#!/usr/bin/env python3
# Yksinkertainen G-koodilähetin konekoordinaattiohjelmille (G53), 10.11.2026.
# Rivi kerrallaan, jokaiselle odotetaan ok. Liikerivin jälkeen odotetaan Idle ja verrataan MPos käskettyyn
# paikkaan (sarjaportti pudottaa merkkejä: väärä luku huomataan heti liikkeen jälkeen). Virhe, ALARM,
# poikkeama tai aikakatkaisu -> M5, nosto G53 Z (--nosto) ja lopetus.
#   python3 lahetin.py ohjelma.nc tarkista      rivit ja rajat, ei lähetä mitään
#   python3 lahetin.py ohjelma.nc aja --alku X Y Z    alkutilan tarkistus (MPos ennallaan) ja ajo
# --virta: ei pysähdystä joka liikkeen jälkeen (kaarevat pinnat), tarkistus nostoissa.
# Vain G53-liikkeet hyväksytään (G90 G53 G0/G1 ...), lisäksi G21 G17 G94 G90 M3 M5 M30 G4 ja kommentit.
import argparse, re, sys, time
from probe_loki import Grbl, list_ports, triple

ap = argparse.ArgumentParser()
ap.add_argument("nc"); ap.add_argument("tila", choices=["tarkista", "aja"])
ap.add_argument("--alku", type=float, nargs=3, help="odotettu MPos ennen ajoa (portin avaus voi nollata koordinaatit)")
ap.add_argument("--nosto", type=float, default=-0.5); ap.add_argument("--tol", type=float, default=0.011)
ap.add_argument("--loki", default="lahetin.log")
ap.add_argument("--virta", action="store_true",
                help="jatkuva syöttö: ok-rivi kerrallaan, paikka tarkistetaan vain pelkän Z:n G0-nostoissa")
a = ap.parse_args()

MOVE = re.compile(r"^G90 G53 G([01])((?: [XYZ]-?\d+\.\d+)+)(?: F(\d+))?$")
OTHER = re.compile(r"^(G21|G17|G94|G90|M5|M30|M3 S\d+|G4 P\d+(\.\d+)?)$")
prog, pos = [], {}
for i, raw in enumerate(open(a.nc), 1):
    t = raw.strip()
    if not t or t.startswith("("):
        continue
    if len(t) > 70 or not t.isascii():
        sys.exit(f"rivi {i}: liian pitkä tai ei-ASCII")
    mm = MOVE.match(t)
    if mm:
        tgt = {k: float(v) for k, v in re.findall(r"([XYZ])(-?\d+\.\d+)", mm.group(2))}
        pos.update(tgt); prog.append((i, t, dict(pos)))
    elif OTHER.match(t):
        prog.append((i, t, None))
    else:
        sys.exit(f"rivi {i}: tuntematon komento {t!r}")
xs = [p["X"] for _, _, p in prog if p and "X" in p]; ys = [p["Y"] for _, _, p in prog if p and "Y" in p]
zs = [p["Z"] for _, _, p in prog if p and "Z" in p]
print(f"{len(prog)} riviä, liikkeitä {sum(1 for _, _, p in prog if p)}: X {min(xs):.3f}…{max(xs):.3f}"
      f" Y {min(ys):.3f}…{max(ys):.3f} Z {min(zs):.3f}…{max(zs):.3f}")
if a.tila == "tarkista":
    sys.exit(0)

log = open(a.loki, "a")
def L(s):
    line = f"{time.strftime('%H:%M:%S')} {s}"
    print(line, flush=True); log.write(line + "\n"); log.flush()

port = next(p for p in list_ports() if "usb" in p.lower())
g = Grbl(port); time.sleep(1.0)
while g.line(0.2) is not None:
    pass
if g.reset_seen:
    sys.exit("GRBL käynnistyi uudelleen portin avauksessa: konekoordinaatit eivät päde")


def mpos():
    prev = None
    for _ in range(10):
        try:
            v = triple(re.search(r"MPos:([^|>]+)", g.status()).group(1))
        except (RuntimeError, AttributeError):
            time.sleep(0.05); continue
        if v == prev:
            return v
        prev = v; time.sleep(0.05)
    raise RuntimeError("MPos ei luettavissa")


def abort(why):
    L(f"KESKEYTYS: {why}")
    for c in ("M5", f"G90 G53 G0 Z{a.nosto:.3f}"):
        try:
            g.cmd(c, 30)
        except Exception as e:
            L(f"  {c}: {e}")
    try:
        g.wait_idle(60); L(f"  nostettu, {g.status()}")
    except Exception as e:
        L(f"  nosto ei varmistunut: {e}")
    sys.exit(1)


st = g.status()
if not st.startswith("<Idle"):
    sys.exit(f"kone ei ole Idle: {st}")
p0 = mpos()
L(f"ALKU {a.nc}: MPos {p0}")
if a.alku and max(abs(u - v) for u, v in zip(p0, a.alku)) > 0.02:
    sys.exit(f"MPos {p0} ei ole odotettu {a.alku}: koordinaatit ovat voineet nollautua (Candle?) - ei ajeta")
t0 = time.time()
try:
    for n, (i, t, tgt) in enumerate(prog, 1):
        out, last = g.cmd(t, 30)
        if last != "ok":
            abort(f"rivi {i} {t!r} -> {last} {out}")
        lift = bool(re.match(r"^G90 G53 G0 Z-?[\d.]+$", t))
        if tgt and (not a.virta or lift):
            o2, l2 = g.cmd("G4 P0.01", 600)          # ok vasta kun liike on ajettu (planneri tyhjä)
            if l2 != "ok":
                abort(f"rivin {i} jälkeinen G4 -> {l2} {o2}")
            g.wait_idle(60)
            p = mpos()
            err = max(abs(p["XYZ".index(k)] - v) for k, v in tgt.items())
            if err > a.tol:
                abort(f"rivi {i} {t!r}: MPos {p} poikkeaa käskystä {err:.3f} mm")
        elif t.startswith("G4"):
            g.wait_idle(60)
        if n % 25 == 0 or not tgt:
            L(f"rivi {i}/{prog[-1][0]} {t}  ({time.time() - t0:.0f} s)")
except KeyboardInterrupt:
    try:
        g.write(b"!")
    except Exception:
        pass
    abort("Ctrl-C (syötönpito lähetetty)")
except (RuntimeError, OSError) as e:
    abort(repr(e))
L(f"VALMIS {time.time() - t0:.0f} s, MPos {mpos()}")
g.close()
