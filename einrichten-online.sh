#!/bin/bash
# Installation direkt von GitHub auf einem frischen Raspberry Pi OS Lite:
#   curl -fsSL https://raw.githubusercontent.com/apoaid/notdienst-navigator/stabil/einrichten-online.sh | sudo bash
set -euo pipefail
REPO="${REPO:-apoaid/notdienst-navigator}"
BRANCH="${BRANCH:-stabil}"
apt-get update -q
apt-get install -y -q git curl
if [ -d /opt/notdienst/.git ]; then
  git -C /opt/notdienst fetch -q origin "$BRANCH" && git -C /opt/notdienst reset -q --hard "origin/$BRANCH"
else
  rm -rf /opt/notdienst
  git clone -q -b "$BRANCH" "https://github.com/$REPO.git" /opt/notdienst
fi
exec bash /opt/notdienst/install.sh
