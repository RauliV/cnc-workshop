#!/usr/bin/env python3
# v7-tuen, stopparin yläpinnan ja pehmikkeiden tasaus kotiinajetussa kehyksessä (10.11.2026).
# Stoppari koneen X--päässä, latta jatkuu +X. Konekoordinaatit G53, ajetaan lahetin.py:llä.
#   python3 tuki_tasaus_v7.py LOKI --paksuus 3.0 --paa 48.85 --yc 76 134.165 --rot -0.312
# LOKI = tasotesti.py:n tuloste jyrsimellä (sama terä kuin tasauksessa).
# Pidikkeen kehys: u stopparin pinnasta latan suuntaan (+X), v poikki keskiviivasta.
#   tuki: u 2…56,9 (ura u 0…2 stopparin edessä), stoppari u -14,9…0, pehmikkeet u -12,9…56,9 (|v| 9,9…15)
# Tuki tasataan alimman kohdan alle (--lisa), koska tulosteen pinta on muhkurainen. Stoppari ja pehmikkeet
# latan uuden pinnan alle 1,0 mm. Rivit aina +X. Siirrot ZT + --siirto (stopparin ja pehmikkeiden yli).
import argparse, math, re

ap = argparse.ArgumentParser()
ap.add_argument("loki")
ap.add_argument("--paksuus", type=float, required=True)
ap.add_argument("--paa", type=float, required=True, help="stopparin pinta (latan pää), kone-X")
ap.add_argument("--yc", type=float, nargs=2, required=True, metavar=("X", "Y"), help="keskiviivan piste")
ap.add_argument("--rot", type=float, default=0.0, help="keskiviivan suunta astetta")
ap.add_argument("--lisa", type=float, default=0.08, help="tuki näin paljon alimman kohdan alle")
ap.add_argument("--max", type=float, default=1.0)
ap.add_argument("--viim-askel", type=float, default=0.8, help="viimeistelyn riviväli")
ap.add_argument("--viim-F", type=int, default=450)
ap.add_argument("--tuki-loppu", type=float, help="tuen rivit päättyvät tähän u:hun (paikkausajo stopparin päähän)")
ap.add_argument("--vain-tuki", action="store_true", help="ei stopparin eikä pehmikkeiden rivejä")
ap.add_argument("--reunarivit", type=float, help="vain tuen reunarivit v = +-tämä, yksi kierros lopputasolle (viisteiden harjanteet)")
ap.add_argument("--jo-yla", type=float, help="jatkoajo: stoppari ja pehmikkeet jo tasattu tähän Z:aan")
ap.add_argument("--jo-z", type=float, help="jatkoajo: tuki on jo tasattu tähän Z:aan; kerrokset alkavat sen alta")
ap.add_argument("--siirto", type=float, default=4.5, help="siirtokorkeus tuen lopputason yläpuolella")
ap.add_argument("--vmax", type=float, default=7.6)
ap.add_argument("--alku-reuna", type=float, default=0.5, help="tuen rivien alku: terän reuna u (uran sisällä, 0…2)")
ap.add_argument("--out", default="tuki_tasaus_v7.nc")
a = ap.parse_args()

R = 3.175 / 2
TU0, TU1, ST0, PE0 = 2.0, 56.9, -14.9, -12.9
FLAT = 9.2
V_PEH = (10.5, 11.3, 12.1)

pts = [tuple(map(float, m.groups())) for m in
       (re.match(r"\s+X\s*(-?[\d.]+) Y\s*(-?[\d.]+)\s+Z\s*(-?[\d.]+)\s*$", l) for l in open(a.loki)) if m]
# bilineaarinen sovite z = c0 + c1 dx + c2 dy + c3 dx dy (pienimmät neliöt, normaaliyhtälöt)
xm = sum(p[0] for p in pts) / len(pts); ym = sum(p[1] for p in pts) / len(pts)
rowsA = [(1.0, p[0] - xm, p[1] - ym, (p[0] - xm) * (p[1] - ym)) for p in pts]
A = [[sum(r[i] * r[j] for r in rowsA) for j in range(4)] + [sum(r[i] * p[2] for r, p in zip(rowsA, pts))] for i in range(4)]
for c in range(4):
    piv = max(range(c, 4), key=lambda k: abs(A[k][c])); A[c], A[piv] = A[piv], A[c]
    for k in range(4):
        if k != c:
            f = A[k][c] / A[c][c]; A[k] = [x - f * y for x, y in zip(A[k], A[c])]
