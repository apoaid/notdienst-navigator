# Notdienst-Navigator für Apotheken im Saarland

Ein Raspberry Pi 3B+ am Fernseher im Schaufenster zeigt die **4 nächstgelegenen
Notdienst-Apotheken** mit Adresse, Telefon, Entfernung (Luftlinie), QR-Kontaktkarte
und einer Karte. Alles läuft **auf dem Pi**: kein Cloud-Dienst, keine Karten-API.
Aus dem Internet wird nur einmal täglich die Notdienst-CSV geladen.

![Daueranzeige im Schaufenster](doku/bilder/anzeige.png)
*Die Daueranzeige (echtes Bildschirmfoto vom Pi, Beispielapotheke „Muster-Apotheke“, mit Herbst-Grüßen)*

| Einrichtung am Handy | | |
|---|---|---|
| ![Apotheke und Öffnungszeiten](doku/bilder/handy-apotheke.png) | ![Logo, Fußtext und Einbrennschutz](doku/bilder/handy-bildschirm.png) | ![Spende und Freischaltcode](doku/bilder/handy-spende.png) |

![Einrichtungsbildschirm am Fernseher](doku/bilder/einrichtung-tv.png)
*Ein neues Gerät zeigt am Fernseher, was man bereitlegen soll, und zwei QR-Codes zum Einrichten per Handy.*

