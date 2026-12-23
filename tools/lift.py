import sys, zlib, struct
W,H=1133,779
d=open("img170_clean.raw","rb").read(); m=open("mask170.raw","rb").read()
g=[d[i]/255 for i in range(W*H)]
# integral image box blur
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
            S=I[y1*(W+1)+x1]-I[y0*(W+1)+x1]-I[y1*(W+1)+x0]+I[y0*(W+1)+x0]
            o[y*W+x]=S/((y1-y0)*(x1-x0))
    return o
# 1) lift shadows: pixels inside person get gamma 0.55 on dark end
def lf(v):
    w=max(0.0,1-v/0.5)**1.5
    return v+(v**0.5-v)*w
l=[v if m[i]<128 or v>0.97 else lf(v) for i,v in enumerate(g)]
# 2) local contrast (big radius) brings out folds/edges in the dark coat
b=blur(l,25)
out=[]
for i,v in enumerate(l):
    if m[i]<128 or g[i]>0.97: out.append(g[i]); continue
    out.append(min(1,max(0,v+(1.4*max(0.0,1-v/0.6)+0.3)*(v-b[i]))))
open("img170_lift.raw","wb").write(bytes(int(v*255+0.5) for v in out))
# histogram of before/after dark pixels in person
p=[i for i in range(W*H) if m[i]>=128]
for name,a in (("ennen",g),("jalkeen",out)):
    print(name, "osuus <0.15:", round(sum(1 for i in p if a[i]<0.15)/len(p),3))
# side-by-side preview at half res
def png(fn,w,h,pix):
    raw=b"".join(b"\x00"+bytes(pix[y*w:(y+1)*w]) for y in range(h))
    ch=lambda t,dd: struct.pack(">I",len(dd))+t+dd+struct.pack(">I",zlib.crc32(t+dd)&0xffffffff)
    open(fn,"wb").write(b"\x89PNG\r\n\x1a\n"+ch(b"IHDR",struct.pack(">IIBBBBB",w,h,8,0,0,0,0))+ch(b"IDAT",zlib.compress(raw,6))+ch(b"IEND",b""))
hw,hh=W//2,H//2; pix=[]
for y in range(hh):
    for a in (g,out):
        pix+= [int(a[2*y*W+2*x]*255) for x in range(hw)]
png("lift_vertailu.png",2*hw,hh,pix)
