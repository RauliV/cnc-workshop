#!/usr/bin/env python3
# Latan pinnan tasotesti pidikkeessä (10.11.2026): Z-kosketukset verkossa, tasosovitus -> kallistus X:ssä ja Y:ssä.
# Ei aseta koordinaatistoja. Kosketukset kirjataan pidike_kosketukset.csv:hen (ajo "tasotesti").
#   python3 tasotesti.py piiri                     piirin testi: oikosulje terä ja latta ennen ajoa (ALARM:4 = OK)
#   python3 tasotesti.py aja X0 Y0 [--dx 10 --n 6 --dy 5 --haku 4]
# X0 Y0 = ensimmäinen piste konekoordinaatteina (terän nykyinen korkeus = lähtö, haku enintään --haku mm alas).
# Pisteet: X0 + i*dx (i = 0…n-1), Y0 - dy, Y0, Y0 + dy. XY-paikoitukset päättyvät +X/+Y-liikkeeseen.
import argparse, sys, time
from pidike_probaus import M, Stop, F_FAST, check_offsets
from probe_loki import list_ports

ap = argparse.ArgumentParser()
ap.add_argument("tila", choices=["piiri", "aja"])
ap.add_argument("xy", type=float, nargs="*")
ap.add_argument("--dx", type=float, default=10.0); ap.add_argument("--n", type=int, default=6)
ap.add_argument("--dy", type=float, default=5.0); ap.add_argument("--haku", type=float, default=4.0)
ap.add_argument("--z", type=float, help="ensimmäisen haun lähtö-Z (kone); oletus nykyinen")
ap.add_argument("--ny", type=int, default=3, help="rivejä Y:ssä (pariton)")
a = ap.parse_args()
port = next(p for p in list_ports() if "usb" in p.lower())
m = M(port, time.strftime("%Y-%m-%d %H:%M:%S") + " tasotesti")
try:
    check_offsets(m)
    if a.tila == "piiri":
        out, last = m.send("G91 G38.2 Z-0.01 F10", ok_alarm=True)
        m.drain(); m.g.cmd("$X"); m.drain(); m.g.cmd("G90")
        print("PIIRI OK (ALARM:4)" if last.startswith("ALARM:4") else f"EI KONTAKTIA ({last})")
        sys.exit(0)
    x0, y0 = a.xy
    m.send("G21"); m.send("G90"); m.reps = 2
    z_start = m.mpos()[2]
    kk = a.ny // 2
    pts = [(x0 + i * a.dx, y0 + j * a.dy) for i in range(a.n) for j in [0] + [s * k for k in range(1, kk + 1) for s in (-1, 1)]]
    res, zs = [], None
    for k, (x, y) in enumerate(pts):
        m.tag = f"tasotesti X{x:.1f} Y{y:.1f}"
        if zs is None:
            m.go_pp(x, y)
            if a.z is not None:
                m.go(z=a.z)
            p = m.probe("Z", -a.haku, 30, must=False)
            if not p:
                m.go(z=z_start)
                raise Stop(f"ei kosketusta {a.haku} mm:n haussa (piiri, hauenleuka tai terä liian korkealla)")
        else:
            m.go(z=zs + 1.0); m.go_pp(x, y)
            p = m.probe("Z", -2.0, F_FAST, must=False)        # enintään 1 mm odotetun pinnan alle
            if not p:
                m.miss(f"{m.tag}: ei kosketusta 1 mm:n sisällä"); m.go(z=zs + 1.0); continue
        z = m.fine(p[2], m.tag)
        if z is None:
            continue
        zs = z
        res.append((x, y, z))
        print(f"  X{x:8.3f} Y{y:8.3f}  Z{z:9.4f}", flush=True)
    m.go(z=z_start)
except Stop as e:
    try:
        m.g.cmd("G90"); m.go(z=-5.0)
    except Exception:
        pass
    sys.exit(f"KESKEYTETTY: {e}")
if len(res) < 3:
    sys.exit("liian vähän pisteitä")
# taso z = c + gx*(x-xm) + gy*(y-ym)
n = len(res); xm = sum(r[0] for r in res) / n; ym = sum(r[1] for r in res) / n; zm = sum(r[2] for r in res) / n
sxx = sum((r[0] - xm) ** 2 for r in res); syy = sum((r[1] - ym) ** 2 for r in res)
sxy = sum((r[0] - xm) * (r[1] - ym) for r in res)
sxz = sum((r[0] - xm) * (r[2] - zm) for r in res); syz = sum((r[1] - ym) * (r[2] - zm) for r in res)
det = sxx * syy - sxy * sxy
gx = (sxz * syy - syz * sxy) / det; gy = (syz * sxx - sxz * sxy) / det
dev = [r[2] - (zm + gx * (r[0] - xm) + gy * (r[1] - ym)) for r in res]
span_x = max(r[0] for r in res) - min(r[0] for r in res)
print(f"\nPisteitä {n}, hutia {len(m.misses)}")
print(f"Kallistus X {gx * 1000:+.2f} µm/mm = {gx * span_x:+.3f} mm / {span_x:.0f} mm,"
      f" Y {gy * 1000:+.2f} µm/mm = {gy * 20:+.3f} mm / 20 mm (latan leveys)")
print(f"Poikkeama tasosta: {min(dev):+.4f} … {max(dev):+.4f}")
for (x, y, z), d in zip(res, dev):
    print(f"  X{x:8.3f} Y{y:8.3f}  Z{z:9.4f}  poikkeama {d:+.4f}")
for s in m.misses:
    print("HUTI " + s)
