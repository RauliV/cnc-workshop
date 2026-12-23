#!/usr/bin/env python3
"""Pitkän .nc-ohjelman lähetin GRBL:lle (14.11.2026), ei lue eikä kirjoita Documentsia (iCloud jumitti 13.11.).

Merkkilaskenta (GRBL:n 128 tavun RX-puskuri, käytetään 120): rivejä lähetetään niin monta kuin puskuriin mahtuu,
ok/error kuitataan vanhimmalle riville. Liikkeet eivät pysähdy rivien välissä (segmentit ovat lyhyitä).
error tai ALARM -> syötönpito + reset (kara pysähtyy), keskeytys (Ctrl-C, SIGTERM, SIGHUP) -> hold + kara seis.
Tila: rivi n / N kirjataan lokiin 10 s välein ja `?`-tilarivistä.

Käyttö: python3 lahetin.py ohjelma.nc [--alku N]   (--alku: jatka riviltä N, ks. loki)
"""
import glob, os, signal, sys, termios, time

path = sys.argv[1]
alku = int(sys.argv[sys.argv.index("--alku") + 1]) if "--alku" in sys.argv else 0
lines = []
for l in open(path):
    l = l.strip()
    if not l or l.startswith("("):
        continue
    lines.append(l)
assert all(len(l) <= 80 and l.isascii() for l in lines)
N = len(lines)
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lahetin.log")
port = (glob.glob("/dev/cu.usbserial-*") or ["/dev/cu.usbserial-130"])[0]
fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
a = termios.tcgetattr(fd); a[4] = a[5] = termios.B115200; a[3] = 0; a[2] |= termios.CLOCAL | termios.CREAD
termios.tcsetattr(fd, termios.TCSANOW, a)
log = open(LOG, "a")
def L(s):
    log.write(f"{time.strftime('%T')} {s}\n"); log.flush(); print(time.strftime('%T'), s, flush=True)
def sig(n, f): raise KeyboardInterrupt(f"signaali {n}")
signal.signal(signal.SIGTERM, sig); signal.signal(signal.SIGHUP, sig)

buf = ""
inflight = []          # (rivin numero, pituus)
sent = alku
done = alku
status = ""
L(f"ALKU {path}: {N} riviä, aloitus rivi {alku}")
if alku:
    L("HUOM: jatko keskeltä; varmista että kara ja koordinaatit ovat oikein ennen tätä")
time.sleep(0.3)
try: os.read(fd, 4096)
except BlockingIOError: pass
last_log = last_q = 0.0
try:
    while done < N:
        # lähetä niin paljon kuin mahtuu
        while sent < N and sum(n for _, n in inflight) + len(lines[sent]) + 1 <= 120:
            os.write(fd, (lines[sent] + "\n").encode())
            inflight.append((sent, len(lines[sent]) + 1))
            sent += 1
        try:
            buf += os.read(fd, 4096).decode(errors="replace")
        except BlockingIOError:
            pass
        while "\n" in buf:
            line, buf = buf.split("\n", 1); line = line.strip()
            if not line:
                continue
            if line.startswith("<"):
                status = line
            elif line == "ok":
                if inflight:
                    inflight.pop(0); done += 1
            elif line.startswith("error") or line.startswith("ALARM"):
                n = inflight[0][0] if inflight else done
                L(f"VIRHE rivillä {n}: '{lines[n] if n < N else ''}' -> {line}")
                os.write(fd, b"!"); time.sleep(0.3); os.write(fd, b"\x18")
                raise SystemExit(f"pysäytetty rivillä {n} ({line}); jatka --alku {n} vasta tarkistuksen jälkeen")
            elif line.startswith("[MSG") or line.startswith("Grbl"):
                L(f"GRBL: {line}")
        now = time.time()
        if now - last_q > 10:
            os.write(fd, b"?"); last_q = now
        if now - last_log > 60:
            L(f"rivi {done}/{N} ({100 * done / N:.0f} %) {status}"); last_log = now
        time.sleep(0.01)
    # odota liikkeiden loppu
    while True:
        os.write(fd, b"?"); time.sleep(0.5)
        try: buf += os.read(fd, 4096).decode(errors="replace")
        except BlockingIOError: pass
        if "<Idle" in buf:
            break
        buf = buf[-300:]
    L(f"VALMIS {N}/{N}")
except KeyboardInterrupt as e:
    os.write(fd, b"!"); time.sleep(0.8); os.write(fd, b"\x9e")
    L(f"KESKEYTYS ({e}) rivillä noin {done}: syötönpito + kara seis. Jatko: ~ tai reset")
finally:
    log.close(); os.close(fd)
