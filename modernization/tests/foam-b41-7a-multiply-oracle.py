# foam-b41-7a-multiply-oracle.py: B41.7a independent Python multiplication
# expectations; no implementation arithmetic.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.7a independent Python multiplication expectations; no implementation arithmetic."""
from pathlib import Path
import random,json
def write_cases(output_directory):
    rng=random.Random(41701);B=1<<64;mask=B-1
    pairs=[]
    vals=[0,1,-1,2,-2,(1<<31)-1,-(1<<31),1<<31,-(1<<63),mask,-mask,B,B+1,-B,1<<(64*16)]
    pairs+=[(x,y,False)for x in vals for y in vals]
    for n in [1,2,3,7,16,31,64,127]:
     a=B**n-1;pairs += [(a,a,True),(a,mask,False),(-a,a,False),(B**n,B**(n//2),False),(a,-1,False)]
    for _ in range(200):
     na=rng.choice([1,2,3,8,31,64,128]);nb=rng.choice([1,2,3,8,31,64,128]);pairs.append((rng.getrandbits(na*64)*rng.choice([-1,1]),rng.getrandbits(nb*64)*rng.choice([-1,1]),False))
    def ds(x,n=None):
     x=abs(x);r=[]
     while x:r.append(x&mask);x>>=64
     return r if n is None else(r+[0]*n)[:n]
    def line(f,x):f.write(' '.join('%x'%d for d in x)+'\n')
    p=Path(output_directory)
    with(p/'cases.txt').open('w')as f:
     f.write(str(len(pairs))+'\n')
     for a,b,alias in pairs:
      r=a*b;aa,bb,rr=map(ds,(a,b,r));f.write('%d %d %d %d %d %d %d\n'%(a<0,len(aa),b<0,len(bb),r<0,len(rr),alias))
      for d in [aa,bb,rr]:line(f,d)
     cases=[]
     for nx,ny in [(0,0),(0,3),(3,0),(1,1),(2,1),(1,4),(4,1),(3,3),(7,31),(31,7),(64,64)]:
      for extra in [0,2]:
       nr=nx+ny+extra
       for pattern in range(4):
        a=(B**nx-1 if pattern==0 else rng.getrandbits(nx*64));b=(B**ny-1 if pattern==0 else rng.getrandbits(ny*64));v=B**nr-1 if pattern in[0,1]else rng.getrandbits(nr*64)
        cases.append((nx,ny,nr,a,b,v))
     f.write(str(len(cases))+'\n')
     for nx,ny,nr,a,b,v in cases:
      t=a*b;aug=t+v;f.write('%d %d %d %x\n'%(nx,ny,nr,aug>>(64*nr)))
      for d in [ds(a,nx),ds(b,ny),ds(v,nr),ds(t,nr),ds(aug,nr)]:line(f,d)
    (p/'oracle.json').write_text(json.dumps(dict(public_cases=len(pairs),span_cases=len(cases)),indent=2))
    return dict(public_cases=len(pairs),span_cases=len(cases))
