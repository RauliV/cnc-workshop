# Extra outline passes (same R8 path, same Z comp) to cut deeper step by step: one file per depth.
import math, sys
exec(open("aariviiva.py").read().split("# 1) outline")[0].replace("sys.argv[1:6]", "['10','-69.8','-69.6','-69.5','-69.4']").replace("float(sys.argv[6]) if len(sys.argv) > 6 else 96.0", "92.6"))
P = outline(1.5875)[::-1]
for d in [float(v) for v in sys.argv[1:]]:
    G = header(f"LEX OUTLINE R8 EXTRA PASS DEPTH {d:g} (BACK EDGE Y92.6)", "3.175 FLAT")
    x0, y0 = P[0]
    G += [f"G0 X{f(x0)} Y{f(y0)}", f"G0 Z{f(1 + dz(x0, y0))}", f"G1 Z{f(-(d - 1.5) + dz(x0, y0))} F300"]
    for i, (x, y) in enumerate(P[1:], 1):
        zt = -((d - 1.5) + 1.5 * min(1.0, i / 8)) + dz(x, y)        # ramp the last 1.5 mm in
        G.append(f"G1 X{f(x)} Y{f(y)} Z{f(zt)} F{F_CUT}")
    G += ["G0 Z5", "M5", "G0 X-15 Y-15", "M30"]
    name = f"levy_v2/lex6_lisa_{str(d).replace('.', '_')}.nc"
    open(name, "w").write("\n".join(G) + "\n"); print(name)
