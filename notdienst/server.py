"""Webserver des Notdienst-Navigators (nur Python-Standardbibliothek + segno).

  /anzeige          Bildschirm im Schaufenster (Kiosk-Browser)
  /einrichtung      Einrichtungsseite (Handy über Access Point oder im Apotheken-Netz)
  /api/...          Daten für alle Seiten
Alle unbekannten Adressen -> Umleitung auf /einrichtung (Captive Portal).
"""
import datetime as dt
import hashlib
import http.server
import json
import logging
import os
import re
import secrets
import socketserver
import sys
import threading
import time
import urllib.parse

from . import config, sdnotify
from .dienste import Dienste
from .mapsvg import MapRenderer
from . import qr
from . import melder
from . import oeffnung
from . import spende
from .zeigen import Zeigen, Fehler, DAUERN, AIRPLAY_DAUERN
from .version import version, brand
from . import version as versionen
from . import apotheken_a

log = logging.getLogger("server")
WEB = os.path.join(config.BASE, "web")
OWN_HOSTS = {"localhost", "127.0.0.1", "10.42.0.1"}
# notdienst.local, bei mehreren Geräten im selben Netz auch notdienst-2.local usw. (Avahi)
OWN_NAME = re.compile(r"notdienst(-\d+)?(\.local)?")
SESSIONS = {}  # token -> Ablaufzeit
SESSION_TTL = 3600
LOGO_TYPEN = {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp", "svg": "image/svg+xml"}


def logo_typ(daten):
    """Dateityp anhand des Inhalts (nicht des Namens) erkennen."""
    if daten.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if daten.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if daten[:4] == b"RIFF" and daten[8:12] == b"WEBP":
        return "webp"
    kopf = daten[:2000].lstrip(b"\xef\xbb\xbf \t\r\n").lower()
    if (kopf.startswith(b"<?xml") or kopf.startswith(b"<svg")) and b"<svg" in kopf:
        return "svg"
    return None


def logo_url(cfg):
    return f"/api/logo?v={cfg.get('logo_ver', 0)}" if cfg.get("logo") else ""


def spende_stand(cfg):
    code = cfg.get("spende_code") or ""
    if not code:
        return {"aktiv": False, "code": False, "effekte": bool(cfg.get("effekte", True))}
    ok, info = spende.pruefen(code, cfg["pharmacy"])
    out = {"aktiv": ok, "code": True, "effekte": bool(cfg.get("effekte", True))}
    if ok:
        out.update(info)
    else:
        out["fehler"] = info
    return out


def oeffnungszeiten(cfg):
    ot = cfg.get("opening_times")
    return ot if ot else oeffnung.aus_text(cfg.get("opening_hours"))


class App:
    def __init__(self):
        self.cfg = config.load()
        if config.ensure_fetch_minute(self.cfg):
            config.save(self.cfg)
        self.cfg_lock = threading.Lock()
        self.dienste = Dienste()
        self.maps = MapRenderer(config.GEO_DB)
        self.zeigen = Zeigen()
        self.map_cache = {}  # key -> svg
        self.started = time.time()

    def reload_cfg(self):
        with self.cfg_lock:
            self.cfg = config.load()

    def save_cfg(self, cfg):
        with self.cfg_lock:
            config.save(cfg)
            self.cfg = cfg

    def airplay_name(self):
        # zweites Gerät im selben Netz (notdienst-2): Nummer in den AirPlay-Namen übernehmen
        nr = re.search(r"-(\d+)\.local", self.net().get("lan_name") or "")
        return "Notdienst-Fernseher" + (f" {nr[1]}" if nr else "")

    def zeigen_takt(self):
        """Abgelaufenes beenden und den AirPlay-Dauerbetrieb den Öffnungszeiten nachführen."""
        cfg = self.cfg
        self.zeigen.aufraeumen()
        self.zeigen.airplay_dauer(cfg["configured"] and cfg.get("airplay") == "dauer", oeffnungszeiten(cfg),
                                  self.airplay_name(), cfg.get("airplay_ton", True))

    def zeigen_stand(self):
        cfg = self.cfg
        return self.zeigen.stand(oeffnungszeiten(cfg), cfg.get("airplay"), cfg.get("airplay_ton", True))

    def net(self):
        return config.read_json(config.NET_STATUS, {}) or {}

    # ---------- Anzeige ----------
    def anzeige(self, now=None):
        cfg, net = self.cfg, self.net()
        now = now or dt.datetime.now()
        out = {
            "now": now.isoformat(timespec="seconds"),
            "configured": cfg["configured"],
            "version": version(), "brand": brand(),
            "net": {k: net.get(k) for k in ("mode", "ssid", "ip", "ap_ssid", "online", "apply", "updated", "lan_name")},
            "data": {
                "ok": self.dienste.health()[0],
                "warning": self.dienste.health()[1],
                "fetch_time": "%02d:%02d" % divmod(cfg.get("fetch_minute") or 360, 60),
                "fetched_at": self.dienste.fetched_at,
                "covered_until": self.dienste.covered_until(),
                "error": self.dienste.last_error,
            },
        }
        ap_ip = net.get("ap_ip") or "10.42.0.1"
        out["setup"] = {"ssid": net.get("ap_ssid") or "Notdienst", "url": f"http://{ap_ip}",
                        "lan_url": "http://" + (net.get("lan_name") or "notdienst.local")}
        # Gespeichert, aber noch ohne Netz: Einrichtungsbildschirm mit dem (noch gültigen) bisherigen
        # WLAN-Passwort stehen lassen, sonst kommt nach einer Unterbrechung niemand mehr aufs Gerät.
        netz_fehlt = bool(cfg["configured"] and cfg.get("ap_password_neu")
                          and net.get("mode") == "ap" and not net.get("wifi_ssid"))
        if not cfg["configured"] or netz_fehlt:
            # Ersteinrichtung: Passwort steht auf dem Bildschirm, damit man sich verbinden kann
            out["setup"]["netz_fehlt"] = netz_fehlt
            pw = cfg.get("ap_password", "")
            out["setup"]["password"] = pw
            out["setup"]["wifi_qr"] = qr.svg(qr.wifi_text(out["setup"]["ssid"], pw), "l") if pw else ""
            out["setup"]["url_qr"] = qr.svg(out["setup"]["url"] + "/einrichtung", "l")
            out["mode"] = "setup"
            return out

        ph = cfg["pharmacy"]
        out["mode"] = "dienst"
        out["pharmacy"] = {k: ph.get(k) for k in ("name", "street", "plz", "city", "phone")}
        out["opening_hours"] = [[d, cfg["opening_hours"].get(d, "")] for d in config.WEEKDAYS
                                if cfg["opening_hours"].get(d)]
        out["footer"] = cfg.get("footer", "")
        out["burnin"] = bool(cfg.get("burnin", True))
        out["logo"] = logo_url(cfg)
        out["apotheken_a"] = apotheken_a.url(cfg)
        sp = spende_stand(cfg)
        out["spende"] = {"org": sp["org"], "effekte": sp["effekte"], "jahreszeit": spende.jahreszeit(now.date())} \
            if sp["aktiv"] else None
        if net.get("mode") == "ap":
            out["setup"]["qr"] = qr.svg(out["setup"]["url"] + "/einrichtung", "l")

        items, n_active = self.dienste.current(ph.get("lat"), ph.get("lon"),
                                               int(cfg.get("show_count", 4)), now)
        out["active_total"] = n_active
        out["until"] = self.dienste.next_change(now)
        out["items"] = []
        for i, e in enumerate(items, 1):
            e = dict(e)
            e["nr"] = i
            e["qr"] = qr.svg(qr.vcard(e))
            out["items"].append(e)
        pts = tuple((e["nr"], round(e["lat"], 5), round(e["lon"], 5)) for e in out["items"] if "lat" in e)
        home = (round(ph["lat"], 5), round(ph["lon"], 5)) if ph.get("lat") is not None else None
        key = hashlib.sha1(repr((home, pts)).encode()).hexdigest()[:16]
        if key not in self.map_cache:
            self.map_cache = {key: self.maps.render(home, pts, 600, 480)}  # nur aktuelle Karte halten
        out["map"] = f"/api/karte/{key}.svg"
        return out


APP = None


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "Notdienst/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        log.debug("%s %s", self.address_string(), fmt % args)

    # ---------- Hilfen ----------
    def send(self, code, body, ctype="application/json; charset=utf-8", headers=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        if "Cache-Control" not in (headers or {}):
            self.send_header("Cache-Control", "no-store")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def redirect(self, url):
        self.send(302, "", "text/plain", {"Location": url})

    def body_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 100_000:
            return {}
        try:
            return json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return {}

    def authed(self):
        if not APP.cfg.get("password_hash"):
            return True
        for part in (self.headers.get("Cookie") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == "nd_session" and SESSIONS.get(v, 0) > time.time():
                SESSIONS[v] = time.time() + SESSION_TTL
                return True
        return False

    def neue_sitzung(self):
        tok = secrets.token_urlsafe(24)
        SESSIONS[tok] = time.time() + SESSION_TTL
        return {"Set-Cookie": f"nd_session={tok}; HttpOnly; SameSite=Strict; Path=/"}

    def lokal(self):
        """Anfrage kommt vom Gerät selbst (Kiosk-Browser, airplay.py)."""
        return self.client_address[0] in ("127.0.0.1", "::1", "::ffff:127.0.0.1")

    def datei_senden(self, pfad, ctype):
        """Datei in Stücken senden, mit Range (Videos brauchen das zum Abspielen und Wiederholen)."""
        try:
            f = open(pfad, "rb")
        except OSError:
            return self.send(404, {"error": "nicht gefunden"})
        with f:
            groesse = os.fstat(f.fileno()).st_size
            von, bis, code = 0, groesse - 1, 200
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
            if m and (m[1] or m[2]):
                if m[1]:
                    von, bis = int(m[1]), min(int(m[2]) if m[2] else groesse - 1, groesse - 1)
                else:
                    von = max(0, groesse - int(m[2]))
                if von > bis:
                    return self.send(416, "", ctype, {"Content-Range": f"bytes */{groesse}"})
                code = 206
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(bis - von + 1))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            if code == 206:
                self.send_header("Content-Range", f"bytes {von}-{bis}/{groesse}")
            self.end_headers()
            if self.command == "HEAD":
                return
            f.seek(von)
            offen = bis - von + 1
            try:
                while offen and (stueck := f.read(min(offen, 256 * 1024))):
                    self.wfile.write(stueck)
                    offen -= len(stueck)
            except (BrokenPipeError, ConnectionResetError):
                self.close_connection = True   # Browser hat abgebrochen (z. B. Sprung im Video)

    def static(self, name, ctype):
        path = os.path.join(WEB, name)
        try:
            with open(path, "rb") as f:
                self.send(200, f.read(), ctype)
        except OSError:
            self.send(404, {"error": "nicht gefunden"})

    # ---------- GET ----------
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        p = url.path
        host = (self.headers.get("Host") or "").split(":")[0].lower()
        if (host and host not in OWN_HOSTS and not OWN_NAME.fullmatch(host)
                and not host.replace(".", "").isdigit()):
            # fremder Hostname (Captive-Portal-Prüfung des Handys) -> Einrichtungsseite
            ap_ip = APP.net().get("ap_ip") or "10.42.0.1"
            return self.redirect(f"http://{ap_ip}/einrichtung")
        if p == "/":
            return self.redirect("/einrichtung")
        if p == "/anzeige":
            return self.static("anzeige.html", "text/html; charset=utf-8")
        if p == "/einrichtung":
            return self.static("einrichtung.html", "text/html; charset=utf-8")
        if p == "/api/zeigen-stand":
            return self.send(200, APP.zeigen.fernseher(mit_code=self.lokal()))
        if p.startswith("/api/zeigen-datei/"):
            teile = p.split("/")
            pfad, ctype = APP.zeigen.pfad(teile[3], teile[4]) if len(teile) == 5 else (None, None)
            return self.datei_senden(pfad, ctype) if pfad else self.send(404, {"error": "nicht gefunden"})
        if p == "/api/zeigen":
            if not self.authed():
                return self.send(401, {"login": True})
            return self.send(200, {"configured": APP.cfg["configured"], **APP.zeigen_stand()})
        if p.startswith("/static/"):
            name = os.path.basename(p)
            ext = name.rsplit(".", 1)[-1]
            ctype = {"css": "text/css", "js": "application/javascript", "svg": "image/svg+xml",
                     "png": "image/png", "woff2": "font/woff2"}.get(ext, "application/octet-stream")
            return self.static(name, ctype)
        if p == "/api/anzeige":
            return self.send(200, APP.anzeige())
        if p.startswith("/api/karte/"):
            key = p.rsplit("/", 1)[-1].removesuffix(".svg")
            svg = APP.map_cache.get(key)
            return self.send(200 if svg else 404, svg or "", "image/svg+xml",
                             {"Cache-Control": "max-age=3600"} if svg else None)
        if p == "/api/version":
            return self.send(200, {"version": version(), "brand": brand()})
        if p == "/api/health":
            return self.send(200, {"ok": True, "uptime": int(time.time() - APP.started)})
        if p == "/api/einrichtung":
            if not self.authed():
                return self.send(401, {"login": True})
            cfg, net = APP.cfg, APP.net()
            return self.send(200, {
                "configured": cfg["configured"],
                "version": version(), "brand": brand(),
                "versionsstand": versionen.stand(),
                "pharmacy": cfg["pharmacy"],
                "opening_times": oeffnungszeiten(cfg),
                "weekdays": config.WEEKDAYS,
                "footer": cfg.get("footer", ""),
                "burnin": bool(cfg.get("burnin", True)),
                "logo": logo_url(cfg),
                "apotheken_a": apotheken_a.stand(cfg),
                "spende": spende_stand(cfg),
                "email": {**{k: v for k, v in cfg["email"].items() if k != "password"},
                          "password_set": bool(cfg["email"].get("password")),
                          "enabled": melder.enabled(cfg)},
                "net": net,
                "data": {"fetched_at": APP.dienste.fetched_at, "error": APP.dienste.last_error,
                         "ok": APP.dienste.health()[0], "warning": APP.dienste.health()[1],
                         "fetch_time": "%02d:%02d" % divmod(cfg.get("fetch_minute") or 360, 60),
                         "covered_until": APP.dienste.covered_until(),
                         "imprecise": APP.dienste.imprecise()},
            })
        if p in ("/api/logo", "/api/apotheken-a"):
            name = APP.cfg.get("logo") if p == "/api/logo" else apotheken_a.url(APP.cfg) and APP.cfg["apotheken_a"]
            ext = (name or "").rsplit(".", 1)[-1]
            try:
                with open(os.path.join(config.STATE, os.path.basename(name or "-")), "rb") as f:
                    daten = f.read()
            except OSError:
                return self.send(404, {"error": "kein Logo"})
            # SVG könnte Skripte enthalten: nie als eigene Seite ausführen lassen
            return self.send(200, daten, LOGO_TYPEN.get(ext, "application/octet-stream"), {
                "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src data:",
                "X-Content-Type-Options": "nosniff", "Cache-Control": "max-age=86400"})
        if p == "/api/email-vorschlag":
            if not self.authed():
                return self.send(401, {"login": True})
            addr = urllib.parse.parse_qs(url.query).get("adresse", [""])[0]
            pr = melder.preset_for(addr)
            hinweis, nicht = melder.info_for(addr)
            out = {"found": bool(pr), "hint": hinweis, "unsupported": nicht}
            if pr:
                out.update(host=pr[0], port=pr[1], security=pr[2])
            return self.send(200, out)
        if p == "/api/ort":
            if not self.authed():
                return self.send(401, {"login": True})
            q = urllib.parse.parse_qs(url.query)
            g = APP.dienste.geo.geocode(q.get("street", [""])[0], q.get("plz", [""])[0],
                                        q.get("city", [""])[0], q.get("name", [None])[0])
            if not g:
                return self.send(200, {"found": False})
            from .geo import Q_TEXT
            return self.send(200, {"found": True, "lat": g[0], "lon": g[1], "quality": Q_TEXT[g[2]]})
        # Captive-Portal-Prüfadressen (generate_204, hotspot-detect.html, ...) und alles andere
        return self.redirect("/einrichtung")

    # ---------- POST ----------
    def do_POST(self):
        p = urllib.parse.urlsplit(self.path).path
        if p == "/api/heartbeat":
            os.makedirs(config.RUN, exist_ok=True)
            with open(config.HEARTBEAT, "w") as f:
                f.write(str(time.time()))
            return self.send(200, {"ok": True})

        if p == "/api/login":
            data = self.body_json()
            if config.check_password(APP.cfg, data.get("password", "")):
                return self.send(200, {"ok": True}, headers=self.neue_sitzung())
            time.sleep(1.5)  # Raten bremsen
            return self.send(403, {"error": "Passwort falsch"})

        if p in ("/api/zeigen-fehler", "/api/airplay-status"):   # nur vom Gerät selbst
            data = self.body_json()
            if not self.lokal():
                return self.send(403, {"error": "nicht erlaubt"})
            if p == "/api/zeigen-fehler":
                APP.zeigen.fehler_melden(data.get("id"))
            else:
                APP.zeigen.airplay_melden(data)
            return self.send(200, {"ok": True})

        if not self.authed():
            self.close_connection = True   # Inhalt der Anfrage wurde nicht gelesen
            return self.send(401, {"login": True})

        if p in ("/api/zeigen-text", "/api/zeigen-datei", "/api/zeigen-ende", "/api/airplay",
                 "/api/airplay-einstellung"):
            return self.zeigen_post(p)

        if p == "/api/einrichtung":
            data = self.body_json()
            cfg = config.load()
            ph = data.get("pharmacy") or {}
            for k in ("name", "street", "plz", "city", "phone"):
                if k in ph:
                    cfg["pharmacy"][k] = str(ph[k]).strip()[:120]
            errors = []
            if not (cfg["pharmacy"]["plz"].isdigit() and len(cfg["pharmacy"]["plz"]) == 5):
                errors.append("Bitte eine fünfstellige Postleitzahl angeben.")
            if isinstance(data.get("lat"), (int, float)) and isinstance(data.get("lon"), (int, float)):
                cfg["pharmacy"]["lat"], cfg["pharmacy"]["lon"] = float(data["lat"]), float(data["lon"])
                cfg["pharmacy"]["geo_quality"] = "von Hand"
            else:
                g = APP.dienste.geo.geocode(cfg["pharmacy"]["street"], cfg["pharmacy"]["plz"],
                                            cfg["pharmacy"]["city"], cfg["pharmacy"]["name"])
                if g:
                    from .geo import Q_TEXT
                    cfg["pharmacy"].update(lat=g[0], lon=g[1], geo_quality=Q_TEXT[g[2]])
                else:
                    errors.append("Adresse nicht gefunden. Bitte Straße und PLZ prüfen.")
            if "opening_times" in data:
                ot, fehler = oeffnung.pruefen(data["opening_times"])
                errors += fehler
                cfg["opening_times"] = ot
                cfg["opening_hours"] = oeffnung.als_text(ot)
            if "burnin" in data:
                cfg["burnin"] = bool(data["burnin"])
            if "footer" in data:
                cfg["footer"] = str(data["footer"]).strip()[:200]
            pw = data.get("password") or ""
            if pw:
                if len(pw) < 8 or len(pw) > 63:
                    errors.append("Das Passwort muss 8 bis 63 Zeichen lang sein.")
                else:
                    config.set_password(cfg, pw)
            elif not cfg.get("password_hash"):
                errors.append("Bitte ein eigenes Passwort festlegen.")
            if errors:
                return self.send(400, {"errors": errors})
            cfg["configured"] = True
            APP.save_cfg(cfg)
            log.info("Einrichtung gespeichert: %s", cfg["pharmacy"]["name"])
            # Wer das Passwort gerade vergeben hat, bleibt angemeldet (sonst erscheint mitten in der
            # Ersteinrichtung die Anmeldemaske)
            return self.send(200, {"ok": True, "pharmacy": cfg["pharmacy"]},
                             headers=self.neue_sitzung() if pw else None)

        if p in ("/api/logo", "/api/apotheken-a"):
            feld = "logo" if p == "/api/logo" else "apotheken_a"
            if feld == "apotheken_a" and not apotheken_a.bis():
                return self.send(403, {"errors": ["Das Apotheken-A ist zurzeit nicht freigegeben."]})
            n = int(self.headers.get("Content-Length") or 0)
            if n > config.LOGO_MAX:
                return self.send(400, {"errors": ["Die Datei ist zu groß (höchstens 3 MB)."]})
            daten = self.rfile.read(n)
            typ = logo_typ(daten)
            if not typ:
                return self.send(400, {"errors": ["Bitte ein Bild als PNG, JPG, WebP oder SVG wählen."]})
            cfg = config.load()
            for alt in LOGO_TYPEN:   # vorherige Datei ersetzen
                try:
                    os.remove(os.path.join(config.STATE, f"{feld}.{alt}"))
                except OSError:
                    pass
            with open(os.path.join(config.STATE, f"{feld}.{typ}"), "wb") as f:
                f.write(daten)
            cfg[feld], cfg[feld + "_ver"] = f"{feld}.{typ}", int(time.time())
            APP.save_cfg(cfg)
            return self.send(200, {"ok": True, "logo": logo_url(cfg) if feld == "logo" else apotheken_a.url(cfg)})

        if p in ("/api/logo-entfernen", "/api/apotheken-a-entfernen"):
            feld = "logo" if p == "/api/logo-entfernen" else "apotheken_a"
            cfg = config.load()
            if cfg.get(feld):
                try:
                    os.remove(os.path.join(config.STATE, os.path.basename(cfg[feld])))
                except OSError:
                    pass
            cfg[feld] = ""
            APP.save_cfg(cfg)
            return self.send(200, {"ok": True})

        if p == "/api/wlan":
            data = self.body_json()
            ssid, psk = str(data.get("ssid", "")).strip(), str(data.get("password", ""))
            if not ssid or len(ssid) > 32:
                return self.send(400, {"errors": ["Bitte ein WLAN auswählen."]})
            if psk and not (8 <= len(psk) <= 63):
                return self.send(400, {"errors": ["WLAN-Passwörter haben 8 bis 63 Zeichen."]})
            config.atomic_write(config.NET_REQUEST, json.dumps(
                {"action": "connect", "ssid": ssid, "password": psk, "ts": time.time()}), mode=0o600)
            return self.send(200, {"ok": True})

        if p == "/api/email":
            data = self.body_json()
            cfg = config.load()
            m = cfg["email"]
            if data.get("abschalten"):
                cfg["email"] = dict(config.DEFAULT["email"])
                APP.save_cfg(cfg)
                return self.send(200, {"ok": True, "msg": "E-Mail-Benachrichtigung ist ausgeschaltet."})
            for k in ("host", "user", "from", "to"):
                if k in data:
                    m[k] = str(data[k]).strip()[:200]
            if data.get("password"):
                m["password"] = str(data["password"])[:200]
            try:
                m["port"] = int(data.get("port") or m.get("port") or 587)
            except ValueError:
                return self.send(400, {"errors": ["Port muss eine Zahl sein."]})
            if data.get("security") in ("ssl", "starttls", "none"):
                m["security"] = data["security"]
            if not m["to"]:
                m["to"] = m["from"] or m["user"]   # Standard: Mail an sich selbst
            nicht = melder.info_for(m["from"] or m["user"])[1]
            if nicht:
                return self.send(400, {"errors": [nicht]})
            if not melder.enabled(cfg):
                return self.send(400, {"errors": ["Bitte Mailserver, Benutzername, Passwort und Empfänger angeben."]})
            try:
                melder.send(cfg, "Test: E-Mail-Benachrichtigung eingerichtet",
                            "Diese Test-Nachricht bestätigt: Der Notdienst-Navigator kann Sie per E-Mail "
                            "benachrichtigen, wenn die Notdienstdaten nicht aktualisiert werden können.")
            except Exception as e:
                return self.send(400, {"errors": [f"Test-Mail fehlgeschlagen: {e}"]})
            APP.save_cfg(cfg)   # nur speichern, wenn der Test geklappt hat
            return self.send(200, {"ok": True, "msg": f"Test-Mail an {m['to']} gesendet. Bitte Posteingang (und Spam-Ordner) prüfen."})

        if p == "/api/spende":
            data = self.body_json()
            cfg = config.load()
            if "effekte" in data:
                cfg["effekte"] = bool(data["effekte"])
            if "code" in data:
                code = str(data["code"] or "").strip()
                if code:
                    ok, info = spende.pruefen(code, cfg["pharmacy"])
                    if not ok:
                        return self.send(400, {"errors": [info]})
                cfg["spende_code"] = code
            APP.save_cfg(cfg)
            return self.send(200, {"ok": True, "spende": spende_stand(cfg)})

        if p == "/api/version-wahl":
            tag = self.body_json().get("tag")
            if tag is not None:
                v = next((x for x in versionen.liste() if x.get("tag") == tag), None)
                if not v:
                    return self.send(400, {"errors": ["Diese Version gibt es nicht."]})
                if not v.get("funktioniert", True):
                    return self.send(400, {"errors": ["Diese Version funktioniert nicht mehr: " + (v.get("grund") or "")]})
            # update.sh (als root, über notdienst-umstellen.path) übernimmt den Wechsel und startet neu
            config.atomic_write(config.VERSION_WAHL, json.dumps({"tag": tag, "ts": time.time()}), mode=0o644)
            try:
                os.remove(config.VERSION_HINWEIS)   # alter Hinweis ist mit der neuen Wahl erledigt
            except OSError:
                pass
            log.info("Versionswahl: %s", tag or "immer die neueste")
            return self.send(200, {"ok": True})

        if p == "/api/wlan-suche":
            config.atomic_write(config.NET_REQUEST, json.dumps({"action": "scan", "ts": time.time()}), 0o600)
            return self.send(200, {"ok": True})

        return self.send(404, {"error": "unbekannt"})


    def zeigen_post(self, p):
        z, cfg = APP.zeigen, APP.cfg
        ot = oeffnungszeiten(cfg)
        try:
            if p == "/api/zeigen-datei":
                # Erst alles prüfen, was ohne die Datei geht; wird abgelehnt, bleibt sie ungelesen
                self.close_connection = True
                q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
                minuten = int((q.get("minuten") or ["0"])[0])
                if not cfg["configured"]:
                    raise Fehler("Bitte zuerst das Gerät einrichten.")
                an = lambda k: q.get(k) == ["1"]
                z.ende(ot, minuten, DAUERN)
                self.connection.settimeout(30)   # Handy mittendrin weg: nicht ewig warten
                z.datei(self.rfile, int(self.headers.get("Content-Length") or 0),
                        lambda: z.ende(ot, minuten, DAUERN), an("wechsel"), an("ton"))
            else:
                data = self.body_json()
                if p == "/api/zeigen-ende":
                    z.beenden()
                    z.airplay_aus()          # im Dauerbetrieb nur die Verbindung trennen:
                    APP.zeigen_takt()        # der Empfänger startet gleich neu, mit neuem Code
                elif not cfg["configured"]:
                    raise Fehler("Bitte zuerst das Gerät einrichten.")
                elif p == "/api/zeigen-text":
                    z.text(data.get("text"), z.ende(ot, data.get("minuten"), DAUERN), data.get("wechsel"))
                elif p == "/api/airplay-einstellung":
                    cfg = config.load()
                    if data.get("modus") in ("knopf", "dauer"):
                        cfg["airplay"] = data["modus"]
                    if "ton" in data:
                        cfg["airplay_ton"] = bool(data["ton"])
                    APP.save_cfg(cfg)
                    APP.zeigen_takt()
                elif cfg.get("airplay") == "dauer":
                    raise Fehler("AirPlay ist schon dauerhaft eingeschaltet.")
                else:
                    z.airplay_an(z.ende(ot, data.get("minuten"), AIRPLAY_DAUERN), APP.airplay_name(),
                                 cfg.get("airplay_ton", True))
        except Fehler as e:
            return self.send(400, {"errors": [str(e)]})
        except ValueError:
            return self.send(400, {"errors": ["Ungültige Anfrage."]})
        return self.send(200, {"ok": True, "configured": cfg["configured"], **APP.zeigen_stand()})


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    global APP
    logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s", stream=sys.stdout)
    port = int(os.environ.get("NOTDIENST_PORT", "80"))
    APP = App()
    threading.Thread(target=APP.dienste.run_forever,
                     args=(lambda: (APP.cfg.get("data_plz", "66"), APP.cfg.get("fetch_minute") or 360),),
                     daemon=True, name="laden").start()
    srv = Server(("", port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True, name="http").start()
    log.info("Webserver läuft auf Port %d", port)
    sdnotify.ready()
    last_cfg = 0
    mel = melder.Melder()

    def melde_schleife():
        while True:
            try:
                mel.check(APP.cfg, APP.dienste.health())
            except Exception as e:
                log.warning("Melder: %s", e)
            time.sleep(30)
    threading.Thread(target=melde_schleife, daemon=True, name="melder").start()
    while True:
        # Watchdog nur melden, wenn der Server wirklich antwortet
        try:
            import urllib.request
            urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=5).read()
            sdnotify.watchdog()
        except Exception as e:
            log.warning("Selbsttest fehlgeschlagen: %s", e)
        try:  # Konfiguration neu laden, falls von außen geändert (z. B. Werksreset)
            m = os.path.getmtime(config.CONFIG)
            if m != last_cfg:
                last_cfg = m
                APP.reload_cfg()
        except OSError:
            pass
        try:
            APP.zeigen_takt()
        except Exception as e:
            log.warning("Zeigen: %s", e)
        time.sleep(10)


if __name__ == "__main__":
    main()
