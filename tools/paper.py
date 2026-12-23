import math, pickle, sys
S_CUT, F_CUT = 3000, 2000
def f(v):
    s=f"{v:.2f}".rstrip("0").rstrip("."); return "0" if s in ("-0","") else s
def header(title, notes):
    return [f"({title})","(LASER, $32=1, SPACER 8 MM ON THE PAPER, NO Z MOVES)",
            "(G55 = MACHINE X Y. A4 PORTRAIT, FRONT-LEFT AT X20 Y20)",
            "(CARDBOARD OR MDF UNDER THE PAPER, TAPE THE EDGES)",
            f"(CUT S{S_CUT} F{F_CUT})"]+[f"({n})" for n in notes]+["G21 G17 G90 G94 G55","M5",f"F{F_CUT}"]
def poly(G, pts, closed=True):
    if closed: pts=pts+[pts[0]]
    G+= [f"G0 X{f(pts[0][0])} Y{f(pts[0][1])}", f"M4 S{S_CUT}"]+[f"G1 X{f(x)} Y{f(y)}" for x,y in pts[1:]]+["M5"]
def dashed(G, p, q, on=3.0, off=2.0):
    L=math.dist(p,q); ux,uy=(q[0]-p[0])/L,(q[1]-p[1])/L; t=0.0
    while t<L:
        b=min(t+on,L); poly(G,[(p[0]+ux*t,p[1]+uy*t),(p[0]+ux*b,p[1]+uy*b)],closed=False); t+=on+off
def rot(pts,a,cx,cy):
    c,s=math.cos(a),math.sin(a); return [(cx+x*c-y*s, cy+x*s+y*c) for x,y in pts]
def snowflake(cx,cy):
    w=2.0; r3=math.sqrt(3)
    def branch(x0,Lb,w2=1.4):
        d=w2/math.sin(math.radians(45)); ca,sa=math.cos(math.radians(45)),math.sin(math.radians(45))
        return [(x0-d,w),(x0-d+Lb*ca,w+Lb*sa),(x0+d+Lb*ca,w+Lb*sa),(x0+d,w)]
    upper=[(w*r3,w)]+branch(14,9)+branch(26,6)+[(39,w),(43,0)]
    pts=[]
    for k in range(6):
        half_lower=[(x,-y) for x,y in upper]
        half_upper=upper[::-1][1:]
        pts+=rot(half_lower+half_upper,math.radians(60*k),cx,cy)
    return pts
def note_loops(pkl, height, ox, oy):
    img,W0,H0,PX,X0m,Z0m=pickle.load(open(pkl,"rb"))
    pad=2; W,H=W0+2*pad,H0+2*pad; g=bytearray(W*H)
    for k in range(H0):
        for i in range(W0):
            if img[k*W0+i]: g[(k+pad)*W+i+pad]=1
    def v(i,k): return 0.5 if g[k*W+i] else -0.5
    segs={}
    def key(p): return (round(p[0],4),round(p[1],4))
    for k in range(H-1):
        for i in range(W-1):
            c=[(i,k),(i+1,k),(i+1,k+1),(i,k+1)]; vals=[v(*p) for p in c]
            if all(x>0 for x in vals) or all(x<0 for x in vals): continue
            e=[]
            for n in range(4):
                a,b=n,(n+1)%4
                if (vals[a]>=0)!=(vals[b]>=0):
                    pa,pb=c[a],c[b]
                    if pb<pa: pa,pb=pb,pa
                    e.append(((pa[0]+pb[0])/2,(pa[1]+pb[1])/2))
            pairs=[(e[0],e[1])] if len(e)==2 else ([(e[0],e[1]),(e[2],e[3])] if len(e)==4 else [])
            for p,q in pairs:
                kp,kq=key(p),key(q); segs.setdefault(kp,[]).append(kq); segs.setdefault(kq,[]).append(kp)
    loops=[]; used=set()
    for s0 in list(segs):
        if s0 in used: continue
        loop=[s0]; used.add(s0); prev=None; cur=s0
        while True:
            nx=[n for n in segs[cur] if n!=prev and (n not in used or (n==s0 and len(loop)>2))]
            if not nx: break
            n=nx[0]
            if n==s0: break
            loop.append(n); used.add(n); prev,cur=cur,n
        if len(loop)>12: loops.append(loop)
    xs=[p[0] for l in loops for p in l]; ys=[p[1] for l in loops for p in l]
    sc=height/(max(ys)-min(ys)); out=[]
    for l in loops:
        pts=[((p[0]-min(xs))*sc+ox,(p[1]-min(ys))*sc+oy) for p in l[::3]]
        out.append(pts)
    out.sort(key=lambda l:(max(p[0] for p in l)-min(p[0] for p in l))*(max(p[1] for p in l)-min(p[1] for p in l)))
    return out, (max(xs)-min(xs))*sc
