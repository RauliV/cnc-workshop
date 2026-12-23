# Export a heightmap (mm above background, board top = 4) of a board region, same mapping as tavoite.py.
import array, math, sys
SW, SH, SS = 1298, 1600, 15.084906
src = array.array('f'); src.frombytes(open("x_VIZG_big.png.f32", "rb").read())
CX0, CY0, CX1, CY1 = 0, 0, 720, 720
FIT_H, BH, BW = 620, 96, 138
SC = BH / (FIT_H/SS); DY = 6.0; NOSE_X = 129.0
FR, TOP = 7.0, 4.0
zs = [src[y*SW+x] for y in range(0, 620) for x in range(0, 720) if not math.isnan(src[y*SW+x])]
zmin, zmax = min(zs), max(zs)
X0, Y0, X1, Y1, PX = [float(a) for a in sys.argv[1:6]]   # board mm (y from top), px per mm
W, H = int(round((X1-X0)*PX)), int(round((Y1-Y0)*PX))
out = array.array('f', [0.0]*(W*H))
for r in range(H):
    ym = Y0 + (r + 0.5)/PX
    for c in range(W):
        xm = X0 + (c + 0.5)/PX
        h = TOP if (xm < FR or xm > BW-FR or ym < FR or ym > BH-FR) else 0.0
        if xm < 0 or xm > BW or ym < 0 or ym > BH:
            out[r*W+c] = TOP; continue
        u = (NOSE_X - xm)/SC*SS; v = (ym + DY)/SC*SS
        if 0 <= u < CX1 and 0 <= v < CY1:
            s = src[int(v)*SW + int(u)]
            if not math.isnan(s): h = min(TOP, 0.6 + 3.4*((s - zmin)/(zmax - zmin))**0.8)
        out[r*W+c] = h
open(sys.argv[6], "wb").write(out.tobytes())
print(W, H)
