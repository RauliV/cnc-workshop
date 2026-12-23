"""Save point for GRBL work offsets.

1. Send $# in Candle, select the output lines and copy them (Cmd+C).
2. Run:  python3 tyokalut/tallenna_nollat.py [name]
   It reads the clipboard and writes tallennuspisteet/<date>_<name>.nc
3. To restore: open that file in Candle and run it. It only sends G10 L2 lines (no motion).
"""
import datetime, os, re, subprocess, sys

text = subprocess.run(["pbpaste"], capture_output=True, text=True).stdout
P = {"G54": 1, "G55": 2, "G56": 3, "G57": 4, "G58": 5, "G59": 6}
lines, found = [], {}
for m in re.finditer(r"\[(G5[4-9]|G92):([-0-9.]+),([-0-9.]+),([-0-9.]+)(?:,([-0-9.]+))?\]", text):
    found[m.group(1)] = [float(v) for v in m.groups()[1:] if v is not None]
if not any(k in found for k in P):
    sys.exit("No $# output found on the clipboard. Copy the [G54:...] ... lines first.")
name = sys.argv[1] if len(sys.argv) > 1 else "nollat"
stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
G = [f"(SAVE POINT {stamp} {name.upper()})", "(RESTORES G54-G59 WORK OFFSETS, NO MOTION)"]
for k, p in P.items():
    if k in found:
        v = found[k]
        axes = "XYZA"[:len(v)]
        G.append(f"G10 L2 P{p} " + " ".join(f"{a}{x:g}" for a, x in zip(axes, v)))
if found.get("G92") and any(abs(x) > 1e-9 for x in found["G92"]):
    G.append("(G92 WAS NOT ZERO WHEN SAVED - CLEARED HERE)")
G.append("G92.1")
G.append("M30")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tallennuspisteet", f"{stamp}_{name}.nc")
open(out, "w").write("\n".join(G) + "\n")
print("\n".join(G)); print("->", os.path.normpath(out))
