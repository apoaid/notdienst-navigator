#!/bin/bash
# Nächtliche Aktualisierung (Timer notdienst-update: feste Zufallszeit je Gerät, 01:30–04:30):
#   1. Systempakete (Sicherheitsupdates von Raspberry Pi OS / Debian)
#   2. Programm: neuester Stand vom Zweig "stabil" – oder die auf der Einrichtungsseite fest
#      gewählte ältere Version (Git-Tag). Ist die gewählte Version in versionen.json als
#      „funktioniert nicht“ markiert, geht das Gerät von selbst zur neuesten zurück.
#   3. Geodaten (Adressen/Karte), wenn auf GitHub eine neuere Fassung liegt (monatlich)
#   4. Neustart
# Mit "--umstellen" (Versionswahl auf der Einrichtungsseite, notdienst-umstellen.path) nur
# Schritt 2, und Neustart nur, wenn sich der Stand geändert hat.
# WICHTIG: Jede Version muss version_wahl.json in dieser Form verstehen, denn nach einem
# Wechsel läuft das update.sh der gewählten Version.
# Die Notdienstdaten selbst lädt der Webserver einmal täglich zu seiner eigenen Zufallszeit.
set -u
LOG=${NOTDIENST_STATE:-/var/lib/notdienst}/update.log
# erst kürzen, dann umleiten (sonst schreibt die Umleitung in die ersetzte Datei ins Leere)
[ -f "$LOG" ] && tail -n 3000 "$LOG" > "$LOG.tmp" 2>/dev/null && mv "$LOG.tmp" "$LOG"
exec >>"$LOG" 2>&1
UMSTELLEN=0; [ "${1:-}" = "--umstellen" ] && UMSTELLEN=1
echo "=== $(date '+%F %T') Aktualisierung$([ $UMSTELLEN = 1 ] && echo ' (Versionswahl)')"
DIR=${NOTDIENST_BASE:-/opt/notdienst}
STATE=${NOTDIENST_STATE:-/var/lib/notdienst}
. "$DIR/system/quelle.conf"
GEAENDERT=0

if ! curl -fsI --max-time 15 https://github.com >/dev/null; then
  echo "kein Internet – übersprungen"; exit 0
fi

# 1. Systempakete
export DEBIAN_FRONTEND=noninteractive
if [ $UMSTELLEN = 0 ] && apt-get update -q; then
  apt-get -y -q -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold full-upgrade \
    || { echo "Upgrade fehlgeschlagen – Reparaturversuch"; dpkg --configure -a; apt-get -y -f install; }
  # Pakete, die eine neuere Programmversion braucht, auf älteren Geräten nachinstallieren
  # (Liste in system/pakete-nachruesten.txt des bisher installierten Stands)
  if [ -f "$DIR/system/pakete-nachruesten.txt" ]; then
    FEHLT=$(grep -v '^#' "$DIR/system/pakete-nachruesten.txt" | while read -r p; do
      [ -n "$p" ] && ! dpkg -s "$p" >/dev/null 2>&1 && echo "$p"; done)
    [ -n "$FEHLT" ] && apt-get install -y -q --no-install-recommends $FEHLT
  fi
  apt-get -y -q autoremove --purge
  apt-get -q clean
fi

