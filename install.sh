#!/bin/bash
# Installation des Notdienst-Navigators auf einem frischen Raspberry Pi OS Lite (Trixie/Bookworm).
# Normalfall: über einrichten-online.sh (holt das Programm per git nach /opt/notdienst).
# Alternativ aus einer Kopie des Ordners:  sudo ./install.sh
set -euo pipefail
cd "$(dirname "$0")"
SRC="$(pwd)"
DEST=/opt/notdienst

[ "$(id -u)" -eq 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
# Läuft das hier beim Bau des SD-Images (pi-gen, chroot)? Dann nichts anfassen, was ein
# laufendes System braucht (NetworkManager, hostnamectl, Dienste starten).
IMAGE=0
systemd-detect-virt -q --chroot 2>/dev/null && IMAGE=1
[ "${NOTDIENST_IMAGE:-0}" = 1 ] && IMAGE=1
. "$SRC/system/quelle.conf"

echo "== Pakete"
export DEBIAN_FRONTEND=noninteractive
apt-get update
CHROMIUM=chromium
apt-cache show chromium >/dev/null 2>&1 || CHROMIUM=chromium-browser
apt-get install -y --no-install-recommends \
  python3 python3-segno network-manager iw rfkill avahi-daemon curl git \
  cage "$CHROMIUM" fonts-liberation2 fonts-dejavu-core plymouth python3-cryptography wlr-randr poppler-utils
# AirPlay-Empfang („Kurz etwas zeigen“). Gibt es das Paket nicht, fehlt nur diese Funktion.
apt-get install -y --no-install-recommends uxplay gstreamer1.0-plugins-good gstreamer1.0-plugins-bad gstreamer1.0-alsa \
  || echo "   (UxPlay nicht verfügbar – AirPlay bleibt aus)"
[ -x /usr/bin/chromium ] || ln -sf "$(command -v chromium-browser)" /usr/bin/chromium

echo "== Benutzer"
id notdienst >/dev/null 2>&1 || useradd --system --home-dir /var/lib/notdienst --shell /usr/sbin/nologin notdienst
id kiosk >/dev/null 2>&1 || useradd --system --create-home --home-dir /var/lib/kiosk --shell /usr/sbin/nologin kiosk
usermod -aG video,render,input,tty,audio kiosk

echo "== Programm nach $DEST"
if [ "$SRC" != "$DEST" ]; then   # Installation aus einer Ordnerkopie
  mkdir -p "$DEST/data"
  cp -r "$SRC/notdienst" "$SRC/web" "$SRC/system" "$SRC/tools" "$DEST/"
  cp "$SRC/VERSION" "$SRC/versionen.json" "$DEST/"
  [ -f "$SRC/data/geo.sqlite" ] && cp "$SRC/data/geo.sqlite" "$SRC/data/geo.version" "$DEST/data/" 2>/dev/null || true
fi
mkdir -p "$DEST/data"
if [ ! -f "$DEST/data/geo.sqlite" ]; then
  echo "== Geodaten von GitHub laden (ca. 50 MB)"
  curl -fSL -o "$DEST/data/geo.sqlite" "https://github.com/$REPO/releases/download/$GEO_TAG/geo.sqlite"
  curl -fsSL -o "$DEST/data/geo.version" "https://github.com/$REPO/releases/download/$GEO_TAG/geo.version" || true
fi
find "$DEST" -name __pycache__ -prune -exec rm -rf {} +
chown -R root:root "$DEST"
chmod +x "$DEST/system/update.sh" "$DEST/system/erststart.sh" "$DEST/system/kiosk-start.sh"
install -d -o notdienst -g notdienst -m 0750 /var/lib/notdienst /var/lib/notdienst/cache

echo "== Systemeinstellungen"
# Gerätename notdienst; ein schon auf notdienst-2 usw. ausgewichenes Gerät behält seinen Namen
NAME=notdienst
if [ "$IMAGE" != 1 ]; then case "$(hostname)" in notdienst-[0-9]*) NAME=$(hostname);; esac; fi
if [ "$IMAGE" = 1 ]; then echo "$NAME" > /etc/hostname; else hostnamectl set-hostname "$NAME"; fi
sed -i "s/^127\.0\.1\.1.*/127.0.1.1\t$NAME/" /etc/hosts
grep -q '^127.0.1.1' /etc/hosts || echo -e "127.0.1.1\t$NAME" >> /etc/hosts
command -v raspi-config >/dev/null && raspi-config nonint do_wifi_country DE || true
install -m 0644 system/tmpfiles-notdienst.conf /etc/tmpfiles.d/notdienst.conf
systemd-tmpfiles --create /etc/tmpfiles.d/notdienst.conf
install -d /etc/NetworkManager/dnsmasq-shared.d
install -m 0644 system/dnsmasq-captive.conf /etc/NetworkManager/dnsmasq-shared.d/notdienst-captive.conf
install -d /etc/systemd/journald.conf.d /etc/systemd/system.conf.d
install -m 0644 system/journald-notdienst.conf /etc/systemd/journald.conf.d/notdienst.conf
install -m 0644 system/watchdog-notdienst.conf /etc/systemd/system.conf.d/notdienst-watchdog.conf

