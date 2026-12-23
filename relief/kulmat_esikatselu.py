# Corner radius / edge chamfer options rendered on the relief, 4 px/mm, 2x2 grid.
import array, math, zlib, struct
W0, H0, X0, Y0, P0 = 1460, 1040, -4.0, -4.0, 10.0
a = array.array('f'); a.frombytes(open("full_hmap2.f32", "rb").read())
BW, BH, PX, TOP = 138, 96, 4, 5.0
def h(xm, ym): return a[min(H0-1, max(0, int((ym-Y0)*P0)))*W0 + min(W0-1, max(0, int((xm-X0)*P0)))]
W, H = BW*PX, BH*PX
opts = [(3, 1.0), (6, 1.5), (10, 2.0), (15, 3.0)]   # (corner radius, chamfer) mm
def inside(xm, ym, R):
    cx = min(max(xm, R), BW-R); cy = min(max(ym, R), BH-R)
    return math.hypot(xm-cx, ym-cy) <= R, R - math.hypot(xm-cx, ym-cy)   # inside, distance to edge
GAP, LAB = 20, 0
CW, CH = 2*W + 3*GAP, 2*H + 3*GAP
img = [[(250, 250, 250)]*CW for _ in range(CH)]
digits = {"0":["111","101","101","101","111"],"1":["010","110","010","010","111"],"2":["111","001","111","100","111"],
          "3":["111","001","111","001","111"],"5":["111","100","111","001","111"],"6":["111","100","111","101","111"],
          ",":["000","000","000","010","100"],".":["000","000","000","000","010"],"R":["110","101","110","101","101"],
          "V":["101","101","101","101","010"]," ":["000","000","000","000","000"],"=":["000","111","000","111","000"],
          "m":["000","000","111","111","101"]}
def text(s, x0, y0, sc=3):
    x = x0
    for ch in s:
        g = digits.get(ch, digits[" "])
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == "1":
                    for dy in range(sc):
                        for dx in range(sc):
                            yy, xx = y0 + r*sc + dy, x + c*sc + dx
                            if 0 <= yy < CH and 0 <= xx < CW: img[yy][xx] = (40, 40, 40)
        x += 4*sc
for k, (R, C) in enumerate(opts):
    ox = GAP + (k % 2)*(W + GAP); oy = GAP + (k // 2)*(H + GAP)
    z = [[0.0]*W for _ in range(H)]; m = [[False]*W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            xm, ym = (x+0.5)/PX, (y+0.5)/PX
            ins, d = inside(xm, ym, R)
            if not ins: continue
            v = h(xm, ym)
            if d < C: v = min(v, TOP - (C - d))           # 45 deg chamfer along the outline
            z[y][x] = v; m[y][x] = True
    for y in range(H):
        for x in range(W):
            if not m[y][x]: continue
            gx = (z[y][min(W-1, x+1)] - z[y][max(0, x-1)]) * PX/2
            gy = (z[min(H-1, y+1)][x] - z[max(0, y-1)][x]) * PX/2
            n = math.sqrt(gx*gx + gy*gy + 1); s = max(0.0, (0.55*gx + 0.55*gy + 0.63)/n)
            v = 0.25 + 0.75*s
            img[oy+y][ox+x] = (min(255, int(235*v)), min(255, int(200*v)), min(255, int(150*v)))
    text(f"R{R} V{C:g}".replace(".", ","), ox + 4, oy + H + 3)
raw = b"".join(b"\x00" + bytes([c for px in row for c in px]) for row in img)
ch = lambda t, dd: struct.pack(">I", len(dd)) + t + dd + struct.pack(">I", zlib.crc32(t+dd) & 0xffffffff)
open("kulmavaihtoehdot.png", "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", CW, CH, 8, 2, 0, 0, 0))
                                          + ch(b"IDAT", zlib.compress(raw, 6)) + ch(b"IEND", b""))
