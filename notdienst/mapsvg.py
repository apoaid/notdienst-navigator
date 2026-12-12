"""Zeichnet einen Kartenausschnitt als SVG direkt aus geo.sqlite – ohne Kachelserver,
ohne Internet. Kartendaten © OpenStreetMap-Mitwirkende (ODbL)."""
import functools
import json
import math
import sqlite3
import threading
from xml.sax.saxutils import escape

KY = 110574.0

STYLE = {
    "bg": "#f3f0ea",
    "forest": "#cfe2c1",
    "urban": "#e6e1d9",
    "water": "#a9d3e0",
    "river": "#8cc3d8",
    "rail": "#9a9a9a",
    "border2": "#8b5fa0",
    "border4": "#a988bb",
}
# rank -> (Farbe, Breite, Rand)
ROAD = {
    5: ("#e58b55", 4.2, "#b8693c"),
    4: ("#f0a364", 3.6, "#c07e45"),
    3: ("#f5c46c", 3.0, "#c79c4c"),
    2: ("#f7e092", 2.4, "#c4b06a"),
    1: ("#ffffff", 1.8, "#c9c3b8"),
    0: ("#e58b55", 1.4, None),
}


class MapRenderer:
    def __init__(self, path):
        self.db = sqlite3.connect(f"file:{path}?mode=ro", uri=True, check_same_thread=False)
        self.lock = threading.Lock()   # Verbindung wird von mehreren Anfragen geteilt

    def _query(self, minx, maxx, miny, maxy):
        with self.lock:
            return self.db.execute(
                "SELECT f.kind, f.rank, f.name, f.geom FROM features f JOIN features_idx i ON f.id=i.id "
                "WHERE i.maxx>=? AND i.minx<=? AND i.maxy>=? AND i.miny<=?",
                (minx, maxx, miny, maxy)).fetchall()

    @functools.lru_cache(maxsize=8)
    def render(self, home, points, width=800, height=600):
        """home = (lat, lon) oder None; points = ((nr, lat, lon), ...). Liefert SVG-Text."""
        allpts = [(p[1], p[2]) for p in points] + ([home] if home else [])
        if not allpts:
            return ""
        lat0 = sum(p[0] for p in allpts) / len(allpts)
        kx = 111320.0 * math.cos(math.radians(lat0))
        # Ausdehnung in Metern um den Mittelpunkt
        lats = [p[0] for p in allpts]
        lons = [p[1] for p in allpts]
        cy, cx = (max(lats) + min(lats)) / 2, (max(lons) + min(lons)) / 2
        span_x = max((max(lons) - min(lons)) * kx, 3000) * 1.30 + 2000
        span_y = max((max(lats) - min(lats)) * KY, 3000) * 1.30 + 2000
        scale = min(width / span_x, height / span_y)  # Pixel pro Meter
        mx, my = width / 2 / scale / kx, height / 2 / scale / KY  # halbe Ausdehnung in Grad
        minx, maxx, miny, maxy = cx - mx, cx + mx, cy - my, cy + my
        span_km = width / scale / 1000

        def P(lon, lat):
            return ((lon - minx) * kx * scale, (maxy - lat) * KY * scale)

        def path(parts, close):
            d = []
            for flat in parts:
                pts = [P(flat[i] / 1e5, flat[i + 1] / 1e5) for i in range(0, len(flat), 2)]
                d.append("M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in pts) + ("Z" if close else ""))
            return "".join(d)

        layers = {k: [] for k in ("urban", "forest", "water", "river", "rail", "border", "casing", "road", "place")}
        places = []
        for kind, rank, name, geom in self._query(minx, maxx, miny, maxy):
            parts = json.loads(geom)
            if kind in ("forest", "urban", "water"):
                layers[kind].append(f'<path d="{path(parts, True)}"/>')
            elif kind == "river":
                layers["river"].append(f'<path d="{path(parts, False)}"/>')
            elif kind == "rail":
                layers["rail"].append(f'<path d="{path(parts, False)}"/>')
            elif kind == "border":
                col = STYLE["border2"] if rank <= 2 else STYLE["border4"]
                w = 2.2 if rank <= 2 else 1.6
                layers["border"].append(
                    f'<path d="{path(parts, False)}" stroke="{col}" stroke-width="{w}"/>')
            elif kind == "road":
                if rank == 1 and span_km > 30:
                    continue
                col, w, casing = ROAD[rank]
                d = path(parts, False)
                if casing:
                    layers["casing"].append((rank, f'<path d="{d}" stroke="{casing}" stroke-width="{w + 1.4}"/>'))
                layers["road"].append((rank, f'<path d="{d}" stroke="{col}" stroke-width="{w}"/>'))
            elif kind == "place":
                lon, lat = parts[0][0] / 1e5, parts[0][1] / 1e5
                places.append((rank, name, P(lon, lat)))

        # Straßen: wichtigste zuletzt (oben)
        casing = "".join(s for _, s in sorted(layers["casing"], key=lambda x: x[0]))
        roads = "".join(s for _, s in sorted(layers["road"], key=lambda x: x[0]))

        # Markierungen
        marks = []
        occupied = []  # Rechtecke, die Beschriftungen nicht überdecken sollen
        hp = P(home[1], home[0]) if home else None
        for nr, lat, lon in points:
            x, y = P(lon, lat)
            if hp:
                marks.append(f'<line x1="{hp[0]:.1f}" y1="{hp[1]:.1f}" x2="{x:.1f}" y2="{y:.1f}" '
                             f'stroke="#c8102e" stroke-width="2" stroke-dasharray="7 6" opacity=".75"/>')
        for nr, lat, lon in points:
            x, y = P(lon, lat)
            occupied.append((x - 20, y - 20, x + 20, y + 20))
            marks.append(
                f'<g transform="translate({x:.1f} {y:.1f})" filter="url(#sh)">'
                f'<circle r="17" fill="#c8102e" stroke="#fff" stroke-width="3.5"/>'
                f'<text y="7.5" text-anchor="middle" font-size="21" font-weight="700" fill="#fff">{nr}</text></g>')
        if hp:
            x, y = hp
            occupied.append((x - 18, y - 18, x + 18, y + 18))
            marks.append(
                f'<g transform="translate({x:.1f} {y:.1f})" filter="url(#sh)">'
                f'<rect x="-15" y="-15" width="30" height="30" rx="6" fill="#1d3557" stroke="#fff" stroke-width="3.5"/>'
                f'<path d="M0 -9 L9 -1 L6 -1 L6 8 L-6 8 L-6 -1 L-9 -1 Z" fill="#fff"/></g>')

        # Ortsnamen ohne Überlappung
        labels = []
        min_rank = 0 if span_km < 25 else 10_000_000
        for rank, name, (x, y) in sorted(places, key=lambda p: -p[0]):
            if rank < min_rank or not (10 < x < width - 10 and 10 < y < height - 10):
                continue
            fs = 22 if rank >= 30_000_000 else 17 if rank >= 20_000_000 else 13.5
            w = len(name) * fs * 0.56
            box = (x - w / 2 - 3, y - fs, x + w / 2 + 3, y + 4)
            if any(not (box[2] < o[0] or box[0] > o[2] or box[3] < o[1] or box[1] > o[3]) for o in occupied):
                continue
            occupied.append(box)
            weight = 700 if fs > 14 else 500
            labels.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{fs}" font-weight="{weight}">{escape(name)}</text>')

        # Maßstab
        target = span_km / 5
        nice = min([0.5, 1, 2, 5, 10, 20], key=lambda v: abs(v - target))
        bar = nice * 1000 * scale
        scalebar = (f'<g transform="translate(18 {height - 22})">'
                    f'<rect x="-6" y="-24" width="{bar + 12:.0f}" height="34" rx="4" fill="#fff" opacity=".8"/>'
                    f'<path d="M0 0 H{bar:.1f}" stroke="#333" stroke-width="3"/>'
                    f'<path d="M0 -5 V3 M{bar:.1f} -5 V3" stroke="#333" stroke-width="2"/>'
                    f'<text x="{bar / 2:.1f}" y="-8" text-anchor="middle" font-size="13" fill="#333">'
                    f'{str(nice).replace(".", ",")} km</text></g>')

        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'preserveAspectRatio="xMidYMid slice" font-family="DejaVu Sans, sans-serif">'
            f'<defs><filter id="sh" x="-50%" y="-50%" width="200%" height="200%">'
            f'<feDropShadow dx="0" dy="2" stdDeviation="2" flood-opacity=".35"/></filter></defs>'
            f'<rect width="{width}" height="{height}" fill="{STYLE["bg"]}"/>'
            f'<g fill="{STYLE["urban"]}">{"".join(layers["urban"])}</g>'
            f'<g fill="{STYLE["forest"]}">{"".join(layers["forest"])}</g>'
            f'<g fill="{STYLE["water"]}">{"".join(layers["water"])}</g>'
            f'<g fill="none" stroke="{STYLE["river"]}" stroke-width="3" stroke-linecap="round">{"".join(layers["river"])}</g>'
            f'<g fill="none" stroke="{STYLE["rail"]}" stroke-width="1.6" stroke-dasharray="6 4">{"".join(layers["rail"])}</g>'
            f'<g fill="none" stroke-dasharray="10 5 2 5">{"".join(layers["border"])}</g>'
            f'<g fill="none" stroke-linecap="round" stroke-linejoin="round">{casing}{roads}</g>'
            f'<g fill="#3b3b3b" text-anchor="middle" stroke="#fff" stroke-width="3.5" paint-order="stroke" '
            f'stroke-linejoin="round">{"".join(labels)}</g>'
            f'{"".join(marks)}{scalebar}'
            f'<text x="{width - 8}" y="{height - 8}" text-anchor="end" font-size="11" fill="#555" '
            f'stroke="#fff" stroke-width="3" paint-order="stroke">© OpenStreetMap-Mitwirkende</text>'
            f'</svg>')
