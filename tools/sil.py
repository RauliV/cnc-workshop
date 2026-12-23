import struct, sys, pickle
from collections import defaultdict
f=open(sys.argv[1],"rb"); f.read(80); n=struct.unpack("<I",f.read(4))[0]
tris=[struct.unpack("<12fH",f.read(50))[3:12] for _ in range(n)]
yext=defaultdict(lambda:[1e9,-1e9])
for t in tris:
    for j in (0,3,6):
        k=int((t[j+2]+50)*2); e=yext[k]; e[0]=min(e[0],t[j+1]); e[1]=max(e[1],t[j+1])
base_top=max(k for k,e in yext.items() if e[1]-e[0]>12)/2-50+0.5
PX=0.15; X0,X1,Z0,Z1=-31,31,base_top,50.5
W=int((X1-X0)/PX)+1; H=int((Z1-Z0)/PX)+1
img=bytearray(W*H)
for t in tris:
    xs=(t[0],t[3],t[6]); zs=(t[2],t[5],t[8])
    if max(zs)<Z0: continue
    i0=max(0,int((min(xs)-X0)/PX)); i1=min(W-1,int((max(xs)-X0)/PX)); k0=max(0,int((min(zs)-Z0)/PX)); k1=min(H-1,int((max(zs)-Z0)/PX))
    for k in range(k0,k1+1):
        row=k*W
        for i in range(i0,i1+1): img[row+i]=1
pickle.dump((img,W,H,PX,X0,Z0),open(sys.argv[2],"wb")); print("ok",W,H)
