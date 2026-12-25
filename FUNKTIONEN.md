# Notdienst-Navigator – Funktionen

## Anzeige im Schaufenster
- Zeigt rund um die Uhr die **4 nächstgelegenen Notdienst-Apotheken** im Saarland
- Je Apotheke: **Name, Adresse, Telefonnummer** (groß) und **Entfernung in km Luftlinie**
  (mit dem Hinweis „Luftlinie“; „ca.“, wenn der Standort nur ungefähr bekannt ist)
- **QR-Code je Apotheke**: Handy scannt ihn und speichert Name, Telefon, Adresse und
  Kartenposition als Kontakt, mit Umlauten (ä, ö, ü, ß)
- **Karte** mit den 4 Apotheken als nummerierte Punkte, dem eigenen Standort und
  gestrichelten Luftlinien. Sie wird vom Gerät selbst gezeichnet, ohne Online-Kartendienst.
- Uhrzeit, Datum und „Dienstbereit bis …“
- Bereich für die **eigene Apotheke**: Name, Adresse, Telefon, **Öffnungszeiten** (der heutige
  Tag ist hervorgehoben, auf Wunsch **mit Mittagspause**, Ruhetage als „geschlossen“) und ein
  frei wählbarer Text
- **Eigenes Apothekenlogo** oben neben der Uhr: vom Handy aus hochladen (PNG, JPG, WebP, SVG),
  große Fotos werden schon auf dem Handy verkleinert
- **Einbrennschutz** (eingeschaltet, abschaltbar): Das ganze Bild wandert jede Minute
  unmerklich um ein paar Bildpunkte auf einer kleinen Kreisbahn. So steht keine Kante
  monatelang auf denselben Bildpunkten und nichts brennt in den Fernseher ein (wichtig bei
  OLED- und Plasma-Geräten). Die Einrichtungsseite erklärt das.
- **Apotheken-A** (geschützte Marke des Deutschen Apothekerverbands, nicht im Programm enthalten):
  Vorbereitet ist, dass berechtigte Apotheken ihre eigene Datei hochladen. Das geht erst, wenn die Nutzung
  vertraglich freigegeben ist, und endet am vereinbarten Tag von selbst. Bis dahin steht dort ein neutrales Zeichen.
- **Startbild beim Einschalten** statt Textmeldungen, bis die Anzeige steht
- Wechselt automatisch beim Dienstwechsel (08:00 Uhr), ohne Zutun
- Passt sich an jede Fernsehergröße an (für Full HD 1920×1080 gestaltet)
- Ersatzanzeige mit der bundesweiten Notdienst-Nummer, falls gar keine Daten vorliegen

## Kurz etwas zeigen
- Aufklappmenü ganz oben in den Einstellungen (`http://notdienst.local`): Foto, PDF (bis 10 Seiten),
  Video (MP4, auf Wunsch mit Ton) oder ein kurzer Text erscheint für 2 bis 60 Minuten auf dem
  Fernseher, von jedem Handy oder PC aus
- **Texte bewegen sich** und fallen so im Schaufenster auf: Die Wörter springen ins Bild, danach läuft
  alle paar Sekunden eine Welle durch den Satz
- **Abwechseln mit dem Notdienst** (wählbar): alle 20 Sekunden im Wechsel
- **AirPlay**: Bildschirm von iPhone, iPad oder Mac spiegeln, mit Ton (abschaltbar). Zwei Arten:
  - **auf Knopfdruck** für 10 bis 30 Minuten, die PIN steht nur auf dem Handy (Voreinstellung)
  - **in den Öffnungszeiten immer bereit**: Der Fernseher zeigt bei jeder Anfrage einen neuen Code
- **Der Notdienst kommt immer von selbst zurück**: nach Ablauf der Zeit, bei Geschäftsschluss, nach
  einem Neustart und auch, wenn das Programm im Hintergrund ausfällt. Eine Spiegelung endet
  spätestens nach 60 Minuten.
- Geht nur **während der eingetragenen Öffnungszeiten** (auch nicht in der Mittagspause; ohne
  eingetragene Zeiten von 08:00 bis 20:00 Uhr)
- **Ton über HDMI** auch dann, wenn der Fernseher dem Gerät keine Daten über sich liefert
- Google Cast (Chromecast) geht nicht: Es verlangt Empfänger mit einem Zertifikat von Google

## Notdienstdaten
- Quelle: apothekennotdienste-saarland.de (offizielle Notdienstplanung)
- **Einmal täglich** neu geladen, zu einer **festen Zufallszeit je Gerät zwischen 05:00 und
  07:45 Uhr**: vor dem Dienstwechsel, und gestreut, damit der Server nicht überlastet wird
