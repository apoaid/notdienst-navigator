"""Notdienstdaten laden (CSV von apothekennotdienste-saarland.de), zwischenspeichern,
die aktuell diensthabenden Apotheken bestimmen und nach Entfernung sortieren."""
import csv
import datetime as dt
import glob
import io
import json
import logging
import os
import random
import re
import threading
import time
import urllib.request

from . import config
from .geo import Geocoder, haversine_km, Q_TEXT

log = logging.getLogger("dienste")

FETCH_DAYS_BACK = 1
FETCH_DAYS_AHEAD = 21   # drei Wochen Vorrat: Anzeige läuft auch ohne Netz weiter
RETRY_MIN, RETRY_MAX = 10 * 60, 20 * 60   # nach Fehler: neuer Versuch nach 10–20 min (gestreut) …
RETRY_CAP = 2 * 3600                      # … bei anhaltendem Fehler immer seltener, höchstens alle 2 h
# (ist der Server der Kammer gestört, sollen ihn nicht hunderte Geräte im Minutentakt bedrängen)
STALE_AFTER = 26 * 3600                    # älter als das -> Warnung auf dem Bildschirm
FAIL_ALARM_AFTER = 60 * 60                 # tägliche Abfrage seit 1 h erfolglos -> Warnung


def parse_csv(text):
    """CSV -> Liste von Diensten (dict). Unvollständige Zeilen werden übersprungen."""
    text = text.lstrip("﻿")
    out = []
    for r in csv.DictReader(io.StringIO(text), delimiter=";"):
        try:
            name = (r.get("Apothekenname") or "").strip()
            if not name:
                continue
            start = dt.datetime.strptime(f'{r["Startdatum"]} {r["Startzeit"]}', "%d.%m.%Y %H:%M")
            end = dt.datetime.strptime(f'{r["Enddatum"]} {r["Endzeit"]}', "%d.%m.%Y %H:%M")
        except (KeyError, ValueError):
            continue
        out.append({
            "name": name,
            "street": (r.get("Strasse") or "").strip(),
            "plz": (r.get("PLZ") or "").strip(),
            "city": (r.get("Ort") or "").strip(),
            "phone": (r.get("Telefon") or "").strip(),
            "start": start.isoformat(timespec="minutes"),
            "end": end.isoformat(timespec="minutes"),
        })
    return out


def phone_e164(phone):
    """'06831/4 88 15 80' -> '+4968314881580' (für vCard/Anruf)."""
    digits = re.sub(r"[^\d+]", "", phone or "")
    if digits.startswith("+"):
        return digits
    if digits.startswith("00"):
        return "+" + digits[2:]
    if digits.startswith("0"):
        return "+49" + digits[1:]
    return digits


