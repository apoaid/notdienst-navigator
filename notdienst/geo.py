"""Geokodierung ohne Internet (über geo.sqlite) und Luftlinien-Entfernung."""
import math
import sqlite3
import threading

from .textnorm import fold, main_city, norm_hn, norm_pharmacy, norm_street, split_street

# Genauigkeitsstufen (je kleiner, desto genauer)
Q_PHARMACY, Q_ADDRESS, Q_STREET, Q_PLZ = 1, 2, 3, 4
Q_TEXT = {Q_PHARMACY: "Apotheke (OSM)", Q_ADDRESS: "Hausadresse", Q_STREET: "Straße", Q_PLZ: "PLZ-Gebiet"}


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _city_ok(row_pc, row_city_n, plz, city):
    if row_pc and plz:
        return row_pc == plz
    mc = main_city(city)
    return bool(mc) and (row_city_n.startswith(mc) or mc.startswith(row_city_n or "#"))


def _mean(rows):
    return (sum(r[0] for r in rows) / len(rows), sum(r[1] for r in rows) / len(rows))


class Geocoder:
    def __init__(self, path):
        self.db = sqlite3.connect(f"file:{path}?mode=ro", uri=True, check_same_thread=False)
        # Fernseher und Handy fragen gleichzeitig; eine gemeinsame SQLite-Verbindung liefert dann
        # ohne Sperre vermischte Ergebnisse oder Abstürze
        self.lock = threading.Lock()

    def _named(self, name):
        """OSM-Apotheken mit gleichem oder ähnlichem Namen."""
        nn = norm_pharmacy(name)
        rows = self.db.execute("SELECT lon, lat, postcode, city, name_n FROM pharmacies").fetchall()
        exact = [r for r in rows if r[4] == nn]
        fuzzy = [r for r in rows if len(nn) >= 4 and len(r[4]) >= 4 and r[4] != nn
                 and (r[4] in nn or nn in r[4])]
        return exact, fuzzy

    def _address(self, st_n, hn_n, plz, city):
        if st_n and hn_n:
            rows = self.db.execute(
                "SELECT lon, lat, postcode, city_n FROM addresses WHERE street_n=? AND hn_n=?",
                (st_n, hn_n)).fetchall()
            hit = [r for r in rows if _city_ok(r[2], r[3], plz, city)]
            if hit:
                lon, lat = _mean(hit)
                return lat, lon, Q_ADDRESS
        if st_n:
            rows = self.db.execute(
                "SELECT lon, lat, postcode, city_n FROM addresses WHERE street_n=?", (st_n,)).fetchall()
            hit = [r for r in rows if _city_ok(r[2], r[3], plz, city)]
            if hit:
                lon, lat = _mean(hit)
                return lat, lon, Q_STREET
        if plz:
            row = self.db.execute(
                "SELECT avg(lon), avg(lat) FROM addresses WHERE postcode=?", (plz,)).fetchone()
            if row and row[0]:
                return row[1], row[0], Q_PLZ
        return None

    def geocode(self, street_full, plz="", city="", name=None):
        """Liefert (lat, lon, qualität) oder None."""
        with self.lock:
            return self._geocode(street_full, plz, city, name)

    def _geocode(self, street_full, plz, city, name):
        street, hn = split_street(street_full)
        addr = self._address(norm_street(street), norm_hn(hn), plz, city)
        if not name:
            return addr
        exact, fuzzy = self._named(name)
        for cands in (exact, fuzzy):
            # 1) OSM-Apotheke mit passender PLZ/Ort
            hit = [r for r in cands if r[2] and _city_ok(r[2], fold(r[3]), plz, city)]
            if len(hit) == 1:
                return hit[0][1], hit[0][0], Q_PHARMACY
            # 2) OSM-Apotheke ohne Adresse, aber nahe der ermittelten Adresse
            if addr:
                radius = {Q_ADDRESS: 0.4, Q_STREET: 2.0, Q_PLZ: 6.0}[addr[2]]
                near = sorted((haversine_km(addr[0], addr[1], r[1], r[0]), r) for r in cands)
                near = [x for x in near if x[0] <= radius]
                if near:
                    r = near[0][1]
                    return r[1], r[0], Q_PHARMACY
        return addr
