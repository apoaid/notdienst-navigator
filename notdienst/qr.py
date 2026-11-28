"""QR-Codes als SVG: Kontaktkarte (vCard, UTF-8 mit Umlauten) und WLAN-Zugang."""
import datetime as dt
import functools

import segno

from .dienste import phone_e164


def _esc(s):
    """vCard-Escaping."""
    return (s or "").replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")


def vcard(e):
    start = dt.datetime.fromisoformat(e["start"])
    end = dt.datetime.fromisoformat(e["end"])
    lines = [
        "BEGIN:VCARD",
        "VERSION:3.0",
        f"N:{_esc(e['name'])};;;;",
        f"FN:{_esc(e['name'])}",
        f"ORG:{_esc(e['name'])}",
        f"TEL;TYPE=WORK,VOICE:{phone_e164(e['phone'])}",
        f"ADR;TYPE=WORK:;;{_esc(e['street'])};{_esc(e['city'])};;{_esc(e['plz'])};Deutschland",
    ]
    if e.get("lat") is not None:
        lines.append(f"GEO:{e['lat']:.6f};{e['lon']:.6f}")
    lines.append(f"NOTE:{_esc('Notdienst ' + start.strftime('%d.%m. %H:%M') + ' bis ' + end.strftime('%d.%m. %H:%M'))}")
    lines.append("END:VCARD")
    return "\r\n".join(lines)


@functools.lru_cache(maxsize=64)
def svg(text, error="m"):
    # encoding='utf-8' erzwingen: sonst wählt segno ISO-8859-1, und manche
    # Handys zeigen dann 'WÃ¼rzbach' statt 'Würzbach'.
    q = segno.make(text, error=error, encoding="utf-8", micro=False)
    s = q.svg_inline(scale=1, border=2, dark="#111")
    w = q.symbol_size(scale=1, border=2)[0]
    # feste Pixelgröße entfernen -> skaliert per CSS
    s = s.replace(f'width="{w}" height="{w}"', f'viewBox="0 0 {w} {w}" preserveAspectRatio="xMidYMid meet"', 1)
    return s


def wifi_text(ssid, password):
    def esc(x):
        return "".join("\\" + c if c in '\\;,:"' else c for c in x)
    return f"WIFI:T:WPA;S:{esc(ssid)};P:{esc(password)};;"