class Dienste:
    """Hält die Daten im Speicher; ein Hintergrund-Thread lädt regelmäßig nach."""

    def __init__(self, geo_path=None):
        self.geo = Geocoder(geo_path or config.GEO_DB)
        self.lock = threading.Lock()
        self.entries = []
        self.fetched_at = None     # Zeitpunkt des letzten erfolgreichen Downloads
        self.last_error = None
        self.next_retry = 0
        self.failing_since = None  # Zeitpunkt des ersten fehlgeschlagenen Versuchs
        self.fail_count = 0
        self._geo_cache = {}
        self._corrections = {}
        self._load_corrections()
        self._load_cache()

    # ---------- Laden ----------
    def _cache_file(self):
        return os.path.join(config.CACHE_DIR, "notdienste.json")

    def _load_cache(self):
        data = config.read_json(self._cache_file())
        if data:
            self.entries = data.get("entries", [])
            self.fetched_at = data.get("fetched_at")
            log.info("Zwischenspeicher geladen: %d Dienste vom %s", len(self.entries), self.fetched_at)

    def _load_corrections(self):
        """korrekturen.csv: Name;PLZ;Breite;Länge – überschreibt die Geokodierung."""
        try:
            with open(config.CORRECTIONS, encoding="utf-8-sig") as f:
                for row in csv.reader(f, delimiter=";"):
                    if len(row) >= 4 and not row[0].startswith("#"):
                        try:
                            self._corrections[(row[0].strip(), row[1].strip())] = (
                                float(row[2].replace(",", ".")), float(row[3].replace(",", ".")))
                        except ValueError:
                            pass
        except OSError:
            pass

    def fetch(self, plz="66", now=None):
        now = now or dt.datetime.now()
        von = (now - dt.timedelta(days=FETCH_DAYS_BACK)).strftime("%Y%m%d")
        bis = (now + dt.timedelta(days=FETCH_DAYS_AHEAD)).strftime("%Y%m%d")
        url = config.DATA_URL.format(von=von, bis=bis, plz=plz)
        req = urllib.request.Request(url, headers={"User-Agent": "Notdienst-Navigator/1.0 (Schaufenster-Anzeige; +https://github.com/apoaid/notdienst-navigator)"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
        entries = parse_csv(raw.decode("utf-8", errors="replace"))
        if not entries:
            raise ValueError("CSV enthält keine Dienste")
        fetched = now.isoformat(timespec="seconds")
        with self.lock:
            self.entries, self.fetched_at, self.last_error = entries, fetched, None
        config.atomic_write(self._cache_file(), json.dumps(
            {"fetched_at": fetched, "url": url, "entries": entries}, ensure_ascii=False))
        # Rohdatei zur Nachvollziehbarkeit aufheben (letzte 10)
        config.atomic_write(os.path.join(config.CACHE_DIR, f"csv_{now:%Y%m%d_%H%M}.csv"),
                            raw.decode("utf-8", errors="replace"))
        for old in sorted(glob.glob(os.path.join(config.CACHE_DIR, "csv_*.csv")))[:-10]:
            os.remove(old)
        log.info("%d Dienste geladen (%s – %s)", len(entries), von, bis)
        return len(entries)

    def due(self, fetch_minute, now=None):
        """Einmal täglich zur gerätespezifischen Zeit laden (fetch_minute = Minuten nach
        Mitternacht). Zusätzlich nachholen, wenn die Daten älter als 24 h sind oder die
        nächsten 2 Tage nicht abdecken (z. B. Gerät war aus)."""
        now = now or dt.datetime.now()
        if self.failing_since is not None:
            return time.time() >= self.next_retry
        if not self.fetched_at:
            return True
        last = dt.datetime.fromisoformat(self.fetched_at)
        if now - last > dt.timedelta(hours=24):
            return True
        cov = self.covered_until()
        if not cov or cov < (now + dt.timedelta(days=2)).isoformat(timespec="minutes"):
            return True
        today_slot = now.replace(hour=fetch_minute // 60, minute=fetch_minute % 60, second=0, microsecond=0)
        return now >= today_slot and last < today_slot

    def maybe_fetch(self, plz="66", fetch_minute=360):
        if not self.due(fetch_minute):
            return
        try:
            self.fetch(plz)
            self.failing_since = None
            self.fail_count = 0
        except Exception as e:  # Netzfehler, Serverfehler, kaputte CSV
            self.last_error = f"{type(e).__name__}: {e}"
            self.failing_since = self.failing_since or time.time()
            faktor = 2 ** min(self.fail_count, 4)   # 1, 2, 4, 8, 16
            self.fail_count += 1
            self.next_retry = time.time() + min(random.randint(RETRY_MIN, RETRY_MAX) * faktor,
                                                RETRY_CAP + random.randint(0, 900))
            log.warning("Laden fehlgeschlagen: %s", self.last_error)

    def run_forever(self, get_settings):
        while True:
            plz, minute = get_settings()
            self.maybe_fetch(plz, minute)
            time.sleep(30)

    def health(self, now=None):
        """Ampel für Bildschirm und Einrichtungsseite: (ok, Meldung)."""
        now = now or dt.datetime.now()
        if not self.fetched_at:
            return False, "Noch keine Notdienstdaten geladen."
        age = (now - dt.datetime.fromisoformat(self.fetched_at)).total_seconds()
        if age > STALE_AFTER:
            return False, f"Notdienstdaten seit {int(age // 3600)} Stunden nicht aktualisiert."
        if self.failing_since and time.time() - self.failing_since > FAIL_ALARM_AFTER:
            return False, "Tägliche Aktualisierung der Notdienstdaten schlägt fehl."
        return True, ""

    # ---------- Auswerten ----------
    def locate(self, e):
        key = (e["name"], e["plz"])
        if key in self._corrections:
            lat, lon = self._corrections[key]
            return lat, lon, 0
        k2 = (e["name"], e["street"], e["plz"])
        if k2 not in self._geo_cache:
            self._geo_cache[k2] = self.geo.geocode(e["street"], e["plz"], e["city"], e["name"])
        return self._geo_cache[k2]

    def current(self, home_lat, home_lon, count=4, now=None):
        """Aktuell diensthabende Apotheken, nächste zuerst."""
        now = now or dt.datetime.now()
        iso = now.isoformat(timespec="minutes")
        with self.lock:
            active = [e for e in self.entries if e["start"] <= iso < e["end"]]
        result = []
        for e in active:
            loc = self.locate(e)
            item = dict(e)
            if loc:
                item.update(lat=loc[0], lon=loc[1], geo_quality=Q_TEXT.get(loc[2], "Korrektur"))
                if home_lat is not None:
                    item["km"] = round(haversine_km(home_lat, home_lon, loc[0], loc[1]), 1)
            result.append(item)
        result.sort(key=lambda x: x.get("km", 9999))
        return result[:count], len(active)

    def next_change(self, now=None):
        """Nächster Wechselzeitpunkt (für die Anzeige 'Dienst bis ...')."""
        now = now or dt.datetime.now()
        iso = now.isoformat(timespec="minutes")
        with self.lock:
            ends = sorted({e["end"] for e in self.entries if e["start"] <= iso < e["end"]})
        return ends[0] if ends else None

    def imprecise(self):
        """Apotheken aus den Daten, die nur ungefähr (Straße/PLZ) oder gar nicht verortet
        werden konnten – z. B. neu eröffnete, die noch nicht in OpenStreetMap stehen."""
        with self.lock:
            uniq = {(e["name"], e["street"], e["plz"]): e for e in self.entries}
        out = []
        for e in uniq.values():
            loc = self.locate(e)
            q = Q_TEXT.get(loc[2], "Korrektur") if loc else "nicht gefunden"
            if q in ("Straße", "PLZ-Gebiet", "nicht gefunden"):
                out.append({"name": e["name"], "address": f'{e["street"]}, {e["plz"]} {e["city"]}', "quality": q})
        return sorted(out, key=lambda x: x["name"])

    def covered_until(self):
        with self.lock:
            return max((e["end"] for e in self.entries), default=None)