**Ausprobieren ohne Pi:** siehe [Lokal testen](#lokal-testen-ohne-pi) – läuft auf jedem Linux-PC (oder Mac) mit Python 3.

## SD-Karte mit einem Klick (Windows)

So kommt der Notdienst-Navigator auf die microSD-Karte für den Raspberry Pi. Sie brauchen einen
Windows-PC (Windows 10 oder 11) mit Kartenleser und eine **microSD-Karte ab 8 GB**
(empfohlen 16 oder 32 GB).

1. **[Notdienst-Navigator-SD-Karte.exe herunterladen](https://github.com/apoaid/notdienst-navigator/releases/download/sd-karte/Notdienst-Navigator-SD-Karte.exe)**
   und doppelklicken.

   > [!IMPORTANT]
   > **Windows warnt beim ersten Start** („Der Computer wurde durch Windows geschützt“), weil
   > das Programm nicht kostenpflichtig signiert ist: auf **„Weitere Informationen“** und dann
   > **„Trotzdem ausführen“** klicken. Danach fragt Windows, ob das Programm Änderungen vornehmen
   > darf: **„Ja“** (es muss direkt auf die Speicherkarte schreiben).

2. **Karte einstecken und auswählen.** Das Programm zeigt nur Speicherkarten und USB-Laufwerke an,
   nie die Festplatte des PCs. Haken setzen „Karte darf gelöscht werden“, dann **Bespielen**
   und die Sicherheitsfrage mit **Ja** beantworten.
3. **Warten.** Das Programm lädt das fertige System (beim ersten Mal etwa 1 GB, danach liegt es
   auf dem PC bereit), prüft den Download, schreibt die Karte und liest sie zur Kontrolle
   zurück. Insgesamt etwa **10 bis 20 Minuten**. Fragt Windows zwischendurch, ob ein Laufwerk
   formatiert werden soll: **Abbrechen** klicken.
4. **Fertig.** Karte in den Pi, HDMI zum Fernseher, Strom einstecken. Der Fernseher zeigt nach
   2 bis 3 Minuten einen QR-Code; damit richten Sie am Handy Apotheke und WLAN ein
   ([Anleitung, Kapitel 3](ANLEITUNG.md#3-ersteinrichtung-mit-dem-smartphone)).
   Für die nächste Karte einfach auf **„Weitere Karte“** klicken. War es der letzte Pi, den Haken
   **„Das war der letzte Pi zum Einrichten – Speicherplatz freigeben“** setzen und
   **„Freigeben und beenden“** klicken. Dann löscht das Programm das zwischengespeicherte Image
   (etwa 1,2 GB) wieder vom PC.

**Immer aktuell:** Das Image auf GitHub wird nur ab und zu neu gebaut. Das macht nichts: Etwa
15 Minuten, nachdem der Pi zum ersten Mal im Internet ist, holt er sich **von selbst die neueste
Programmversion**, danach jede Nacht. Systemupdates und neue Kartendaten kommen ebenfalls nachts.

**Mac, Linux oder lieber von Hand:** mit dem Raspberry Pi Imager, Schritt für Schritt mit Bildern in
[ANLEITUNG.md, Kapitel 10](ANLEITUNG.md#sd-karte-selbst-beschreiben).

## Aufbau

| Teil | Datei | Aufgabe |
|---|---|---|
| Webserver | [notdienst/server.py](notdienst/server.py) | Anzeige `/anzeige`, Einrichtung `/einrichtung`, Captive Portal |
| Notdienstdaten | [notdienst/dienste.py](notdienst/dienste.py) | CSV laden (1× täglich, Zufallszeit je Gerät), Vorrat 3 Wochen, Warnung bei Ausfall |
| Geokodierung | [notdienst/geo.py](notdienst/geo.py) | Adresse → Koordinate offline über `data/geo.sqlite`, Luftlinie |
| Karte | [notdienst/mapsvg.py](notdienst/mapsvg.py) | zeichnet die Karte als SVG aus OSM-Daten, ohne Kachelserver |
| QR-Codes | [notdienst/qr.py](notdienst/qr.py) | vCard (UTF-8, Umlaute) und WLAN-QR |
| Netzwerk | [notdienst/netman.py](notdienst/netman.py) | WLAN-Client ↔ Access Point (NetworkManager), Werksreset |
| Kurz etwas zeigen | [notdienst/zeigen.py](notdienst/zeigen.py) | Bild, PDF, Video, Text befristet am Fernseher (Aufklappmenü der Einrichtungsseite), nur in den Öffnungszeiten |
| AirPlay | [notdienst/airplay.py](notdienst/airplay.py) | startet UxPlay auf Knopfdruck oder dauerhaft in den Öffnungszeiten, reicht Codes an den Fernseher weiter; läuft in cage neben Chromium ([system/kiosk-start.sh](system/kiosk-start.sh)) |
| E-Mail-Melder | [notdienst/melder.py](notdienst/melder.py) | optionale Mail bei Datenproblem, Erinnerung, Entwarnung |
| Wachhund | [notdienst/wachhund.py](notdienst/wachhund.py) | prüft jede Minute Server, Anzeige, Netzwerk; startet neu |
| Oberflächen | [web/anzeige.html](web/anzeige.html), [web/einrichtung.html](web/einrichtung.html) | Fernseher (1920×1080) und Handy |
| System | [system/](system/), [install.sh](install.sh) | systemd-Dienste, nächtliches Update, Hardware-Watchdog |
| Werkzeuge | [tools/build_geodata.py](tools/build_geodata.py), [tools/vorschau.py](tools/vorschau.py) | Geodaten bauen, Vorschau-HTML |
| SD-Karte bespielen (Windows) | [windows/karte-schreiben.ps1](windows/karte-schreiben.ps1) | Fenster-Assistent: Image laden, prüfen, auf die Karte schreiben, zurücklesen; als .exe verpackt von [.github/workflows/sd-karte.yml](.github/workflows/sd-karte.yml) |

## Datenquelle

`https://apothekennotdienste-saarland.de/calendar/csv/from/JJJJMMTT/to/JJJJMMTT/code/66`
liefert ohne Formular-Token eine CSV mit allen Notdiensten im Saarland (PLZ 66…), Spalten
`Apothekenname;Strasse;PLZ;Ort;Telefon;Startdatum;Startzeit;Enddatum;Endzeit`. Der Pi
lädt das ganze Saarland für gestern bis +21 Tage und sortiert dann selbst nach Entfernung.

**Abruf:** einmal täglich zu einer **zufälligen, festen Zeit je Gerät zwischen 05:00 und
07:45 Uhr** (in `config.json` → `fetch_minute`), also vor dem Dienstwechsel um 08:00. Nach
einem Ausfall wird nachgeholt (Daten älter als 24 h). Bei einem Fehler gibt es einen neuen
Versuch nach 10–20 Minuten, gestreut. Klappt der Abruf länger als 1 Stunde nicht, oder sind
die Daten älter als 26 Stunden, erscheint auf dem Fernseher ein **roter, pulsierender
Warnbalken**, und auch die Einrichtungsseite zeigt die Warnung.

## Netzwerk-Verhalten

* **Netzwerkkabel** → Access Point läuft dauerhaft
* **noch kein WLAN eingerichtet** → Access Point dauerhaft, der Fernseher zeigt WLAN-Name, Passwort und QR-Code
* **nach jedem Einschalten** → 5 Minuten Access Point (Wartungsfenster: „Stecker ziehen, einstecken“)
* **WLAN > 2 min weg** → Access Point für 3 min, dann neuer Versuch (im Wechsel)
* **ein Handy ist am Access Point** → es wird nicht umgeschaltet
* Access Point: `Notdienst-XXXX`, Adresse `http://10.42.0.1`; im Apotheken-Netz: `http://notdienst.local`
* **Werksreset:** leere Datei `notdienst-reset.txt` auf die Boot-Partition der SD-Karte legen
  (am Windows-PC sichtbar). Das löscht Passwort und WLAN, die Apothekendaten bleiben erhalten.

## Installation auf dem Pi

**Fertiges SD-Image (neu, noch nicht auf einem echten Gerät getestet):** Im Release
[`sd-image`](https://github.com/apoaid/notdienst-navigator/releases/tag/sd-image) liegt
Raspberry Pi OS Lite mit fertig installiertem Notdienst-Navigator. Mit dem Raspberry Pi Imager
als „Eigenes Image“ auf die microSD-Karte schreiben, einstecken, fertig. Unter Windows geht es noch einfacher
mit dem [Ein-Klick-Programm](#sd-karte-mit-einem-klick-windows). Bebilderte Schritt-für-Schritt-Anleitung:
[ANLEITUNG.md, Kapitel 10](ANLEITUNG.md#sd-karte-selbst-beschreiben). Direkter Download:
[notdienst-navigator.img.xz](https://github.com/apoaid/notdienst-navigator/releases/download/sd-image/notdienst-navigator.img.xz). Wie es gebaut und vor
dem Hochladen automatisch geprüft wird: [image/LIESMICH.md](image/LIESMICH.md).

**Oder von Hand auf ein frisches Raspberry Pi OS Lite:**

1. **Raspberry Pi OS Lite (64-bit)** mit dem Raspberry Pi Imager aufspielen. Dabei SSH aktivieren
   und optional schon das WLAN eintragen (es wird übernommen).
2. Auf dem Pi: `curl -fsSL https://raw.githubusercontent.com/apoaid/notdienst-navigator/stabil/einrichten-online.sh | sudo bash`
   Das holt das Programm per git nach `/opt/notdienst` und die Geodaten vom Release `geodaten`.
3. `sudo reboot`

**Versionen freigeben:** `VERSION` hochzählen, Eintrag oben in [versionen.json](versionen.json)
(Datum, „neu“), Commit, Tag `v<Nummer>`, dann `git push origin main:stabil --tags`. Ändert sich
die Datenquelle so, dass alte Versionen nicht mehr laufen, dort `"funktioniert": false` und
`"grund"` setzen: Die Einrichtungsseite zeigt sie rot und gesperrt, und Geräte, die sie fest
gewählt haben, kehren nachts zur neuesten zurück ([system/update.sh](system/update.sh)).

Updates: Die Geräte folgen dem Zweig **`stabil`**. Entwickelt wird auf `main`; ein getesteter
Stand wird mit `git push origin main:stabil` freigegeben. Das Repository steht in
[system/quelle.conf](system/quelle.conf).

## Spenden-Freischaltcode

* Gerät: [notdienst/spende.py](notdienst/spende.py) prüft Codes mit den öffentlichen Schlüsseln in
  `SCHLUESSEL` (braucht `python3-cryptography`).
* Ausstellen: [docs/freischaltung.html](docs/freischaltung.html), eine statische Seite (WebCrypto
  Ed25519, alles im Browser). Über GitHub Pages veröffentlichen: Repository → *Settings → Pages →
  Branch `main`, Ordner `/docs`*. Die Kammer erzeugt dort einmal ihr Schlüsselpaar, verwahrt die
  geheime Datei selbst und schickt uns den öffentlichen Schlüssel → in `SCHLUESSEL` eintragen,
  neue Version freigeben.
* Zum Ausprobieren gibt es den Schlüssel „Test (ApoAid)“. Die geheime Datei liegt **nicht** im
  Repository, sondern unter `~/.config/apoaid/spende-testschluessel-GEHEIM.json`. Vor dem
  echten Einsatz entscheiden, ob er drin bleibt.

## Geodaten aktualisieren (selten nötig)

```bash
curl -LO https://download.geofabrik.de/europe/germany/saarland-latest.osm.pbf
python3 tools/build_geodata.py saarland-latest.osm.pbf data/geo.sqlite   # braucht python3-pyosmium
```
Stand des Tests (26.11.2026): 238 von 239 Notdienst-Apotheken genau verortet, eine
straßengenau. Korrekturen: `/var/lib/notdienst/korrekturen.csv` mit `Name;PLZ;Breite;Länge`.

## Lokal testen (ohne Pi)

Die Anzeige und die Einrichtungsseite laufen auch auf einem normalen PC – ideal zum Ausprobieren
oder Mitentwickeln. WLAN-Hotspot, Startbild und Watchdog gibt es dabei natürlich nicht.

1. Holen und die zwei Python-Pakete installieren (Debian/Ubuntu/Raspberry Pi OS):
   ```bash
   git clone https://github.com/apoaid/notdienst-navigator.git
   cd notdienst-navigator
   sudo apt install python3-segno python3-cryptography
   ```
   Andere Systeme: `pip install segno cryptography` (am besten in einer venv).
2. Die Adressdatenbank holen (≈ 45 MB, liegt nicht im Repository):
   ```bash
   mkdir -p data
   curl -fL -o data/geo.sqlite https://github.com/apoaid/notdienst-navigator/releases/download/geodaten/geo.sqlite
   ```
3. Starten (Einstellungen landen in `/tmp/nd`, Port 8080 statt 80):
   ```bash
   NOTDIENST_BASE=$PWD NOTDIENST_STATE=/tmp/nd NOTDIENST_RUN=/tmp/nd NOTDIENST_PORT=8080 python3 -m notdienst.server
   ```
4. Im Browser öffnen:
   * <http://localhost:8080/einrichtung> – zuerst Apotheke eintragen und speichern (beim ersten Mal ohne Passwort)
   * <http://localhost:8080/anzeige> – die Daueranzeige; mit F11 im Vollbild, am besten in 1920 × 1080
   * <http://localhost:8080/anzeige?fx=winter> – mit Jahreszeiten-Effekt (auch `fruehling`, `sommer`, `herbst`)

Zum Zurücksetzen einfach `/tmp/nd` löschen. Der Spenden-Freischaltcode lässt sich nur mit einem
Code testen, der mit einem der Schlüssel in `notdienst/spende.py` unterschrieben ist.

## ApoAid-Logo ändern

Das Logo liegt als `web/marke.svg` (Entwürfe und Vorschauen in `doku/logo/`). Es erscheint in der
Fußzeile der Anzeige, auf dem Einrichtungsbildschirm, auf der Einrichtungsseite und auf dem Startbild.
Nach einer Änderung an `web/marke.svg` das Startbild neu erzeugen:

    firefox --headless --window-size=1920,1080 --screenshot system/startbild/startbild.png file://$PWD/tools/startbild.html

Über das normale Update kommt beides auf die Geräte; das Startbild wird dabei automatisch übernommen.

Das Logo ist © saarcastic, alle Rechte vorbehalten, und steht nicht unter der Lizenz des Codes –
siehe [doku/logo/RECHTE.md](doku/logo/RECHTE.md).

## Lizenz

Der Notdienst-Navigator ist freie Software: Sie dürfen das Programm nach den Bedingungen der
**GNU General Public License, Version 3** ([LICENSE](LICENSE)) nutzen, weitergeben und verändern.
Veränderte Fassungen müssen wieder unter der GPLv3 und mit Quelltext weitergegeben werden.
Das Programm wird ohne jede Gewährleistung bereitgestellt.

Das **Apotheken-A** ist eine geschützte Marke des Deutschen Apothekerverbands e.V. Es ist nicht Teil
dieses Repositorys und nicht von der GPL erfasst. Nutzungsberechtigte Apotheken laden ihre eigene Datei am
Gerät hoch, sobald und solange die Nutzung freigegeben ist (`system/apotheken-a.json`). Wer das Programm
verändert oder weitergibt, erhält damit kein Recht an dieser Marke.

Ausgenommen sind das ApoAid-Logo (© saarcastic, alle Rechte vorbehalten, siehe
[doku/logo/RECHTE.md](doku/logo/RECHTE.md)), die Bilder in `doku/bilder/imager/` (CC BY-SA 4.0, siehe
dort) sowie Karten- und Adressdaten (© OpenStreetMap-Mitwirkende, ODbL).

## Offen / noch zu tun

* **Auf echter Hardware testen:** Access Point, Captive Portal, Kiosk-Browser, Leistung des Pi 3B+
* Apotheken-A: Nach Abschluss des Lizenzvertrags den Zeitraum in `system/apotheken-a.json` eintragen
* Fertiges SD-Karten-Abbild (pi-gen), damit Apotheken nur noch die Karte einstecken

Karten- und Adressdaten © OpenStreetMap-Mitwirkende, ODbL.
