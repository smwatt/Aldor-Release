# foam-b41-7-mini-oracle.py: B41.7 independent long-digit oracle; no
# machine primitive implementation.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.7 independent long-digit oracle; no machine primitive implementation."""
import random

def write_cases(path):
    rng=random.Random(417)
    mask=(1<<64)-1
    pairs=[]
    for n in (1,2,3,8,31,64,127,256,1024,4096,8192):
        top=1<<(64*n)
        # Full carry, full borrow, cancellation, mixed lengths, both signs,
        # and aliasing of a published operand. These are real public additions.
        pairs.extend([(top-1,1,False),(-top,1,False),(top,-top,False),
                      (top-1,top-1,True),(-top,-top,True),
                      (top+1,-2,False),(1,-top,False)])
    pairs.extend([(0,0,True),(0,-1,False),(1,-1,False),(-(1<<63),-1,False),
                  (-(1<<63),1<<63,False),((1<<31)-1,1,False),(-(1<<31),-1,False)])
    for _ in range(100):
        na=rng.choice((0,1,2,3,8,64,256,1024));nb=rng.choice((0,1,2,3,8,31,128,1024))
        a=rng.getrandbits(64*na)*rng.choice((-1,1));b=rng.getrandbits(64*nb)*rng.choice((-1,1))
        pairs.append((a,b,False))
    def digits(x):
        x=abs(x);r=[]
        while x:r.append(x&mask);x>>=64
        return r
    with path.open('w')as f:
        f.write(str(len(pairs))+'\n')
        for a,b,alias in pairs:
            r=a+b;aa,bb,rr=map(digits,(a,b,r))
            f.write('%d %d %d %d %d %d %d\n'%(a<0,len(aa),b<0,len(bb),r<0,len(rr),alias))
            for ds in (aa,bb,rr):f.write(' '.join('%x'%d for d in ds)+'\n')
    return dict(cases=len(pairs),max_digits=max(len(digits(a))for a,b,_ in pairs),expected_checks=sum(6+len(digits(a))+len(digits(b))+len(digits(a+b))for a,b,_ in pairs)+3)
