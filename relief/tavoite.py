import array, math, zlib, struct
SW, SH, SS = 1298, 1600, 15.084906          # source depth image (x view), px/mm
src = array.array('f'); src.frombytes(open("x_VIZG_big.png.f32", "rb").read())
CX0, CY0, CX1, CY1 = 0, 0, 720, 720
FIT_H = 620                                  # crop height (src px) that maps to the board height
PX = 10                                       # preview px/mm
BW, BH = 138, 96                             # final board mm
W, H = BW*PX, BH*PX
FR, TOP = 7.0, 4.0                           # frame width mm, background depth mm
SC = BH / (FIT_H/SS)
DY = 6.0                                     # move dog up (mm) so the ear crosses the top frame
cw = (CX1-CX0)/SS*SC                         # dog width on board, mm
NOSE_X = 129.0                               # mirrored: nose (crop left edge) goes to x = NOSE_X
zs = [src[y*SW+x] for y in range(CY0, CY1) for x in range(CX0, CX1) if not math.isnan(src[y*SW+x])]
zmin, zmax = min(zs), max(zs)
print("crop %.1f x %.1f mm on board, z %.1f..%.1f" % (cw, BH, zmin, zmax))
z = [0.0]*(W*H)
for y in range(H):
    for x in range(W):
        xm, ym = x/PX, y/PX
        inframe = xm < FR or xm > BW-FR or ym < FR or ym > BH-FR
        h = TOP if inframe else 0.0
        u = (NOSE_X - xm)/SC*SS + CX0                 # mirrored
        v = (ym + DY)/SC*SS + CY0
        if CX0 <= u < CX1 and CY0 <= v < CY1:
            s = src[int(v)*SW + int(u)]
            if not math.isnan(s):
                t = (s - zmin)/(zmax - zmin)
                h = min(TOP, 0.6 + 3.4*t**0.8)
        z[y*W+x] = h
out = []
for y in range(H):
    row = bytearray()
    for x in range(W):
        i = y*W+x
        gx = (z[i+1 if x < W-1 else i] - z[i-1 if x else i]) * PX / 2
        gy = (z[i+W if y < H-1 else i] - z[i-W if y else i]) * PX / 2
        n = math.sqrt(gx*gx + gy*gy + 1)
        s = max(0.0, (0.6*gx + 0.6*gy + 0.53) / n)        # light from top-left
        v = (0.3 + 0.7*s) * (0.6 + 0.4*z[i]/TOP)
        row += bytes((min(255, int(240*v)), min(255, int(205*v)), min(255, int(155*v))))
    out.append(b"\x00" + bytes(row))
ch = lambda t, dd: struct.pack(">I", len(dd)) + t + dd + struct.pack(">I", zlib.crc32(t+dd) & 0xffffffff)
open("tavoite.png", "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
                              + ch(b"IDAT", zlib.compress(b"".join(out), 6)) + ch(b"IEND", b""))
