#!/bin/bash -e
# Bau-Datum und Programmstand ins Image schreiben (zum Nachsehen: /etc/notdienst-image).
# Heißt 01-…, damit es NACH 00-run-chroot.sh läuft (dort wird das Programm erst geholt).
{
  echo "gebaut: $(date -u '+%Y-%m-%d %H:%M UTC')"
  # (ohne git: im pi-gen-Container ist es nicht installiert)
  G="${ROOTFS_DIR}/opt/notdienst/.git"; REF=$(sed -n 's/^ref: //p' "$G/HEAD" 2>/dev/null || true)
  echo "programm: $(cut -c1-7 "$G/$REF" 2>/dev/null || grep " $REF\$" "$G/packed-refs" 2>/dev/null | cut -c1-7)"
} > "${ROOTFS_DIR}/etc/notdienst-image"
