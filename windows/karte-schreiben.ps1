# Notdienst-Navigator - SD-Karte bespielen (Windows, fuer Laien)
#
# Wird von Notdienst-Navigator-SD-Karte.exe gestartet. Laedt das fertige Karten-Image von GitHub
# (nur beim ersten Mal, danach aus dem Zwischenspeicher), prueft die Pruefsumme, schreibt es auf
# die gewaehlte microSD-Karte und liest zur Kontrolle alles wieder zurueck.
# Alles Weitere (Apotheke, WLAN) richtet die Apotheke danach am Handy ein; der Pi holt sich nach
# der WLAN-Einrichtung von selbst die neueste Programmversion.
#
# Reines ASCII mit CRLF (Windows PowerShell 5.1 liest UTF-8 ohne BOM falsch).

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Repo     = if ($env:NOTDIENST_REPO) { $env:NOTDIENST_REPO } else { "apoaid/notdienst-navigator" }
$ImageUrl = "https://github.com/$Repo/releases/download/sd-image/notdienst-navigator.img.zip"
$ShaUrl   = "$ImageUrl.sha256"
$Anleitung = "https://github.com/$Repo/blob/main/ANLEITUNG.md#3-ersteinrichtung-mit-dem-smartphone"
$Ablage   = Join-Path $env:ProgramData "NotdienstNavigator\sd-karte"
$Titel    = "Notdienst-Navigator - SD-Karte bespielen"

