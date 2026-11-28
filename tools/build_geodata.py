#!/usr/bin/env python3
"""Baut data/geo.sqlite aus einem OpenStreetMap-Auszug (.osm.pbf).

Enthält:
  pharmacies  – alle Apotheken aus OSM (Name, Adresse, Koordinate)
  addresses   – alle Hausadressen (für die Geokodierung ohne Internet)
  features    – vereinfachte Kartengeometrie (Wald, Siedlung, Wasser, Straßen,
                Bahn, Grenzen, Ortsnamen) + R-Tree-Index für schnelle Ausschnitte

Aufruf:
  python3 tools/build_geodata.py saarland-latest.osm.pbf data/geo.sqlite

Quelle: https://download.geofabrik.de/europe/germany/saarland-latest.osm.pbf
Daten © OpenStreetMap-Mitwirkende, ODbL.
"""
import json
import math
import os
import sqlite3
import sys
import time

import osmium

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from notdienst.textnorm import norm_street, norm_hn, norm_pharmacy, fold  # noqa: E402

LAT0 = 49.4
KX = 111320 * math.cos(math.radians(LAT0))  # Meter pro Grad Länge
KY = 110574                                 # Meter pro Grad Breite

ROADS = {
    "motorway": 5, "trunk": 4, "primary": 3, "secondary": 2, "tertiary": 1,
    "motorway_link": 0, "trunk_link": 0,
}
# Vereinfachungstoleranz in Metern je Art
TOL = {"forest": 30, "urban": 25, "water": 15, "river": 15, "road": 8, "rail": 15, "border": 30}
# Mindestfläche in m² für Flächen
MIN_AREA = {"forest": 60_000, "urban": 30_000, "water": 15_000}


def dp(pts, tol):
    """Douglas-Peucker in lokalen Metern; pts = [(lon, lat), ...]."""
    if len(pts) < 3:
        return pts
    xy = [((x - 7.0) * KX, (y - LAT0) * KY) for x, y in pts]
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    t2 = tol * tol
    while stack:
        a, b = stack.pop()
        ax, ay = xy[a]
        bx, by = xy[b]
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy
        best, bi = -1.0, -1
        for i in range(a + 1, b):
            px, py = xy[i]
            if L == 0:
                d = (px - ax) ** 2 + (py - ay) ** 2
            else:
                t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
                d = (px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2
            if d > best:
                best, bi = d, i
        if best > t2:
            keep[bi] = True
            stack.append((a, bi))
            stack.append((bi, b))
    return [p for p, k in zip(pts, keep) if k]


def ring_area(pts):
    s = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        s += (x1 * KX) * (y2 * KY) - (x2 * KX) * (y1 * KY)
    return abs(s) / 2


def enc(pts):
    """Koordinaten als flache Integer-Liste (1e5 ≈ 1 m)."""
    out = []
    for x, y in pts:
        out += [round(x * 1e5), round(y * 1e5)]
    return out


class Builder:
    def __init__(self, db):
        self.db = db
        self.n = {"pharmacies": 0, "addresses": 0, "features": 0}

    def feature(self, kind, rank, name, parts):
        parts = [p for p in parts if len(p) >= (1 if kind == "place" else 2)]
        if not parts:
            return
        xs = [x for p in parts for x, _ in p]
        ys = [y for p in parts for _, y in p]
        cur = self.db.execute(
            "INSERT INTO features(kind, rank, name, geom) VALUES (?,?,?,?)",
            (kind, rank, name, json.dumps([enc(p) for p in parts], separators=(",", ":"))))
        self.db.execute("INSERT INTO features_idx VALUES (?,?,?,?,?)",
                        (cur.lastrowid, min(xs), max(xs), min(ys), max(ys)))
        self.n["features"] += 1

    def address(self, tags, lon, lat):
        hn, st = tags.get("addr:housenumber"), tags.get("addr:street") or tags.get("addr:place")
        if not hn or not st:
            return
        self.db.execute(
            "INSERT INTO addresses(street, hn, postcode, city, street_n, hn_n, city_n, lon, lat)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (st, hn, tags.get("addr:postcode", ""), tags.get("addr:city", ""),
             norm_street(st), norm_hn(hn), fold(tags.get("addr:city", "")), lon, lat))
        self.n["addresses"] += 1

    def pharmacy(self, osm_id, tags, lon, lat):
        name = tags.get("name", "")
        self.db.execute(
            "INSERT INTO pharmacies(osm_id, name, name_n, street, hn, postcode, city, phone, lon, lat)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)",
            (osm_id, name, norm_pharmacy(name), tags.get("addr:street", ""),
             tags.get("addr:housenumber", ""), tags.get("addr:postcode", ""),
             tags.get("addr:city", ""), tags.get("phone") or tags.get("contact:phone", ""), lon, lat))
        self.n["pharmacies"] += 1


