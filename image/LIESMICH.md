# SD-Image bauen (pi-gen)

Das fertige Image ist Raspberry Pi OS Lite (Trixie, 64 Bit) mit fertig installiertem
Notdienst-Navigator. Apotheken schreiben es mit dem Raspberry Pi Imager auf eine microSD-Karte
(„Eigenes Image“), stecken den Pi an den Fernseher, und der Einrichtungsbildschirm erscheint.

## Bauen

* **Auf GitHub (empfohlen):** Actions → „SD-Image“ → „Run workflow“. Dauert 1–2 Stunden, das
  Ergebnis liegt danach im Release `sd-image`.
* **Lokal:** Linux mit Docker und ~20 GB freiem Platz: `bash image/bauen.sh`

## Was im Image steckt

* `stage0`–`stage2` von pi-gen = Raspberry Pi OS Lite, dazu `stage-notdienst`:
  holt den Zweig `stabil` von GitHub nach `/opt/notdienst` und ruft `install.sh` auf
  (erkennt den Image-Bau und lässt alles weg, was ein laufendes System braucht).
* Einstellungen in `image/config`: deutsch, Zeitzone Berlin, WLAN-Land DE, Name `notdienst`.
* **Kein SSH**, Wartungsbenutzer `wartung` gesperrt (Zufallspasswort, nirgends gespeichert).
  Bedient wird das Gerät nur über die Einrichtungsseite.

## Was pro Gerät verschieden ist (nicht im Image)

Wird erst beim ersten Start erzeugt, ist also auf jedem Gerät anders:
Passwort des Einrichtungs-WLANs und WLAN-Name (aus der MAC-Adresse), Abrufzeit der
Notdienstdaten, Update-Zeit in der Nacht (aus der machine-id, die pi-gen leert und das System
beim ersten Start neu erzeugt), SSH-Schlüssel des Systems.

## Erster Start

Raspberry Pi OS vergrößert das Dateisystem und richtet sich ein; ein im Imager voreingestelltes
WLAN wird übernommen (`notdienst-erststart.service` → `system/erststart.sh`), danach wird
cloud-init abgeschaltet. Ohne Voreinstellung erscheint wie gewohnt der Einrichtungsbildschirm.
Im Imager **keinen Benutzer/kein Passwort und keinen Hostnamen** vorgeben – nicht nötig.

## Noch zu prüfen beim ersten echten Bau

* Läuft der erste Start ohne Rückfrage durch (kein Benutzer-Assistent, Dateisystem vergrößert)?
* Startbild (Plymouth) und HDMI-Einstellungen in `cmdline.txt` vorhanden?
* Übernimmt `erststart.sh` ein im Imager eingetragenes WLAN?