# ---------------------------------------------------------------- Administratorrechte
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
         ).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) {
    Start-Process powershell -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$PSCommandPath`""
    return
}

Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()

# ---------------------------------------------------------------- Helfer in C#: Laden, Pruefsumme, Karte schreiben
# (laufen in einem eigenen Faden, damit das Fenster nicht einfriert; das Fenster fragt den Stand ab)
Add-Type -ReferencedAssemblies System.IO.Compression, System.IO.Compression.FileSystem -TypeDefinition @"
using System;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Threading;
using System.Security.Cryptography;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

public static class NdSd {
    public static volatile string Fehler = null;
    public static volatile bool Fertig = false;
    public static volatile string Phase = "";
    public static long Erledigt = 0, Gesamt = 0;
    public static string Ergebnis = null;

    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern SafeFileHandle CreateFile(string name, uint access, uint share, IntPtr sec, uint disp, uint flags, IntPtr tmpl);

    static void Lauf(ThreadStart arbeit) {
        Fehler = null; Fertig = false; Erledigt = 0; Gesamt = 0; Ergebnis = null; Phase = "";
        Thread t = new Thread(() => {
            try { arbeit(); } catch (Exception e) { Fehler = e.Message; } finally { Fertig = true; }
        });
        t.IsBackground = true;
        t.Start();
    }

    public static void Laden(string url, string ziel) {
        Lauf(() => {
            ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
            HttpWebRequest req = (HttpWebRequest)WebRequest.Create(url);
            req.UserAgent = "Notdienst-Navigator-SD-Karte";
            req.Timeout = 60000; req.ReadWriteTimeout = 120000;
            using (HttpWebResponse resp = (HttpWebResponse)req.GetResponse()) {
                Gesamt = resp.ContentLength;
                using (Stream s = resp.GetResponseStream())
                using (FileStream f = File.Create(ziel + ".teil")) {
                    byte[] buf = new byte[1 << 20]; int n;
                    while ((n = s.Read(buf, 0, buf.Length)) > 0) { f.Write(buf, 0, n); Interlocked.Add(ref Erledigt, n); }
                }
            }
            if (File.Exists(ziel)) File.Delete(ziel);
            File.Move(ziel + ".teil", ziel);
        });
    }

    public static void Pruefsumme(string datei) {
        Lauf(() => {
            Gesamt = new FileInfo(datei).Length;
            using (SHA256 sha = SHA256.Create())
            using (FileStream f = File.OpenRead(datei)) {
                byte[] buf = new byte[1 << 20]; int n;
                while ((n = f.Read(buf, 0, buf.Length)) > 0) { sha.TransformBlock(buf, 0, n, null, 0); Interlocked.Add(ref Erledigt, n); }
                sha.TransformFinalBlock(buf, 0, 0);
                Ergebnis = BitConverter.ToString(sha.Hash).Replace("-", "").ToLowerInvariant();
            }
        });
    }

    static int Voll(Stream s, byte[] buf, int len) {
        int n = 0, r;
        while (n < len && (r = s.Read(buf, n, len - n)) > 0) n += r;
        return n;
    }

    // Image aus dem Zip direkt auf die Karte schreiben. Die ersten 1 MB (Partitionstabelle) kommen
    // zuletzt, damit Windows nicht schon waehrend des Schreibens Laufwerke einbindet. Danach wird
    // alles zurueckgelesen und verglichen.
    public static void Schreiben(string zip, int disk, long kartenGroesse) {
        Lauf(() => {
            const int B = 4 << 20, KOPF = 1 << 20;
            using (ZipArchive z = ZipFile.OpenRead(zip)) {
                ZipArchiveEntry e = null;
                foreach (ZipArchiveEntry x in z.Entries) if (x.FullName.EndsWith(".img", StringComparison.OrdinalIgnoreCase)) { e = x; break; }
                if (e == null) throw new Exception("Im Download steckt kein Karten-Image (.img).");
                long laenge = e.Length, gepolstert = (laenge + 4095) / 4096 * 4096;
                if (gepolstert > kartenGroesse) throw new Exception(String.Format("Die SD-Karte ist zu klein: gebraucht werden mindestens {0:0.0} GB.", laenge / 1e9));
                Gesamt = laenge * 2;
                SafeFileHandle h = CreateFile(@"\\.\PhysicalDrive" + disk, 0xC0000000, 3, IntPtr.Zero, 3, 0x80000000, IntPtr.Zero);
                if (h.IsInvalid) throw new Exception("Die SD-Karte laesst sich nicht oeffnen (Windows-Fehler " + Marshal.GetLastWin32Error() + "). Ist sie schreibgeschuetzt (Schiebeschalter an der Seite)?");
                using (FileStream d = new FileStream(h, FileAccess.ReadWrite, 1)) {
                    Phase = "schreiben";
                    byte[] kopf = new byte[KOPF], buf = new byte[B];
                    using (SHA256 soll = SHA256.Create()) {
                        using (Stream s = e.Open()) {
                            int k = Voll(s, kopf, KOPF);
                            soll.TransformBlock(kopf, 0, KOPF, null, 0);
                            Interlocked.Add(ref Erledigt, k);
                            d.Seek(KOPF, SeekOrigin.Begin);
                            while (true) {
                                int n = Voll(s, buf, B);
                                if (n == 0) break;
                                int m = n;
                                if (m % 4096 != 0) { int pad = 4096 - m % 4096; Array.Clear(buf, m, pad); m += pad; }
                                d.Write(buf, 0, m);
                                soll.TransformBlock(buf, 0, m, null, 0);
                                Interlocked.Add(ref Erledigt, n);
                                if (n < B) break;
                            }
                            d.Flush();
                            d.Seek(0, SeekOrigin.Begin);
                            d.Write(kopf, 0, KOPF);
                            d.Flush();
                        }
                        soll.TransformFinalBlock(buf, 0, 0);
                        Phase = "pruefen";
                        d.Seek(0, SeekOrigin.Begin);
                        using (SHA256 ist = SHA256.Create()) {
                            long rest = Math.Max(gepolstert, KOPF);
                            while (rest > 0) {
                                int n = (int)Math.Min(B, rest);
                                int r = Voll(d, buf, n);
                                if (r < n) throw new Exception("Die SD-Karte liefert beim Zuruecklesen zu wenig Daten.");
                                ist.TransformBlock(buf, 0, r, null, 0);
                                rest -= r;
                                Interlocked.Add(ref Erledigt, Math.Min(r, laenge));
                            }
                            ist.TransformFinalBlock(buf, 0, 0);
                            if (Convert.ToBase64String(ist.Hash) != Convert.ToBase64String(soll.Hash))
                                throw new Exception("Beim Pruefen stimmen die Daten auf der SD-Karte nicht. Die Karte ist vermutlich defekt - bitte eine andere nehmen.");
                        }
                    }
                }
            }
        });
    }
}
"@

# ---------------------------------------------------------------- Fenster und Bausteine
$schrift      = New-Object Drawing.Font("Segoe UI", 11)
$schriftFett  = New-Object Drawing.Font("Segoe UI", 11, [Drawing.FontStyle]::Bold)
$schriftTitel = New-Object Drawing.Font("Segoe UI", 17, [Drawing.FontStyle]::Bold)
$rot   = [Drawing.Color]::FromArgb(200, 16, 46)
$q1 = [char]0x201E; $q2 = [char]0x201C   # deutsche Anfuehrungszeichen

$form = New-Object Windows.Forms.Form
$form.Text = $Titel
$form.ClientSize = New-Object Drawing.Size(820, 640)
$form.StartPosition = "CenterScreen"
$form.FormBorderStyle = "FixedDialog"
$form.MaximizeBox = $false
$form.Font = $schrift
$form.BackColor = [Drawing.Color]::White
try { $form.Icon = [Drawing.Icon]::ExtractAssociatedIcon([Diagnostics.Process]::GetCurrentProcess().MainModule.FileName) } catch {}

$kopf = New-Object Windows.Forms.Panel
$kopf.Dock = "Top"; $kopf.Height = 92; $kopf.BackColor = $rot
$kopfTitel = New-Object Windows.Forms.Label
$kopfTitel.ForeColor = [Drawing.Color]::White; $kopfTitel.Font = $schriftTitel
$kopfTitel.Location = New-Object Drawing.Point(28, 14); $kopfTitel.AutoSize = $true
$kopfSchritt = New-Object Windows.Forms.Label
$kopfSchritt.ForeColor = [Drawing.Color]::FromArgb(255, 220, 225)
$kopfSchritt.Location = New-Object Drawing.Point(30, 56); $kopfSchritt.AutoSize = $true
$kopf.Controls.AddRange(@($kopfTitel, $kopfSchritt))

$fuss = New-Object Windows.Forms.Panel
$fuss.Dock = "Bottom"; $fuss.Height = 70; $fuss.BackColor = [Drawing.Color]::FromArgb(242, 239, 234)
function Knopf($text, $x, $breite = 170) {
    $b = New-Object Windows.Forms.Button
    $b.Text = $text; $b.Size = New-Object Drawing.Size($breite, 40); $b.Location = New-Object Drawing.Point($x, 15)
    $b.FlatStyle = "System"
    $fuss.Controls.Add($b); return $b
}
$knopfAbbruch = Knopf "Abbrechen" 24 140
$knopfZurueck = Knopf "< Zurueck" 438 170
$knopfWeiter  = Knopf "Weiter >" 622 175
$knopfWeiter.Font = $schriftFett
$form.AcceptButton = $knopfWeiter

$inhalt = New-Object Windows.Forms.Panel
$inhalt.Location = New-Object Drawing.Point(0, 92); $inhalt.Size = New-Object Drawing.Size(820, 478); $inhalt.AutoScroll = $true
$form.Controls.AddRange(@($inhalt, $kopf, $fuss))

$script:y = 0
function Leeren($titel, $schritt) {
    foreach ($c in @($inhalt.Controls)) { $c.Dispose() }
    $inhalt.Controls.Clear()
    $inhalt.AutoScrollPosition = New-Object Drawing.Point(0, 0)
    $kopfTitel.Text = $titel; $kopfSchritt.Text = $schritt
    $script:letzte = $null
    $script:y = 22
    $knopfZurueck.Visible = $true; $knopfZurueck.Enabled = $true
    $knopfWeiter.Visible = $true; $knopfWeiter.Enabled = $true; $knopfWeiter.Text = "Weiter >"
    $knopfAbbruch.Text = "Abbrechen"; $knopfAbbruch.Enabled = $true
}
function Text($text, [switch]$Fett, $farbe = $null, $abstand = 12, $x = 30) {
    $l = New-Object Windows.Forms.Label
    $l.Text = $text; $l.AutoSize = $true; $l.MaximumSize = New-Object Drawing.Size((780 - $x), 0)
    $l.Location = New-Object Drawing.Point($x, $script:y)
    if ($Fett) { $l.Font = $schriftFett }
    if ($farbe) { $l.ForeColor = $farbe }
    $inhalt.Controls.Add($l)
    $script:y += $l.PreferredHeight + $abstand
    return $l
}
function Kasten($text, $farbe) {
    $l = New-Object Windows.Forms.Label
    $l.Text = $text; $l.AutoSize = $false; $l.Padding = New-Object Windows.Forms.Padding(10)
    $l.BackColor = $farbe; $l.Location = New-Object Drawing.Point(30, $script:y)
    $l.Width = 750
    $g = [Windows.Forms.TextRenderer]::MeasureText($text, $schrift, (New-Object Drawing.Size(728, 0)), [Windows.Forms.TextFormatFlags]::WordBreak)
    $l.Height = $g.Height + 22
    $inhalt.Controls.Add($l); $script:y += $l.Height + 12
    return $l
}
$gelb = [Drawing.Color]::FromArgb(255, 246, 214)
$hellrot = [Drawing.Color]::FromArgb(255, 232, 235)
$gruen = [Drawing.Color]::FromArgb(222, 245, 226)
function Balken {
    $p = New-Object Windows.Forms.ProgressBar
    $p.Location = New-Object Drawing.Point(30, $script:y); $p.Size = New-Object Drawing.Size(750, 28)
    $p.Maximum = 1000
    $inhalt.Controls.Add($p); $script:y += 40
    return $p
}
function GB($bytes) { "{0:0.0} GB" -f ($bytes / 1e9) }

# Seiten-Verlauf fuer "Zurueck"
$script:verlauf = New-Object Collections.ArrayList
$script:aktuell = $null
$script:weiter = $null
function Zeige($seite, [switch]$OhneVerlauf) {
    if ($script:aktuell -and -not $OhneVerlauf) { [void]$script:verlauf.Add($script:aktuell) }
    $script:aktuell = $seite
    & $seite
    $knopfZurueck.Enabled = $knopfZurueck.Enabled -and $script:verlauf.Count -gt 0
}
$knopfZurueck.Add_Click({
    if ($script:verlauf.Count) {
        $s = $script:verlauf[$script:verlauf.Count - 1]; $script:verlauf.RemoveAt($script:verlauf.Count - 1)
        $script:aktuell = $s; & $s
        $knopfZurueck.Enabled = $knopfZurueck.Enabled -and $script:verlauf.Count -gt 0
    }
})
$knopfWeiter.Add_Click({ if ($script:weiter) { & $script:weiter } })
$knopfAbbruch.Add_Click({ $form.Close() })
$form.Add_FormClosing({
    param($s, $e)
    if ($script:beschaeftigt) {
        $a = [Windows.Forms.MessageBox]::Show("Die SD-Karte wird gerade bespielt. Wirklich abbrechen?" +
            "`n`nEine halb beschriebene Karte kann spaeter einfach noch einmal bespielt werden.",
            $Titel, "YesNo", "Warning", "Button2")
        if ($a -ne "Yes") { $e.Cancel = $true }
    }
})
$script:beschaeftigt = $false
$uhr = New-Object Windows.Forms.Timer
$uhr.Interval = 400
$script:tick = $null
$uhr.Add_Tick({ if ($script:tick) { & $script:tick } })
$uhr.Start()

# ================================================================ Seite: Willkommen
$seiteStart = {
    Leeren "Notdienst-Navigator" "SD-Karte fuer den Raspberry Pi im Schaufenster bespielen"
    $knopfZurueck.Visible = $false
    Text ("Dieses Programm laedt das fertige System fuer den Notdienst-Navigator aus dem Internet " +
          "und schreibt es auf eine microSD-Karte. Folgen Sie einfach den Schritten.") | Out-Null
    Text "Sie brauchen:" -Fett -abstand 2 | Out-Null
    Text ("  -  eine microSD-Karte mit mindestens 8 GB (empfohlen: 16 oder 32 GB, Markenware)`n" +
          "  -  einen Kartenleser (im Laptop eingebaut oder als USB-Stecker)`n" +
          "  -  Internet: beim ersten Mal werden etwa 1 GB geladen, weitere Karten gehen schneller") | Out-Null
    Text "So geht es danach weiter:" -Fett -abstand 2 | Out-Null
    Text ("Karte in den Raspberry Pi stecken, Fernseher anschliessen, Strom einstecken. Der Fernseher zeigt " +
          "einen QR-Code: Damit richten Sie am Handy Ihre Apotheke und das WLAN ein. Sobald der Pi im Internet ist, " +
          "holt er sich von selbst die neueste Version.") | Out-Null
    Kasten ("Alles, was auf der Karte gespeichert ist, wird geloescht. Im naechsten Schritt waehlen Sie die Karte aus - " +
            "nichts passiert, bevor Sie es ausdruecklich bestaetigt haben.") $gelb | Out-Null
    $script:weiter = { Zeige $seiteKarte }
}

