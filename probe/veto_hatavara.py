#!/usr/bin/env python3
"""Hätävaralähetin (13.11.2026): Documents (iCloud) jumittaa, joten tämä ei lue eikä kirjoita sinne.
Sama veto kuin a_koelastu.py + aja_nc.py: rivi kerrallaan ok:n odotus, signaali/Ctrl-C -> hold + kara seis.
Käyttö: python3 veto.py Z kierr_min [pituus]"""
import os, sys, termios, time, signal, glob

z, rpm = float(sys.argv[1]), float(sys.argv[2])
pituus = float(sys.argv[3]) if len(sys.argv) > 3 else 22.0
dx = -(pituus + 2.0); da = abs(dx) / 0.5 * 360.0; F = rpm * 360.0
L = ["G21 G94", "G53 G0 Z-5", "G90 G54 G0 X2.000 Y0.000", "M3 S9000", "G4 P3", "G90 G54 G0 Z2.000",
     f"G90 G54 G1 Z{z:.3f} F50", f"G91 G1 X{dx:.3f} A{da:.1f} F{F:.0f}", "G90", "G53 G0 Z-5", "M5", "M2"]
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "veto.log")
port = (glob.glob("/dev/cu.usbserial-*") or ["/dev/cu.usbserial-130"])[0]
fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
a = termios.tcgetattr(fd); a[4] = a[5] = termios.B115200; a[3] = 0; a[2] |= termios.CLOCAL | termios.CREAD
termios.tcsetattr(fd, termios.TCSANOW, a)
buf = ""
def rd():
    global buf
    try: buf += os.read(fd, 4096).decode(errors="replace")
    except BlockingIOError: pass
def wait_ok(timeout):
    global buf
    t = time.time()
    while time.time() - t < timeout:
        rd()
        while "\n" in buf:
            line, buf = buf.split("\n", 1); line = line.strip()
            if line == "ok" or line.startswith("error") or line.startswith("ALARM"): return line
        time.sleep(0.05)
    return "timeout"
def sig(n, f): raise KeyboardInterrupt(f"signaali {n}")
signal.signal(signal.SIGTERM, sig); signal.signal(signal.SIGHUP, sig)
log = open(LOG, "a"); log.write(f"\n{time.strftime('%F %T')} veto Z {z} kierr/min {rpm} pituus {pituus}\n")
time.sleep(0.3); rd(); buf = ""
try:
    for l in L:
        log.write(f"{time.strftime('%T')} > {l}\n"); log.flush()
        os.write(fd, (l + "\n").encode())
        r = wait_ok(3600)
        log.write(f"{l} -> {r}\n"); log.flush(); print(l, r, flush=True)
        if r != "ok":
            os.write(fd, b"!"); time.sleep(0.3); os.write(fd, b"\x18"); print("VIRHE: pysäytetty"); break
    while True:
        os.write(fd, b"?"); time.sleep(0.5); rd()
        if "<Idle" in buf: break
        buf = buf[-500:]
except KeyboardInterrupt as e:
    os.write(fd, b"!"); time.sleep(0.8); os.write(fd, b"\x9e")
    log.write(f"keskeytys ({e}): hold + kara seis\n"); print("keskeytys")
finally:
    log.write(f"{time.strftime('%T')} loppu\n"); log.close(); os.close(fd)
