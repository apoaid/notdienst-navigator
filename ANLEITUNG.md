# Notdienst-Navigator – Anleitung für die Apotheke

Diese Anleitung erklärt Schritt für Schritt, wie Sie den Notdienst-Navigator aufstellen,
einrichten und im Alltag nutzen. Sie brauchen dafür **keine Computerkenntnisse**, nur ein
Smartphone.

---

## 1. Was ist im Paket, was brauchen Sie?

**Im Paket:**
- das kleine Gerät (Raspberry Pi) im Gehäuse, die Speicherkarte steckt schon drin
- ein Netzteil (USB, 5 Volt, 2,5 Ampere)
- ein HDMI-Kabel

**Sie brauchen dazu:**
- einen Fernseher oder Monitor mit HDMI-Anschluss, am besten Full HD
- eine Steckdose (ideal: zwei, für Fernseher und Gerät)
- Internet in der Apotheke: **WLAN** mit seinem Passwort, *oder* ein freier
  **Netzwerkanschluss** (LAN-Kabel)
- ein Smartphone für die Einrichtung

> **Tipp:** Notieren Sie sich vorab Name und Passwort Ihres WLANs. Sie stehen oft auf der
> Rückseite des Routers (z. B. FRITZ!Box: „WLAN-Netzwerkschlüssel“).

---

## 2. Aufstellen und anschließen

1. Fernseher ins Schaufenster stellen.
2. Gerät per **HDMI-Kabel** mit dem Fernseher verbinden.
3. *Falls vorhanden:* **Netzwerkkabel** vom Gerät zur Netzwerkdose bzw. zum Router stecken.
   Das ist die zuverlässigste Variante.
4. Fernseher einschalten und den richtigen **HDMI-Eingang** wählen (Taste „Source“ oder „Input“).
5. Zum Schluss das **Netzteil** ins Gerät und in die Steckdose stecken. Einen Schalter gibt es
   nicht; das Gerät startet von selbst.

Nach etwa **1 Minute** erscheint auf dem Fernseher der Einrichtungsbildschirm
„Dieses Gerät ist noch nicht eingerichtet“.

**Einstellungen am Fernseher:**
- **Energiesparmodus / automatisches Abschalten** ausschalten (heißt oft „Auto-Aus“,
  „Eco“ oder „Ausschalten ohne Signal“)
- Falls möglich: Fernseher soll nach Stromausfall **wieder einschalten** und den
  **letzten Eingang** behalten
- Bild-Format: „Bildschirmfüllend“ / „Just Scan“ / „1:1“, damit nichts abgeschnitten wird

---

## 3. Ersteinrichtung mit dem Smartphone

### Vorher bereitlegen
Das steht auch beim Einschalten und auf dem Einrichtungsbildschirm (Feld 1).

**Nötig:**
- ein Smartphone mit Kamera
- Name und Passwort des Apotheken-WLANs (oder ein Netzwerkkabel zum Router)
- Ihre Öffnungszeiten
- ein sicheres Passwort für dieses Gerät, mindestens 8 Zeichen (gleich sicher notieren)

**Wenn Sie möchten:**
- das Logo Ihrer Apotheke auf dem Smartphone: am besten PNG oder SVG mit durchsichtigem
  Hintergrund, eher breit als hoch, mindestens 400 Pixel breit
- eine eigene E-Mail-Adresse nur für dieses Gerät (z. B. kostenlos bei WEB.DE oder GMX):
  Darüber meldet sich das Gerät, falls etwas nicht stimmt (Schritt 8)
- einen kurzen Satz für den Bildschirm, z. B. „Wir sind für Sie da!“

### Schritt 1: Mit dem Gerät verbinden
Auf dem Fernseher stehen unten links (Feld 2) ein **WLAN-Name** (z. B. `Notdienst-3F2A`), ein
**Passwort** und ein **QR-Code**.

- **Einfach:** Handy-Kamera öffnen, auf den QR-Code unten links halten, auf „Verbinden“ tippen.
- **Oder von Hand:** Handy → Einstellungen → WLAN → `Notdienst-…` wählen → Passwort vom
  Fernseher abtippen.

> Ihr Handy meldet eventuell „Kein Internet“. Das ist richtig so: Sie sind gerade nur mit dem
> Gerät verbunden. Tippen Sie auf „Verbunden bleiben“, falls gefragt wird.

### Schritt 2: Einrichtungsseite öffnen
Meist öffnet sich die Seite **„Notdienst-Navigator – Einrichtung“ von selbst**. Falls nicht:
- den QR-Code unten rechts auf dem Fernseher (Feld 3) scannen, **oder**
- im Browser (Safari, Chrome) eingeben: **`http://10.42.0.1`**

### Schritt 3: Ihre Apotheke eintragen (Abschnitt 1)
- **Name der Apotheke**, z. B. „Marien-Apotheke“
- **Straße und Hausnummer**, **PLZ**, **Ort**
- **Telefon** (optional, erscheint unten rechts auf dem Bildschirm)

