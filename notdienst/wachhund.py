"""Wachhund (läuft als root, jede Minute per systemd-Timer).

Prüft von außen, ob alles lebt, und greift abgestuft ein:
  * Webserver antwortet nicht              -> notdienst-web neu starten
  * Anzeige im Browser meldet sich nicht   -> notdienst-kiosk neu starten
  * Netzwerk-Wächter schreibt keinen Status -> notdienst-netman neu starten
  * lange kein Internet trotz WLAN         -> NetworkManager neu starten, später Neustart
Neustarts des ganzen Geräts höchstens alle 6 Stunden (keine Neustart-Schleife).
Hängt der ganze Pi, greift der Hardware-Watchdog (systemd RuntimeWatchdogSec).
"""
import json
import logging
import os
import subprocess
import sys
import time
import urllib.request

from . import config

log = logging.getLogger("wachhund")
STATE_FILE = os.path.join(config.STATE, "wachhund.json")
PORT = int(os.environ.get("NOTDIENST_PORT", "80"))

KIOSK_STALE = 180          # s ohne Lebenszeichen der Anzeige
NETMAN_STALE = 120
OFFLINE_NM_RESTART = 30 * 60
OFFLINE_REBOOT = 3 * 3600
REBOOT_MIN_GAP = 6 * 3600


def uptime():
    with open("/proc/uptime") as f:
        return float(f.read().split()[0])


def restart(unit):
    log.warning("Starte %s neu", unit)
    subprocess.run(["systemctl", "restart", unit], timeout=90)


def age(path):
    try:
        return time.time() - os.path.getmtime(path)
    except OSError:
        return None


def main():
    logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s", stream=sys.stdout)
    st = config.read_json(STATE_FILE, {}) or {}
    now = time.time()
    if uptime() < 240:  # nach dem Start erst in Ruhe hochfahren lassen
        return

    # 1) Webserver
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/health", timeout=10).read()
    except Exception as e:
        log.warning("Webserver antwortet nicht: %s", e)
        restart("notdienst-web.service")

    # 2) Anzeige (Browser schickt alle 30 s ein Lebenszeichen)
    a = age(config.HEARTBEAT)
    if a is None or a > KIOSK_STALE:
        log.warning("Anzeige ohne Lebenszeichen (%s s)", None if a is None else int(a))
        restart("notdienst-kiosk.service")

    # 3) Netzwerk-Wächter
    a = age(config.NET_STATUS)
    if a is None or a > NETMAN_STALE:
        restart("notdienst-netman.service")

    # 4) Internet
    net = config.read_json(config.NET_STATUS, {}) or {}
    if net.get("online") or net.get("mode") == "ap":
        st["offline_since"] = None  # im AP-Betrieb kümmert sich netman
    else:
        st["offline_since"] = st.get("offline_since") or now
        off = now - st["offline_since"]
        if off > OFFLINE_REBOOT and now - st.get("last_reboot", 0) > REBOOT_MIN_GAP:
            log.warning("Seit %d min offline -> Neustart", off / 60)
            st["last_reboot"] = now
            st["offline_since"] = None
            config.atomic_write(STATE_FILE, json.dumps(st))
            subprocess.run(["systemctl", "reboot"])
            return
        if off > OFFLINE_NM_RESTART and now - st.get("last_nm_restart", 0) > OFFLINE_NM_RESTART:
            st["last_nm_restart"] = now
            restart("NetworkManager.service")
    config.atomic_write(STATE_FILE, json.dumps(st))


if __name__ == "__main__":
    main()
