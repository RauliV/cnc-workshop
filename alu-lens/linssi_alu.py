# Flat (unrolled) aluminium lens for the statue goggles from 3 x 20 flat bar, then bent around D40.
# usage: python3 linssi_alu.py [bar thickness, default 3.0] [bar angle in degrees, + = right end toward Y+]
# G58: X0 Y0 = lens centre on the bar, Z0 = bar top (probed). Lens width along X, nose notch toward Y-.
# 1) face 0.2  2) thin the lens area down to a 0.8 floor  3) cut the outline through the floor with 2 tabs.
import math, sys
T = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
ROT = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0   # bar angle vs the X axis, degrees, + = right end further back (Y+)
LT = 0.8                          # lens thickness
RC, LW, LH = 20.0, 30.0, 12.0     # same as lasit.swift (scale 1)
SW = RC * math.asin(LW / 2 / RC)  # half of the unrolled width
NW, ND, CR = 9.0, 4.5, 4.0        # nose notch width / depth, corner radius
TR = 3.175 / 2
S, F, FP, DOC = 9000, 300, 100, 0.15
DOC_LAST = 0.08                   # light last pass to the floor
F_SLOT = 150                      # first row of every layer is a full-width slot: half feed
FLOOR = -(T - LT)
def outline(x, y):                # signed distance of the unrolled lens outline (same shape as lasit.swift)
    qx, qy = abs(x) - (SW - CR), abs(y) - (LH / 2 - CR)
    rr = math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - CR
    top, bot = -LH / 2 + ND - NW / 2, -LH / 2 - 10
    cy = min(max(y, bot), top)
    n = math.hypot(x, y - cy) - NW / 2
    return max(rr, -n)
def contour(off, h=0.05):         # marching squares on outline - off = 0, returns one closed loop
    xs = [-SW - 6 + i * h for i in range(int((2 * SW + 12) / h))]
    ys = [-LH / 2 - 6 + j * h for j in range(int((LH + 12) / h))]
    g = [[outline(x, y) - off for x in xs] for y in ys]
    segs = []
    def ip(p, q, a, b): t = a / (a - b); return (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            c = [(xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])]
            v = [g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]]
            pts = [ip(c[k], c[(k + 1) % 4], v[k], v[(k + 1) % 4]) for k in range(4) if (v[k] < 0) != (v[(k + 1) % 4] < 0)]
            if len(pts) == 2: segs.append((pts[0], pts[1]))
    key = lambda p: (round(p[0], 3), round(p[1], 3))
    ends = {}
    for idx, (a_, b_) in enumerate(segs):
        ends.setdefault(key(a_), []).append(idx); ends.setdefault(key(b_), []).append(idx)
    used = [False] * len(segs)
    loops = []
    for start in range(len(segs)):
        if used[start]: continue
        used[start] = True
        loop = [segs[start][0], segs[start][1]]
        while True:
            k = key(loop[-1]); nxt_i = None
            for idx in ends.get(k, []):
                if not used[idx]: nxt_i = idx; break
            if nxt_i is None: break
            used[nxt_i] = True
            a_, b_ = segs[nxt_i]
            loop.append(b_ if key(a_) == k else a_)
        loops.append(loop)
    loop = max(loops, key=len)
    out = [loop[0]]                 # thin to ~0.2 mm spacing
    for p in loop[1:]:
        if math.dist(p, out[-1]) >= 0.2: out.append(p)
    a = sum(out[i][0] * out[(i + 1) % len(out)][1] - out[(i + 1) % len(out)][0] * out[i][1] for i in range(len(out)))
    return out if a < 0 else out[::-1]            # clockwise = conventional milling outside
# optional surface compensation: korkeudet.txt = "zFL zFR zBL zBR", bar top Z in G58 at X-+PX, Y-+PY (F = Y-)
import os
PX, PY = 17.0, 6.5
CZ = [float(v) for v in open("korkeudet.txt").read().split()[:4]] if os.path.exists("korkeudet.txt") else [0, 0, 0, 0]
def comp(x, y):                   # bilinear, extrapolates outside the probed rectangle
    u, v = (x + PX) / (2 * PX), (y + PY) / (2 * PY)
    return (1 - v) * ((1 - u) * CZ[0] + u * CZ[1]) + v * ((1 - u) * CZ[2] + u * CZ[3])
def f(v): s = f"{v:.3f}".rstrip("0").rstrip("."); return "0" if s in ("-0", "") else s
G = [f"(ALU LENS, ONE TOOL: FACE + THIN TO FLOOR + OUTLINE FROM THE FLOOR)",
     f"(LENS FLAT PATTERN {2*SW:.1f} X {LH:g}, {LT:g} THICK, FROM {T:g} MM BAR)",
     "(TOOL 3.175 2-FLUTE FLAT, ALUMINIUM, LUBRICATE)",
     "(G58: X0 Y0 = LENS CENTRE, Z0 = BAR TOP; SACRIFICIAL BOARD BELOW)",
     "G21 G17 G90 G94 G58", "G53 G0 Z-5", f"M3 S{S}", "G4 P3"]
