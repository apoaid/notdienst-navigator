"""E-Mail-Benachrichtigung (optional). Ohne eingetragene Zugangsdaten passiert nichts.

Meldet:
  * Notdienstdaten nicht aktuell (einmal, danach höchstens alle 24 h eine Erinnerung)
  * wieder in Ordnung
Hat das Gerät gar kein Internet, kann es keine Mail senden – die Meldung geht dann raus,
sobald die Verbindung wieder da ist (mit Angabe, wie lange das Problem bestand).
"""
import datetime as dt
import json
import logging
import os
import smtplib
import socket
import ssl
import time
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from . import config

log = logging.getLogger("melder")
STATE_FILE = os.path.join(config.STATE, "melder.json")
REMIND_EVERY = 24 * 3600
RETRY_EVERY = 10 * 60

# Bekannte Anbieter: Domain der Absenderadresse -> (Server, Port, Verschlüsselung)
PRESETS = {
    "gmx.de": ("mail.gmx.net", 587, "starttls"), "gmx.net": ("mail.gmx.net", 587, "starttls"),
    "gmx.at": ("mail.gmx.net", 587, "starttls"), "gmx.ch": ("mail.gmx.net", 587, "starttls"),
    "web.de": ("smtp.web.de", 587, "starttls"),
    "t-online.de": ("securesmtp.t-online.de", 465, "ssl"),
    "gmail.com": ("smtp.gmail.com", 587, "starttls"), "googlemail.com": ("smtp.gmail.com", 587, "starttls"),
    "ionos.de": ("smtp.ionos.de", 587, "starttls"),
    "strato.de": ("smtp.strato.de", 465, "ssl"),
    "freenet.de": ("mx.freenet.de", 587, "starttls"),
    "posteo.de": ("posteo.de", 587, "starttls"),
    "mailbox.org": ("smtp.mailbox.org", 465, "ssl"),
}

# Was man beim jeweiligen Anbieter wissen muss (erscheint auf der Einrichtungsseite)
GMX_HINWEIS = ("Wichtig bei {name}: Im Postfach unter Einstellungen → „POP3 & IMAP“ den Haken "
               "„Zugriff über POP3 und IMAP erlauben“ setzen. Sonst lehnt {name} die Anmeldung ab.")
HINWEISE = {
    "gmx": GMX_HINWEIS.format(name="GMX"),
    "web.de": GMX_HINWEIS.format(name="WEB.DE"),
    "gmail": ("Wichtig bei Google: Ihr normales Google-Passwort funktioniert hier nicht. Sie brauchen ein "
              "„App-Passwort“: 1. Unter myaccount.google.com → Sicherheit die „Bestätigung in zwei Schritten“ "
              "einschalten (falls noch nicht an). 2. myaccount.google.com/apppasswords öffnen, Name z. B. "
              "„Notdienst-Navigator“, „Erstellen“. 3. Die 16 Buchstaben hier als Passwort eintragen. "
              "Das App-Passwort kann nur Mails senden und abrufen, Ihr Google-Konto selbst bleibt geschützt, "
              "und Sie können es dort jederzeit wieder löschen."),
    "t-online": ("Wichtig bei T-Online: Hier das eigene „E-Mail-Passwort“ eintragen, nicht das Passwort für "
                 "den Telekom-Login. Es wird im Telekom-Kundencenter unter „E-Mail-Passwort“ angelegt."),
}
NICHT_MOEGLICH = {
    "outlook": "Outlook-, Hotmail- und Live-Adressen von Microsoft erlauben seit 2024 keine Anmeldung "
               "mit Passwort mehr für Geräte wie dieses. Bitte eine Adresse eines anderen Anbieters "
               "verwenden – am besten ein kostenloses Zusatz-Postfach nur für das Gerät (siehe unten).",
}


def lan_name():
    net = config.read_json(config.NET_STATUS, {}) or {}
    return net.get("lan_name") or "notdienst.local"


def _familie(dom):
    for key in ("gmx", "gmail", "googlemail", "t-online", "web.de", "outlook", "hotmail", "live.", "msn."):
        if dom.startswith(key) or dom == key:
            return {"googlemail": "gmail", "hotmail": "outlook", "live.": "outlook", "msn.": "outlook"}.get(key, key)
    return None


def preset_for(address):
    dom = (address or "").rsplit("@", 1)[-1].lower()
    return PRESETS.get(dom)


