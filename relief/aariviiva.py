# Outline (R8, 3.175 flat, onion skin) and 45 deg chamfer (V90) for the Lex board, with Z compensation.
# usage: python3 aariviiva.py T zFL zFR zBL zBR
#   T   = board thickness (mm)
#   zXX = machine Z of the board top measured with ONE tool at G57 X3 Y3 (FL), X135 Y3 (FR), X3 Y93 (BL), X135 Y93 (BR)
# Every tool is then zeroed at G57 X3 Y3 (front-left frame): G10 L20 P4 Z0. Only the differences matter.
import math, sys
T, zFL, zFR, zBL, zBR = [float(v) for v in sys.argv[1:6]]
BW, BH, R = 138.0, float(sys.argv[6]) if len(sys.argv) > 6 else 96.0, 8.0   # BH = back edge of the outline (G57 Y)
SKIN, STEP, F_CUT, F_CH = 0.4, 1.0, 500, 600
CH = 1.5
def dz(x, y):          # bilinear surface offset relative to the zeroing point (X3, Y3)
    u = min(max((x - 3) / 132, 0), 1); v = min(max((y - 3) / 90, 0), 1)
    z = (1-u)*(1-v)*zFL + u*(1-v)*zFR + (1-u)*v*zBL + u*v*zBR
    return z - zFL
def outline(off, n_arc=16):
    """Closed rounded-rectangle path offset 'off' outward from the design edge, CCW from front-left straight."""
    r = R + off; pts = []
    corners = [(BW - R, R, -90), (BW - R, BH - R, 0), (R, BH - R, 90), (R, R, 180)]
    for cx, cy, a0 in corners:
        for k in range(n_arc + 1):
            a = math.radians(a0 + 90 * k / n_arc)
            pts.append((cx + r*math.cos(a), cy + r*math.sin(a)))
    pts.append(pts[0])
    return pts
def f(v): s = f"{v:.3f}".rstrip("0").rstrip("."); return "0" if s in ("-0", "") else s
def header(title, tool):
    return [f"({title})", f"(TOOL {tool})", "(G57, Z0 = BOARD TOP AT X3 Y3: G10 L20 P4 Z0)",
            f"(SURFACE COMP FL{zFL:g} FR{zFR:g} BL{zBL:g} BR{zBR:g})",
            "G21 G17 G90 G94 G57", "G0 Z5", "M3 S12000", "G4 P3"]
# 1) outline, conventional milling (CW around the outside), stepdown, ramp in along the first segment
P = outline(1.5875)[::-1]
depth = T - SKIN
levels = []; d = STEP
while d < depth - 1e-9: levels.append(d); d += STEP
levels.append(depth)
G = header(f"LEX OUTLINE R8, DEPTH {depth:g} ({SKIN:g} SKIN LEFT), {len(levels)} PASSES", "3.175 FLAT")
x0, y0 = P[0]
G += [f"G0 X{f(x0)} Y{f(y0)}", f"G0 Z{f(1 + dz(x0, y0))}"]
prev = 0.0
for lv in levels:
    G.append(f"(PASS Z-{lv:g})")
    for i, (x, y) in enumerate(P[1:], 1):
        zt = -(prev + (lv - prev) * min(1.0, i / 8)) + dz(x, y)    # ramp over the first 8 points
        G.append(f"G1 X{f(x)} Y{f(y)} Z{f(zt)} F{F_CUT}")
    prev = lv
G += ["G0 Z5", "M5", "G0 X-15 Y-15", "M30"]
open("levy_v2/lex6_aariviiva_R8_tasa3175.nc", "w").write("\n".join(G) + "\n")
# 2) chamfer with V90: tip runs on the design edge, two passes
P = outline(0.0, 24)[::-1]   # CW = conventional
G = header(f"LEX CHAMFER {CH:g} MM 45 DEG ALONG R8 OUTLINE", "V90 SHARP D6.22")
x0, y0 = P[0]
G += [f"G0 X{f(x0)} Y{f(y0)}", f"G0 Z{f(1 + dz(x0, y0))}"]
for c in (CH / 2, CH):
    G.append(f"G1 Z{f(-c + dz(x0, y0))} F150")
    for x, y in P[1:]:
        G.append(f"G1 X{f(x)} Y{f(y)} Z{f(-c + dz(x, y))} F{F_CH}")
G += ["G0 Z5", "M5", "G0 X-15 Y-15", "M30"]
open("levy_v2/lex7_viiste_V90.nc", "w").write("\n".join(G) + "\n")
print("comp range %.2f .. %.2f mm" % (min(0, zFR-zFL, zBL-zFL, zBR-zFL), max(0, zFR-zFL, zBL-zFL, zBR-zFL)))
