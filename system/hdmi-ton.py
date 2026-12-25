#!/usr/bin/env python3
"""Ton über HDMI auch dann, wenn der Fernseher keine Gerätedaten (EDID) liefert.

Manche Kabel, Adapter und Umschalter reichen die Datenleitung nicht durch: Das Bild kommt an (die
Auflösung ist in der cmdline.txt erzwungen), aber der Pi weiß nicht, dass der Fernseher Ton kann, und
sperrt den Tonausgang. Dann bekommt der Kernel hier eine Ersatzbeschreibung: Full HD mit Stereoton.
Liefert der Fernseher eigene Daten, bleibt alles, wie es ist.

Läuft als root vor dem Kiosk (notdienst-kiosk.service). Gilt bis zum nächsten Neustart des Pi.
"""
import glob
import os
import sys


def block(daten):
    daten = daten.ljust(127, b"\0")
    return daten + bytes([-sum(daten) % 256])


def ersatz():
    name = b"\0\0\0\xfc\0" + b"Fernseher\n".ljust(13)
    grenzen = b"\0\0\0\xfd\0" + bytes([49, 61, 15, 70, 15, 0, 10]) + b" " * 6
    full_hd = bytes.fromhex("023a801871382d40582c4500c48e2100001e")          # 1920x1080, 60 Hz
    basis = (bytes.fromhex("00ffffffffffff00") + bytes.fromhex("39f0010001000000") + bytes([1, 34])
             + bytes([1, 3, 0x80, 96, 54, 120, 0x0A]) + bytes.fromhex("ee91a3544c99260f5054")
             + b"\0\0\0" + b"\x01\x01" * 8 + full_hd + name + grenzen + b"\0\0\0\x10".ljust(18, b"\0") + b"\x01")
    bloecke = (bytes([0x44, 0x90, 31, 4, 3])              # Bildformate: 1080p60, 1080p50, 720p60, 480p60
               + bytes([0x23, 0x09, 0x07, 0x01])          # Ton: Stereo, 32/44,1/48 kHz, 16 Bit
               + bytes([0x83, 0x01, 0, 0])                # Lautsprecher vorn links und rechts
               + bytes([0x65, 0x03, 0x0C, 0, 0x10, 0]))   # Kennung „HDMI“ (sonst gälte er als DVI, ohne Ton)
    return block(basis) + block(bytes([2, 3, 4 + len(bloecke), 0x41]) + bloecke)


def schreiben(pfad, daten):
    with open(pfad, "wb", buffering=0) as f:
        f.write(daten)


def main():
    for anschluss in sorted(glob.glob("/sys/class/drm/card*-HDMI-A-1")):
        name = os.path.basename(anschluss).split("-", 1)
        status = f"{anschluss}/status"
        schreiben(status, b"detect")                      # den Fernseher wirklich fragen
        with open(f"{anschluss}/edid", "rb") as f:
            vorhanden = f.read()
        if not vorhanden:
            schreiben(f"/sys/kernel/debug/dri/{name[0][4:]}/{name[1]}/edid_override", ersatz())
        schreiben(status, b"on-digital")                  # wie in der cmdline.txt: Bild immer an
        print("HDMI:", "Daten vom Fernseher" if vorhanden and vorhanden != ersatz() else "keine Daten vom Fernseher, Ersatz mit Stereoton")


if __name__ == "__main__":
    try:
        main()
    except OSError as e:
        print("HDMI-Ton nicht einstellbar:", e)           # ohne Ton weiter, der Bildschirm geht vor
        sys.exit(0)