# ================================================================ Seite: SD-Karte waehlen
function Karten {
    $liste = @()
    foreach ($d in (Get-Disk -ErrorAction SilentlyContinue | Where-Object {
            $_.BusType -in @("USB", "SD", "MMC") -and -not $_.IsBoot -and -not $_.IsSystem -and $_.Size -gt 3GB -and $_.Size -le 300GB })) {
        $buchst = @(Get-Partition -DiskNumber $d.Number -ErrorAction SilentlyContinue | Where-Object { $_.DriveLetter } |
                    ForEach-Object { "$($_.DriveLetter):" }) -join " "
        $name = if ($d.FriendlyName) { $d.FriendlyName } else { "Wechseldatentraeger" }
        $liste += [pscustomobject]@{ Nummer = $d.Number; Groesse = $d.Size
            Text = ("{0}   {1}   ({2})" -f $(if ($buchst) { $buchst } else { "ohne Laufwerksbuchstaben" }), $name, (GB $d.Size)) }
    }
    return $liste
}
$seiteKarte = {
    Leeren "Schritt 1: SD-Karte waehlen" "Die Karte, auf die der Notdienst-Navigator kommt"
    Text "1.  Stecken Sie die microSD-Karte in den Kartenleser (bei Bedarf mit dem Adapter)." | Out-Null
    Text "2.  Waehlen Sie die Karte hier aus. Die Liste aktualisiert sich von selbst." | Out-Null
    $script:kartenListe = New-Object Windows.Forms.ListBox
    $script:kartenListe.Location = New-Object Drawing.Point(50, $script:y); $script:kartenListe.Size = New-Object Drawing.Size(710, 110)
    $script:kartenListe.DisplayMember = "Text"
    $inhalt.Controls.Add($script:kartenListe); $script:y += 120
    $script:kartenLeer = Text "Noch keine SD-Karte gefunden. Bitte einstecken ..." -farbe ([Drawing.Color]::Gray) -x 50
    Kasten ("ACHTUNG: Alles, was auf der gewaehlten Karte gespeichert ist (Fotos usw.), wird geloescht. " +
            "Andere USB-Sticks und Festplatten am besten vorher abziehen, damit nichts verwechselt wird. " +
            "Pruefen Sie die Groesse: Eine 32-GB-Karte erscheint z. B. als 31,9 GB.") $hellrot | Out-Null
    $script:kartenOk = New-Object Windows.Forms.CheckBox
    $script:kartenOk.Text = "Ja, die gewaehlte Karte darf komplett geloescht und neu bespielt werden."
    $script:kartenOk.Location = New-Object Drawing.Point(34, $script:y); $script:kartenOk.AutoSize = $true
    $inhalt.Controls.Add($script:kartenOk)
    $pruefen = { $knopfWeiter.Enabled = ($script:kartenListe.SelectedItem -ne $null) -and $script:kartenOk.Checked }
    $script:kartenListe.Add_SelectedIndexChanged($pruefen); $script:kartenOk.Add_CheckedChanged($pruefen)
    $knopfWeiter.Enabled = $false
    $knopfWeiter.Text = "Bespielen >"
    if (-not $script:verlauf.Count) { $knopfZurueck.Enabled = $false }
    $script:kartenZuletzt = ""
    $script:kartenZeit = [datetime]::MinValue
    $script:tick = {
        if (((Get-Date) - $script:kartenZeit).TotalSeconds -lt 2) { return }
        $script:kartenZeit = Get-Date
        $k = @(Karten)
        $schluessel = ($k | ForEach-Object { $_.Text }) -join "|"
        if ($schluessel -eq $script:kartenZuletzt) { return }
        $script:kartenZuletzt = $schluessel
        $alt = if ($script:kartenListe.SelectedItem) { $script:kartenListe.SelectedItem.Nummer } else { $null }
        $script:kartenListe.Items.Clear()
        foreach ($x in $k) { [void]$script:kartenListe.Items.Add($x) }
        $script:kartenLeer.Visible = ($k.Count -eq 0)
        for ($i = 0; $i -lt $k.Count; $i++) { if ($k[$i].Nummer -eq $alt) { $script:kartenListe.SelectedIndex = $i } }
        if ($k.Count -eq 1 -and $script:kartenListe.SelectedIndex -lt 0) { $script:kartenListe.SelectedIndex = 0 }
        $knopfWeiter.Enabled = ($script:kartenListe.SelectedItem -ne $null) -and $script:kartenOk.Checked
    }
    $script:weiter = {
        $k = $script:kartenListe.SelectedItem
        if (-not $k) { return }
        if ([Windows.Forms.MessageBox]::Show("Letzte Sicherheitsfrage:`n`nDie Karte`n`n      $($k.Text)`n`nwird jetzt komplett geloescht und neu bespielt. Fortfahren?",
                $Titel, "YesNo", "Warning", "Button2") -ne "Yes") { return }
        $script:karte = $k
        $script:tick = $null
        Zeige $seiteSchreiben
    }
}

