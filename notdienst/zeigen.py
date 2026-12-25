"""„Kurz etwas zeigen“: Bild, PDF, Video oder Text für begrenzte Zeit auf dem Fernseher.

Grundsatz: Der Notdienst kommt immer von selbst zurück. Darum
  * hat jede Einblendung ein Ende (höchstens HOECHSTDAUER, nie über die Öffnungszeit hinaus),
  * steht der Stand nur im Arbeitsspeicher – nach einem Neustart ist die Einblendung weg,
  * zählt der Fernseher die Restzeit selbst herunter, auch wenn der Server ausfällt.
AirPlay gibt es in zwei Arten (Einstellung „airplay“): auf Knopfdruck, befristet und mit PIN am Handy,
oder dauerhaft in den Öffnungszeiten; dann erscheint bei jeder Anfrage ein neuer Code am Fernseher.
Der Webserver schreibt nur einen Auftrag (config.AIRPLAY), das Programm airplay.py am Bildschirm
startet und beendet damit den Empfänger.
"""
import datetime as dt
import json
import logging
import os
import re
import secrets
import shutil
import subprocess
import threading
import time

from . import config, oeffnung

log = logging.getLogger("zeigen")
ORDNER = os.path.join(config.STATE, "zeigen")
DAUERN = (2, 5, 10, 20, 30, 60)       # Minuten zur Auswahl
HOECHSTDAUER = max(DAUERN)
AIRPLAY_DAUERN = (10, 20, 30)
TEXT_MAX = 160
CODE_SICHTBAR = 90                     # s, so lange steht ein AirPlay-Code am Fernseher
PDF_SEITEN = 10
RESERVE = 300 * 1024 * 1024            # so viel muss auf der Speicherkarte frei bleiben
MAX = {"bild": 10 * 1024 * 1024, "pdf": 20 * 1024 * 1024, "video": 150 * 1024 * 1024}
MIME = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp",
        "mp4": "video/mp4", "webm": "video/webm"}
SPERRE_TEXT = ("Etwas zeigen geht nur während Ihrer Öffnungszeiten. Sonst brauchen die Menschen vor dem "
               "Schaufenster den Notdienst.")


class Fehler(Exception):
    """Meldung für die Handyseite."""


def dateityp(kopf):
    """(art, endung) anhand des Inhalts, nicht des Namens."""
    if kopf.startswith(b"\xff\xd8\xff"):
        return "bild", "jpg"
    if kopf.startswith(b"\x89PNG\r\n\x1a\n"):
        return "bild", "png"
    if kopf[:4] == b"RIFF" and kopf[8:12] == b"WEBP":
        return "bild", "webp"
    if kopf.startswith(b"%PDF-"):
        return "pdf", "pdf"
    if kopf[4:8] == b"ftyp" and kopf[8:12] not in (b"heic", b"heix", b"mif1", b"msf1", b"avif"):
        return "video", "mp4"          # auch .mov vom iPhone
    if kopf.startswith(b"\x1a\x45\xdf\xa3"):
        return "video", "webm"
    return None, None