# area to clear: big enough for the 3.175 outline path (lens + full tool diameter + 0.3), so one tool does everything
AX, AY = SW + 2 * TR + 0.3, LH / 2 + 2 * TR + 0.3
STEP = 1.2
STEP_LAST = 0.4                   # floor pass: a tilted bar leaves steps of stepover x slope across the rows
pos = [0.0, 0.0, 0.0]
def mv(x, y, z, feed=None, seg=1.0):  # G1 in compensated Z, split into <= seg mm pieces
    n = max(1, math.ceil(math.dist(pos[:2], (x, y)) / seg))
    for i in range(1, n + 1):
        t = i / n; px, py, pz = pos[0] + (x - pos[0]) * t, pos[1] + (y - pos[1]) * t, pos[2] + (z - pos[2]) * t
        G.append(f"G1 X{f(px)} Y{f(py)} Z{f(pz + comp(px, py))}" + (f" F{feed}" if feed and i == 1 else ""))
    pos[:] = [x, y, z]
def rapid(x, y, z):
    G.append(f"G0 X{f(x)} Y{f(y)}"); G.append(f"G0 Z{f(z + comp(x, y))}"); pos[:] = [x, y, z]
def raster(z, step=STEP):
    G.append(f"(CLEAR AREA Z{f(z)})")
    # ramp in INSIDE the area (previous layer is already cleared), never outside it
    # long shallow ramp (10 mm) from just above the previous floor
    G.append(f"G0 Z{f(1 + max(CZ))}"); rapid(-AX + TR + 10, -AY + TR, z + DOC + 0.1 if z < -0.2 else 0.3)
    mv(-AX + TR, -AY + TR, z, FP)
    y, fwd, first = -AY + TR, True, True
    while y <= AY - TR + 1e-9:
        mv(AX - TR if fwd else -AX + TR, y, z, F_SLOT if first else F); first = False
        y2 = y + step
        if y2 > AY - TR + 1e-9 and y < AY - TR - 1e-6: y2 = AY - TR
        if y2 > AY - TR + 1e-9: break
        mv(pos[0], y2, z, F); y, fwd = y2, not fwd
    G.append(f"G0 Z{f(1 + max(CZ))}")
z = -0.2
raster(z)                                     # facing
while z > FLOOR + 1e-9:
    z = max(FLOOR, z - DOC)
    if z - FLOOR < DOC_LAST: z = FLOOR + DOC_LAST if z - FLOOR > 0.02 else FLOOR
    raster(z, STEP_LAST if z == FLOOR else STEP)
# outline with the same tool, starting from the pocket floor: helix 0.2 / lap, no plunges, 2 tabs at the short ends
P = contour(TR)
ODOC, OF, TABW, TABT = 0.2, 150, 2.0, 0.3
ZB, ztab = -T - 0.1, -T + TABT
L = [math.dist(P[i], P[(i + 1) % len(P)]) for i in range(len(P))]; LAP = sum(L)
x0, y0 = P[0]
G.append("(OUTLINE, SAME TOOL, FROM THE FLOOR DOWN 0.2 / LAP)")
G.append(f"G0 Z{f(1 + max(CZ))}"); G.append(f"G0 X{f(x0)} Y{f(y0)}"); G.append(f"G0 Z{f(FLOOR + 0.3 + comp(x0, y0))}")
G.append(f"G1 Z{f(FLOOR + comp(x0, y0))} F{FP}")
def onTab(x, y): return abs(y) < TABW / 2 + TR and abs(x) > SW
z, lap = FLOOR, 0
while z > ZB + 1e-9:
    ztop, zend, s_ = z, max(ZB, z - ODOC), 0.0
    G.append(f"F{OF // 2 if lap == 0 else OF}")
    for i, (x, y) in enumerate(P[1:] + [P[0]]):
        s_ += L[i]; zz = ztop + (zend - ztop) * s_ / LAP
        G.append(f"G1 X{f(x)} Y{f(y)} Z{f((max(zz, ztab) if onTab(x, y) else zz) + comp(x, y))}")
    z, lap = zend, lap + 1
for x, y in P[1:] + [P[0]]:
    G.append(f"G1 X{f(x)} Y{f(y)} Z{f((ztab if onTab(x, y) else ZB) + comp(x, y))}")
G += [f"G0 Z{f(5 + max(CZ))}", "M5", "G53 G0 Z-5", "M30"]
import re
def rot(line):                    # rotate every X/Y pair about G58 X0 Y0 so the lens follows the bar
    mx, my = re.search(r"X(-?[\d.]+)", line), re.search(r"Y(-?[\d.]+)", line)
    if not (mx and my) or line.startswith("("): return line
    x, y, a = float(mx.group(1)), float(my.group(1)), math.radians(ROT)
    xr, yr = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
    return re.sub(r"Y-?[\d.]+", "Y" + f(yr), re.sub(r"X-?[\d.]+", "X" + f(xr), line))
G = [rot(l) for l in G]
G.insert(1, f"(ROTATED {ROT:g} DEG TO FOLLOW THE BAR)")
# two files so the engraving can go in between while the lens is still part of the bar
cut = next(i for i, l in enumerate(G) if l.startswith("(OUTLINE"))
head = G[:G.index("G4 P3") + 1]
part1 = G[:cut] + [f"G0 Z{f(5 + max(CZ))}", "M5", "G53 G0 Z-5", "M30"]
part2 = head + G[cut:]
open("linssi_alu_1_ohennus.nc", "w").write("\n".join(part1) + "\n")
open("linssi_alu_2_aariviiva.nc", "w").write("\n".join(part2) + "\n")
print("comp", CZ, "|", len(part1), "+", len(part2), "lines; floor Z", f(FLOOR), "; outline to Z", f(-T - 0.1), "; tool reaches X", f(-AX), f(AX), "Y", f(-AY), f(AY))
