#!/usr/bin/env python3
# Latan Y-reunat tai stopparipää (X-) jyrsimellä ylhäältä, pintamallina tasotesti.py:n loki (10.11.2026).
# Otsaterät käännetään käsin probaussuuntaan: Y-reunat -> särmät Y-suuntaan, X-pää -> X-suuntaan.
#   python3 reunat_jyrsin.py LOKI Y --x 52 64 76 88 100 --yc 134.6 [--leveys 20]
#   python3 reunat_jyrsin.py LOKI X --yc 134.6 --sisa 52 --ulko 45 [--ulottuma 1.5875]
import argparse, json, re, sys, time
import pidike_probaus as P
from probe_loki import list_ports

ap = argparse.ArgumentParser()
ap.add_argument("loki"); ap.add_argument("mita", choices=["X", "Y"])
ap.add_argument("--x", type=float, nargs="+", default=[52, 64, 76, 88, 100])
ap.add_argument("--yc", type=float, default=134.6); ap.add_argument("--leveys", type=float, default=20.0)
ap.add_argument("--sisa", type=float, default=52.0); ap.add_argument("--ulko", type=float, default=45.0)
ap.add_argument("--ulottuma", type=float, default=3.175 / 2)
ap.add_argument("--tulos", default="reunat_jyrsin.json")
a = ap.parse_args()
pts = [tuple(map(float, m.groups())) for m in
       (re.match(r"\s+X\s*(-?[\d.]+) Y\s*(-?[\d.]+)\s+Z\s*(-?[\d.]+)\s*$", l) for l in open(a.loki)) if m]
fit = P.Fit(pts, P.BILIN, sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
m = P.M(next(p for p in list_ports() if "usb" in p.lower()), time.strftime("%Y-%m-%d %H:%M:%S") + f" reunat {a.mita}")
res = {}
try:
    P.check_offsets(m); m.send("G21"); m.send("G90"); m.reps = 2
    z0 = m.mpos()[2]
    m.tag = "piirin varmistus"                        # kosketus tunnetussa pisteessä, muuten ei reunahakua
    m.go(z=fit(pts[0][0], pts[0][1]) + P.HOP); m.go_pp(pts[0][0], pts[0][1])
    if not m.probe("Z", -(P.HOP + 0.3), P.F_FAST, must=False):
        m.go(z=z0); raise P.Stop("ei kosketusta tunnetussa latan kohdassa: hauenleuka tai maadoitus")
    if a.mita == "Y":
        cx = sum(a.x) / len(a.x)
        st = tuple(x - cx for x in a.x)
        lo = P.edge_series(m, fit, cx, -1, a.yc, a.leveys, a.ulottuma, P.DROP, st)
        hi = P.edge_series(m, fit, cx, +1, a.yc, a.leveys, a.ulottuma, P.DROP, st)
        res = {"alareuna": lo, "ylareuna": hi}
        dl, dh = dict(lo), dict(hi)
        for x in a.x:
            if x in dl and x in dh:
                print(f"  X {x:7.2f}: keskiviiva Y {(dl[x] + dh[x]) / 2:.4f}, väli {dh[x] - dl[x]:.4f}"
                      f" -> ulottuma {(dh[x] - dl[x] - a.leveys) / 2:.4f}")
    else:
        xt = P.find_edge(m, fit, "X", a.yc, a.sisa, a.ulko, P.DROP, "X--pää")
        res = {"xt": xt, "paa": None if xt is None else xt + a.ulottuma}
        if xt is not None:
            print(f"  kosketus loppuu X {xt:.4f} -> stopparin pinta {xt + a.ulottuma:.4f} (ulottuma {a.ulottuma:.4f})")
    m.go(z=z0)
except P.Stop as e:
    try:
        m.g.cmd("G90"); m.go(z=z0)
    except Exception:
        pass
    sys.exit(f"KESKEYTETTY: {e}")
old = {}
try:
    old = json.load(open(a.tulos))
except (OSError, ValueError):
    pass
old[a.mita] = res; old["aika_" + a.mita] = time.strftime("%Y-%m-%d %H:%M")
json.dump(old, open(a.tulos, "w"), indent=1)
for s in m.misses:
    print("HUTI " + s)