# ================================================================ Seite: Karte schreiben
$seiteSchreiben = {
    Leeren "Schritt 2: SD-Karte wird bespielt" "Bitte die Karte nicht herausziehen"
    $knopfZurueck.Enabled = $false; $knopfWeiter.Enabled = $false
    $script:sStatus = Text "Vorbereiten ..." -Fett
    $script:sBalken = Balken
    $script:sDetail = Text " " -farbe ([Drawing.Color]::DimGray)
    Kasten ("Falls Windows gleich fragt, ob ein Datentraeger formatiert werden soll: bitte auf " + $q1 + "Abbrechen" + $q2 +
            " klicken! Ein Teil der Karte ist fuer Windows unlesbar - das ist richtig so.") $gelb | Out-Null
    $script:beschaeftigt = $true
    New-Item -ItemType Directory -Force -Path $Ablage | Out-Null
    $script:zip = Join-Path $Ablage "notdienst-navigator.img.zip"
    $script:geprueftDatei = Join-Path $Ablage "geprueft.sha256"
    $script:phase = "start"
    $script:fehlerZeigen = {
        param($t)
        $script:tick = $null; $script:beschaeftigt = $false
        $script:sStatus.Text = "Das hat leider nicht geklappt."; $script:sStatus.ForeColor = $rot
        $script:sDetail.Text = $t; $script:sDetail.ForeColor = $rot
        $knopfWeiter.Text = "Nochmal versuchen"; $knopfWeiter.Enabled = $true
        $knopfZurueck.Enabled = $true
        $script:weiter = { Zeige $seiteSchreiben -OhneVerlauf }
    }
    $script:tick = {
        try {
            switch ($script:phase) {
                "start" {
                    $script:sStatus.Text = "Pruefen, ob die neueste Fassung schon auf diesem PC liegt ..."
                    $form.Refresh()
                    try { $wc = New-Object Net.WebClient; $script:sha = ($wc.DownloadString($ShaUrl) -split "\s+")[0].Trim().ToLower() }
                    catch {
                        $ex = $_.Exception; while ($ex.InnerException -and -not $ex.Response) { $ex = $ex.InnerException }
                        if ($ex.Response -and [int]$ex.Response.StatusCode -eq 404) { throw "Das Karten-Image ist auf GitHub gerade nicht verfuegbar. Bitte spaeter noch einmal versuchen." }
                        if ((Test-Path $script:zip) -and (Test-Path $script:geprueftDatei)) { $script:sha = (Get-Content $script:geprueftDatei -Raw).Trim() }
                        else { throw "Keine Verbindung zum Internet (GitHub). $($_.Exception.Message)" }
                    }
                    $vorhanden = (Test-Path $script:zip) -and (Test-Path $script:geprueftDatei) -and ((Get-Content $script:geprueftDatei -Raw).Trim() -eq $script:sha)
                    if ($vorhanden) { $script:phase = "vorbereiten" }
                    else {
                        Remove-Item $script:geprueftDatei -ErrorAction SilentlyContinue
                        [NdSd]::Laden($ImageUrl, $script:zip); $script:phase = "laden"
                    }
                }
                "laden" {
                    $g = [NdSd]::Gesamt; $e = [NdSd]::Erledigt
                    $script:sStatus.Text = "Karten-Image wird aus dem Internet geladen (nur beim ersten Mal) ..."
                    if ($g -gt 0) { $script:sBalken.Value = [Math]::Min(1000, [int](1000 * $e / $g)); $script:sDetail.Text = "{0} von {1}" -f (GB $e), (GB $g) }
                    if ([NdSd]::Fertig) {
                        if ([NdSd]::Fehler) { throw "Download fehlgeschlagen: $([NdSd]::Fehler)" }
                        [NdSd]::Pruefsumme($script:zip); $script:phase = "pruefsumme"
                    }
                }
                "pruefsumme" {
                    $script:sStatus.Text = "Download wird geprueft ..."
                    $g = [NdSd]::Gesamt; if ($g -gt 0) { $script:sBalken.Value = [Math]::Min(1000, [int](1000 * [NdSd]::Erledigt / $g)) }
                    $script:sDetail.Text = " "
                    if ([NdSd]::Fertig) {
                        if ([NdSd]::Fehler) { throw [NdSd]::Fehler }
                        if ([NdSd]::Ergebnis -ne $script:sha) {
                            Remove-Item $script:zip -ErrorAction SilentlyContinue
                            throw "Der Download ist beschaedigt (Pruefsumme stimmt nicht). Bitte noch einmal versuchen."
                        }
                        Set-Content $script:geprueftDatei $script:sha -Encoding ASCII
                        $script:phase = "vorbereiten"
                    }
                }
                "vorbereiten" {
                    $script:sStatus.Text = "SD-Karte wird vorbereitet ..."; $script:sBalken.Value = 0; $script:sDetail.Text = " "
                    $form.Refresh()
                    $n = $script:karte.Nummer
                    $d = Get-Disk -Number $n -ErrorAction SilentlyContinue
                    if (-not $d -or $d.Size -ne $script:karte.Groesse) { throw "Die SD-Karte ist nicht mehr da (herausgezogen?). Bitte wieder einstecken und neu auswaehlen." }
                    if ($d.IsBoot -or $d.IsSystem) { throw "Dieser Datentraeger ist ein Systemlaufwerk und wird nicht beschrieben." }
                    if ($d.IsReadOnly) { try { Set-Disk -Number $n -IsReadOnly $false } catch { throw "Die SD-Karte ist schreibgeschuetzt. Bitte den kleinen Schiebeschalter am Adapter nach oben schieben." } }
                    if ($d.IsOffline) { Set-Disk -Number $n -IsOffline $false }
                    try { Clear-Disk -Number $n -RemoveData -RemoveOEM -Confirm:$false -ErrorAction Stop } catch {}
                    [NdSd]::Schreiben($script:zip, $n, $d.Size); $script:phase = "schreiben"
                }
                "schreiben" {
                    $g = [NdSd]::Gesamt; $e = [NdSd]::Erledigt
                    $script:sStatus.Text = if ([NdSd]::Phase -eq "pruefen") { "Karte wird zur Kontrolle zurueckgelesen ..." } else { "Karte wird beschrieben ..." }
                    if ($g -gt 0) { $script:sBalken.Value = [Math]::Min(1000, [int](1000 * $e / $g)); $script:sDetail.Text = "{0:0} %   (dauert je nach Karte 5 bis 15 Minuten)" -f (100 * $e / $g) }
                    if ([NdSd]::Fertig) {
                        if ([NdSd]::Fehler) { throw [NdSd]::Fehler }
                        try { Update-HostStorageCache -ErrorAction SilentlyContinue } catch {}
                        $script:tick = $null; $script:beschaeftigt = $false
                        Zeige $seiteFertig -OhneVerlauf
                    }
                }
            }
        } catch {
            $t = if ($_.Exception.Message) { $_.Exception.Message } else { "$_" }
            & $script:fehlerZeigen $t
        }
    }
}

