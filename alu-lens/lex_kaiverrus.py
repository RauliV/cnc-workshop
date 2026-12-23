# "Lex" inlay pocket for the alu lens with the V30 (tip 0.1): raster rows, cutting only in +X, rows only in +Y,
# every row entered with a 1 mm lead in +X, so the ~0.85 mm backlash never flips while cutting.
# Layout from the inlay plan (2026-11-03): Brush Script, L 3.2 mm, "ex" 1.5 x, stroke +0.12 mm per side,
# arc R12 at 20 deg, top right corner of the lens, about 0.8 mm from the top and right edges.
# Pocket top edge = the letter shape; the 15 deg flank makes the floor about 0.08 mm smaller per side at 0.3 deep.
# usage: python3 lex_kaiverrus.py [koe] [from to]   e.g. "0 0" (tip just touching), "0 0.1", "0.1 0.2"
#        koe = same pocket on the bar top at G58 X30. Each run starts at the depth the previous one reached.
# Writes lex_kaiverrus_<to>.nc (or lex_koe_<to>.nc) and a preview png.
import math, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

args = sys.argv[1:]
KOE = "koe" in args
OHUT = "ohut" in args                              # plain engraving: letters as drawn, no emboldening for an inlay
args = [t for t in args if t not in ("koe", "ohut")]
D_FROM, D_TO = (float(args[0]), float(args[1])) if len(args) >= 2 else (0.0, 0.3)
FONT = "/System/Library/Fonts/Supplemental/Brush Script.ttf"
LHT, EXS, BOLD, GAP, RB, PHI, MMIN = 3.2, 1.5, 0.12, 0.5, 12.0, 20.0, 0.8
if OHUT: BOLD = 0.0
DEPTH, DOC, STEP, LEAD = 0.30, 0.03, 0.08, 1.0
TIP, TAN = 0.05, math.tan(math.radians(15))        # tip radius, flank slope of the V30
S, F, FP = 12000, 60, 30
FLOOR = -2.2                                       # lens floor in G58, as in linssi_alu.py
PX = 150                                           # letter raster, px/mm
RES = 0.01                                         # pocket grid, mm

# lens outline, same as linssi_alu.py (unrolled flat pattern, G58 X = s, Y = y)
RC, LW, LH = 20.0, 30.0, 12.0
SW = RC * math.asin(LW / 2 / RC)
NW, ND, CR = 9.0, 4.5, 4.0
def outline(s, y):
    qx, qy = np.abs(s) - (SW - CR), np.abs(y) - (LH / 2 - CR)
    rr = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - CR
    top, bot = -LH / 2 + ND - NW / 2, -LH / 2 - 10
    cy = np.minimum(np.maximum(y, bot), top)
    return np.maximum(rr, -(np.hypot(s, y - cy) - NW / 2))

def disc(d, px):
    r = max(1, int(round(d * px / 2))); y, x = np.mgrid[-r:r + 1, -r:r + 1]; return (x * x + y * y <= r * r).astype(float)
def conv(a, k):
    s = [a.shape[0] + k.shape[0], a.shape[1] + k.shape[1]]
    R = np.fft.irfft2(np.fft.rfft2(a, s) * np.fft.rfft2(k, s), s)
    y, x = k.shape[0] // 2, k.shape[1] // 2; return R[y:y + a.shape[0], x:x + a.shape[1]]
def dil(a, d, px): return conv(a.astype(float), disc(d, px)) > 0.5
def ero(a, d, px): k = disc(d, px); return conv(a.astype(float), k) > k.sum() - 0.5

def compose():
    """L at height LHT, 'ex' EXS times the L font size on the same baseline, GAP between them, then emboldened."""
    ref = ImageFont.truetype(FONT, 400); b = ref.getbbox("L"); sz = 400 * LHT * PX / (b[3] - b[1])
    F1, F2 = ImageFont.truetype(FONT, int(sz)), ImageFont.truetype(FONT, int(sz * EXS))
    W, H, base = 3000, 1500, 1000
    def draw(F, t):
        im = Image.new("L", (W, H), 0); ImageDraw.Draw(im).text((100, base), t, font=F, fill=255, anchor="ls")
        return np.array(im) > 127
    aL, ex0 = draw(F1, "L"), draw(F2, "ex")
    gapd = dil(aL, GAP, PX)
    xs = next(x for x in range(0, 1900, 3) if not (np.roll(ex0, x, axis=1) & gapd).any())
    a = aL | np.roll(ex0, xs, axis=1)
    if BOLD > 0: a = dil(a, 2 * BOLD, PX)
    ys, xx = np.nonzero(a); return a[ys.min():ys.max() + 1, xx.min():xx.max() + 1]

