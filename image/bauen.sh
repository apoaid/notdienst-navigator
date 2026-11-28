#!/bin/bash
# Baut das SD-Image mit pi-gen (in Docker). Braucht: Linux mit Docker, ~20 GB frei, 1–2 Stunden.
# Ergebnis: image/pi-gen/deploy/notdienst-navigator*.img.xz
set -euo pipefail
cd "$(dirname "$0")"
HIER=$(pwd)
[ -d pi-gen ] || git clone --depth 1 -b arm64 https://github.com/RPi-Distro/pi-gen.git pi-gen
rm -rf pi-gen/stage-notdienst
cp -r stage-notdienst pi-gen/
touch pi-gen/stage2/SKIP_IMAGES
cp config pi-gen/config
# Zufälliges Passwort für den (gesperrten) Wartungsbenutzer – wird nicht gespeichert
echo "FIRST_USER_PASS=\"$(head -c 24 /dev/urandom | base64 | tr -d '/+=')\"" >> pi-gen/config
[ -n "${NOTDIENST_BRANCH:-}" ] && echo "export NOTDIENST_BRANCH=\"$NOTDIENST_BRANCH\"" >> pi-gen/config
cd pi-gen
./build-docker.sh
ls -la deploy/
