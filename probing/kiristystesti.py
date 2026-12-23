#!/usr/bin/env python3
# Latan pinnan Z keskiviivalla muutamassa pisteessä (10.11.2026): kiristyksen vaikutus.
#   python3 kiristystesti.py nimi X1 Y1 X2 Y2 ...   (tulokset kiristystesti.csv:hen)
import os, sys, time, csv
import pidike_probaus as P
from probe_loki import list_ports
name, v = sys.argv[1], list(map(float, sys.argv[2:]))
pts = list(zip(v[0::2], v[1::2]))
m = P.M(next(p for p in list_ports() if "usb" in p.lower()), time.strftime("%Y-%m-%d %H:%M:%S") + " kiristys " + name)
P.check_offsets(m); m.send("G90"); m.reps = int(os.environ.get("REPS", "3"))
z0 = m.mpos()[2]; out = []; zs = None
try:
    for x, y in pts:
        m.tag = f"kiristys {name} X{x:g}"
        m.go(z=z0 if zs is None else zs + 1.0); m.go_pp(x, y)
        p = m.probe("Z", -(4.0 if zs is None else 2.0), 30 if zs is None else P.F_FAST, must=False)
        if not p:
            raise P.Stop(f"ei kosketusta X{x} Y{y}")
        z = m.fine(p[2], m.tag); zs = z if z is not None else p[2]
        out.append((x, y, z)); print(f"  {name}: X{x:7.2f} Y{y:8.3f}  Z {z:.4f}", flush=True)
    m.go(z=z0)
except P.Stop as e:
    m.g.cmd("G90"); m.go(z=z0); sys.exit(f"KESKEYTETTY: {e}")
with open("kiristystesti.csv", "a", newline="") as f:
    w = csv.writer(f)
    for x, y, z in out:
        w.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), name, x, y, f"{z:.4f}"])
