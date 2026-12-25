#!/bin/bash -e
# Läuft im zukünftigen System (chroot): Programm von GitHub holen und installieren,
# genau wie einrichten-online.sh auf einem echten Pi.
REPO="${NOTDIENST_REPO:-apoaid/notdienst-navigator}"
BRANCH="${NOTDIENST_BRANCH:-stabil}"
apt-get install -y -q git curl ca-certificates
rm -rf /opt/notdienst
git clone -q --depth 1 -b "$BRANCH" "https://github.com/$REPO.git" /opt/notdienst
NOTDIENST_IMAGE=1 bash /opt/notdienst/install.sh

# Wartungsbenutzer von pi-gen sperren: keine Anmeldung mit Passwort, kein SSH (ENABLE_SSH=0)
passwd -l "${FIRST_USER_NAME}" || true
# Kein Assistent zum Umbenennen des Benutzers beim ersten Start (würde den Start anhalten)
systemctl disable userconfig.service 2>/dev/null || true
rm -f /etc/ssh/sshd_config.d/rename_user.conf
