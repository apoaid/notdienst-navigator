"""Öffnungszeiten: Eingabe (je Tag von/bis, optional mit Mittagspause) <-> Anzeigetext."""
import re

from .config import WEEKDAYS

ZEIT = re.compile(r"^([01]?\d|2[0-3])[:.]([0-5]\d)$")


def _zeit(s):
    m = ZEIT.match(str(s or "").strip())
    return f"{int(m.group(1)):02d}:{m.group(2)}" if m else ""


def leer():
    return {"lunch": False, "days": {d: {"closed": False, "a": ["", ""], "b": ["", ""]} for d in WEEKDAYS}}


def aus_text(alt):
    """Alte Freitext-Angaben („08:00 – 18:30“, „geschlossen“) in die neue Form übernehmen."""
    ot = leer()
    for d in WEEKDAYS:
        t = (alt or {}).get(d) or ""
        if re.search(r"geschlossen|zu\b", t, re.I):
            ot["days"][d]["closed"] = True
            continue
        zeiten = re.findall(r"(\d{1,2}[:.]\d{2})", t)
        if len(zeiten) >= 2:
            ot["days"][d]["a"] = [_zeit(zeiten[0]), _zeit(zeiten[1])]
        if len(zeiten) >= 4:
            ot["days"][d]["b"] = [_zeit(zeiten[2]), _zeit(zeiten[3])]
            ot["lunch"] = True
    return ot


def pruefen(data):
    """Eingabe vom Handy säubern. Gibt (opening_times, fehlerliste) zurück."""
    ot = leer()
    fehler = []
    ot["lunch"] = bool((data or {}).get("lunch"))
    for d in WEEKDAYS:
        e = ((data or {}).get("days") or {}).get(d) or {}
        t = ot["days"][d]
        t["closed"] = bool(e.get("closed"))
        for k in ("a", "b"):
            v = e.get(k) or ["", ""]
            t[k] = [_zeit(v[0]) if len(v) > 0 else "", _zeit(v[1]) if len(v) > 1 else ""]
        if t["closed"]:
            continue
        spannen = [t["a"]] + ([t["b"]] if ot["lunch"] else [])
        for von, bis in spannen:
            if bool(von) != bool(bis):
                fehler.append(f"{d}: bitte „von“ und „bis“ angeben.")
            elif von and von >= bis:
                fehler.append(f"{d}: „bis“ muss nach „von“ liegen.")
        if ot["lunch"] and all(t["a"]) and all(t["b"]) and t["b"][0] < t["a"][1]:
            fehler.append(f"{d}: der Nachmittag beginnt vor dem Ende des Vormittags.")
    return ot, fehler


def als_text(ot):
    """{Tag: "08:00 – 13:00 · 14:30 – 18:30" | "geschlossen" | ""} für die Anzeige."""
    out = {}
    for d in WEEKDAYS:
        t = ot["days"][d]
        if t["closed"]:
            out[d] = "geschlossen"
            continue
        teile = [f"{von} – {bis}" for von, bis in ([t["a"]] + ([t["b"]] if ot["lunch"] else []))
                 if von and bis]
        out[d] = " · ".join(teile)
    return out


def offen_bis(ot, now):
    """Ende der laufenden Öffnungsspanne als datetime, oder None, wenn gerade geschlossen ist.
    Sind gar keine Zeiten eingetragen, gilt 08:00 bis 20:00 Uhr."""
    tage = (ot or leer())["days"]
    lunch = (ot or {}).get("lunch")

    def spannen(t):
        return [] if t["closed"] else [s for s in [t["a"]] + ([t["b"]] if lunch else []) if all(s)]
    if not any(spannen(t) or t["closed"] for t in tage.values()):
        heute = [["08:00", "20:00"]]
    else:
        heute = spannen(tage[WEEKDAYS[now.weekday()]])
    jetzt = now.strftime("%H:%M")
    for von, bis in heute:
        if von <= jetzt < bis:
            return now.replace(hour=int(bis[:2]), minute=int(bis[3:]), second=0, microsecond=0)
    return None