C = [A[i][4] / A[i][i] for i in range(4)]
zl = lambda x, y: C[0] + C[1] * (x - xm) + C[2] * (y - ym) + C[3] * (x - xm) * (y - ym)
res = max(abs(p[2] - zl(p[0], p[1])) for p in pts)

ca, sa = math.cos(math.radians(a.rot)), math.sin(math.radians(a.rot))
yF = a.yc[1] + (a.paa - a.yc[0]) * sa / ca
to_m = lambda u, v: (a.paa + u * ca - v * sa, yF + u * sa + v * ca)
tuki = lambda u, v: zl(*to_m(u, v)) - a.paksuus
grid = [tuki(TU0 + (TU1 - TU0) * i / 40, -FLAT + 2 * FLAT * j / 10) for i in range(41) for j in range(11)]
lo, hi = min(grid), max(grid)
ZT = lo - a.lisa
if a.jo_z is not None and ZT >= a.jo_z - 0.05:
    raise SystemExit("jatkoajon taso ei ole jo tasatun alapuolella")
if hi - ZT > a.max:
    raise SystemExit(f"syvyys {hi - ZT:.3f} > --max {a.max}")
ZP = ZT + a.paksuus - 1.0
ZS = ZT + a.siirto

mv = lambda t: "G90 G53 " + t
xy = lambda u, v: "X{:.3f} Y{:.3f}".format(*to_m(u, v))
L = ["(V7 TUKI, STOPPARI JA PEHMIKKEET, KONEKOORDINAATIT G53, KOTIINAJETTU)",
     f"(LATTA {a.paksuus:.3f}, PAA X{a.paa:.3f}, KESKIVIIVA Y{yF:.3f} {a.rot:+.3f} ASTETTA)",
     f"(TUKI {lo:.3f}...{hi:.3f} -> {ZT:.3f}, STOPPARI JA PEHMIKKEET -> {ZP:.3f})",
     "(LATTA POIS, KARAN NOPEUS KASIN)", "G21", "G17", "G94", "G90", mv(f"G0 Z{ZS:.3f}")]
cut, spindle = 0.0, False


def rows(vmax, step):
    k = max(2, math.ceil(2 * vmax / step) + 1)
    return [-vmax + i * 2 * vmax / (k - 1) for i in range(k)]


def row(u0, u1, v, z, f, fz):
    global cut, spindle
    L.extend([mv(f"G0 Z{ZS:.3f}"), mv(f"G0 {xy(u0 - 1.2, v)}"), mv(f"G0 {xy(u0, v)}")])
    if not spindle:
        L.extend(["M3 S8000", "G4 P5"]); spindle = True
    L.extend([mv(f"G1 Z{z:.3f} F{fz}"), mv(f"G1 {xy(u1, v)} F{f}")])
    cut += (u1 - u0) / f


# 1) tuki: alku uran kohdalla (terän reuna u --alku-reuna), rivit vapaan pään yli ilmaan
tu0, tu1 = a.alku_reuna + R, TU1 + R + 1.0
if a.tuki_loppu is not None:
    tu1 = a.tuki_loppu
levels, z = [], (hi if a.jo_z is None else a.jo_z)
while z - 0.1 > ZT + 0.05 + 1e-6:  # rouhinta 0,1 kerroksin
    z -= 0.1; levels.append((z, 1.2, 600))
if not levels or levels[-1][0] - (ZT + 0.05) > 0.005:
    levels.append((ZT + 0.05, 1.2, 600))
levels.append((ZT, a.viim_askel, a.viim_F))
if a.reunarivit is not None:
    levels = [(ZT, None, a.viim_F)]
for z, step, f in levels:
    L.append(f"(TUKI Z{z:.3f})")
    for v in ([-a.reunarivit, a.reunarivit] if a.reunarivit is not None else rows(a.vmax, step)):
        row(tu0, tu1, v, z, f, 150)
# 2) stopparin yläpinta: rivit stopparin takaosasta pintaan asti (reuna 0,2 pinnasta), syöksy muoviin 0,15
jo_p = a.jo_yla                     # stoppari ja pehmikkeet jo tasattu tähän (jatkoajo), muuten koko pino
for k in range(6, -1, -1):
    z = ZP + 0.15 * k
    if a.vain_tuki:
        break
    if jo_p is not None and z > jo_p - 0.01:
        continue
    L.append(f"(STOPPARI Z{z:.3f})")
    for v in rows(a.vmax, 1.2):
        row(ST0 + R + 0.9, -R - 0.2, v, z, 400, 100)