# ================================================================ Seite: fertig
$seiteFertig = {
    Leeren "Die SD-Karte ist fertig!" "So geht es weiter"
    $knopfZurueck.Visible = $false
    Kasten "Sie koennen die Karte jetzt aus dem Kartenleser nehmen." $gruen | Out-Null
    Text "1.  Die microSD-Karte in den Raspberry Pi stecken (Schlitz an der Unterseite, Kontakte zur Platine)." | Out-Null
    Text "2.  Den Pi mit dem HDMI-Kabel an den Fernseher anschliessen und den Fernseher einschalten." | Out-Null
    Text "3.  Falls vorhanden: Netzwerkkabel in den Pi stecken." | Out-Null
    Text "4.  Zuletzt das Netzteil einstecken - der Pi startet von selbst." | Out-Null
    Text ("Der erste Start dauert 2 bis 3 Minuten (der Bildschirm kann dabei kurz schwarz sein). Dann zeigt der Fernseher " +
          $q1 + "Dieses Geraet ist noch nicht eingerichtet" + $q2 + " mit einem QR-Code: mit der Handy-Kamera scannen " +
          "und den Schritten folgen. Etwa 15 Minuten nach der WLAN-Einrichtung holt sich der Pi die neueste Version.") | Out-Null
    $knopfWeiter.Text = "Weitere Karte >"
    $knopfAbbruch.Text = "Fertig"
    $script:weiter = { $script:verlauf.Clear(); Zeige $seiteKarte -OhneVerlauf }
    $oeffnen = New-Object Windows.Forms.Button
    $oeffnen.Text = "Anleitung oeffnen"; $oeffnen.Size = New-Object Drawing.Size(200, 40); $oeffnen.Location = New-Object Drawing.Point(30, $script:y)
    $oeffnen.Add_Click({ Start-Process $Anleitung })
    $inhalt.Controls.Add($oeffnen)
    $script:y += 58
    # Das geladene Image (ca. 1,2 GB) bleibt sonst fuer weitere Karten liegen.
    $mb = 0; Get-ChildItem $Ablage -File -ErrorAction SilentlyContinue | ForEach-Object { $mb += $_.Length }
    $script:letzte = New-Object Windows.Forms.CheckBox
    $script:letzte.Text = "Das war der letzte Pi zum Einrichten - Speicherplatz freigeben (" + (GB $mb) + " auf diesem PC)"
    $script:letzte.AutoSize = $true; $script:letzte.Font = $schriftFett
    $script:letzte.Location = New-Object Drawing.Point(30, $script:y)
    $script:letzte.Add_CheckedChanged({
        $knopfWeiter.Enabled = -not $script:letzte.Checked
        $knopfAbbruch.Text = if ($script:letzte.Checked) { "Freigeben und beenden" } else { "Fertig" }
        $knopfAbbruch.Width = if ($script:letzte.Checked) { 230 } else { 140 }
    })
    $inhalt.Controls.Add($script:letzte); $script:y += 30
    Text "Keine Sorge: Fuer weitere Karten laedt das Programm das Image spaeter einfach neu herunter." -farbe ([Drawing.Color]::DimGray) -x 50 | Out-Null
}

# ---------------------------------------------------------------- los
$form.Add_Shown({ $form.Activate(); Zeige $seiteStart })
[void]$form.ShowDialog()
$uhr.Stop()
if ($script:letzte -and $script:letzte.Checked) {
    # nur die eigenen Dateien dieses Programms (Image + Pruefsumme), nichts anderes
    Remove-Item (Join-Path $Ablage "notdienst-navigator.img.zip"), (Join-Path $Ablage "geprueft.sha256") -Force -ErrorAction SilentlyContinue
    foreach ($o in @($Ablage, (Split-Path $Ablage))) {   # Ordner nur, wenn leer
        if ((Test-Path $o) -and -not (Get-ChildItem $o -Force -ErrorAction SilentlyContinue)) { Remove-Item $o -Force -ErrorAction SilentlyContinue }
    }
    Remove-Item (Join-Path $env:TEMP "notdienst-karte-schreiben.ps1") -Force -ErrorAction SilentlyContinue
}
