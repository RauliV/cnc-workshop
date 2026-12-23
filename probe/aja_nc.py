#!/usr/bin/env python3
"""Lyhyen .nc-tiedoston ajo GRBL:lle rivi kerrallaan (odottaa ok:n joka riville).

Vain lyhyille ohjelmille (pitkät Candlella). Kommenttirivit ohitetaan.
Virherivillä ohjelma pysähtyy: syötönpito (!), kara pois.
Ctrl-C, SIGTERM ja SIGHUP (esim. session sulkeminen): syötönpito + karan
pysäytys (0x9E Hold-tilassa). Jatko: ~ (kara käynnistyy uudelleen) tai reset.
13.11.2026: lähetin kuoli kesken 24 min vedon (SIGHUP/kill), M5:n ok jäi
saamatta ja lokista puuttui tieto, mikä rivi oli lähetetty.
Käyttö: python3 aja_nc.py tiedosto.nc
"""
import sys, time, os, signal
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "probing"))
import probe_loki as p

path = sys.argv[1]
lines = [l.strip() for l in open(path) if l.strip() and not l.strip().startswith("(")]
port = p.list_ports()[0] if hasattr(p, "list_ports") and p.list_ports() else "/dev/cu.usbserial-130"
g = p.Grbl(port); time.sleep(0.5)
log = open(os.path.join(os.path.dirname(__file__), "aja_nc.log"), "a")
log.write(f"\n{time.strftime('%F %T')} {path}\n")

def _sig(n, f):
    raise KeyboardInterrupt(f"signaali {n}")
signal.signal(signal.SIGTERM, _sig)
signal.signal(signal.SIGHUP, _sig)
try:
    print(g.status())
    for l in lines:
        log.write(f"{time.strftime('%T')} > {l}\n"); log.flush()
        r = g.cmd(l, timeout=3600)
        print(f"{l:40s} {r[1]}"); log.write(f"{l} -> {r[1]}\n"); log.flush()
        if r[1] != "ok":
            g.write(b"!"); time.sleep(0.3); g.write(b"\x18")
            print("VIRHE: pysäytetty (feed hold + reset)"); break
    g.wait_idle(timeout=3600)
    print(g.status())
except KeyboardInterrupt as e:
    g.write(b"!"); time.sleep(0.8); g.write(b"\x9e")   # hold, sitten kara seis
    msg = f"keskeytys ({e or 'Ctrl-C'}): syotonpito + kara seis. Jatko ~ tai reset."
    print(msg); log.write(msg + "\n")
finally:
    log.write(f"{time.strftime('%T')} loppu\n"); log.close(); g.close()
