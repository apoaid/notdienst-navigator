"""AirPlay-Empfang (läuft als Benutzer kiosk innerhalb von cage, gestartet von kiosk-start.sh).

Wartet auf einen Auftrag des Webservers (config.AIRPLAY: PIN, Ende, Name) und startet dafür UxPlay.
Dessen Fenster legt sich beim Spiegeln über Chromium; hört das iPhone auf oder ist die Zeit um,
verschwindet es, und dahinter steht wieder der Notdienst. Darauf achtet dieses Programm selbst: Kappt
das iPhone die Verbindung ohne Abmeldung, ließe UxPlay das letzte Bild sonst stehen.

Zwei Arten: auf Knopfdruck (feste PIN im Auftrag, steht am Handy) oder dauerhaft in den Öffnungszeiten.
Im Dauerbetrieb würfelt UxPlay für jede Anfrage einen Code; den reicht dieses Programm an den
Webserver weiter, und der Fernseher zeigt ihn.

Sicherheit: Jeder Lauf ist befristet und bekommt eine neue Geräteadresse (-m) und ein leeres Register
(-reg), damit ein früher zugelassenes Handy nicht ohne PIN hereinkommt. Das Ende setzt zusätzlich
"timeout" durch, falls dieses Programm ausfallen sollte. Eine Spiegelung dauert höchstens SITZUNG_MAX,
dann ist wieder der Notdienst zu sehen, auch wenn jemand das Trennen vergisst.
"""
import glob
import json
import logging
import os
import re
import shlex
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

from . import config

log = logging.getLogger("airplay")
PORT = os.environ.get("NOTDIENST_PORT", "80")
# Full HD bei 30 Bildern: am Pi 3B+ gemessen ohne ein verworfenes Bild, während Chromium weiterläuft.
# -bt709 braucht die Hardware-Dekodierung des Pi laut UxPlay-Anleitung ab GStreamer 1.22.
OPTIONEN = shlex.split(os.environ.get("NOTDIENST_AIRPLAY_OPTIONEN",
                                      "-s 1920x1080@30 -fps 30 -vs waylandsink -fs -bt709"))


SITZUNG_MAX = 60 * 60
TRENNEN_NACH = 1.5      # so lange darf der Bildstrom weg sein (z. B. Neuaufbau), dann gilt das Handy als getrennt
CODE = re.compile(r'CLIENT MUST NOW ENTER PIN = "(\d{4})"')


def melden(kennung, **stand):
    try:
        urllib.request.urlopen(urllib.request.Request(
            f"http://127.0.0.1:{PORT}/api/airplay-status", method="POST",
            data=json.dumps({"id": kennung, **stand}).encode(),
            headers={"Content-Type": "application/json"}), timeout=5).read()
    except OSError as e:
        log.warning("Rückmeldung an den Webserver fehlgeschlagen: %s", e)


def auftrag():
    a = config.read_json(config.AIRPLAY, {}) or {}
    if not a.get("id") or not isinstance(a.get("bis"), (int, float)):
        return None
    return a if a["bis"] > time.time() else None


def tonausgang(asound="/proc/asound"):
    """HDMI-Tonkarte des Pi (vc4hdmi, beim Pi 4/5 vc4hdmi0) – aber nur, wenn der Fernseher gerade Ton
    anbietet (sad_count in seiner ELD). Ist er aus oder kann er keinen Ton, ließe sich der Ausgang nicht
    öffnen, und UxPlay würde die ganze Spiegelung abbrechen. Dann lieber ein stummes Bild (None)."""
    try:
        with open(f"{asound}/cards") as f:
            m = re.search(r"(\d+) \[(vc4hdmi0?)\s*\]", f.read())
        for eld in glob.glob(f"{asound}/card{m[1]}/eld*") if m else ():
            with open(eld) as f:
                if re.search(r"^sad_count\s+[1-9]", f.read(), re.M):
                    return f"alsasink device=default:CARD={m[2]}"
    except OSError:
        pass
    return None


def ton_fuer(a):
    return (os.environ.get("NOTDIENST_AIRPLAY_TON") or tonausgang()) if a.get("ton") else None


def befehl(a, register, ton):
    rest = max(1, int(a["bis"] - time.time()))
    # stdbuf: jede Zeile sofort, sonst käme der Code erst an, wenn der Puffer voll ist
    return ["timeout", "-k", "5", str(rest), "stdbuf", "-oL", "uxplay",
            "-n", str(a.get("name") or "Notdienst-Fernseher"), "-nh",
            *(["-pin", str(a["pin"])] if a.get("pin") else ["-pin"]),
            "-reg", register, "-m", "-as", ton or "0", "-nofreeze", *OPTIONEN]


