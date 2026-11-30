; Notdienst-Navigator-SD-Karte.exe - kleines Startprogramm fuer karte-schreiben.ps1 (Fenster-Assistent).
; Bau: makensis setup.nsi  (im Ordner windows/setup-exe; karte-schreiben.ps1 wird von ..\ genommen)
Unicode true
!include LogicLib.nsh
Name "Notdienst-Navigator"
Caption "Notdienst-Navigator - SD-Karte bespielen"
OutFile "Notdienst-Navigator-SD-Karte.exe"
!if /FileExists "apoaid.ico"
  Icon "apoaid.ico"
!endif
RequestExecutionLevel admin
SilentInstall silent
VIProductVersion "1.0.0.0"
VIAddVersionKey "ProductName" "Notdienst-Navigator"
VIAddVersionKey "CompanyName" "ApoAid"
VIAddVersionKey "FileDescription" "Notdienst-Navigator - SD-Karte bespielen"
VIAddVersionKey "FileVersion" "1.0.0.0"
VIAddVersionKey "ProductVersion" "1.0.0.0"
VIAddVersionKey "LegalCopyright" "saarcastic, GPLv3"

Section
  InitPluginsDir
  SetOutPath $PLUGINSDIR
  File "..\karte-schreiben.ps1"
  File "start.ps1"
  ; immer die 64-bit-PowerShell nehmen (Zugriff auf die Datentraeger-Befehle)
  StrCpy $0 "$WINDIR\Sysnative\WindowsPowerShell\v1.0\powershell.exe"
  ${IfNot} ${FileExists} $0
    StrCpy $0 "$SYSDIR\WindowsPowerShell\v1.0\powershell.exe"
  ${EndIf}
  ExecWait '"$0" -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "$PLUGINSDIR\start.ps1" -Eingebaut "$PLUGINSDIR\karte-schreiben.ps1"'
  SetOutPath $TEMP
SectionEnd