# 2. Programm
if [ -d "$DIR/.git" ]; then
  OLD=$(git -C "$DIR" rev-parse HEAD)
  git -C "$DIR" fetch -q --tags --force origin "$BRANCH" || echo "git fetch fehlgeschlagen"
  # aktuelle Versionsliste für die Einrichtungsseite ablegen
  if git -C "$DIR" show "origin/$BRANCH:versionen.json" > "$STATE/versionen.json.neu" 2>/dev/null; then
    mv "$STATE/versionen.json.neu" "$STATE/versionen.json"; chmod 644 "$STATE/versionen.json"
  else
    rm -f "$STATE/versionen.json.neu"
  fi
  # gewählte Version prüfen (nur gültige Tags, die in der Liste stehen und funktionieren)
  ZIEL="origin/$BRANCH"
  WAHL=$(python3 - "$STATE/version_wahl.json" "$STATE/versionen.json" <<'PY'
import json, re, sys
try:
    tag = json.load(open(sys.argv[1])).get("tag")
except Exception:
    tag = None
if not tag:
    sys.exit()
if not re.fullmatch(r"v[0-9][0-9.]*", str(tag)):
    print("UNGUELTIG"); sys.exit()
try:
    liste = json.load(open(sys.argv[2]))["versionen"]
except Exception:
    liste = []
v = next((x for x in liste if x.get("tag") == tag), None)
if v is None:
    print("UNGUELTIG")
elif not v.get("funktioniert", True):
    print("DEFEKT " + tag + " " + (v.get("grund") or ""))
else:
    print("OK " + tag)
PY
)
  case "$WAHL" in
    OK\ *)
      TAG=${WAHL#OK }
      if git -C "$DIR" rev-parse -q --verify "refs/tags/$TAG" >/dev/null; then
        ZIEL="refs/tags/$TAG"; echo "fest gewählte Version: $TAG"
      else
        echo "gewählte Version $TAG nicht verfügbar – bleibe beim neuesten Stand"
      fi ;;
    DEFEKT\ *)
      echo "gewählte Version funktioniert nicht mehr – zurück zur neuesten"
      echo '{"tag": null}' > "$STATE/version_wahl.json"; chmod 644 "$STATE/version_wahl.json"
      REST=${WAHL#DEFEKT }; GRUND=${REST#* }; [ "$GRUND" = "$REST" ] && GRUND=""
      printf '%s\n' "$(date '+%d.%m.%Y'): Die gewählte Version ${REST%% *} funktioniert nicht mehr${GRUND:+ ($GRUND)}. Das Gerät ist deshalb automatisch zur neuesten Version zurückgekehrt." > "$STATE/version_hinweis.txt"
      chmod 644 "$STATE/version_hinweis.txt" ;;
    UNGUELTIG)
      echo "ungültige Versionswahl – ignoriert" ;;
  esac
  if git -C "$DIR" reset -q --hard "$ZIEL"; then
    NEW=$(git -C "$DIR" rev-parse HEAD)
    if [ "$OLD" != "$NEW" ]; then
      GEAENDERT=1
      echo "Programm gewechselt: ${OLD:0:7} -> ${NEW:0:7} ($ZIEL)"
      # geänderte Dienstdateien übernehmen
      for u in "$DIR"/system/*.service "$DIR"/system/*.timer "$DIR"/system/*.path; do
        [ -f "$u" ] && install -m 0644 "$u" /etc/systemd/system/
      done
      systemctl daemon-reload
      bash "$DIR/system/startbild/einrichten.sh" || echo "Startbild nicht übernommen"
    fi
  else
    echo "Programm-Update fehlgeschlagen – alter Stand bleibt"
  fi
fi

if [ $UMSTELLEN = 1 ]; then
  if [ $GEAENDERT = 1 ]; then echo "Neustart"; sync; systemctl reboot; fi
  exit 0
fi

# 3. Geodaten
BASE="https://github.com/$REPO/releases/download/$GEO_TAG"
REMOTE=$(curl -fsSL --max-time 30 "$BASE/geo.version" 2>/dev/null || true)
LOCAL=$(cat "$DIR/data/geo.version" 2>/dev/null || true)
if [ -n "$REMOTE" ] && [ "$REMOTE" != "$LOCAL" ]; then
  echo "Neue Geodaten: $LOCAL -> $REMOTE"
  if curl -fsSL --max-time 900 -o "$DIR/data/geo.sqlite.neu" "$BASE/geo.sqlite" \
     && python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); assert c.execute('select count(*) from addresses').fetchone()[0] > 100000" "$DIR/data/geo.sqlite.neu"; then
    mv "$DIR/data/geo.sqlite.neu" "$DIR/data/geo.sqlite"
    echo "$REMOTE" > "$DIR/data/geo.version"
  else
    echo "Geodaten-Download fehlerhaft – alte Daten bleiben"; rm -f "$DIR/data/geo.sqlite.neu"
  fi
fi

echo "Neustart"
sync
systemctl reboot
