#!/bin/bash
# Einmalige Übernahme der Imager-Voreinstellungen (Raspberry Pi Imager → cloud-init/netplan).
# - aus install.sh direkt aufgerufen (Installation auf einem laufenden Pi)
# - beim fertigen SD-Image einmal beim ersten Start (notdienst-erststart.service), nachdem
#   cloud-init seine Arbeit (WLAN, Dateisystem vergrößern, SSH-Schlüssel) getan hat
set -u
STATE=/var/lib/notdienst
install -d -o notdienst -g notdienst -m 0750 "$STATE"

# Ein bereits eingerichtetes WLAN (z. B. aus dem Imager) als "notdienst-wlan" übernehmen
if command -v nmcli >/dev/null && nmcli -t -f RUNNING general 2>/dev/null | grep -q running; then
  if ! nmcli -t -f NAME connection show | grep -qx notdienst-wlan; then
    OLD=$(nmcli -t -f NAME,TYPE connection show | awk -F: '$2=="802-11-wireless" && $1!="notdienst-ap" {print $1; exit}')
    if [ -n "${OLD:-}" ]; then
      echo "   übernehme vorhandenes WLAN-Profil '$OLD'"
      # netplan-Profile liegen nur in /run: als feste NM-Datei speichern
      nmcli connection modify "$OLD" connection.id notdienst-wlan connection.autoconnect-retries 0 || true
    fi
  fi
fi
# Trixie-Imager legt WLAN per netplan an; NM hat es oben als eigene Datei übernommen.
# Die netplan-Vorlage beiseitelegen, sonst entsteht beim Start ein zweites Profil.
for f in /etc/netplan/*.yaml; do
  [ -f "$f" ] && grep -q 'wifis:' "$f" || continue
  install -d -m 0700 "$STATE/netplan-alt"
  mv "$f" "$STATE/netplan-alt/"
  echo "   netplan-WLAN-Vorlage $(basename "$f") nach $STATE/netplan-alt verschoben"
done

# cloud-init ist danach erledigt; sonst überschreibt es bei jedem Start u. a. /etc/hosts
[ -d /etc/cloud ] && touch /etc/cloud/cloud-init.disabled
touch "$STATE/erststart-erledigt"
exit 0