G=header("8A. SHEET 1: SNOWFLAKE AND NOTE",["SNOWFLAKE D86 FRONT, NOTE 140 HIGH BEHIND IT"])
poly(G, snowflake(125,75))
loops,nw=note_loops(sys.argv[1],140,125-0,165)
dx=125-(nw/2)-125
loops=[[(x-nw/2,y) for x,y in l] for l in loops]
for l in loops: poly(G,l)
G+=["M5","G0 X20 Y10","M30"]
open("8a_arkki1_hiutale_nuotti.nc","w").write("\n".join(G)+"\n")
allp=[(float(l.split("X")[1].split()[0]),float(l.split("Y")[1])) for l in G if l.startswith("G1 X") and " Y" in l]
print("sheet1",len(G),"loops",len(loops),"X",min(p[0] for p in allp),max(p[0] for p in allp),"Y",min(p[1] for p in allp),max(p[1] for p in allp))
G=header("8B. SHEET 2: CARD AND CUBE",["CARD 210 X 148 FOLDS TO 105 X 148, HEART WINDOW","CUBE NET 30 MM, DASHED = FOLD"])
def heart(cx,cy,s):
    pts=[]
    for i in range(0,360,4):
        t=math.radians(i); x=16*math.sin(t)**3; y=13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t)
        pts.append((cx+x*s,cy+y*s))
    return pts
poly(G, heart(177.5,98,1.6))
dashed(G,(125,20),(125,168))
poly(G,[(20,20),(230,20),(230,168),(20,168)])
a=30; bx,by=50,190
sq=lambda i,j:(bx+i*a,by+j*a)
outline=[sq(1,0),sq(2,0),sq(2,1),sq(4,1),sq(4,2),sq(2,2),sq(2,3),sq(1,3),sq(1,2),sq(0,2),sq(0,1),sq(1,1)]
for p,q in [(sq(1,1),sq(2,1)),(sq(1,2),sq(2,2)),(sq(1,1),sq(1,2)),(sq(2,1),sq(2,2)),(sq(3,1),sq(3,2))]: dashed(G,p,q)
tabs=[(sq(2,0),sq(2,1),(1,0)),(sq(0,1),sq(0,2),(-1,0)),(sq(2,2),sq(2,3),(1,0)),(sq(3,2),sq(4,2),(0,1)),(sq(1,0),sq(2,0),(0,-1))]
for p,q,(nx,ny) in tabs:
    dashed(G,p,q); t=8
    ux,uy=q[0]-p[0],q[1]-p[1]; L=math.hypot(ux,uy); ux,uy=ux/L,uy/L
    poly(G,[p,(p[0]+nx*t+ux*t,p[1]+ny*t+uy*t),(q[0]+nx*t-ux*t,q[1]+ny*t-uy*t),q],closed=False)
tabset={(p,q) for p,q,_ in tabs}|{(q,p) for p,q,_ in tabs}
for k in range(len(outline)):
    p,q=outline[k],outline[(k+1)%len(outline)]
    if (p,q) not in tabset: poly(G,[p,q],closed=False)
G+=["M5","G0 X20 Y10","M30"]
open("8b_arkki2_kortti_kuutio.nc","w").write("\n".join(G)+"\n")
print("sheet2",len(G))
