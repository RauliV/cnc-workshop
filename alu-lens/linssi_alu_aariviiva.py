# Lens outline only, with a small end mill, after the pocket of linssi_alu.nc is done.
# usage: python3 linssi_alu_aariviiva.py <tool diameter, e.g. 1.5>
import math, sys
exec(open("linssi_alu.py").read().split("def f(v)")[0].replace("float(sys.argv[1]) if len(sys.argv) > 1 else 3.0", "3.0"))
D = float(sys.argv[1]); TR = D / 2
S, F, FP, DOC = 12000, 150, 50, 0.1
def f(v): s = f"{v:.3f}".rstrip("0").rstrip("."); return "0" if s in ("-0", "") else s
P = contour(TR)
G = [f"(ALU LENS OUTLINE ONLY, TOOL D{D:g} FLAT, AFTER THE POCKET)",
     "(G58: X0 Y0 = LENS CENTRE, Z0 = ORIGINAL BAR TOP. DO NOT PROBE THIS TOOL. SPINDLE ON, JOG 0.01 DOWN ONTO THE POCKET FLOOR AT X0 Y0 UNTIL IT JUST MARKS, THEN G10 L20 P5 Z(FLOOR+COMP))",
     f"(HELIX {DOC:g}/LAP, NO PLUNGES, F{F} S{S}, 2 TABS 0.3 THICK AT THE SHORT ENDS)",
     "G21 G17 G90 G94 G58", "G53 G0 Z-5", f"M3 S{S}", "G4 P3"]
TABW, TABT = 1.6, 0.3
ztab = -T + TABT
x0, y0 = P[0]
G += [f"G0 X{f(x0)} Y{f(y0)}", f"G0 Z{f(FLOOR + 0.3 + comp(x0, y0))}", f"G1 Z{f(FLOOR + comp(x0, y0))} F{FP}"]
# no plunges: continuous helix along the outline, DOC per lap, then one flat lap at the bottom
L = [math.dist(P[i], P[(i + 1) % len(P)]) for i in range(len(P))]; LAP = sum(L)
ZB = -T - 0.1
z, lap = FLOOR, 0
while True:
    ztop = z; zend = max(ZB, z - DOC); s_ = 0.0
    G.append(f"F{F // 2 if lap == 0 else F}")              # first lap at half feed
    for i, (x, y) in enumerate(P[1:] + [P[0]]):
        s_ += L[i]; zz = ztop + (zend - ztop) * s_ / LAP
        ontab = abs(y) < TABW / 2 + TR and abs(x) > SW
        G.append(f"G1 X{f(x)} Y{f(y)} Z{f((max(zz, ztab) if ontab else zz) + comp(x, y))}")
    z, lap = zend, lap + 1
    if z <= ZB + 1e-9: break
for x, y in P[1:] + [P[0]]:                                  # flat clean-up lap at full depth
    ontab = abs(y) < TABW / 2 + TR and abs(x) > SW
    G.append(f"G1 X{f(x)} Y{f(y)} Z{f((ztab if ontab else ZB) + comp(x, y))}")
G += [f"G0 Z{f(5 + max(CZ))}", "M5", "G53 G0 Z-5", "M30"]
name = f"linssi_alu_aariviiva_D{str(D).replace('.', '_')}.nc"
open(name, "w").write("\n".join(G) + "\n")
xs = [p[0] for p in P]; ys = [p[1] for p in P]
print(name, len(G), "lines; tool edge X", f(min(xs) - TR), f(max(xs) + TR), "Y", f(min(ys) - TR), f(max(ys) + TR))
