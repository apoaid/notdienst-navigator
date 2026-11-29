#!/bin/bash -e
# Bau-Datum und Programmstand ins Image schreiben (zum Nachsehen: /etc/notdienst-image)
{
  echo "gebaut: $(date -u '+%Y-%m-%d %H:%M UTC')"
  echo "programm: $(git -c safe.directory="*" -C "${ROOTFS_DIR}/opt/notdienst" rev-parse --short HEAD 2>/dev/null || echo ?)"
} > "${ROOTFS_DIR}/etc/notdienst-image"
