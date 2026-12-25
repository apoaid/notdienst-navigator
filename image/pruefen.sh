#!/bin/bash
# Prüft ein fertiges Image (.img.xz) auf die wichtigsten Punkte. Braucht root (Loop-Mount).
#   sudo bash image/pruefen.sh deploy/xyz.img.xz
set -uo pipefail
XZ=$1
IMG=$(mktemp --suffix=.img)
xz -dc "$XZ" > "$IMG"
LOOP=$(losetup -fP --show "$IMG")
M=$(mktemp -d)
mount -o ro "${LOOP}p2" "$M" && mount -o ro "${LOOP}p1" "$M/boot/firmware"
FEHLER=0
pruef() { if eval "$2"; then echo "OK      $1"; else echo "FEHLER  $1"; FEHLER=1; fi; }
an() { [ -L "$M/etc/systemd/system/$2.wants/$1" ]; }   # -L: Links zeigen absolut ins Image-System
pruef "Programm in /opt/notdienst (git)"          "[ -d $M/opt/notdienst/.git ]"
pruef "Geodaten vorhanden"                          "[ -s $M/opt/notdienst/data/geo.sqlite ]"
pruef "notdienst-web aktiv"                         "an notdienst-web.service multi-user.target"
pruef "notdienst-netman aktiv"                      "an notdienst-netman.service multi-user.target"
pruef "notdienst-kiosk aktiv"                       "an notdienst-kiosk.service graphical.target"
pruef "notdienst-erststart aktiv"                   "an notdienst-erststart.service multi-user.target"
pruef "Update-Timer aktiv"                          "an notdienst-update.timer timers.target"
pruef "Start ins grafische Ziel"                    "readlink $M/etc/systemd/system/default.target | grep -q graphical"
pruef "SSH aus"                                     "! an ssh.service multi-user.target && ! an ssh.socket sockets.target"
pruef "Kein Benutzer-Assistent (userconfig)"        "! ls $M/etc/systemd/system/*.wants/userconfig.service >/dev/null 2>&1"
pruef "Wartungsbenutzer gesperrt"                   "grep -q '^wartung:!' $M/etc/shadow"
pruef "Kein NOPASSWD-sudo"                          "! grep -rqs NOPASSWD $M/etc/sudoers.d/"
pruef "machine-id leer (pro Gerät neu)"             "[ ! -s $M/etc/machine-id ] || grep -qx uninitialized $M/etc/machine-id"
pruef "Startbild (Plymouth-Theme)"                  "[ -f $M/usr/share/plymouth/themes/notdienst/startbild.png ]"
pruef "AirPlay und PDF (uxplay, pdftoppm)"         "[ -x $M/usr/bin/uxplay ] && [ -x $M/usr/bin/pdftoppm ]"
pruef "cmdline: HDMI erzwungen, quiet splash"       "grep -q 'video=HDMI-A-1' $M/boot/firmware/cmdline.txt && grep -q 'splash' $M/boot/firmware/cmdline.txt"
pruef "config.txt: Watchdog"                        "grep -q 'dtparam=watchdog=on' $M/boot/firmware/config.txt"
pruef "Hostname notdienst"                          "grep -qx notdienst $M/etc/hostname"
pruef "keine Einstellungen/Geheimnisse vorab"       "[ ! -e $M/var/lib/notdienst/config.json ]"
echo "--- cmdline.txt:"; cat "$M/boot/firmware/cmdline.txt"
echo "--- /etc/machine-id: $(cat $M/etc/machine-id 2>/dev/null | head -c 12)… ($(wc -c < $M/etc/machine-id 2>/dev/null) Bytes)"
echo "--- /etc/notdienst-image:"; cat "$M/etc/notdienst-image" 2>/dev/null
umount "$M/boot/firmware" "$M"; losetup -d "$LOOP"; rm -f "$IMG"; rmdir "$M"
exit $FEHLER
