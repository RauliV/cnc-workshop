#!/usr/bin/env python3
"""Pyöröakselin kevyt koelastu Ø30-aihion vapaaseen päähän (12.11.2026).

Koordinaatisto G54: Y0 = akselin keskiviiva, X0 = aihion vapaa pää (+X ulos),
Z0 = aihion yläpinta akselin kohdalla. Aihio on X < 0 -puolella.
Kara akselin päällä, terä pystyssä; A pyörii ja X syöttää (sorvausmainen veto).

Veto kulkee aina -X-suuntaan (välys). A annetaan inkrementaalisena, jottei
seuraava ohjelma kelaa kierroksia takaisin.

Käyttö: python3 a_koelastu.py --syv 0.1 [--pituus 10 --nousu 1.0 --kierr-min 3]
        --syv -1 = ilmaveto 1 mm pinnan yläpuolella.
"""
import argparse
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument("--syv", type=float, default=0.1, help="säteittäinen syvyys mm (neg = ilmassa)")
ap.add_argument("--z", type=float, default=None, help="vedon Z suoraan (ohittaa --syv)")
ap.add_argument("--pituus", type=float, default=10.0, help="vedon pituus päästä mm")
ap.add_argument("--nousu", type=float, default=1.0, help="X-syöttö mm / A-kierros")
ap.add_argument("--kierr-min", type=float, default=3.0, help="A-kierrosta / min")
ap.add_argument("--d", type=float, default=30.0, help="aihion halkaisija")
ap.add_argument("--s", type=int, default=9000)
ap.add_argument("--out", default=None)
a = ap.parse_args()

x0, x1 = 2.0, -a.pituus                     # alku ulkona päästä, loppu sisällä
dx = x1 - x0
rev = abs(dx) / a.nousu
da = 360.0 * rev
F = 360.0 * a.kierr_min                       # GRBL: liikkeen pituus ~ A-asteet
z = -a.syv if a.z is None else a.z
assert a.z is not None or a.syv <= 0.25 + 1e-9, "Rauli: enintään 0,25 mm (0,3 kuulosti kivuliaalta, 12.11.)"
t = (dx * dx + da * da) ** 0.5 / F
pinta = a.kierr_min * 3.14159 * a.d
tag = (f"z{z:+.2f}".replace(".", "_").replace("+", "p").replace("-", "m") if a.z is not None
       else "ilma" if a.syv < 0 else f"{a.syv:.2f}".replace(".", "_"))
out = a.out or f"a_koelastu_{tag}"

L = [
    "(A-akselin koelastu, G54: X0 vapaa paa, Y0 akseli, Z0 ylapinta)",
    f"(Z {z:.2f} pituus {a.pituus:.1f} nousu {a.nousu:.2f} mm/kierr)",
    f"(F {F:.0f} = {a.kierr_min:.1f} kierr/min, pinta {pinta:.0f} mm/min)",
    f"(kesto noin {t:.1f} min)",
    "G21 G94",
    "G53 G0 Z-5",
    "G90 G54 G0 X2.000 Y0.000",
    f"M3 S{a.s}",
    "G4 P3",
    "G90 G54 G0 Z2.000",
    f"G90 G54 G1 Z{z:.3f} F50",
    f"G91 G1 X{dx:.3f} A{da:.1f} F{F:.0f}",
    "G90",
    "G53 G0 Z-5",
    "M5",
    "M2",
]
for s in L:
    assert len(s) <= 80 and s.isascii(), s
open(out + ".nc", "w").write("\n".join(L) + "\n")

# esikatselu: sivukuva XZ, mittakaava 20 px/mm
k, W, H = 20, 700, 420
im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
ox, oz = 520, 120
def P(x, zz): return (ox + x * k, oz - zz * k)
r = a.d / 2
d.rectangle([P(-25, 0), P(0, -2 * r)], outline="gray")          # aihio (leikattu ruudussa)
d.rectangle([P(-25, 0), P(0, -3)], fill=(225, 225, 225), outline="gray")
d.line([P(x0, z), P(x1, z)], fill="red", width=3)
d.line([P(x0, 2), P(x0, z)], fill="blue", width=1)
d.line([P(x1, z), P(x1, 6)], fill="green", width=1)
d.text((10, 10), f"{out}: Z {z:.2f}, X {x0:.0f} -> {x1:.0f}, {rev:.1f} kierr, "
       f"F{F:.0f}, {t:.1f} min", fill="black")
d.text((10, 26), "punainen = veto (-X), sininen = laskeutuminen ulkona, vihrea = nosto",
       fill="black")
d.text(P(0.3, 0.6), "X0", fill="black")
im.save(out + ".png")
print(f"{out}.nc  Z {z:.3f}  dX {dx:.1f}  dA {da:.0f}  F {F:.0f}  {t:.1f} min  pinta {pinta:.0f} mm/min")
