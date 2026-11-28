"""Spenden-Dankeschön: Freischaltcode prüfen.

Ablauf: Die Apotheke spendet an eine gemeinnützige Organisation ihrer Wahl und schickt den
Spendenbescheid an die Apothekerkammer. Die Kammer erzeugt auf ihrer Seite (docs/freischaltung.html,
läuft komplett im Browser) einen Code und unterschreibt ihn mit ihrem GEHEIMEN Schlüssel.
Hier im (öffentlichen) Programm steht nur der passende ÖFFENTLICHE Schlüssel: Damit lässt sich
eine Unterschrift prüfen, aber keine erzeugen. Ein Code enthält Apothekenname, PLZ,
Organisation und „gültig bis“. Geprüft werden TELEFONNUMMER und PLZ der Apotheke (die sind
eindeutig und schreibfehlerarm); der Name steht nur für den Text drin. Der Code passt also nur
zu dieser einen Apotheke und läuft ab.

Format:  <base64url(JSON)>.<base64url(Ed25519-Unterschrift über das JSON)>
JSON:    {"v": 2, "n": Name, "t": Telefon (vereinheitlicht), "p": PLZ, "o": Organisation, "b": "JJJJ-MM-TT"}
"""
import base64
import datetime as dt
import json
import re

# Öffentliche Schlüssel (Ed25519, roh, base64), die Codes unterschreiben dürfen.
# Neuer Schlüssel (z. B. weitere Kammer): hier ergänzen. Alte nie entfernen, solange Codes gelten.
SCHLUESSEL = {
    # "Apothekerkammer des Saarlandes": "…",   # kommt, sobald die Kammer ihren Schlüssel erzeugt hat
    "Test (ApoAid)": "KXMqB/nGsSqjUj3NOk+/H+Lffgi8YqHMXlbYNMZxxms=",   # nur zum Ausprobieren; vor dem Einsatz durch den Kammer-Schlüssel ergänzen
}


def _b64(s):
    s = s.strip()
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def telefon(s):
    """Telefonnummer vereinheitlichen: +49 / 0049 / (0) / Leerzeichen / Schrägstrich / Bindestrich egal.
    "+49 (0)681 / 12 34 56" -> "0681123456". Gleiche Regel steht in docs/freischaltung.html."""
    s = (s or "").strip()
    s = s.replace("(0)", "")
    s = re.sub(r"[^\d+]", "", s)
    if s.startswith("+49"):
        s = "0" + s[3:]
    elif s.startswith("0049"):
        s = "0" + s[4:]
    s = s.replace("+", "")
    if s.startswith("00"):          # 0 + (0)… doppelt
        s = s[1:]
    return s


def pruefen(code, apotheke, heute=None):
    """Gibt (True, info) oder (False, Fehlertext) zurück. info = {"org", "bis", "name", "aussteller"}."""
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.exceptions import InvalidSignature
    except ImportError:
        return False, "Prüfung nicht möglich (Paket python3-cryptography fehlt)."
    code = re.sub(r"\s+", "", code or "")
    try:
        teil_daten, teil_sig = code.split(".")
        roh = _b64(teil_daten)
        sig = _b64(teil_sig)
        d = json.loads(roh.decode("utf-8"))
    except Exception:
        return False, "Das ist kein gültiger Freischaltcode. Bitte vollständig kopieren und einfügen."
    aussteller = None
    for name, pub in SCHLUESSEL.items():
        if not pub:
            continue
        try:
            Ed25519PublicKey.from_public_bytes(base64.b64decode(pub)).verify(sig, roh)
            aussteller = name
            break
        except (InvalidSignature, ValueError):
            continue
    if not aussteller:
        return False, "Die Unterschrift des Codes stimmt nicht. Bitte den Code genau so einfügen, wie er gekommen ist."
    if d.get("v") != 2:
        return False, "Dieser Code hat ein altes Format. Bitte bei der Kammer einen neuen anfordern."
    if not telefon(apotheke.get("phone")):
        return False, "Bitte zuerst in Abschnitt 1 die Telefonnummer der Apotheke eintragen und speichern – der Code wird damit geprüft."
    if telefon(d.get("t")) != telefon(apotheke.get("phone")) or str(d.get("p")) != str(apotheke.get("plz")):
        return False, (f"Dieser Code gehört zur Telefonnummer {d.get('t')} und PLZ {d.get('p')}. In Abschnitt 1 "
                       f"steht {apotheke.get('phone') or '–'} und {apotheke.get('plz') or '–'}. Bitte prüfen, ob die Kammer "
                       "die richtige Nummer bekommen hat.")
    try:
        bis = dt.date.fromisoformat(d.get("b", ""))
    except ValueError:
        return False, "Im Code fehlt das Ablaufdatum."
    heute = heute or dt.date.today()
    info = {"org": d.get("o", ""), "bis": bis.isoformat(), "name": d.get("n"), "aussteller": aussteller,
            "tage": (bis - heute).days}
    if bis < heute:
        return False, f"Dieser Code ist am {bis.strftime('%d.%m.%Y')} abgelaufen. Danke für Ihre Spende – für ein neues Jahr gibt es einen neuen Code."
    return True, info


def jahreszeit(datum=None):
    m = (datum or dt.date.today()).month
    return {12: "winter", 1: "winter", 2: "winter", 3: "fruehling", 4: "fruehling", 5: "fruehling",
            6: "sommer", 7: "sommer", 8: "sommer"}.get(m, "herbst")
