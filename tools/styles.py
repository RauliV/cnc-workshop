import sys, math, zlib, struct
W,H,PX=400,275,0.1            # 40 x 27.5 mm each
X0,Y0=float(sys.argv[1]),float(sys.argv[2]); OUT=sys.argv[3]
S_MAX,F=6000,1500
d=bytearray(open("img_s.raw","rb").read()); m=open("mask_s.raw","rb").read()
for r in range(55,165):
    for c in range(170,205):
        if m[r*W+c]<248: d[r*W+c]=255
g0=[[d[(H-1-r)*W+c]/255.0 for c in range(W)] for r in range(H)]
def tone(v): 
    if v>0.97: return 1.0
    v=min(1,max(0,(v-0.05)/0.85)); return v**1.25
g=[[tone(v) for v in row] for row in g0]
def f(v): s=f"{v:.2f}".rstrip("0").rstrip("."); return "0" if s in ("-0","") else s
def raster(G, x0, val):   # val(r,c) -> power 0..1
    for r in range(H):
        y=Y0+r*PX; row=[val(r,c) for c in range(W)]
        on=[c for c in range(W) if row[c]>0.02]
        if not on: continue
        c0,c1=on[0],on[-1]; fwd=r%2==0
        cols=range(c0,c1+1) if fwd else range(c1,c0-1,-1)
        xs=lambda c:x0+(c*PX if fwd else (c+1)*PX)
        G+= [f"G0 X{f(xs(cols[0])-(1.5 if fwd else -1.5))} Y{f(y)}", f"G1 X{f(xs(cols[0]))} S0"]
        cur=None
        for c in cols:
            p=round(row[c]*S_MAX/250)*250
            if cur is None: cur=p; continue
            if p!=cur: G.append(f"G1 X{f(xs(c))} S{cur}"); cur=p
        xe=x0+((c1+1)*PX if fwd else c0*PX)
        G+= [f"G1 X{f(xe)} S{cur}", f"G1 X{f(xe+(1.5 if fwd else -1.5))} S0"]
G=["(3 STYLES, EACH 40 X 27.5 MM, AREA 85 X 60 MM)","(FRONT ROW: DITHER, GRAYSCALE. BACK ROW: SKETCH)",
   f"(G55, BOTTOM-LEFT X{X0:g} Y{Y0:g}, LASER $32=1, SPACER 8 MM)",f"(S UP TO {S_MAX}, F{F}, OVERRIDES 100 PERCENT)",
   "G21 G90 G94 G55","M5",f"F{F}","M4 S0"]
# 1 dither
e=[row[:] for row in g]; burn=[[0]*W for _ in range(H)]
K=[(0,1,7),(0,2,5),(1,-2,3),(1,-1,5),(1,0,7),(1,1,5),(1,2,3),(2,-2,1),(2,-1,3),(2,0,5),(2,1,3),(2,2,1)]
for r in range(H):
    for c in range(W):
        o=e[r][c]; n=1.0 if o>0.5 else 0.0; burn[r][c]=1-int(n); err=o-n
        for dr,dc,wt in K:
            if 0<=r+dr<H and 0<=c+dc<W: e[r+dr][c+dc]+=err*wt/48
raster(G, X0, lambda r,c: float(burn[r][c]))
# 2 grayscale
raster(G, X0+45, lambda r,c: 0.0 if g[r][c]>=0.97 else (1-g[r][c])*0.85+0.15)
# 3 sketch: edges (sobel) on blurred image
def px(r,c): return g0[min(H-1,max(0,r))][min(W-1,max(0,c))]
ed=[[0.0]*W for _ in range(H)]
for r in range(H):
    for c in range(W):
        gx=(px(r-1,c+1)+2*px(r,c+1)+px(r+1,c+1))-(px(r-1,c-1)+2*px(r,c-1)+px(r+1,c-1))
        gy=(px(r+1,c-1)+2*px(r+1,c)+px(r+1,c+1))-(px(r-1,c-1)+2*px(r-1,c)+px(r-1,c+1))
        ed[r][c]=math.hypot(gx,gy)
Y0s=Y0
Y0=Y0+32.5
raster(G, X0, lambda r,c: 1.0 if ed[r][c]>0.45 else (0.6 if g[r][c]<0.12 else 0.0))
Y0=Y0s
G+=["M5",f"G0 X{X0:g} Y{Y0-5:g}","M30"]
open(OUT+"/tyylikoe_3_kuvaa.nc","w").write("\n".join(G)+"\n")
# preview
img=[[235]*(W*3+100) for _ in range(H)]
for r in range(H):
    for c in range(W):
        img[r][c]=0 if burn[r][c] else 235
        img[r][c+450]=235 if g[r][c]>=0.97 else int(235*(g[r][c]))
        v=1.0 if ed[r][c]>0.45 else (0.6 if g[r][c]<0.12 else 0.0); img[r][c+900]=int(235*(1-v))
WW=W*3+100
raw=b"".join(b"\x00"+bytes(img[H-1-k]) for k in range(H))
def ch(t,dd): return struct.pack(">I",len(dd))+t+dd+struct.pack(">I",zlib.crc32(t+dd)&0xffffffff)
open(OUT+"/tyylikoe_esikatselu.png","wb").write(b"\x89PNG\r\n\x1a\n"+ch(b"IHDR",struct.pack(">IIBBBBB",WW,H,8,0,0,0,0))+ch(b"IDAT",zlib.compress(raw,6))+ch(b"IEND",b""))
print(len(G))