# Ein im Raspberry Pi Imager eingerichtetes WLAN übernehmen, cloud-init danach abschalten.
# Beim Bau des SD-Images (chroot, nichts läuft) geschieht das erst beim ersten Start des Geräts.
if [ "$IMAGE" = 1 ]; then
  echo "   (SD-Image: Übernahme beim ersten Start, notdienst-erststart.service)"
else
  bash system/erststart.sh
fi

# HDMI auch erzwingen, wenn der Fernseher beim Start aus ist
CMDLINE=/boot/firmware/cmdline.txt; [ -f $CMDLINE ] || CMDLINE=/boot/cmdline.txt
# (R = Timing mit verkürzter Austastlücke, 138,5 MHz: das schafft der Pi 3 auch ohne Angaben
#  vom Fernseher; ist der Fernseher beim Start an, nimmt er dessen eigenen 1080p-Modus)
if [ -f $CMDLINE ] && ! grep -q 'video=HDMI-A-1' $CMDLINE; then
  sed -i '1 s/$/ video=HDMI-A-1:1920x1080MR@60D consoleblank=0 vt.global_cursor_default=0/' $CMDLINE
fi
sed -i -E '1 s/video=HDMI-A-1:1920x1080R?@60D/video=HDMI-A-1:1920x1080MR@60D/' $CMDLINE 2>/dev/null || true
CONFIG=/boot/firmware/config.txt; [ -f $CONFIG ] || CONFIG=/boot/config.txt
if [ -f $CONFIG ] && ! grep -q '# Notdienstanzeige' $CONFIG; then
  cat >> $CONFIG <<'EOT'

# Notdienstanzeige
disable_splash=1
dtparam=watchdog=on
dtoverlay=disable-bt
EOT
fi

# Startbild beim Einschalten statt Textmeldungen
bash system/startbild/einrichten.sh

# Unnötiges abschalten (schneller Start, weniger RAM)
for s in bluetooth hciuart ModemManager triggerhappy cups; do
  if [ "$IMAGE" = 1 ]; then systemctl disable "$s" 2>/dev/null || true
  else systemctl disable --now "$s" 2>/dev/null || true; fi
done
systemctl enable avahi-daemon.service

echo "== Dienste"
for u in notdienst-web.service notdienst-netman.service notdienst-kiosk.service \
         notdienst-wachhund.service notdienst-wachhund.timer \
         notdienst-update.service notdienst-update.timer \
         notdienst-umstellen.service notdienst-umstellen.path notdienst-erststart.service; do
  install -m 0644 "system/$u" /etc/systemd/system/
done
systemctl daemon-reload
systemctl set-default graphical.target
systemctl disable getty@tty1.service 2>/dev/null || true
systemctl enable notdienst-web.service notdienst-netman.service notdienst-kiosk.service \
  notdienst-wachhund.timer notdienst-update.timer notdienst-umstellen.path
# Beim fertigen Image einmal beim ersten Start; bei der Installation auf dem Pi ist es schon erledigt
[ "$IMAGE" = 1 ] && systemctl enable notdienst-erststart.service

echo
echo "Fertig. Bitte neu starten:  sudo reboot"
echo "Danach zeigt der Fernseher den Einrichtungsbildschirm mit WLAN-Name und Passwort."
