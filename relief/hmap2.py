# Bas-relief heightmap with detail enhancement: compressed overall form + amplified local detail.
# usage: hmap2.py X0 Y0 X1 Y1 PX out.f32 [preview.png]   (board mm, y from the board top edge)
import array, math, sys, zlib, struct
SW, SH, SS = 1298, 1600, 15.084906
src = array.array('f'); src.frombytes(open("x_VIZG_big.png.f32", "rb").read())
CW, CH = 720, 720                       # source crop (px)
FIT_H, BH, BW = 620, 96, 138
SC = BH / (FIT_H/SS); DY = 6.0; NOSE_X = 129.0
FR, TOP = 7.0, 5.0                      # frame width, relief depth (mm)
BASE_LO, BASE_HI = 0.8, 3.6             # overall form range above background
G_MID, G_FINE, CLIP = 1.0, 2.5, 1.6       # mid / fine detail gains (board mm per model mm), soft clip
SIGMA_MM = 5.0                          # low-pass size on the board
# crop + mask
s = [0.0]*(CW*CH); m = [0.0]*(CW*CH)
for y in range(CH):
    for x in range(CW):
        v = src[y*SW + x]
        if not math.isnan(v): s[y*CW+x] = v; m[y*CW+x] = 1.0
# normalized box blur x3 ~ gaussian
def box(a, r):
    out = [0.0]*(CW*CH)
    for y in range(CH):                      # horizontal
        row = a[y*CW:(y+1)*CW]; acc = [0.0]*(CW+1)
        for x in range(CW): acc[x+1] = acc[x] + row[x]
        for x in range(CW):
            x0, x1 = max(0, x-r), min(CW, x+r+1); out[y*CW+x] = acc[x1] - acc[x0]
    out2 = [0.0]*(CW*CH)
    for x in range(CW):                      # vertical
        acc = [0.0]*(CH+1)
        for y in range(CH): acc[y+1] = acc[y] + out[y*CW+x]
        for y in range(CH):
            y0, y1 = max(0, y-r), min(CH, y+r+1); out2[y*CW+x] = acc[y1] - acc[y0]
    return out2
r = max(1, int(SIGMA_MM/SC*SS/1.7))
sm = [s[i]*m[i] for i in range(CW*CH)]; mm = m[:]
for _ in range(3): sm = box(sm, r); mm = box(mm, r)
low = [sm[i]/mm[i] if mm[i] > 1e-6 else 0.0 for i in range(CW*CH)]
r1 = max(1, int(1.0/SC*SS/1.7))
sm = [s[i]*m[i] for i in range(CW*CH)]; mm = m[:]
for _ in range(3): sm = box(sm, r1); mm = box(mm, r1)
mid = [sm[i]/mm[i] if mm[i] > 1e-6 else 0.0 for i in range(CW*CH)]
vals = [low[i] for i in range(CW*CH) if m[i] and (i // CW) < FIT_H]
lmin, lmax = min(vals), max(vals)
def height(u, v):
    i = int(v)*CW + int(u)
    if not m[i]: return None
    t = (low[i] - lmin)/(lmax - lmin)
    base = BASE_LO + (BASE_HI - BASE_LO)*min(1, max(0, t))**0.8
    d = G_MID*(mid[i] - low[i]) + G_FINE*(s[i] - mid[i]); d = CLIP*math.tanh(d/CLIP)
    return min(TOP, max(0.3, base + d))
X0, Y0, X1, Y1, PX = [float(a) for a in sys.argv[1:6]]
W, H = int(round((X1-X0)*PX)), int(round((Y1-Y0)*PX))
out = array.array('f', [0.0]*(W*H))
for rr in range(H):
    ym = Y0 + (rr + 0.5)/PX
    for c in range(W):
        xm = X0 + (c + 0.5)/PX
        if xm < 0 or xm > BW or ym < 0 or ym > BH: out[rr*W+c] = TOP; continue
        hh = TOP if (xm < FR or xm > BW-FR or ym < FR or ym > BH-FR) else 0.0
        u = (NOSE_X - xm)/SC*SS; v = (ym + DY)/SC*SS
        if 0 <= u < CW and 0 <= v < CH:
            g = height(u, v)
            if g is not None: hh = g
        out[rr*W+c] = hh
open(sys.argv[6], "wb").write(out.tobytes())
print(W, H, "r", r)
if len(sys.argv) > 7:                        # realistic preview: light 35 deg high from top-left
    L = (-0.55, -0.55, 0.63); n0 = math.sqrt(sum(a*a for a in L)); L = [a/n0 for a in L]
    rows = []
    for y in range(H):
        row = bytearray()
        for x in range(W):
            i = y*W+x
            gx = (out[i+1 if x < W-1 else i] - out[i-1 if x else i])*PX/2
            gy = (out[i+W if y < H-1 else i] - out[i-W if y else i])*PX/2
            n = math.sqrt(gx*gx+gy*gy+1)
            sh = max(0.0, (-gx*L[0] - gy*L[1] + L[2])/n)
            v = 0.25 + 0.75*sh
            row += bytes((min(255, int(235*v)), min(255, int(200*v)), min(255, int(150*v))))
        rows.append(b"\x00" + bytes(row))
    ch = lambda t, dd: struct.pack(">I", len(dd)) + t + dd + struct.pack(">I", zlib.crc32(t+dd) & 0xffffffff)
    open(sys.argv[7], "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
                                  + ch(b"IDAT", zlib.compress(b"".join(rows), 6)) + ch(b"IEND", b""))