class Lauf:
    """Ein laufendes UxPlay samt Mitleser."""
    def __init__(self, a, register, ton):
        self.kennung, self.dauer = a["id"], not a.get("pin")
        self.ton = ton
        self.start, self.spiegelt_seit = time.time(), None
        self.verbunden, self.getrennt_seit = set(), None
        self.proc = subprocess.Popen(befehl(a, register, ton), stdin=subprocess.DEVNULL, text=True,
                                     errors="replace", stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, start_new_session=True)
        threading.Thread(target=self.mitlesen, daemon=True).start()

    def mitlesen(self):
        for zeile in self.proc.stdout:
            zeile = zeile.strip()
            self.verbindung(zeile)
            if m := CODE.search(zeile):
                log.info("Handy fragt an, Code wird angezeigt")
                if self.dauer:
                    melden(self.kennung, code=m[1])
            elif "starting mirroring" in zeile:
                self.spiegelt_seit = time.time()
                log.info("Spiegelung beginnt")
                melden(self.kennung, code="")
            elif re.search(r"[A-Za-z]{3}", zeile):   # ins Journal; ohne die Ziffernbilder des Codes
                log.info("uxplay: %s", zeile)

    def verbindung(self, zeile):
        """Merkt sich, ob das spiegelnde Handy noch da ist."""
        if m := re.search(r"Accepted .*client on socket (\d+)", zeile):
            self.verbunden.add(m[1])
        elif m := re.search(r"Connection closed for socket (\d+)", zeile):
            self.verbunden.discard(m[1])
        elif "starting mirroring" in zeile or "Begin streaming" in zeile:
            self.getrennt_seit = None
            return
        elif "raop_rtp_mirror->running is no longer true" not in zeile and "lost connection with client" not in zeile:
            return
        else:
            self.getrennt_seit = self.getrennt_seit or time.time()
        if self.spiegelt_seit and not self.verbunden:
            self.getrennt_seit = self.getrennt_seit or time.time()

    def getrennt(self):
        return bool(self.spiegelt_seit and self.getrennt_seit and time.time() - self.getrennt_seit > TRENNEN_NACH)

    def lebt(self):
        return self.proc.poll() is None

    def zu_lange(self):
        return self.spiegelt_seit and time.time() - self.spiegelt_seit > SITZUNG_MAX


def beenden(proc):
    if proc and proc.poll() is None:
        proc.terminate()        # timeout reicht das Signal an uxplay weiter
        try:
            proc.wait(8)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()


def main():
    logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s", stream=sys.stdout)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    # Rest eines abgestürzten Vorgängers (gleicher Benutzer) nicht neben dem neuen laufen lassen
    subprocess.run(["pkill", "-u", str(os.getuid()), "-x", "uxplay"])
    lauf, kennung, versuche = None, None, 0
    with tempfile.TemporaryDirectory(prefix="airplay-") as tmp:
        register = os.path.join(tmp, "register")
        try:
            while True:
                a = auftrag()
                # Fernseher inzwischen an- oder ausgeschaltet: Ton nachziehen, aber nie mitten im Spiegeln
                if a and lauf and lauf.lebt() and not lauf.spiegelt_seit and versuche <= 2 \
                        and time.time() - lauf.start > 10 and ton_fuer(a) != lauf.ton:
                    log.info("Ton am Fernseher hat sich geändert, Empfang startet neu")
                    beenden(lauf.proc)
                    lauf = None
                # Handy weg: neu starten. Das schließt das stehende Bild, und der nächste Code ist wieder zu sehen
                if lauf and lauf.getrennt():
                    log.info("Handy getrennt, zurück zum Notdienst")
                    beenden(lauf.proc)
                    lauf, versuche = None, 0
                if lauf and (not a or a["id"] != lauf.kennung or lauf.zu_lange()):
                    beenden(lauf.proc)
                    lauf = None
                    log.info("AirPlay aus")
                if a and a["id"] != kennung:
                    kennung, versuche = a["id"], 0
                if a and not (lauf and lauf.lebt()) and versuche < 4:
                    if lauf:
                        log.warning("uxplay beendet (Code %s) nach %d s", lauf.proc.returncode, time.time() - lauf.start)
                        time.sleep(2)
                    versuche += 1
                    open(register, "w").close()
                    try:
                        # Nach zwei Fehlstarts ohne Ton: lieber ein stummes Bild als gar keins
                        lauf = Lauf(a, register, ton_fuer(a) if versuche <= 2 else None)
                        time.sleep(2)
                        if lauf.lebt():
                            log.info("AirPlay an")
                            melden(kennung, laeuft=True)
                    except OSError as e:
                        log.warning("uxplay startet nicht: %s", e)
                        lauf, versuche = None, 4
                    if versuche >= 4 and not (lauf and lauf.lebt()):
                        melden(kennung, laeuft=False, fehler="Der AirPlay-Empfang startet nicht.")
                elif lauf and lauf.lebt() and time.time() - lauf.start > 60:
                    versuche = 0      # läuft stabil: nach einem späteren Abbruch wieder neu starten
                time.sleep(0.5)
        finally:
            if lauf:
                beenden(lauf.proc)


if __name__ == "__main__":
    main()