Tippen Sie auf **„Standort prüfen“**. Erscheint „Gefunden“, ist alles gut. Mit „Auf Karte
ansehen“ können Sie kontrollieren, ob der Punkt auf Ihrer Apotheke liegt.

> **Nicht gefunden?** Schreibweise prüfen („Str.“ oder „Straße“ ist egal). Hilft das nicht:
> „Standort von Hand eingeben“ aufklappen und die Koordinaten eintragen. Die bekommen Sie,
> wenn Sie in Google Maps oder Apple Karten lange auf Ihre Apotheke tippen.

### Schritt 4: Öffnungszeiten (Abschnitt 2, freiwillig)
- Haben Sie **mittags geschlossen**, setzen Sie oben den Haken bei **„Wir haben eine
  Mittagspause“**. Dann gibt es für jeden Tag zwei Zeilen: Vormittag und Nachmittag.
- Tippen Sie auf ein Zeitfeld: Es öffnet sich ein **Zahlenrad**, an dem Sie die Uhrzeit
  einstellen. Tippen ist nicht nötig. Das Rad steht schon auf der üblichen Zeit: **08:00** für
  den Beginn, **12:15** bzw. **18:30** für das Ende, nachmittags **14:00** bis **18:30**.
- Sind Montag bis Freitag gleich, füllen Sie nur den **Montag** aus und tippen auf
  **„Montag für Dienstag bis Freitag übernehmen“**.
- An Ruhetagen den Haken bei **„geschlossen“** setzen. Tage ohne Angabe erscheinen nicht auf
  dem Bildschirm.

### Schritt 5: Bildschirm (Abschnitt 3, freiwillig)
- **Logo Ihrer Apotheke:** „Logo auswählen …“ tippen und ein Bild vom Handy wählen (Foto,
  Datei oder Bild aus der Mail). Es erscheint oben auf dem Fernseher neben der Uhr und wird
  **sofort übernommen**. Am schönsten ist ein Logo mit durchsichtigem Hintergrund (PNG oder
  SVG), eher breit als hoch. Ihre Werbeagentur oder Ihr Webseiten-Betreuer hat so eine Datei.
- **Zusätzlicher Text**, z. B. „Wir sind für Sie da!“, erscheint unter den Öffnungszeiten.
- **Einbrennschutz** (ist eingeschaltet): Steht ein Bild monatelang unverändert auf einem
  Fernseher, kann es sich **einbrennen**. Man sieht dann auch später noch Schatten von Schrift
  und Rahmen, besonders bei OLED-Fernsehern. Der Einbrennschutz verschiebt das ganze Bild jede
  Minute unmerklich um ein paar Bildpunkte. Deshalb ist rundherum ein ganz schmaler dunkler
  Rand zu sehen. Bitte nur ausschalten, wenn das stört.

### Schritt 6: Eigenes Passwort festlegen (Abschnitt 4)
Wählen Sie ein Passwort mit **mindestens 8 Zeichen** und geben Sie es zweimal ein.
Dann auf **„Speichern“** tippen. Es erscheint ein Hinweis, wofür das Passwort gilt: Mit
**„Verstanden“** wird gespeichert, **„Erkläre mir das näher“** zeigt eine ausführliche Erklärung.

Dieses Passwort brauchen Sie künftig für:
- die Einrichtungsseite
- das Einrichtungs-WLAN `Notdienst-…` (erst **nach** der Einrichtung; solange Ihr Handy jetzt
  verbunden ist, gilt dort weiter das Passwort vom Fernseher)