def schema(db):
    db.executescript("""
    CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
    CREATE TABLE pharmacies(osm_id TEXT, name TEXT, name_n TEXT, street TEXT, hn TEXT,
        postcode TEXT, city TEXT, phone TEXT, lon REAL, lat REAL);
    CREATE TABLE addresses(street TEXT, hn TEXT, postcode TEXT, city TEXT,
        street_n TEXT, hn_n TEXT, city_n TEXT, lon REAL, lat REAL);
    CREATE TABLE features(id INTEGER PRIMARY KEY, kind TEXT, rank INTEGER, name TEXT, geom TEXT);
    CREATE VIRTUAL TABLE features_idx USING rtree(id, minx, maxx, miny, maxy);
    """)


def main(pbf, out):
    t0 = time.time()
    if os.path.exists(out):
        os.remove(out)
    db = sqlite3.connect(out)
    schema(db)
    b = Builder(db)

    # Pass 1: Wege, die zu Landes-/Staatsgrenzen gehören
    border_ways = {}
    for r in osmium.FileProcessor(pbf, osmium.osm.RELATION):
        if r.tags.get("boundary") == "administrative" and r.tags.get("admin_level") in ("2", "4"):
            lvl = int(r.tags["admin_level"])
            for m in r.members:
                if m.type == "w":
                    border_ways[m.ref] = min(lvl, border_ways.get(m.ref, 9))
    print(f"Grenzwege: {len(border_ways)}")

    # Pass 2: alles andere
    fp = osmium.FileProcessor(pbf).with_locations().with_areas()
    for o in fp:
        t = o.tags
        if o.is_node():
            if not o.location.valid():
                continue
            lon, lat = o.location.lon, o.location.lat
            if t.get("amenity") == "pharmacy":
                b.pharmacy(f"n{o.id}", t, lon, lat)
            if "addr:housenumber" in t:
                b.address(t, lon, lat)
            pl = t.get("place")
            if pl in ("city", "town", "village") and t.get("name"):
                rank = {"city": 3, "town": 2, "village": 1}[pl]
                try:
                    pop = int(t.get("population", "0").replace(".", ""))
                except ValueError:
                    pop = 0
                b.feature("place", rank * 10_000_000 + pop, t.get("name"), [[(lon, lat)]])

        elif o.is_way():
            try:
                pts = [(n.lon, n.lat) for n in o.nodes]
            except osmium.InvalidLocationError:
                continue
            if not pts:
                continue
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            if t.get("amenity") == "pharmacy":
                b.pharmacy(f"w{o.id}", t, cx, cy)
            if "addr:housenumber" in t:
                b.address(t, cx, cy)
            hw = t.get("highway")
            if hw in ROADS:
                b.feature("road", ROADS[hw], t.get("ref") or t.get("name"), [dp(pts, TOL["road"])])
            elif t.get("railway") == "rail" and t.get("usage") in ("main", "branch", None) \
                    and "service" not in t:
                b.feature("rail", 0, None, [dp(pts, TOL["rail"])])
            elif t.get("waterway") == "river":
                b.feature("river", 0, t.get("name"), [dp(pts, TOL["river"])])
            if o.id in border_ways:
                b.feature("border", border_ways[o.id], None, [dp(pts, TOL["border"])])

        elif o.is_area():
            kind = None
            if t.get("landuse") == "forest" or t.get("natural") == "wood":
                kind = "forest"
            elif t.get("landuse") in ("residential", "commercial", "retail", "industrial"):
                kind = "urban"
            elif t.get("natural") == "water" or t.get("landuse") == "reservoir":
                kind = "water"
            if not kind:
                continue
            parts = []
            for outer in o.outer_rings():
                ring = [(n.lon, n.lat) for n in outer]
                if ring_area(ring) < MIN_AREA[kind]:
                    continue
                parts.append(dp(ring, TOL[kind]))
                for inner in o.inner_rings(outer):
                    iring = [(n.lon, n.lat) for n in inner]
                    if ring_area(iring) >= MIN_AREA[kind]:
                        parts.append(dp(iring, TOL[kind]))
            if parts:
                b.feature(kind, 0, t.get("name"), parts)

    db.executescript("""
    CREATE INDEX addr_street ON addresses(street_n, hn_n);
    CREATE INDEX addr_pc ON addresses(postcode);
    CREATE INDEX ph_name ON pharmacies(name_n);
    """)
    db.execute("INSERT INTO meta VALUES ('source', ?)", (os.path.basename(pbf),))
    db.execute("INSERT INTO meta VALUES ('built', ?)", (time.strftime("%Y-%m-%d %H:%M"),))
    db.commit()
    db.execute("VACUUM")
    db.close()
    print(b.n, f"{os.path.getsize(out) / 1e6:.1f} MB, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
