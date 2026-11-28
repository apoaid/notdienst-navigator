"""Versionsnummer: VERSION-Datei + Git-Stand (ohne git-Programm gelesen, klappt für jeden Benutzer).

Ergebnis z. B. "1.0 (a1b2c3d)". Die Nummer steht klein auf dem Bildschirm und auf der
Einrichtungsseite, damit Apotheken bei Problemen nach einem Update sagen können, welcher
Stand vorher und nachher lief.
"""
import functools
import os

from . import config


def _git_hash(base):
    git = os.path.join(base, ".git")
    try:
        with open(os.path.join(git, "HEAD")) as f:
            head = f.read().strip()
        if not head.startswith("ref:"):
            return head[:7]
        ref = head[4:].strip()
        p = os.path.join(git, ref)
        if os.path.exists(p):
            with open(p) as f:
                return f.read().strip()[:7]
        with open(os.path.join(git, "packed-refs")) as f:
            for line in f:
                if line.rstrip().endswith(" " + ref):
                    return line[:7]
    except OSError:
        pass
    return ""


@functools.lru_cache(maxsize=1)
def version():
    try:
        with open(os.path.join(config.BASE, "VERSION")) as f:
            v = f.read().strip()
    except OSError:
        v = "?"
    h = _git_hash(config.BASE)
    return f"{v} ({h})" if h else v


def brand():
    """ApoAid-Logo, falls als web/marke.svg abgelegt; sonst "" (dann steht der Schriftzug da)."""
    return "/static/marke.svg" if os.path.exists(os.path.join(config.BASE, "web", "marke.svg")) else ""


def liste():
    """Freigegebene Versionen (neueste zuerst), wie zuletzt von GitHub geholt; sonst die mitgelieferte."""
    for pfad in (config.VERSIONEN, os.path.join(config.BASE, "versionen.json")):
        d = config.read_json(pfad)
        if d and isinstance(d.get("versionen"), list):
            return [v for v in d["versionen"] if isinstance(v, dict) and v.get("tag")]
    return []


def nummer():
    try:
        with open(os.path.join(config.BASE, "VERSION")) as f:
            return f.read().strip()
    except OSError:
        return "?"


def stand():
    """Alles für den Abschnitt „Version“ der Einrichtungsseite."""
    wahl = (config.read_json(config.VERSION_WAHL, {}) or {}).get("tag")
    try:
        with open(config.VERSION_HINWEIS, encoding="utf-8") as f:
            hinweis = f.read().strip()
    except OSError:
        hinweis = ""
    vs = liste()
    akt = next((v for v in vs if v.get("version") == nummer()), None)
    return {"installiert": version(), "datum": (akt or {}).get("datum", ""),
            "funktioniert": (akt or {}).get("funktioniert", True), "grund": (akt or {}).get("grund", ""),
            "wahl": wahl, "versionen": vs, "hinweis": hinweis}