def fit(a):
    """Arc centre so that the top and right margins are equal and every point is at least MMIN inside the lens."""
    h, w = a.shape; wm = w / PX
    ys, xs = np.nonzero(a); idx = np.random.RandomState(1).choice(len(ys), 3000, replace=False); ys, xs = ys[idx], xs[idx]
    th = math.radians(PHI) + (xs / PX - wm / 2) / RB; r = RB + (h - ys) / PX; best = None
    for cx in np.arange(-8, 16, 0.04):
        Sx = cx + r * np.sin(th); rg = SW - Sx.max()
        if rg < MMIN or rg > 3: continue
        for cy in np.arange(-26, 2, 0.04):
            Y = cy + r * np.cos(th); tg = LH / 2 - Y.max()
            if abs(tg - rg) > 0.03 or outline(Sx, Y).max() > -MMIN: continue
            if best is None or tg + rg < best[0]: best = (tg + rg, (cx, cy), tg, rg)
    return best, wm

a = compose()
best, wm = fit(a)
_, (cx, cy), tg, rg = best
h, w = a.shape

# letters mapped onto the lens grid (G58 coordinates)
X0, X1, Y0, Y1 = 5.0, SW, -1.0, LH / 2
gx = np.arange(X0, X1, RES); gy = np.arange(Y0, Y1, RES)
XX, YY = np.meshgrid(gx, gy)
dx, dy = XX - cx, YY - cy
u = (np.arctan2(dx, dy) - math.radians(PHI)) * RB + wm / 2; v = np.hypot(dx, dy) - RB
j = np.floor(u * PX).astype(int); i = h - 1 - np.floor(v * PX).astype(int)
ok = (i >= 0) & (i < h) & (j >= 0) & (j < w)
M = np.zeros(XX.shape, bool); M[ok] = a[i[ok], j[ok]]
assert outline(XX[M], YY[M]).max() <= -MMIN + 0.02, "letters too close to the lens edge"
SHIFT = (30.0 - (XX[M].min() + XX[M].max()) / 2, -(YY[M].min() + YY[M].max()) / 2) if KOE else (0.0, 0.0)

# surface compensation, same file and formula as linssi_alu.py
PXC, PYC = 17.0, 6.5
CZ = [float(t) for t in open("korkeudet.txt").read().split()[:4]] if os.path.exists("korkeudet.txt") else [0, 0, 0, 0]
def comp(x, y):
    uu, vv = (x + PXC) / (2 * PXC), (y + PYC) / (2 * PYC)
    return (1 - vv) * ((1 - uu) * CZ[0] + uu * CZ[1]) + vv * ((1 - uu) * CZ[2] + uu * CZ[3])
BASE = 0.0 if KOE else FLOOR
def surf(x, y): return BASE + comp(x, y)
REF = (30.0, 0.0) if KOE else (0.0, 0.0)          # Z is set by probing the surface here

def f(t): s_ = f"{t:.3f}".rstrip("0").rstrip("."); return "0" if s_ in ("-0", "") else s_
name = ("lex_koe_" if KOE else "lex_ohut_" if OHUT else "lex_kaiverrus_") + f"{D_TO:.1f}".replace(".", "_")
G = [f"(LEX POCKET, V30 TIP 0.1, DEPTH {f(D_FROM)} TO {f(D_TO)}, LAYERS {DOC}, ROWS {STEP} +X ONLY)",
     f"(G58. Z: PROBE THE {'BAR TOP' if KOE else 'LENS FLOOR'} AT X{f(REF[0])} Y{f(REF[1])} WITH THIS TOOL, "
     f"THAT POINT = Z{f(surf(*REF))})",
     "G21 G17 G90 G94 G58", "G53 G0 Z-5", f"M3 S{S}", "G4 P3"]
