"""Small deterministic full-range arithmetic oracle for the supported integers."""
from pathlib import Path
import random
rng=random.Random(11264)
rows=[]
for name,width,signed in [('Int16',16,True),('Int32',32,True),('Int64',64,True),
                          ('Nat16',16,False),('Nat32',32,False),('Nat64',64,False),
                          ('Int',64,True),('Nat',64,False)]:
    low=-(1<<(width-1)) if signed else 0
    high=(1<<(width-1))-1 if signed else (1<<width)-1
    def wrap(n):
        n%=1<<width
        return n-(1<<width) if signed and n>=1<<(width-1) else n
    pairs=[(low,1),(high,3),(high,high),(low,high)]
    pairs += [(rng.randint(low,high),rng.randint(low,high) or 1) for _ in range(8)]
    for a,b in pairs:
        q=abs(a)//abs(b)
        if (a<0)!=(b<0):q=-q
        expected=[wrap(a+b),wrap(a-b),wrap(a*b),q,a-q*b,a%abs(b)]
        rows.append('oracle'+name+'('+','.join('"'+str(n)+'"' for n in [a,b,*expected])+');')
base=Path(__file__).resolve().parent.parent
(base/'build/integer-cases.as').write_text('\n'.join(rows)+'\n')
print(f'Integer oracle: {len(rows)} full-range input pairs, {len(rows)*6} arithmetic checks')
