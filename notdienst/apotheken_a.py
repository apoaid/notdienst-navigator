"""Das Apotheken-A (Marke des Deutschen Apothekerverbands e.V.).

Das Programm enthält die Marke nicht. Eine nutzungsberechtigte Apotheke lädt ihre eigene Datei am Gerät
hoch. Gezeigt wird sie nur in der Schaufenster-Anzeige und nur im erlaubten Zeitraum aus
system/apotheken-a.json; danach (oder ohne Datum) erscheint wieder das neutrale Zeichen.
"""
import datetime as dt
import os

from . import config

ZEITRAUM = os.path.join(config.BASE, "system", "apotheken-a.json")


def bis(heute=None):
    """Letzter erlaubter Tag, wenn das A heute gezeigt werden darf, sonst None. Im Zweifel nein."""
    z = config.read_json(ZEITRAUM, {}) or {}
    try:
        ab, ende = (dt.date.fromisoformat(z[k]) for k in ("erlaubt_ab", "erlaubt_bis"))
    except (KeyError, TypeError, ValueError):
        return None
    return ende if ab <= (heute or dt.date.today()) <= ende else None


def url(cfg):
    return f"/api/apotheken-a?v={cfg.get('apotheken_a_ver', 0)}" if cfg.get("apotheken_a") and bis() else ""


def stand(cfg):
    ende = bis()
    return {"erlaubt": bool(ende), "bis": ende.strftime("%d.%m.%Y") if ende else "", "url": url(cfg)}