class Zeigen:
    def __init__(self):
        self.lock = threading.RLock()
        self.upload = threading.Lock()   # immer nur eine Datei gleichzeitig annehmen
        self.aktiv = None                # {id, typ, bis, wechsel, ton, text | dateien}
        self.airplay = None              # Auftrag: {id, dauer, bis, name, ton, pin (nur auf Knopfdruck)}
        self.airplay_stand = {}          # Rückmeldung von airplay.py
        self.code = None                 # (Code, sichtbar bis) – von UxPlay für ein anfragendes Handy
        self.fehler = ""
        self._leeren()
        self._airplay_auftrag(None)

    # ---------- Zeiten ----------
    def ende(self, ot, minuten, erlaubt, now=None):
        """Ende als Unixzeit; Fehler, wenn gerade geschlossen ist oder die Dauer nicht passt."""
        now = now or dt.datetime.now()
        if minuten not in erlaubt:
            raise Fehler("Bitte eine der angebotenen Zeiten wählen.")
        zu = oeffnung.offen_bis(ot, now)
        if not zu:
            raise Fehler(SPERRE_TEXT)
        return min(now + dt.timedelta(minutes=minuten), zu).timestamp()

    # ---------- Einblendung ----------
    def _leeren(self, behalten=None):
        """Nur die eigenen, vorübergehenden Dateien – der Ordner gehört allein dieser Funktion."""
        try:
            for name in os.listdir(ORDNER):
                if name != behalten:
                    shutil.rmtree(os.path.join(ORDNER, name), ignore_errors=True)
        except OSError:
            pass

    def _setzen(self, neu):
        with self.lock:
            if self.airplay and not self.airplay["dauer"]:
                self.airplay_aus()
            self.aktiv, self.fehler = neu, ""
            self._leeren(neu["id"])
        log.info("Zeige %s bis %s", neu["typ"], time.strftime("%H:%M", time.localtime(neu["bis"])))

    def text(self, text, bis, wechsel=False):
        text = re.sub(r"[ \t]+", " ", str(text or "")).strip()
        if not text:
            raise Fehler("Bitte einen Text eingeben.")
        if len(text) > TEXT_MAX:
            raise Fehler(f"Der Text ist zu lang (höchstens {TEXT_MAX} Zeichen).")
        self._setzen({"id": secrets.token_hex(8), "typ": "text", "text": text, "bis": bis,
                      "wechsel": bool(wechsel), "ton": False})

    def datei(self, strom, laenge, bis_fn, wechsel=False, ton=False):
        """Datei aus der Anfrage in Stücken auf die Karte schreiben. bis_fn liefert das Ende erst
        nach dem Hochladen, damit ein langsames Handy keine Anzeigezeit kostet."""
        if laenge <= 0:
            raise Fehler("Die Datei ist leer.")
        if laenge > max(MAX.values()):
            raise Fehler("Die Datei ist zu groß (Videos höchstens 150 MB).")
        if not self.upload.acquire(blocking=False):
            raise Fehler("Es wird gerade schon etwas hochgeladen. Bitte kurz warten.")
        kennung = secrets.token_hex(8)
        ziel = os.path.join(ORDNER, kennung)
        fertig = False
        try:
            kopf = strom.read(min(laenge, 64))
            art, endung = dateityp(kopf)
            if not art:
                raise Fehler("Dieses Format geht leider nicht. Möglich sind Fotos, PDF und Videos (MP4).")
            if laenge > MAX[art]:
                raise Fehler(f"Die Datei ist zu groß (höchstens {MAX[art] // 1024 // 1024} MB).")
            os.makedirs(ziel, exist_ok=True)
            if shutil.disk_usage(ziel).free < laenge + RESERVE:
                raise Fehler("Auf der Speicherkarte des Geräts ist zu wenig Platz.")
            name = f"datei.{endung}"
            with open(os.path.join(ziel, name), "wb") as f:
                f.write(kopf)
                offen = laenge - len(kopf)
                while offen:
                    stueck = strom.read(min(offen, 256 * 1024))
                    if not stueck:
                        raise Fehler("Die Übertragung wurde unterbrochen. Bitte noch einmal versuchen.")
                    f.write(stueck)
                    offen -= len(stueck)
            dateien = self._pdf(ziel, name) if art == "pdf" else [name]
            self._setzen({"id": kennung, "typ": "video" if art == "video" else "bild",
                          "dateien": dateien, "bis": bis_fn(), "wechsel": bool(wechsel), "ton": bool(ton)})
            fertig = True
        except OSError as e:             # Handy weg (Zeitüberschreitung) oder Karte voll
            log.warning("Hochladen abgebrochen: %s", e)
            raise Fehler("Die Übertragung wurde unterbrochen. Bitte noch einmal versuchen.") from None
        finally:
            if not fertig:
                shutil.rmtree(ziel, ignore_errors=True)
            self.upload.release()

    @staticmethod
    def _pdf(ziel, name):
        """PDF-Seiten in Bilder umwandeln (ruhiger und sparsamer als ein PDF-Betrachter am Fernseher)."""
        if not shutil.which("pdftoppm"):
            raise Fehler("PDF geht erst nach dem nächsten nächtlichen Update des Geräts. "
                         "Bis dahin bitte ein Foto oder Bildschirmfoto nehmen.")
        try:
            subprocess.run(["pdftoppm", "-jpeg", "-l", str(PDF_SEITEN), "-scale-to", "1920",
                            os.path.join(ziel, name), os.path.join(ziel, "seite")],
                           check=True, timeout=90, stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (subprocess.SubprocessError, OSError):
            raise Fehler("Dieses PDF kann nicht gelesen werden (beschädigt oder mit Passwort geschützt?).") from None
        seiten = sorted((n for n in os.listdir(ziel) if n.startswith("seite")),
                        key=lambda n: int(re.search(r"(\d+)\.jpg$", n).group(1)))
        if not seiten:
            raise Fehler("Dieses PDF enthält keine Seiten.")
        os.remove(os.path.join(ziel, name))
        return seiten

    def beenden(self, fehler=""):
        with self.lock:
            self.aktiv, self.fehler = None, fehler
            self._leeren()

    def fehler_melden(self, kennung):
        """Der Fernseher konnte die Datei nicht abspielen."""
        with self.lock:
            if self.aktiv and self.aktiv["id"] == kennung:
                self.beenden("Der Fernseher kann diese Datei leider nicht abspielen. iPhone-Tipp: Einstellungen → "
                             "Kamera → Formate → „Maximale Kompatibilität“ und das Video neu aufnehmen.")

    def aufraeumen(self):
        """Regelmäßig aufgerufen: Abgelaufenes beenden."""
        with self.lock:
            if self.aktiv and self.aktiv["bis"] <= time.time():
                self.beenden()
            if self.airplay and self.airplay["bis"] <= time.time():
                self.airplay_aus()

    def fernseher(self, mit_code=False):
        """Stand für den Fernseher. Den AirPlay-Code bekommt nur das Gerät selbst (mit_code)."""
        self.aufraeumen()
        with self.lock:
            a = self.aktiv
            code = {"code": self.aktueller_code()} if mit_code else {}
            if not a:
                return {"id": None, **code}
            out = {"id": a["id"], "typ": a["typ"], "rest": max(0, a["bis"] - time.time()),
                   "wechsel": a["wechsel"], "ton": a["ton"], **code}
            if a["typ"] == "text":
                out["text"] = a["text"]
            else:
                out["dateien"] = [f"/api/zeigen-datei/{a['id']}/{n}" for n in a["dateien"]]
            return out

    def pfad(self, kennung, name):
        with self.lock:
            a = self.aktiv
            if a and a["id"] == kennung and name in a.get("dateien", ()):
                return os.path.join(ORDNER, kennung, name), MIME[name.rsplit(".", 1)[-1]]
        return None, None

    # ---------- AirPlay ----------
    @staticmethod
    def _airplay_auftrag(daten):
        try:
            config.atomic_write(config.AIRPLAY, json.dumps(daten or {}), 0o644)
        except OSError as e:
            log.warning("AirPlay-Auftrag nicht geschrieben: %s", e)

    def _airplay_start(self, bis, name, ton, dauer):
        self.airplay = {"id": secrets.token_hex(8), "dauer": dauer, "bis": bis, "name": name, "ton": bool(ton)}
        if not dauer:
            self.airplay["pin"] = f"{secrets.randbelow(9000) + 1000}"
        self.airplay_stand, self.code = {}, None
        self._airplay_auftrag(self.airplay)

    def airplay_an(self, bis, name, ton):
        """Auf Knopfdruck, befristet."""
        if not shutil.which("uxplay"):
            raise Fehler("AirPlay wird beim nächsten nächtlichen Update des Geräts nachgerüstet. "
                         "Bitte morgen noch einmal versuchen.")
        with self.lock:
            self.beenden()
            self._airplay_start(bis, name, ton, False)

    def airplay_aus(self):
        with self.lock:
            if self.airplay:
                self.airplay, self.code = None, None
                self._airplay_auftrag(None)

    def airplay_dauer(self, an, ot, name, ton, now=None):
        """Dauerbetrieb nachführen (alle paar Sekunden aufgerufen): in den Öffnungszeiten an, sonst aus."""
        zu = oeffnung.offen_bis(ot, now or dt.datetime.now()) if an and shutil.which("uxplay") else None
        with self.lock:
            p = self.airplay
            if zu:
                soll = (True, zu.timestamp(), name, bool(ton))
                if not p or (p["dauer"], p["bis"], p["name"], p["ton"]) != soll:
                    self._airplay_start(zu.timestamp(), name, ton, True)
            elif p and p["dauer"]:
                self.airplay_aus()

    def airplay_melden(self, stand):
        """Rückmeldung von airplay.py: läuft/Fehler, neuer Code, oder Verbindung steht (code = "")."""
        with self.lock:
            if not self.airplay or stand.get("id") != self.airplay["id"]:
                return
            if "code" in stand:
                code = str(stand["code"] or "")
                self.code = (code, time.time() + CODE_SICHTBAR) if re.fullmatch(r"\d{4}", code) else None
            if "laeuft" in stand:
                self.airplay_stand = {"laeuft": bool(stand["laeuft"]), "fehler": str(stand.get("fehler") or "")[:200]}

    def aktueller_code(self):
        return self.code[0] if self.code and self.code[1] > time.time() else None

    # ---------- Handyseite ----------
    def stand(self, cfg_ot, modus, ton, now=None):
        now = now or dt.datetime.now()
        zu = oeffnung.offen_bis(cfg_ot, now)
        with self.lock:
            tv = self.fernseher()
            uhr = lambda ts: time.strftime("%H:%M", time.localtime(ts))
            a, p = self.aktiv, self.airplay
            return {
                "erlaubt": bool(zu), "sperre": "" if zu else SPERRE_TEXT,
                "offen_bis": zu.strftime("%H:%M") if zu else "",
                "dauern": DAUERN, "airplay_dauern": AIRPLAY_DAUERN, "text_max": TEXT_MAX, "max": MAX,
                "aktiv": {**tv, "bis": uhr(a["bis"])} if a else None,
                "fehler": self.fehler,
                "airplay": {"vorhanden": bool(shutil.which("uxplay")), "an": bool(p),
                            "modus": modus, "ton": bool(ton),
                            **({"pin": p.get("pin"), "code": self.aktueller_code(), "bis": uhr(p["bis"]),
                                "name": p["name"], **self.airplay_stand} if p else {})},
            }
