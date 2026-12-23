import sys, zlib, struct
RAW, OUTDIR = sys.argv[1], sys.argv[2]
W, H, PX = 1133, 779, 0.15
S_ON, F = 6000, 1500
X0, Y0 = 80.0, 198.0                     # machine coords (G55), bottom-left corner of the picture
d = open(RAW,"rb").read()
g = [[d[(H-1-r)*W+c]/255.0 for c in range(W)] for r in range(H)]   # row 0 = front (bottom of picture)
# tone: background stays white, stretch contrast, gamma for wood
for r in range(H):
    for c in range(W):
        v=g[r][c]
        if v>0.97: g[r][c]=1.0; continue
        v=(v-0.05)/0.85; v=min(1,max(0,v)); g[r][c]=v**1.25
# unsharp mask: emphasise eyes, brows and mouth
R=4
def blur(img):
    tmp=[[0.0]*W for _ in range(H)]
    for r in range(H):
        acc=0.0; row=img[r]
        win=[row[0]]*(R+1)+row[:R]
        acc=sum(win)
        for c in range(W):
            acc+=row[min(W-1,c+R)]-row[max(0,c-R-1)] if c>0 else 0
            tmp[r][c]=acc/(2*R+1) if c>0 else sum(row[max(0,c-R):c+R+1])/(2*R+1)
    out=[[0.0]*W for _ in range(H)]
    for c in range(W):
        for r in range(H):
            lo,hi=max(0,r-R),min(H-1,r+R)
            out[r][c]=sum(tmp[k][c] for k in range(lo,hi+1))/(hi-lo+1)
    return out
bl=blur(g)
for r in range(H):
    for c in range(W):
        if g[r][c]<1.0: g[r][c]=min(1.0,max(0.0,g[r][c]+0.9*(g[r][c]-bl[r][c])))
# Jarvis-Judice-Ninke dithering
K=[(0,1,7),(0,2,5),(1,-2,3),(1,-1,5),(1,0,7),(1,1,5),(1,2,3),(2,-2,1),(2,-1,3),(2,0,5),(2,1,3),(2,2,1)]
burn=[[0]*W for _ in range(H)]
for r in range(H):
    for c in range(W):
        old=g[r][c]; new=1.0 if old>0.5 else 0.0
        burn[r][c]=1 if new==0.0 else 0
        e=old-new
        for dr,dc,wt in K:
            rr,cc=r+dr,c+dc
            if 0<=rr<H and 0<=cc<W: g[rr][cc]+=e*wt/48
# preview
raw=b"".join(b"\x00"+bytes(0 if burn[H-1-k][c] else 235 for c in range(W)) for k in range(H))
def chunk(t,dd): return struct.pack(">I",len(dd))+t+dd+struct.pack(">I",zlib.crc32(t+dd)&0xffffffff)
open(OUTDIR+"/esikatselu_170mm_terav.png","wb").write(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",W,H,8,0,0,0,0))+chunk(b"IDAT",zlib.compress(raw,6))+chunk(b"IEND",b""))
def f(v): s=f"{v:.2f}".rstrip("0").rstrip("."); return "0" if s in ("-0","") else s
G=["(PHOTO ENGRAVING, DITHERED, %g X %g MM)"%(W*PX,H*PX),"(LASER, $32=1, SPACER 8 MM ON THE PANEL TOP)",
   "(G55 = MACHINE X Y, PICTURE BOTTOM-LEFT AT X%g Y%g)"%(X0,Y0),f"(S{S_ON} F{F}, BOTH OVERRIDES 100 PERCENT)",
   "(NO Z MOVES)","G21 G90 G94 G55","M5",f"F{F}","M4 S0"]
OVR=1.5
for r in range(H):
    y=Y0+r*PX; row=burn[r]
    on=[c for c in range(W) if row[c]]
    if not on: continue
    c0,c1=on[0],on[-1]
    fwd=(r%2==0)
    cols=range(c0,c1+1) if fwd else range(c1,c0-1,-1)
    startx=X0+(c0*PX-OVR if fwd else (c1+1)*PX+OVR)
    G.append(f"G0 X{f(startx)} Y{f(y)}")
    G.append(f"G1 X{f(X0+(c0*PX if fwd else (c1+1)*PX))} S0")
    cur=None; segend=None
    for c in cols:
        v=row[c]
        if cur is None: cur=v; continue
        if v!=cur:
            x=X0+(c*PX if fwd else (c+1)*PX)
            G.append(f"G1 X{f(x)} S{S_ON if cur else 0}"); cur=v
    xe=X0+((c1+1)*PX if fwd else c0*PX)
    G.append(f"G1 X{f(xe)} S{S_ON if cur else 0}")
    G.append(f"G1 X{f(xe+(OVR if fwd else -OVR))} S0")
G+=["M5","G0 X%g Y%g"%(X0,Y0-10),"M30"]
open(OUTDIR+"/kuva_170mm_X80_Y198.nc","w").write("\n".join(G)+"\n")
# power test: 6 squares 8x8 mm, S2000..4500 at F3000, filled raster
T=["(POWER TEST: 6 SQUARES 8X8 MM, F3000, S2000..4500)","(LEFT TO RIGHT S2000 S2500 S3000 S3500 S4000 S4500)",
   "(G55, BOTTOM-LEFT X20 Y10, SPACER 8 MM, $32=1)","G21 G90 G94 G55","M5",f"F{F}","M4 S0"]
for i,s in enumerate(range(2000,4501,500)):
    x0=20+i*12
    for k in range(int(8/PX)):
        y=10+k*PX
        a,b=(x0,x0+8) if k%2==0 else (x0+8,x0)
        T+= [f"G0 X{f(a-(OVR if k%2==0 else -OVR))} Y{f(y)}",f"G1 X{f(a)} S0",f"G1 X{f(b)} S{s}",f"G1 X{f(b+(OVR if k%2==0 else -OVR))} S0"]
T+=["M5","G0 X20 Y5","M30"]
open("/dev/null","w").write("\n".join(T)+"\n")
print("lines",len(G),"burn%",round(100*sum(map(sum,burn))/(W*H),1))
