# Lower the whole frame by DEPTH with a 7 mm flat end mill (removes the gouge on the left frame).
# Drop-cutter on the v2 heightmap where the frame is lowered: target = min(h, TOP - DEPTH).
# Only frame bands are machined. Rows along +X only. G57, Z0 = original board top.
import array, math
W, H, X0, Y0, PX = 1460, 1040, -4.0, -4.0, 10.0
a = array.array('f'); a.frombytes(open("full_hmap2.f32", "rb").read())
TOP, BW, BH = 5.0, 138.0, 96.0
R, STEP, DS, F = 3.5, 5.0, 0.5, 900
PASSES = [-0.2, -0.4]
def h(xm, ym):
    c = min(W-1, max(0, int((xm - X0)*PX))); r = min(H-1, max(0, int((ym - Y0)*PX)))
    return a[r*W + c]
offs = [(i/PX, j/PX) for j in range(-35, 36) for i in range(-35, 36) if (i*i + j*j) <= 35*35]
def tip(xm, ym, depth):
    return max(depth, max(min(h(xm+dx, ym+dy), TOP + depth) for dx, dy in offs) - TOP)   # never below the skim plane
def f(v): s = f"{v:.3f}".rstrip("0").rstrip("."); return "0" if s in ("-0", "") else s
rows = []
y = -1.5
while y <= BH + 1.5 + 1e-9:
    full = y < 7 + R or y > BH - 7 - R          # top / bottom band: whole row
    segs = [(-R - 1, BW + R + 1)] if full else [(-R - 1, 7 + R), (BW - 7 - R, BW + R + 1)]
    rows.append((y, segs)); y += STEP
G = ["(LEX FRAME SKIM, 7 MM FLAT, FRAME LOWERED 0.4 MM IN 2 PASSES)",
     "(G57: X0 Y0 = DESIGN FRONT-LEFT, Z0 = ORIGINAL BOARD TOP)",
     "(ROWS ALONG +X ONLY, RETURN IN THE AIR)",
     "G21 G17 G90 G94 G57", "G0 Z5", "M3 S12000", "G4 P3"]
for depth in PASSES:
    G.append(f"(PASS {depth:g})")
    for y, segs in rows:
        Y = BH - y
        for x0, x1 in segs:
            pts = []; x = x0
            while x <= x1 + 1e-9: pts.append((x, tip(x, y, depth))); x += DS
            G += [f"G0 X{f(pts[0][0])} Y{f(Y)}", "G0 Z1", f"G1 Z{f(pts[0][1])} F300", f"F{F}"]
            last = pts[0][1]
            for k in range(1, len(pts)):
                xk, zk = pts[k]; zp = pts[k-1][1]
                if abs(zk - last) > 0.005 or k == len(pts) - 1:
                    if abs(zp - last) > 0.005 or True:
                        G.append(f"G1 X{f(pts[k-1][0])} Z{f(zp)}")
                    if zk < zp - 0.2: G.append(f"G1 X{f(xk)} Z{f(zp)}")
                    elif zk > zp + 0.2: G.append(f"G1 X{f(pts[k-1][0])} Z{f(zk)}")
                    G.append(f"G1 X{f(xk)} Z{f(zk)}"); last = zk
            G.append("G0 Z1")
G += ["G0 Z5", "M5", "G0 X0 Y-15", "M30"]
open("levy_v2/lex2b_kehyksen_tasoitus_tasa7.nc", "w").write("\n".join(G) + "\n")
zs = [float(l.split("Z")[1].split()[0]) for l in G if l.startswith("G1") and "Z" in l]
print(len(G), "lines, min Z", min(zs), "max Z", max(zs))
