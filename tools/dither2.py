import sys, zlib, struct
W,H,PX=400,275,0.1            # 40 x 27.5 mm
X0,Y0=float(sys.argv[1]),float(sys.argv[2]); OUT=sys.argv[3]
S_ON,F=6000,1500
DMAX=0.6                      # darkest tone burns at most 60 % of the dots
d=bytearray(open("img_s.raw","rb").read()); m=open("mask_s.raw","rb").read()
for r in range(55,165):
    for c in range(170,205):
        if m[r*W+c]<248: d[r*W+c]=255
g=[d[i]/255 for i in range(W*H)]
def blur(a,R):
    I=[0.0]*((W+1)*(H+1))
    for y in range(H):
        s=0.0
        for x in range(W):
            s+=a[y*W+x]; I[(y+1)*(W+1)+x+1]=I[y*(W+1)+x+1]+s
    o=[0.0]*(W*H)
    for y in range(H):
        y0,y1=max(0,y-R),min(H,y+R+1)
        for x in range(W):
            x0,x1=max(0,x-R),min(W,x+R+1)
            o[y*W+x]=(I[y1*(W+1)+x1]-I[y0*(W+1)+x1]-I[y1*(W+1)+x0]+I[y0*(W+1)+x0])/((y1-y0)*(x1-x0))
    return o
# lift shadows inside the person, then local contrast in dark areas
def lf(v):
    w=max(0.0,1-v/0.5)**1.5; return v+(v**0.5-v)*w
bg=[m[i]<128 or g[i]>0.97 for i in range(W*H)]
l=[g[i] if bg[i] else lf(g[i]) for i in range(W*H)]
b=blur(l,9)
t=[]
for i,v in enumerate(l):
    if bg[i]: t.append(1.0); continue
    v=min(1,max(0,v+(1.4*max(0.0,1-v/0.6)+0.3)*(v-b[i])))
    v=min(1,max(0,(v-0.05)/0.85))**1.25
    t.append(1-DMAX*(1-v))       # clamp darkest burn density
# old tone for comparison preview
def tone(v):
    if v>0.97: return 1.0
    return min(1,max(0,(v-0.05)/0.85))**1.25
K=[(0,1,7),(0,2,5),(1,-2,3),(1,-1,5),(1,0,7),(1,1,5),(1,2,3),(2,-2,1),(2,-1,3),(2,0,5),(2,1,3),(2,2,1)]
def dither(a):          # a row-major, row 0 = picture top
    e=[[a[(H-1-r)*W+c] for c in range(W)] for r in range(H)]   # row 0 = front
    burn=[[0]*W for _ in range(H)]
    for r in range(H):
        for c in range(W):
            o=e[r][c]; n=1.0 if o>0.5 else 0.0; burn[r][c]=1-int(n); err=o-n
            for dr,dc,wt in K:
                if 0<=r+dr<H and 0<=c+dc<W: e[r+dr][c+dc]+=err*wt/48
    return burn
new=dither(t); old=dither([tone(v) for v in g])
def f(v): s=f"{v:.2f}".rstrip("0").rstrip("."); return "0" if s in ("-0","") else s
G=["(DITHER TEST, SHADOWS LIFTED, MAX 60 PCT DOTS, 40 X 27.5 MM)",
   f"(G55, BOTTOM-LEFT X{X0:g} Y{Y0:g}, LASER $32=1)","(SPACER 8 MM JUST TOUCHING THE SURFACE)",
   f"(S{S_ON} F{F}, OVERRIDES 100 PERCENT)","G21 G90 G94 G55","M5",f"F{F}","M4 S0"]
for r in range(H):
    y=Y0+r*PX; row=new[r]
    on=[c for c in range(W) if row[c]]
    if not on: continue
    c0,c1=on[0],on[-1]; fwd=r%2==0
    cols=range(c0,c1+1) if fwd else range(c1,c0-1,-1)
    xs=lambda c:X0+(c*PX if fwd else (c+1)*PX)
    G+=[f"G0 X{f(xs(cols[0])-(1.5 if fwd else -1.5))} Y{f(y)}", f"G1 X{f(xs(cols[0]))} S0"]
    cur=None
    for c in cols:
        p=S_ON if row[c] else 0
        if cur is None: cur=p; continue
        if p!=cur: G.append(f"G1 X{f(xs(c))} S{cur}"); cur=p
    xe=X0+((c1+1)*PX if fwd else c0*PX)
    G+=[f"G1 X{f(xe)} S{cur}", f"G1 X{f(xe+(1.5 if fwd else -1.5))} S0"]
G+=["M5",f"G0 X{X0:g} Y{Y0+35:g}","M30"]
open(OUT+"/rasterikoe_vaalennettu.nc","w").write("\n".join(G)+"\n")
WW=2*W+40
img=[[235]*WW for _ in range(H)]
for r in range(H):
    for c in range(W):
        img[r][c]=0 if old[r][c] else 235
        img[r][c+W+40]=0 if new[r][c] else 235
raw=b"".join(b"\x00"+bytes(img[H-1-k]) for k in range(H))
def ch(t_,dd): return struct.pack(">I",len(dd))+t_+dd+struct.pack(">I",zlib.crc32(t_+dd)&0xffffffff)
open(OUT+"/rasterikoe_esikatselu.png","wb").write(b"\x89PNG\r\n\x1a\n"+ch(b"IHDR",struct.pack(">IIBBBBB",WW,H,8,0,0,0,0))+ch(b"IDAT",zlib.compress(raw,6))+ch(b"IEND",b""))
print(len(G))