> **Bitte gut aufbewahren**, z. B. auf einem Zettel in der Kassenschublade … oder in einer
> Passwortdatenbank wie z. B. [KeePass](https://www.keepass.info), wie es jede Apotheke
> vorbildlich tun sollte.
> Vergessen? Siehe Kapitel 7, „Zurücksetzen“.

Nach dem Speichern bleiben Sie verbunden und angemeldet. Der Fernseher zeigt **„Fast fertig“**,
bis das Gerät im Internet ist (nächster Schritt). Mit Netzwerkkabel erscheinen gleich die Notdienste.

### Schritt 7: Internet verbinden (Abschnitt 5)
- **Mit Netzwerkkabel:** Dort steht „per Netzwerkkabel verbunden“. **Fertig!**
- **Mit WLAN:**
  1. Ihr WLAN in der Liste auswählen (steht es nicht dabei: „Neu suchen“, oder „Anderes WLAN“
     wählen und den Namen eintippen)
  2. WLAN-Passwort eingeben
  3. **„Verbinden“** tippen und den Hinweis mit **„Verstanden“** bestätigen. Erst dann
     verbindet sich das Gerät.

Jetzt verliert Ihr Handy die Verbindung zum Gerät, das ist normal. **Schauen Sie auf den
Fernseher:**
- ✔ **„Verbunden mit …“**: Fertig! Die Anzeige läuft.
- ✘ **„Verbindung fehlgeschlagen“**: meistens ein falsches WLAN-Passwort. Nach etwa einer
  Minute ist das Einrichtungs-WLAN wieder da. Verbinden Sie das Handy erneut (mit dem
  **Passwort oder QR-Code vom Fernseher**), melden Sie sich mit Ihrem Passwort aus Schritt 6 an
  und wiederholen Sie Schritt 7.

### Schritt 8 (freiwillig): E-Mail bei Problemen (Abschnitt 6)
Das Gerät kann Ihnen eine E-Mail schreiben, wenn es die Notdienste nicht aktualisieren
kann, und eine zweite, wenn wieder alles läuft. Dafür braucht es ein E-Mail-Postfach, über
das es senden darf.

> **Unser Rat: ein eigenes Zusatz-Postfach nur für das Gerät.** Legen Sie z. B. bei
> [GMX](https://www.gmx.net) oder [WEB.DE](https://web.de) kostenlos eine neue Adresse an,
> etwa `notdienst.marienapotheke@gmx.de` (dauert 5 Minuten). Die tragen Sie hier ein, und bei
> **„Meldungen senden an“** Ihre richtige Adresse. So steht Ihr wichtiges Passwort nirgends
> auf dem Gerät, und die Meldungen landen trotzdem in Ihrem normalen Posteingang.

1. **E-Mail-Adresse, von der gesendet werden soll** (das Zusatz-Postfach) eintragen. Bei bekannten Anbietern (GMX, WEB.DE,
   T-Online, Gmail, IONOS, Strato …) füllt sich der Mailserver von selbst aus, und darunter
   erscheint ein Hinweis, falls bei diesem Anbieter etwas zu beachten ist.
2. **Passwort des Postfachs** eintragen (siehe Kasten unten).
3. **„Meldungen senden an“**: Ihre richtige Adresse. Leer lassen = an die Adresse von oben.
4. **„Speichern und Test-Mail senden“** tippen und im Posteingang (auch im Spam-Ordner)
   nachsehen.

Kommt die Test-Mail nicht an, wird nichts gespeichert; die Fehlermeldung sagt, woran es lag.
Wollen Sie keine E-Mails, lassen Sie den Abschnitt einfach leer.

**Was bei welchem Anbieter zu beachten ist:**

| Anbieter | Was tun? |
|---|---|
| **GMX, WEB.DE** | Im Postfach unter *Einstellungen → POP3 & IMAP* den Haken **„Zugriff über POP3 und IMAP erlauben“** setzen. Ohne diesen Haken lehnt der Anbieter das Gerät ab. |
| **Gmail / Googlemail** | Ihr normales Google-Passwort geht **nicht**. Sie brauchen ein **App-Passwort**: 1. Unter myaccount.google.com → *Sicherheit* die **„Bestätigung in zwei Schritten“** einschalten. 2. **myaccount.google.com/apppasswords** öffnen, Namen eingeben (z. B. „Notdienst-Navigator“), *Erstellen*. 3. Die angezeigten 16 Buchstaben als Passwort eintragen. |
| **T-Online** | Das eigene **„E-Mail-Passwort“** eintragen, nicht das Login-Passwort. Es wird im Telekom-Kundencenter angelegt. |
| **Outlook, Hotmail, Live (Microsoft)** | **Geht leider nicht.** Microsoft erlaubt seit 2024 keine Anmeldung mit Passwort mehr für Geräte wie dieses. Nehmen Sie ein Zusatz-Postfach bei einem anderen Anbieter (siehe Rat oben). |
| **eigene Domain** (z. B. @marien-apotheke.de) | Die Zugangsdaten (Postausgangsserver, Port) stehen in den Unterlagen Ihres Webhosters oder IT-Betreuers. „Mailserver“ aufklappen und eintragen. |

> **Ist mein Passwort dort sicher?** Ehrliche Antwort:
> - Das Passwort **bleibt auf dem Gerät**. Es geht nur verschlüsselt an Ihren eigenen
>   Mailserver, wenn eine Mail verschickt wird, genau wie bei jedem Mailprogramm. An uns oder an
>   Dritte geht es nie.
> - Auf dem Gerät liegt es in einer Datei, die nur das Programm lesen darf. Die
>   Einrichtungsseite zeigt es nie wieder an und ist durch Ihr Gerätepasswort geschützt.
> - Das Gerät muss das Passwort aber **lesbar** speichern, sonst könnte es keine Mail
>   senden. Wer die Speicherkarte ausbaut, könnte es mit Fachwissen auslesen. Deshalb raten wir
>   zum Zusatz-Postfach.
> - Der **gesamte Programmcode ist offen** (Open Source) und kann von jedem geprüft werden:
>   [github.com/apoaid/notdienst-navigator](https://github.com/apoaid/notdienst-navigator).
> - Geben Sie die Daten am besten über das **Einrichtungs-WLAN** des Geräts ein. Dort sind
>   Handy und Gerät direkt verbunden, und die Funkstrecke ist mit Ihrem Gerätepasswort
>   verschlüsselt. Im normalen Apotheken-Netz läuft die Einrichtungsseite unverschlüsselt (der
>   Browser zeigt „nicht sicher“); ein anderes Gerät im selben Netz könnte theoretisch mitlesen.

> **Warum keine Anmeldung über ein Google-Fenster?** Viele Programme öffnen dafür ein
> Anmeldefenster von Google. Dazu müsste dieses Gerät bei Google als eigene Anwendung
> angemeldet und geprüft sein, und es müsste regelmäßig Verbindung zu Google halten. Für Geräte
> ohne Bildschirmtastatur (wie Drucker, Scanner und diese Anzeige) ist das App-Passwort der von
> Google vorgesehene Weg.

> Hat das Gerät gar keine Internetverbindung, kann es auch keine Mail senden. Die Nachricht
> kommt dann, sobald es wieder online ist. Den roten Balken am Fernseher sehen Sie trotzdem.

### Schritt 9 (freiwillig): Spende & Dankeschön (Abschnitt 7)
Der Notdienst-Navigator ist **kostenlos und Open Source**. Statt einer Gebühr bitten wir Sie
um eine **Spende an eine gemeinnützige Organisation Ihrer Wahl**, egal wie hoch.

1. Spenden Sie an eine gemeinnützige Organisation, die Ihnen am Herzen liegt.
2. Schicken Sie den **Spendenbescheid** an Ihre Apothekerkammer.
3. Die Kammer schickt Ihnen per E-Mail einen **Freischaltcode** (eine lange Zeichenkette).
4. Code auf der Einrichtungsseite in Abschnitt 7 einfügen → **„Code prüfen und übernehmen“**.

**Das Dankeschön:** Ein Jahr lang zeigt Ihr Bildschirm **Jahreszeiten-Grüße**: Schnee im Winter,
Blüten im Frühling, Pusteblumen im Sommer, Blätter im Herbst. Dazu steht im Feld Ihrer Apotheke:
„Die Jahreszeiten-Grüße gibt es, weil diese Apotheke an … gespendet hat. Danke!“ Ein Betrag wird
nicht genannt. Möchten Sie nur den Text ohne Effekte, nehmen Sie den Haken bei
„Jahreszeiten-Effekte zeigen“ heraus.

> **Gut zu wissen:**
> - Der Code passt **nur zu Ihrer Apotheke**: Er enthält Ihre **Telefonnummer und PLZ**. Das
>   Gerät vergleicht sie mit Abschnitt 1. Die Schreibweise der Nummer ist egal (+49, 0049,
>   Schrägstrich, Leerzeichen). Tragen Sie in Abschnitt 1 also die Telefonnummer ein, die Sie auch
>   der Kammer genannt haben. Weitergeben an andere Apotheken bringt nichts.
> - Der Code gilt **ein Jahr**. 30 Tage vorher erinnert die Einrichtungsseite daran. Für ein
>   weiteres Jahr: neue Spende, neuer Code.
> - Der Code ist von der Kammer **elektronisch unterschrieben**. Das Gerät prüft die Unterschrift
>   selbst, ohne Internet.

**Die Einrichtung ist abgeschlossen.** 🎉

---

## 4. Im Alltag

**Sie müssen nichts tun.** Das Gerät
- lädt jeden Morgen die aktuellen Notdienste,
- wechselt die Anzeige um 08:00 Uhr von selbst,
- spielt nachts Updates ein und startet dabei kurz neu (je Gerät zu einer festen Zeit zwischen 01:30 und 04:30 Uhr),
- startet sich selbst neu, falls etwas hängt.

**Am besten bleibt das Gerät immer eingesteckt**, auch nachts und am Wochenende. Den
Fernseher dürfen Sie gern per Zeitschaltuhr oder Fernbedienung ausschalten; das Gerät läuft
weiter und ist sofort wieder da.

> Wird das Gerät nachts über eine Zeitschaltuhr mit ausgeschaltet, funktioniert die Anzeige
> trotzdem: Die Notdienste werden nach dem Einschalten sofort geladen. Nur die nächtlichen
> Sicherheitsupdates entfallen dann.

### Was auf dem Bildschirm steht
| Bereich | Bedeutung |
|---|---|
| Karten 1–4 | die vier nächstgelegenen Notdienst-Apotheken, die nächste zuerst |
| „6,1 km Luftlinie“ | gerade Strecke, die Fahrstrecke ist länger |
| „ca. 6,1 km“ | Standort dieser Apotheke nur ungefähr bekannt (z. B. neu eröffnet) |
| QR-Code | Kunden speichern damit die Apotheke als Kontakt im Handy |
| Karte rechts | Punkte 1–4 = Apotheken, dunkles Haus = Ihre Apotheke |
| oben, neben der Uhr | Ihr Apothekenlogo (falls hochgeladen) |
| unten rechts | Ihre Öffnungszeiten, der heutige Tag ist rot |
| Fußzeile | Datenquelle, Zeitpunkt der letzten Aktualisierung, ganz rechts klein: bereitgestellt von ApoAid und die **Versionsnummer** |

### Kurz etwas zeigen (Bild, Text, Video oder iPhone)
Sie möchten zwischendurch etwas anderes auf den Fernseher bringen, zum Beispiel „Bin in 10 Minuten
zurück“ oder ein Plakat zur Grippeimpfung?

1. Handy oder PC ins **WLAN der Apotheke** bringen und die Einstellungen öffnen: **`http://notdienst.local`**
2. mit dem **Gerätepasswort** anmelden und ganz oben **„Kurz etwas zeigen“** aufklappen
3. Dauer wählen, dann Foto, PDF oder Video auswählen oder einen Text eintippen

Mit **„Mit dem Notdienst abwechseln“** zeigt der Fernseher alle 20 Sekunden abwechselnd Ihren Inhalt und
die Notdienst-Apotheken. Nach Ablauf der Zeit erscheint der Notdienst **von selbst** wieder. Mit „Jetzt
beenden“ geht es sofort.

**iPhone, iPad oder Mac spiegeln (AirPlay):** Im selben Menü wählen Sie eine von zwei Arten.

| Art | So geht es | Passt, wenn … |
|---|---|---|
| **Nur auf Knopfdruck** | „AirPlay einschalten“ antippen, die PIN steht auf Ihrem Handy | auch Kunden Ihr WLAN benutzen, oder Sie sichergehen möchten |
| **Während der Öffnungszeiten immer bereit** | nichts einschalten; der Fernseher zeigt einen Code, sobald sich ein iPhone verbinden will | es schnell gehen soll und nur das Team im WLAN ist |

Am iPhone das Kontrollzentrum öffnen, „Bildschirmsynchronisierung“ antippen, „Notdienst-Fernseher“
wählen und PIN oder Code eingeben. Sehen Sie den Fernseher von drinnen nicht, steht der Code auch im Menü.
Eine Spiegelung endet spätestens nach 60 Minuten.

> **Achtung:** Beim Spiegeln sieht man im Schaufenster alles, was auf dem iPhone erscheint, auch
> eingehende Nachrichten. Schalten Sie vorher „Nicht stören“ ein. Kopiergeschützte Filme
> (z. B. Netflix) lassen sich nicht zeigen.

Das geht nur **während Ihrer Öffnungszeiten**, denn danach brauchen die Menschen vor dem Schaufenster
den Notdienst. Android-Handys können ihren Bildschirm nicht spiegeln, aber Fotos, PDF, Videos und Text
zeigen.

### Versionsnummer: bitte notieren
Ganz unten rechts auf dem Bildschirm steht klein **„Version …“**, z. B. `Version 1.0 (a1b2c3d)`.
Dieselbe Nummer steht auf der Einrichtungsseite unter „Zustand“ und ganz unten.

Das Gerät spielt nachts von selbst Verbesserungen ein. **Schreiben Sie sich die Nummer auf**,
wenn alles so läuft, wie Sie es mögen (z. B. auf die Kurzhilfe in Kapitel 9).

**Gefällt Ihnen nach einem Update etwas nicht?** Auf der Einrichtungsseite, Abschnitt 8
„Version“, stehen alle bisherigen Versionen mit Datum und was neu war. Wählen Sie die Version,
die Sie sich notiert haben, und tippen Sie auf **„Diese Version verwenden“**. Das Gerät lädt sie
und startet neu (etwa 2 Minuten). Es bleibt dann bei dieser Version, bis Sie dort wieder
**„Immer die neueste Version“** wählen. Sagen Sie uns gern, was Ihnen nicht gefallen hat.

> **Rot markierte Versionen** funktionieren nicht mehr, z. B. weil die Notdienst-Webseite ihr
> Datenformat geändert hat. Sie lassen sich nicht wählen. Läuft bei Ihnen gerade so eine
> Version fest, kehrt das Gerät **nachts von selbst zur neuesten zurück**, damit die Anzeige
> stimmt, und die Einrichtungsseite zeigt einen Hinweis.

---

## 5. Warnungen und was zu tun ist

| Was Sie sehen | Bedeutung | Was tun? |
|---|---|---|
| **Roter, blinkender Balken unten**: „Notdienstdaten seit … Stunden nicht aktualisiert“ | Das Gerät kommt nicht ins Internet. Die angezeigten Dienste stimmen meist noch, könnten aber veraltet sein. | Router prüfen (läuft das Internet?). Gerät **aus- und wieder einstecken**. Hilft das nicht: Kapitel 6, Einstellungen öffnen, und den Zustand ansehen. |
| Kasten **„Einrichtung aktiv“** oben rechts | Das Einrichtungs-WLAN ist an: nach dem Einschalten für 5 Minuten, oder weil das Apotheken-WLAN fehlt | Verschwindet von selbst. Bleibt er dauerhaft: WLAN-Passwort geändert? → Kapitel 6 |
| Einrichtungsbildschirm „noch nicht eingerichtet“ | Gerät ist neu oder wurde zurückgesetzt | Kapitel 3 |
| „Die Notdienstdaten sind gerade nicht verfügbar“ | Es gibt gar keine gespeicherten Daten | Internet prüfen, Gerät neu einstecken |
| Schwarzer Bildschirm / „Kein Signal“ | Fernseher auf falschem Eingang, oder das Gerät hat keinen Strom | HDMI-Eingang wählen; Netzteil prüfen; Gerät aus- und einstecken, 2 Minuten warten |
| Schmaler dunkler Rand ums Bild, das Bild „wandert“ minimal | Einbrennschutz, gewollt | nichts; ausschalten in Abschnitt 3 |
| Bild ist am Rand abgeschnitten | Bildformat des Fernsehers | Fernseher-Menü: „Just Scan“, „1:1“ oder „Bildschirmfüllend“ |

> **Aus- und wieder einstecken** ist immer erlaubt und schadet nicht. Es ist die Lösung für
> fast alles.

---

## 6. Einstellungen später ändern

Es gibt zwei Wege. Sie brauchen dafür Ihr Passwort aus Schritt 6.

**Weg A: über das Apotheken-WLAN (Handy oder PC im selben Netz)**
Im Browser **`http://notdienst.local`** öffnen. Klappt das nicht (bei manchen
Android-Handys), nehmen Sie Weg B.
Haben Sie **zwei Geräte** im selben Netz, heißt das zweite von selbst
**`http://notdienst-2.local`** (ein drittes `notdienst-3.local`) und behält diesen Namen.
Welches Gerät welchen Namen hat, steht auf der Einstellungsseite unter „Zustand“ → „Adresse“.

**Weg B: über das Einrichtungs-WLAN (klappt immer)**
1. Gerät **ausstecken, wieder einstecken**
2. etwa 1 Minute warten; für die nächsten **5 Minuten** ist das WLAN `Notdienst-…` da
3. Handy damit verbinden (**Ihr Passwort** aus Schritt 6)
4. die Seite öffnet sich, oder `http://10.42.0.1` eingeben

Solange Ihr Handy verbunden ist, bleibt das Einrichtungs-WLAN an.

**Häufige Änderungen:**
- **Neue Öffnungszeiten:** Abschnitt 2 ändern → Speichern
- **Logo austauschen:** Abschnitt 3 → „Anderes Logo auswählen …“
- **WLAN-Passwort des Routers geändert:** Das Gerät merkt, dass es nicht mehr hineinkommt,
  und schaltet nach 2 Minuten das Einrichtungs-WLAN ein. Weg B → Abschnitt 5 → neues
  Passwort → Verbinden.
- **Neuer Router:** genauso wie oben.
- **Passwort des Geräts ändern:** Abschnitt 4 → neues Passwort zweimal → Speichern.
- **E-Mail-Benachrichtigung ändern oder ausschalten:** Abschnitt 6 → neue Daten → „Speichern und
  Test-Mail senden“, oder „E-Mails ausschalten“.

---

## 7. Zurücksetzen (Passwort vergessen)

Haben Sie das Passwort des Geräts vergessen, können Sie es zurücksetzen. Dabei werden **das
Passwort und das WLAN gelöscht**. Name, Adresse und Öffnungszeiten der Apotheke bleiben
erhalten.

Sie brauchen einen **PC oder Laptop mit Kartenleser** (oder einen USB-Kartenleser für wenige
Euro) für **microSD-Karten**.

1. Gerät **ausstecken**.
2. Die kleine **Speicherkarte** herausziehen. Sie steckt an der Unterseite, an der schmalen
   Seite gegenüber den USB-Buchsen.
3. Karte in den PC stecken. Es erscheint ein Laufwerk namens **„bootfs“**.
   *(Fragt Windows, ob es ein anderes Laufwerk „formatieren“ soll: **Nein / Abbrechen!**)*
   **Kein „bootfs“ zu sehen?** Siehe unten.
4. Im Laufwerk „bootfs“: Rechtsklick → **Neu → Textdokument**, Name:
   **`notdienst-reset.txt`**
5. Karte am PC **auswerfen** (Rechtsklick auf das Laufwerk → „Auswerfen“) und herausnehmen.
6. Karte wieder ins Gerät stecken, Gerät einstecken.
7. Nach etwa 1 Minute zeigt der Fernseher wieder den **Einrichtungsbildschirm** mit einem neuen
   Passwort. Weiter wie in Kapitel 3. Die Apothekendaten sind schon ausgefüllt.

### „bootfs“ erscheint nicht unter „Dieser PC“
Dann hat Windows dem Laufwerk keinen Buchstaben gegeben. Die Karte ist in Ordnung.

1. Rechtsklick auf das **Startmenü** → **Datenträgerverwaltung**.
2. Rechtsklick auf **bootfs** → **„Laufwerkbuchstaben und -pfade ändern …“**.
3. **„Hinzufügen …“** → einen freien Buchstaben weit hinten wählen, z. B. **R:** → **OK**.
   *(Steht dort schon ein Buchstabe, benutzt ihn vermutlich auch ein Netzlaufwerk: dann
   **„Ändern …“** und einen anderen nehmen.)*
4. „bootfs“ erscheint jetzt im Explorer. Weiter mit Punkt 4 oben.

> **Bitte nichts formatieren und kein Volume löschen.** Die zweite, große Partition der Karte
> kann Windows nicht lesen. Das ist normal.

---

## 8. Häufige Fragen

**Kostet das laufend etwas?**
Nein. Das Gerät nutzt keine kostenpflichtigen Dienste.

**Werden Daten über unsere Kunden oder die Apotheke gesammelt?**
Nein. Das Gerät lädt nur die öffentliche Notdienstliste und Updates herunter. Es verschickt
keine Daten.

**Woher kommen die Notdienste?**
Von apothekennotdienste-saarland.de, der offiziellen Notdienstplanung im Saarland. Kurzfristige
Tauschungen erscheinen spätestens am nächsten Morgen.

**Warum „Luftlinie“?**
Das Gerät berechnet die Entfernung selbst, ohne Online-Routenplaner. Die Fahrstrecke ist
meist 20–40 % länger.

**Eine neue Apotheke hat eröffnet. Muss ich etwas tun?**
Nein. Sie erscheint automatisch, sobald sie in der Notdienstliste steht. Ist ihr genauer
Standort noch nicht bekannt, steht „ca.“ vor der Entfernung. Mit den monatlichen
Kartenupdates wird der Standort genauer.

**Kann ich das Gerät woanders hinstellen / umziehen?**
Ja. Ausstecken, umstellen, einstecken. Bei neuer Adresse: Kapitel 6 → Abschnitt 1 ändern.

**Der Fernseher ist kaputt. Kann ich einen anderen nehmen?**
Ja, jeder Fernseher mit HDMI geht. Am Gerät muss nichts eingestellt werden.

**Darf das Gerät warm werden?**
Ja, handwarm ist normal. Bitte nicht in direkte Sonne hinter die Scheibe legen und nicht
abdecken.

---

## 9. Kurzfassung zum Aufhängen

```
NOTDIENST-NAVIGATOR – KURZHILFE
─────────────────────────────────────────────
Problem?              → Gerät aus- und einstecken, 2 min warten
Einstellungen ändern  → Gerät aus-/einstecken, Handy mit WLAN
                        „Notdienst-____“ verbinden (5 Minuten Zeit)
                        Passwort: ____________________
Adresse im Notfall    → http://10.42.0.1
Im Apotheken-WLAN     → http://notdienst.local
Passwort vergessen    → Anleitung Kapitel 7 (Datei auf Speicherkarte)
Roter Balken unten    → Internet/Router prüfen
Version (unten rechts) → läuft gut mit: ____________  (Datum: ________)
```

---

<a id="sd-karte-selbst-beschreiben"></a>
## 10. SD-Karte selbst beschreiben

Normalerweise steckt die fertige Speicherkarte schon im Gerät. Diesen Abschnitt brauchen Sie
nur, wenn Sie eine **neue Karte** machen wollen, z. B. weil die alte kaputt ist oder Sie ein
zweites Gerät aufbauen. Dafür brauchen Sie einen PC oder Mac mit Kartenleser und eine
**microSD-Karte mit mindestens 8 GB** (empfohlen: 16 oder 32 GB, Markenware).

> **Achtung:** Alles, was auf der Karte ist, wird dabei gelöscht.

> [!TIP]
> **Am einfachsten unter Windows:**
> [Notdienst-Navigator-SD-Karte.exe](https://github.com/apoaid/notdienst-navigator/releases/download/sd-karte/Notdienst-Navigator-SD-Karte.exe)
> herunterladen und doppelklicken. Das Programm lädt alles selbst und führt Sie durch die
> Schritte: Karte wählen, bestätigen, fertig. Windows warnt beim ersten Start („Der Computer
> wurde durch Windows geschützt“): auf **„Weitere Informationen“** und dann **„Trotzdem
> ausführen“** klicken. Mehr dazu im
> [README](https://github.com/apoaid/notdienst-navigator#sd-karte-mit-einem-klick-windows).
> Die folgenden Schritte brauchen Sie dann nicht.

Mit dem Raspberry Pi Imager (Windows, Mac und Linux):

### Schritt 1: Image herunterladen

Diese Datei herunterladen (etwa 830 MB):

**https://github.com/apoaid/notdienst-navigator/releases/download/sd-image/notdienst-navigator.img.xz**

Die Datei **nicht entpacken**. Der Imager liest sie so, wie sie ist.

### Schritt 2: Raspberry Pi Imager installieren

Das kostenlose Programm gibt es unter **https://www.raspberrypi.com/software/** für Windows,
macOS und Linux. Herunterladen, installieren und starten.

Je nach Sprache Ihres Computers sind die Knöpfe deutsch oder englisch beschriftet. Die Bilder
unten zeigen die englische Fassung; der Aufbau ist derselbe.

### Schritt 3: Gerät wählen

**Raspberry Pi 3** anklicken (gilt auch für den 3B+), dann **Weiter** („Next“).

![Imager: Raspberry Pi 3 wählen](doku/bilder/imager/device-tab.png)

### Schritt 4: Das heruntergeladene Image wählen

In der Liste der Betriebssysteme **ganz nach unten** blättern und **„Eigenes Image“** („Use
custom“) anklicken. Im Dateifenster die Datei `notdienst-navigator.img.xz` aus Schritt 1
auswählen (meist im Ordner „Downloads“). Dann **Weiter**.

![Imager: ganz unten „Use custom“ wählen](doku/bilder/imager/os-tab.png)

### Schritt 5: Speicherkarte wählen

Die Karte in den Kartenleser stecken. Im Imager **Ihre Karte** anklicken und **Weiter**.

Prüfen Sie die **Größe**: Eine 32-GB-Karte erscheint z. B. als „29,7 GB“. Stimmt sie nicht oder
erscheinen mehrere Laufwerke, lieber andere USB-Sticks und Karten abziehen. Den Haken bei
„Systemlaufwerke ausblenden“ („Exclude system drives“) **drin lassen**.

![Imager: die SD-Karte wählen](doku/bilder/imager/storage-tab.png)

### Schritt 6: Anpassungen überspringen

Fragt der Imager nach **Anpassungen** („Customisation“: Hostname, Benutzer, WLAN, SSH …),
wählen Sie **„Überspringen“** („Skip customisation“) bzw. **„Nein“**. Der Notdienst-Navigator
richtet sich selbst ein; WLAN und alles andere tragen Sie später am Handy ein
(Kapitel 3). Bei einem eigenen Image lässt der Imager diesen Schritt meist ganz weg.

### Schritt 7: Schreiben

Der Imager zeigt eine Zusammenfassung. Bei Ihnen steht dort „Raspberry Pi 3“,
„notdienst-navigator.img.xz“ und Ihre Karte, und **keine** Anpassungen (das Bild unten ist
ein Beispiel mit Anpassungen). Auf **Schreiben** („Write“) klicken.

![Imager: Zusammenfassung, dann Schreiben](doku/bilder/imager/write.png)

Die Warnung, dass alles auf der Karte gelöscht wird, mit **„Ich verstehe, löschen und
schreiben“** („I understand, erase and write“) bestätigen. Eventuell fragt der Computer nach
Ihrem Passwort, weil der Imager auf die Karte schreiben darf.

![Imager: Löschen bestätigen](doku/bilder/imager/are-you-sure.png)

Jetzt schreibt der Imager die Karte und **prüft** sie danach. Das dauert zusammen etwa
**5 bis 15 Minuten**. Die Prüfung bitte nicht abbrechen. Wenn „Fertig“ („Done“/„Finish“)
erscheint, die Karte herausnehmen.

> Windows meldet danach eventuell „Laufwerk muss formatiert werden“. Das ist normal:
> **Abbrechen** klicken, **nicht formatieren**.

### Schritt 8: Karte einsetzen und starten

1. Gerät vom Strom trennen.
2. Neue Karte in den Kartenschlitz unten am Raspberry Pi schieben (Kontakte zeigen zur Platine).
3. Fernseher anschließen und einschalten, dann das Netzteil einstecken (wie in Kapitel 2).

Beim **ersten Start** vergrößert sich das System auf die ganze Karte und startet dabei
eventuell einmal von selbst neu. Rechnen Sie mit **2 bis 3 Minuten**, in denen der Bildschirm
auch kurz schwarz sein kann. Danach erscheint der Einrichtungsbildschirm:

![So sieht der Fernseher aus, wenn alles geklappt hat](doku/bilder/einrichtung-tv.png)

Weiter geht es mit **Kapitel 3, Ersteinrichtung mit dem Smartphone**.

<sub>Bildschirmfotos des Raspberry Pi Imager: © Raspberry Pi Ltd, aus der
[offiziellen Dokumentation](https://github.com/raspberrypi/documentation), Lizenz
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), mit Markierungen ergänzt
(siehe [doku/bilder/imager/LIZENZ.md](doku/bilder/imager/LIZENZ.md)).</sub>