# 3) pehmikkeiden sisäosa
for k in range(4, -1, -1):
    z = ZP + 0.15 * k
    if a.vain_tuki:
        break
    if jo_p is not None and z > jo_p - 0.01:
        continue
    L.append(f"(PEHMIKKEET Z{z:.3f})")
    for v in sorted([-x for x in V_PEH] + list(V_PEH)):
        row(PE0 + R + 0.3, TU1 - R - 0.3, v, z, 500, 100)
L += [mv(f"G0 Z{ZS:.3f}"), "M5", "M30"]
bad = [t for t in L if len(t) > 70 or not t.isascii()]
assert not bad, bad[:3]
open(a.out, "w").write("\n".join(L) + "\n")
print(f"Pintasovite {len(pts)} pisteestä, suurin poikkeama {res:.4f}")
print(f"Tuki nyt {lo:.3f} … {hi:.3f} (vaihtelu {hi - lo:.3f}) -> ZT {ZT:.3f}, syvyys enintään {hi - ZT:.3f}")
print(f"Stoppari ja pehmikkeet -> {ZP:.3f} (latan uusi pinta {ZT + a.paksuus:.3f} - 1,0), siirrot Z {ZS:.3f}")
for n, (u, v) in {"tuen alku": (tu0, 0), "tuen loppu": (tu1, 0), "stopparin rivit": (ST0 + R + 0.9, 0),
                  "pehmikkeet": (PE0 + R + 0.3, 0)}.items():
    print(f"  {n}: X {to_m(u, v)[0]:.2f}")
print(f"Leikkuuaika noin {cut:.0f} min + siirrot, {len(L)} riviä -> {a.out}")

from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 14)
S, ox, oy = 9, 200, 330
P = lambda x, y: (ox + (x - a.paa) * S, oy - (y - yF) * S)
im = Image.new("RGB", (1000, 600), "white"); g = ImageDraw.Draw(im)
quad = lambda u0, u1, v0, v1: [P(*to_m(u, v)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
for sg in (1, -1):
    g.polygon(quad(PE0, TU1, sg * 15, sg * 26), fill="#cccccc", outline="#888888")
    g.polygon(quad(PE0, TU1, sg * 9.9, sg * 15), fill="#f2b0a8", outline="black")
g.polygon(quad(0, TU1, -9.7, 9.7), fill="#f3e2b0", outline="black")
g.polygon(quad(0, TU0, -9.7, 9.7), fill="#d8c48a", outline="black")
g.polygon(quad(ST0, 0, -9.7, 9.7), fill="#999999", outline="black")
for v in rows(a.vmax, 0.8):
    g.line([P(*to_m(tu0, v)), P(*to_m(tu1, v))], fill="#1f5fbf")
for v in rows(a.vmax, 1.2):
    g.line([P(*to_m(ST0 + R + 0.9, v)), P(*to_m(-R - 0.2, v))], fill="#2a8a2a", width=2)
for v in [-x for x in V_PEH] + list(V_PEH):
    g.line([P(*to_m(PE0 + R + 0.3, v)), P(*to_m(TU1 - R - 0.3, v)), ], fill="#b0201a", width=2)
c = P(*to_m(tu0, -a.vmax)); g.ellipse([c[0] - R * S, c[1] - R * S, c[0] + R * S, c[1] + R * S], outline="#1f5fbf", width=2)
for i, t in enumerate(["Sininen = tuen rivit, vihreä = stopparin yläpinta, punainen = pehmikkeet; ympyrä = terä ensimmäisellä rivillä",
                       f"Tuki {lo:.3f}…{hi:.3f} -> {ZT:.3f}; stoppari ja pehmikkeet -> {ZP:.3f}; siirrot Z {ZS:.3f}",
                       f"Stopparin pinta X {a.paa:.2f}, keskiviiva Y {yF:.3f} {a.rot:+.2f}°"]):
    g.text((10, 540 + i * 18), t, fill="black", font=F)
g.text((10, 10), "v7-tasaus ylhäältä (kone X oikealle, Y ylös)", fill="black", font=F)
im.save(a.out.replace(".nc", ".png"))