- War das Gerät aus, holt es den Abruf nach dem Einschalten sofort nach
- Bei einem Fehler gibt es automatisch neue Versuche: zuerst nach 10–20 Minuten, bei anhaltender
  Störung immer seltener (höchstens alle 2 Stunden), damit der Server nicht bedrängt wird
- **3 Wochen Vorrat**: Auch ohne Internet zeigt das Gerät weiter die richtigen Dienste
- **Warnung bei Problemen**: Ist der Abruf länger als 1 Stunde fehlgeschlagen oder sind die
  Daten älter als 26 Stunden, erscheint am Fernseher ein **rot blinkender Warnbalken**.
  Die Einrichtungsseite zeigt die Warnung auch.
- **E-Mail bei Problemen (optional)**: Sind Postfach-Zugangsdaten eingetragen, schreibt das
  Gerät eine Mail, wenn die Daten nicht aktuell sind (Erinnerung alle 24 h) und eine
  Entwarnung, wenn alles wieder läuft. Beim Einrichten wird eine Test-Mail an Sie selbst
  geschickt; gespeichert wird nur, wenn diese ankommt. Ohne Zugangsdaten werden keine Mails
  verschickt. Häufige Anbieter (GMX, web.de, T-Online, Gmail, Outlook, IONOS, Strato …)
  werden automatisch erkannt, mit passendem Hinweis (GMX/WEB.DE: IMAP-Zugriff erlauben,
  Gmail: App-Passwort, T-Online: E-Mail-Passwort). Outlook/Hotmail wird mit Erklärung
  abgelehnt, weil Microsoft keine Passwort-Anmeldung mehr zulässt.
- **Vertrauen beim Mail-Passwort**: Die Seite erklärt ehrlich, wo das Passwort liegt und wohin
  es geht, verweist auf den offenen Quellcode und rät zu einem Zusatz-Postfach nur für das
  Gerät. Eine eigene Empfängeradresse („Meldungen senden an“) macht das bequem.
- **Neue Apotheken** werden automatisch erkannt und verortet, wenn sie in den Notdienstdaten
  auftauchen

## Ohne Cloud, alles auf dem Gerät
- Webserver, Karte, QR-Codes, Adresssuche und Entfernungsberechnung laufen **auf dem
  Raspberry Pi selbst**
- Offline-Adressdatenbank des Saarlands aus OpenStreetMap (342.000 Adressen, alle Apotheken)
- Aus dem Internet kommen nur: die Notdienstliste (täglich), Sicherheitsupdates (nachts),
  neue Kartendaten (monatlich, von GitHub)
- Es werden keine Daten über Besucher oder die Apotheke verschickt

## Einfache Einrichtung (ohne IT-Kenntnisse)
- Beim ersten Start zeigt der Fernseher **WLAN-Name, Passwort und QR-Code** des Geräts
- Handy scannt den Code und ist verbunden; die **Einrichtungsseite öffnet sich von selbst**
- Die Einrichtungsseite ist schlicht und für das Handy gemacht: Apotheke, Öffnungszeiten,
  Bildschirm (Logo, Text, Einbrennschutz), Passwort, WLAN, E-Mail
- Öffnungszeiten mit **Zahlenrad** statt Tippen; „Montag für Dienstag bis Freitag übernehmen“
  spart Arbeit
- **Standort prüfen** per Knopfdruck, mit Link zur Kontrolle auf der Karte
- Das Ergebnis der WLAN-Verbindung erscheint **groß auf dem Fernseher**
- Später erreichbar im Apotheken-Netz unter **http://notdienst.local**, oder über das
  Einrichtungs-WLAN nach dem Aus- und Einstecken
- **Mehrere Geräte im selben Netz**: Das zweite nennt sich von selbst
  **notdienst-2.local** (dann -3 usw.) und behält den Namen dauerhaft

## Netzwerk
- **WLAN oder Netzwerkkabel**
- **Einrichtungs-WLAN (Access Point)**:
  - mit Kabel: läuft immer
  - nach jedem Einschalten: 5 Minuten (Wartungsfenster)
  - wenn das Apotheken-WLAN länger als 2 Minuten weg ist: springt von selbst an und versucht
    danach wieder das WLAN
  - solange ein Handy verbunden ist, wird nicht umgeschaltet
- Das Passwort des Einrichtungs-WLANs ist bei jedem Gerät anders und wird bei der
  Einrichtung durch ein eigenes ersetzt. Gewechselt wird erst, wenn das Gerät am Netz der
  Apotheke hängt und kein Handy mehr verbunden ist; bis dahin steht das bisherige auf dem Fernseher