def info_for(address):
    """(Hinweis, nicht_möglich) für die Adresse."""
    dom = (address or "").rsplit("@", 1)[-1].lower()
    fam = _familie(dom)
    return HINWEISE.get(fam, ""), NICHT_MOEGLICH.get(fam, "")


def enabled(cfg):
    m = cfg.get("email") or {}
    return bool(m.get("host") and m.get("user") and m.get("password") and m.get("to"))


def send(cfg, subject, body):
    """Sendet eine Mail. Wirft eine Exception mit verständlicher Meldung bei Fehlern."""
    m = cfg["email"]
    ph = cfg.get("pharmacy", {})
    msg = EmailMessage()
    msg["From"] = m.get("from") or m["user"]
    msg["To"] = m["to"]
    msg["Subject"] = f"[Notdienst-Navigator {ph.get('name') or ''}] {subject}".replace("  ", " ")
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain="notdienst.local")
    msg.set_content(body + f"\n\n--\nNotdienst-Navigator {ph.get('name', '')}, {ph.get('street', '')}, "
                           f"{ph.get('plz', '')} {ph.get('city', '')}\nDiese Nachricht wurde automatisch "
                           "vom Gerät im Schaufenster gesendet.\n")
    host, port, sec = m["host"], int(m.get("port") or 587), m.get("security") or "starttls"
    ctx = ssl.create_default_context()
    try:
        if sec == "ssl":
            s = smtplib.SMTP_SSL(host, port, timeout=30, context=ctx)
        else:
            s = smtplib.SMTP(host, port, timeout=30)
            s.ehlo()
            if sec == "starttls":
                s.starttls(context=ctx)
                s.ehlo()
        with s:
            s.login(m["user"], m["password"])
            s.send_message(msg)
    except smtplib.SMTPAuthenticationError:
        raise RuntimeError("Anmeldung abgelehnt – Benutzername/Passwort prüfen. Bei Gmail/Outlook "
                           "ist meist ein eigenes App-Passwort nötig.")
    except (socket.gaierror, ConnectionRefusedError, TimeoutError, socket.timeout):
        raise RuntimeError(f"Mailserver {host}:{port} nicht erreichbar – Server/Port prüfen.")
    except ssl.SSLError as e:
        raise RuntimeError(f"Verschlüsselung passt nicht (SSL/STARTTLS, Port) – {e}")
    except smtplib.SMTPException as e:
        raise RuntimeError(f"Mailserver meldet: {e}")


class Melder:
    def __init__(self):
        self.st = config.read_json(STATE_FILE, {}) or {}
        self.next_try = 0

    def _save(self):
        config.atomic_write(STATE_FILE, json.dumps(self.st), mode=0o640)

    def check(self, cfg, health):
        """Regelmäßig aufrufen. health = (ok, text) aus Dienste.health()."""
        ok, text = health
        now = time.time()
        if not ok and not self.st.get("alarm"):
            self.st.update(alarm=True, since=now, text=text, sent=0)
            self._save()
        elif ok and self.st.get("alarm"):
            self.st.update(alarm=False, recovered=now, need_ok_mail=bool(self.st.get("sent")))
            self._save()

        if not enabled(cfg) or now < self.next_try:
            return
        try:
            if self.st.get("alarm"):
                if now - (self.st.get("sent") or 0) > REMIND_EVERY:
                    seit = dt.datetime.fromtimestamp(self.st["since"]).strftime("%d.%m.%Y %H:%M")
                    erinnerung = " (Erinnerung)" if self.st.get("sent") else ""
                    send(cfg, f"Problem: Notdienstdaten nicht aktuell{erinnerung}",
                         f"{text}\n\nDas Problem besteht seit {seit} Uhr.\n\n"
                         "Die Anzeige im Schaufenster zeigt einen roten Warnbalken. Bitte prüfen:\n"
                         "  1. Funktioniert das Internet in der Apotheke?\n"
                         "  2. Gerät aus- und wieder einstecken.\n"
                         f"  3. Einrichtungsseite öffnen (http://{lan_name()}) und den Zustand ansehen.")
                    self.st["sent"] = now
                    self._save()
            elif self.st.get("need_ok_mail"):
                dauer = (self.st["recovered"] - self.st["since"]) / 3600
                send(cfg, "Wieder in Ordnung",
                     f"Die Notdienstdaten sind wieder aktuell. Das Problem bestand etwa {dauer:.1f} Stunden.")
                self.st["need_ok_mail"] = False
                self._save()
        except Exception as e:
            log.warning("Mail nicht gesendet: %s", e)
            self.next_try = now + RETRY_EVERY
