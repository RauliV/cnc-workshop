# One probe file for the alu lens. The 3.175 bit is the probe (ground clip on the bar, pads insulate the jaws).
# Pads must be at least 0.5 mm below the bar top.
# Before: jog the bit over the estimated lens centre, G58 Z0 within ~2 mm of the bar top (first probe goes from Z3 to Z-2.5)
# Then run probaus.nc and paste every [PRB:...] line to Claude.
# Order: 1) Z at the centre -> sets G58 Z0 there  2) edges at X-15 and X+15 only with EDGES = True, tip 0.25 below the top
#        (off now: the soft jaws cover both edges, G58 Y comes from the front-left corner instead)
#        3) Z at the 4 corners X+-17 Y+-6.5 (for the surface compensation)
R, W = 3.175 / 2, 20.0
EDGES = False
YS, YT, ZE = W / 2 + R + 1.5, W / 2 + R - 2.5, -0.25      # edge probe start / target / tip height
G = ["(PROBE: CENTRE Z, " + ("FRONT EDGE AT X-15 AND X15, " if EDGES else "") + "4 CORNER Z. NO SPINDLE.)", "G21 G90 G58", "M5", "G53 G0 Z-5",
     "G0 X0 Y0", "G0 Z3", "G38.2 Z-2.5 F40", "G90", "G10 L20 P5 Z0", "G0 Z1"]
for x in ((-15, 15) if EDGES else ()):
    for sy in (-1,):
        G += [f"(EDGE X{x} Y{'-' if sy < 0 else '+'})", f"G0 X{x} Y{sy * YS:.3f}",
              f"G38.3 Z{ZE} F60",                      # down with G38.3: stops (no alarm) if Y is so far off that it lands on the bar
              f"G38.2 Y{sy * YT:.3f} F40", "G90",      # ALARM:4 here = it landed on the bar, ALARM:5 = edge further than 4 mm
              f"G0 Y{sy * YS:.3f}", "G0 Z1"]
for x, y in [(-17, -6.5), (17, -6.5), (-17, 6.5), (17, 6.5)]:
    G += [f"G0 X{x} Y{y}", "G38.2 Z-1 F40", "G90", "G0 Z1"]
G += ["G53 G0 Z-5", "G0 X0 Y0", "M30"]
open("probaus.nc", "w").write("\n".join(G) + "\n")
print("probaus.nc", len(G), "lines; edge start Y", f"{YS:.2f}", "target", f"{YT:.2f}", "tip Z", ZE)