- Ein zuvor im Raspberry Pi Imager eingetragenes WLAN wird übernommen

## Betriebssicherheit
- **Wachhund**: prüft jede Minute Webserver, Bildschirm und Netzwerk und startet
  Hängengebliebenes neu
- **Hardware-Watchdog**: hängt das ganze System, startet der Pi nach 15 Sekunden neu
- Selbstüberwachung der Dienste durch systemd (Watchdog-Meldungen)
- **Internet-Prüfung** etwa stündlich (Zufallsabstand), nur ein kurzer Verbindungsaufbau zu
  öffentlichen DNS-Diensten (Cloudflare, Quad9, Google), nie zum Server der Kammer; bei
  Störung alle 5 Minuten, nach jedem WLAN-Wechsel sofort
- Längere Zeit kein Internet: zuerst Neustart des Netzwerks, später des ganzen Geräts
  (höchstens alle 6 Stunden)
- Protokolle nur im Arbeitsspeicher: schont die SD-Karte
- Der Bildschirm lädt sich alle 6 Stunden vorsorglich neu
- HDMI-Bild auch dann, wenn der Fernseher beim Start aus ist

## Spende & Dankeschön
- Kostenlos und Open Source; Apotheken werden gebeten, an eine **gemeinnützige Organisation
  ihrer Wahl** zu spenden
- Die Apothekerkammer stellt nach Vorlage des Spendenbescheids einen **Freischaltcode** aus,
  über eine Webseite, die komplett im Browser läuft (kann auf GitHub Pages liegen, kein eigener
  Server nötig)
- Der Code ist mit dem geheimen Schlüssel der Kammer **digital unterschrieben** (Ed25519); das
  Gerät prüft ihn offline mit dem öffentlichen Schlüssel. Er gilt nur für die eine Apotheke
  (Telefonnummer + PLZ, Schreibweise der Nummer egal) und **ein Jahr**; Erinnerung 30 Tage vor Ablauf
- Dankeschön: **Jahreszeiten-Effekte** (Schnee, Blüten, Pusteblumen, Blätter; dezent) und ein
  Dankestext mit der Organisation, **ohne Betrag**. Die Teilchen bewegt allein die Grafikeinheit
  (CSS-Animation), und der Fernseher wird auf 30 Hz gestellt, wenn er das kann: So läuft es auf dem
  Pi 3 gleichmäßig mit 30 Bildern/s, ohne Ruckeln. Effekte abschaltbar, dann nur der Text

## Kennzeichnung
- **Versionsnummer** klein unten rechts am Fernseher, auf der Einrichtungsseite unter
  „Zustand“ und in der Fußzeile, damit sich Apotheken den Stand merken und nach einem Update
  genau sagen können, was sich geändert hat
- **Versionswahl** auf der Einrichtungsseite: alle bisherigen Versionen mit Datum und „Was ist
  neu“; eine ältere Version lässt sich fest wählen (Wechsel sofort, mit Neustart) und wieder
  zurück auf „immer die neueste“. Versionen, die nicht mehr funktionieren (z. B. weil sich die
  Notdienstdaten geändert haben), sind **rot markiert und gesperrt**; Geräte auf so einer
  Version kehren nachts von selbst zur neuesten zurück
- Dezent **„bereitgestellt von ApoAid“** auf dem Einrichtungsbildschirm, in der Fußzeile der
  Anzeige und der Einrichtungsseite (als Logo aus `web/marke.svg`, auch auf dem Startbild)

## Wartung und Updates
- **Jede Nacht** (feste Zufallszeit je Gerät zwischen 01:30 und 04:30 Uhr, damit nicht alle
  Geräte gleichzeitig GitHub und die Paketserver abfragen): Sicherheitsupdates des Systems, Programm-Update
  (nur geprüfte Stände, Zweig „stabil“), neue Kartendaten, falls vorhanden, danach Neustart
- **Monatlich** baut GitHub die Karten- und Adressdaten automatisch neu
- **Werksreset** ohne Werkzeug: Textdatei auf die SD-Karte legen
- Korrekturliste für falsch verortete Apotheken

## Technik
- Raspberry Pi 3B+ (oder neuer), Raspberry Pi OS Lite
- Python (nur Standardbibliothek + segno für QR-Codes), Chromium im Kiosk-Modus (cage),
  NetworkManager
- Karten- und Adressdaten © OpenStreetMap-Mitwirkende (ODbL)
