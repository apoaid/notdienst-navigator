#!/bin/bash
# Läuft innerhalb von cage (notdienst-kiosk.service) und startet Chromium.
# Vorher wird der Fernseher auf 1920×1080 bei 30 Hz gestellt, wenn er das anbietet:
# Der Pi 3 schafft bei 60 Hz nur ~40 Bilder/s, die dann ungleichmäßig ankommen (die
# Jahreszeiten-Effekte „ruckeln“). Bei 30 Hz kommt jedes Bild pünktlich, und der Pi hat nur
# halb so viel zu tun. Für eine Anzeige mit ruhigem Inhalt macht 30 Hz sonst keinen Unterschied.
# Jede Minute wird nachgesehen, ob der Takt noch stimmt (z. B. nachdem der Fernseher aus- und
# wieder eingeschaltet wurde). Ohne wlr-randr oder ohne passenden Modus bleibt alles, wie es ist.
bildtakt() {
  command -v wlr-randr >/dev/null || return 0
  wlr-randr 2>/dev/null | awk '
    /^[^ ]/ { out = $1 }
    /^ +1920x1080 px, 30\.0+ Hz/ {
      if ($0 ~ /current/) ok[out] = 1
      else if (!(out in modus)) modus[out] = "1920x1080@" $3 "Hz"
    }
    END { for (o in modus) if (!(o in ok)) print o, modus[o] }' |
  while read -r ausgang modus; do
    wlr-randr --output "$ausgang" --mode "$modus" && echo "Bildtakt: $ausgang auf $modus gestellt"
  done
}
( sleep 2; while :; do bildtakt; sleep 60; done ) &
# AirPlay-Empfang: wartet auf Aufträge von der Seite „Kurz etwas zeigen“ (siehe notdienst/airplay.py)
( while :; do PYTHONPATH=/opt/notdienst PYTHONUNBUFFERED=1 python3 -m notdienst.airplay; sleep 5; done ) &
# Ton von Videos über HDMI statt über die Klinkenbuchse
TON=$(sed -nE 's/.*\[(vc4hdmi0?) *\].*/\1/p' /proc/asound/cards 2>/dev/null | head -1)
exec /usr/bin/chromium ${TON:+--alsa-output-device=default:CARD=$TON} "$@"
