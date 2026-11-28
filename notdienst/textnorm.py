"""Normalisierung von Namen, Straßen und Orten für den Abgleich CSV <-> OSM."""
import re
import unicodedata

_UML = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "é": "e", "è": "e"})


def fold(s: str) -> str:
    """Kleinbuchstaben, Umlaute ausschreiben, nur a-z0-9 behalten."""
    s = (s or "").lower().translate(_UML)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "", s)


def norm_street(s: str) -> str:
    """'Saarbrücker Str. 62' und 'Saarbrücker Straße' -> 'saarbrueckerstr'."""
    s = (s or "").lower().translate(_UML)
    s = re.sub(r"stra(ss|ß)e\b", "str", s)
    s = re.sub(r"\bstr\b\.?", "str", s)
    s = s.replace("str.", "str")
    return fold(s)


def split_street(s: str):
    """'Theeltalstr. 10a' -> ('Theeltalstr.', '10a'). Ohne Hausnummer: (s, '')."""
    s = (s or "").strip()
    m = re.match(r"^(.*?)[\s,]+(\d+\s*[a-zA-Z]?(?:\s*[-/]\s*\d+\s*[a-zA-Z]?)?)$", s)
    if m:
        return m.group(1).strip(), re.sub(r"\s+", "", m.group(2)).lower()
    return s, ""


def norm_hn(hn: str) -> str:
    """Hausnummer vereinheitlichen; bei '10-12' zählt die erste."""
    hn = re.sub(r"\s+", "", (hn or "").lower())
    return re.split(r"[-/,;]", hn)[0] if hn else ""


def norm_pharmacy(name: str) -> str:
    """'Marien-Apotheke am Markt' -> 'marienammarkt' (ohne das Wort Apotheke)."""
    f = fold(name)
    return f.replace("apotheke", "") or f


def main_city(city: str) -> str:
    """'Blieskastel-Niederwürzbach' -> 'blieskastel'; 'Dillingen/Saar' -> 'dillingen'."""
    return fold(re.split(r"[-/(]", city or "")[0])