ZHI = max(CZ) + 1.0                               # above the unfaced bar top, so every rapid is clear
G.append(f"G0 Z{f(ZHI)}")
mx, my = SHIFT
pos = None
def seg(x0, x1, y, z_rel):                        # +X cut with Z comp every 0.5 mm
    n = max(1, math.ceil((x1 - x0) / 0.5))
    for k in range(1, n + 1):
        x = x0 + (x1 - x0) * k / n
        G.append(f"G1 X{f(x + mx)} Z{f(surf(x + mx, y + my) + z_rel)}" + (f" F{F}" if k == 1 else ""))
rows = np.arange(0, len(gy), int(round(STEP / RES)))
if D_TO <= D_FROM + 1e-9: depths = [D_TO]
else:
    depths = list(np.arange(D_FROM + DOC, D_TO - 1e-9, DOC)) + [D_TO]
d_prev, cutlen, layers = D_FROM, 0.0, 0
paths = []
for d in depths:
    d = float(d); layers += 1
    Rg = ero(M, 2 * (TIP + d * TAN), 1 / RES)      # where the tip centre may go without cutting past the top edge
    G.append(f"(LAYER {layers}: {f(d)} DEEP)")
    first = True
    for iy in rows:
        row = Rg[iy]
        if not row.any(): continue
        y = gy[iy]
        e = np.diff(np.concatenate(([0], row.astype(int), [0])))
        for js, je in zip(np.nonzero(e == 1)[0], np.nonzero(e == -1)[0] - 1):
            xs_, xe_ = gx[js], gx[je]
            if first:                              # come in from -Y and -X so both axes start loaded the same way
                G.append(f"G0 X{f(xs_ - LEAD + mx)} Y{f(y - LEAD + my)}")
                G.append(f"G0 Z{f(surf(xs_ + mx, y + my) + 0.1)}")
                G.append(f"G0 Y{f(y + my)}"); first = False
            elif pos is None or pos[1] != y or xs_ < pos[0]:
                G.append(f"G0 X{f(xs_ - LEAD + mx)} Y{f(y + my)}")
            G.append(f"G0 X{f(xs_ + mx)}")
            G.append(f"G0 Z{f(surf(xs_ + mx, y + my) - d_prev + 0.05)}")
            G.append(f"G1 Z{f(surf(xs_ + mx, y + my) - d)} F{FP}")
            if xe_ > xs_: seg(xs_, xe_, y, -d)
            G.append(f"G0 Z{f(surf(xe_ + mx, y + my) + 0.1)}")
            pos = (xe_, y); cutlen += xe_ - xs_ + 0.0; paths.append((d, xs_, xe_, y))
    d_prev = d
    G.append(f"G0 Z{f(ZHI)}"); pos = None
G += [f"G0 Z{f(ZHI + 4)}", "M5", "G53 G0 Z-5", "M30"]
open(name + ".nc", "w").write("\n".join(G) + "\n")

# preview: letters, lens edge, deepest layer reach
sc = 60; W_, H_ = int((X1 - X0) * sc), int((Y1 - Y0) * sc)
img = Image.new("RGB", (W_, H_), (235, 236, 238)); px = img.load()
Ms = np.array(Image.fromarray((M[::-1] * 255).astype(np.uint8)).resize((W_, H_))) > 127
for yy, xx in zip(*np.nonzero(Ms)): px[int(xx), int(yy)] = (200, 160, 70)
dr = ImageDraw.Draw(img)
for (dd, xs_, xe_, y) in paths:
    if dd >= D_TO - 1e-9:
        dr.line([((xs_ - X0) * sc, (Y1 - y) * sc), ((xe_ - X0) * sc, (Y1 - y) * sc)], fill=(30, 30, 30))
for xx in range(W_):
    for yy in range(H_):
        o = outline(np.array(X0 + xx / sc), np.array(Y1 - yy / sc))
        if abs(o) < 0.6 / sc * 3: px[xx, yy] = (60, 90, 140)
img.save(name + ".png")
print(f"{name}.nc {len(G)} lines, {layers} layers, cut {cutlen / 1000:.2f} m (~{cutlen / F:.0f} min at F{F} + moves) | "
      f"text {wm:.2f} x {h / PX:.2f} mm, top {tg:.2f} right {rg:.2f} | X {XX[M].min() + mx:.2f}..{XX[M].max() + mx:.2f} "
      f"Y {YY[M].min() + my:.2f}..{YY[M].max() + my:.2f} | Z ref X{f(REF[0])} Y{f(REF[1])} = {surf(*REF):.4f}")
