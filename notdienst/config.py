"""Pfade und Konfiguration (JSON in /var/lib/notdienst)."""
import hashlib
import json
import os
import secrets
import tempfile

BASE = os.environ.get("NOTDIENST_BASE", "/opt/notdienst")
STATE = os.environ.get("NOTDIENST_STATE", "/var/lib/notdienst")
RUN = os.environ.get("NOTDIENST_RUN", "/run/notdienst")

GEO_DB = os.path.join(BASE, "data", "geo.sqlite")
CORRECTIONS = os.path.join(STATE, "korrekturen.csv")
CONFIG = os.path.join(STATE, "config.json")
CACHE_DIR = os.path.join(STATE, "cache")
NET_STATUS = os.path.join(RUN, "net.json")          # schreibt netman
NET_REQUEST = os.path.join(RUN, "wifi_request.json")  # schreibt Webserver, liest netman
HEARTBEAT = os.path.join(RUN, "heartbeat")           # Anzeige im Browser lebt
AIRPLAY = os.path.join(RUN, "airplay.json")         # Auftrag vom Webserver, liest airplay.py
LOGO_MAX = 3 * 1024 * 1024                           # größte erlaubte Logodatei
VERSIONEN = os.path.join(STATE, "versionen.json")     # Liste von GitHub (legt update.sh nachts ab)
VERSION_WAHL = os.path.join(STATE, "version_wahl.json")  # {"tag": "v1.0"} oder {"tag": null}; liest update.sh
VERSION_HINWEIS = os.path.join(STATE, "version_hinweis.txt")  # Nachricht von update.sh an die Einrichtungsseite

DATA_URL = "https://apothekennotdienste-saarland.de/calendar/csv/from/{von}/to/{bis}/code/{plz}"

WEEKDAYS = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]

DEFAULT = {
    "configured": False,
    "pharmacy": {"name": "", "street": "", "plz": "", "city": "", "phone": "",
                 "lat": None, "lon": None, "geo_quality": None},
    "opening_hours": {d: "" for d in WEEKDAYS},   # Text für die Anzeige (aus opening_times erzeugt)
    "opening_times": None,     # Eingabe: {"lunch": bool, "days": {Tag: {"closed", "a": [von, bis], "b": [von, bis]}}}
    "footer": "",
    "burnin": True,            # Einbrennschutz: Bild jede Minute um wenige Bildpunkte verschieben
    "logo": "",                # Dateiname des hochgeladenen Apothekenlogos in STATE ("" = keins)
    "logo_ver": 0,
    "apotheken_a": "",         # Dateiname des von der Apotheke hochgeladenen Apotheken-A in STATE
    "apotheken_a_ver": 0,
    "spende_code": "",         # Freischaltcode der Kammer (Spenden-Dankeschön), "" = keiner
    "effekte": True,           # Jahreszeiten-Effekte zeigen, wenn der Code gilt
    "airplay": "knopf",        # "knopf": auf Knopfdruck mit PIN am Handy; "dauer": in den Öffnungszeiten immer an
    "airplay_ton": True,       # Ton beim Spiegeln über den Fernseher ausgeben
    "show_count": 4,
    "data_plz": "66",          # 66 = ganzes Saarland
    "fetch_minute": None,      # tägliche Abrufzeit (Minuten nach Mitternacht), je Gerät zufällig
    "password_hash": "",       # Einrichtungspasswort (zugleich WLAN-Passwort des Access Points)
    "password_salt": "",
    "ap_password": "",         # im Klartext nötig, um den Access Point zu starten
    "ap_password_neu": "",     # gewünschtes AP-Passwort; netman übernimmt es, wenn kein Handy mehr dranhängt
    # E-Mail-Benachrichtigung (optional; leer = aus). Passwort muss im Klartext liegen,
    # damit das Gerät senden kann – Datei ist nur für root/notdienst lesbar.
    "email": {"host": "", "port": 587, "security": "starttls", "user": "", "password": "",
              "from": "", "to": ""},
}


def atomic_write(path, text, mode=0o644):
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.chmod(tmp, mode)
    os.replace(tmp, path)


def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def load():
    cfg = json.loads(json.dumps(DEFAULT))
    data = read_json(CONFIG, {}) or {}
    for k, v in data.items():
        if isinstance(v, dict) and isinstance(cfg.get(k), dict):
            cfg[k].update(v)
        else:
            cfg[k] = v
    return cfg


def save(cfg):
    atomic_write(CONFIG, json.dumps(cfg, ensure_ascii=False, indent=2), mode=0o640)


def hash_pw(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 100_000).hex()


def set_password(cfg, pw):
    cfg["password_salt"] = secrets.token_hex(16)
    cfg["password_hash"] = hash_pw(pw, cfg["password_salt"])
    # Das WLAN-Passwort des Access Points NICHT sofort wechseln: Das würde das Handy mitten in der
    # Einrichtung hinauswerfen. netman.ap_password() übernimmt es, sobald es niemanden mehr stört.
    if cfg.get("ap_password"):
        cfg["ap_password_neu"] = pw if pw != cfg["ap_password"] else ""
    else:
        cfg["ap_password"] = pw


def check_password(cfg, pw):
    if not cfg.get("password_hash"):
        return True  # noch nicht eingerichtet
    return secrets.compare_digest(hash_pw(pw or "", cfg["password_salt"]), cfg["password_hash"])


def ensure_fetch_minute(cfg):
    """Zufällige, aber feste tägliche Abrufzeit je Gerät zwischen 05:00 und 07:45 Uhr –
    vor dem Dienstwechsel um 08:00, und gestreut, damit nicht alle Geräte gleichzeitig laden."""
    if not isinstance(cfg.get("fetch_minute"), int):
        cfg["fetch_minute"] = secrets.randbelow(166) + 300
        return True
    return False


def initial_ap_password():
    """Werkspasswort beim ersten Start: leicht abzutippen, 10 Zeichen."""
    alphabet = "abcdefghjkmnpqrstuvwxyz23456789"
    return "".join(secrets.choice(alphabet) for _ in range(10))
