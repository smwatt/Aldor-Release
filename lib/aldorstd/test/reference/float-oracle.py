"""Exact rational IEEE round-to-nearest/even reference; writes Aldor cases only.

No host scanner is used by the Aldor implementation. Fractions here are an
independent test oracle for the selected textual inputs.
"""
from fractions import Fraction as Q
from pathlib import Path
import random

def power(b, e):
    return Q(b ** e) if e >= 0 else Q(1, b ** -e)

def ieee(x, p, emin, emax, width, negative=False):
    sign = (1 << (width-1)) if negative else 0
    x = abs(x)
    if not x:
        return sign
    lead = x.numerator.bit_length() - x.denominator.bit_length()
    if x < power(2, lead):
        lead -= 1
    quantum = max(lead-p+1, emin-p+1)
    v = x / power(2, quantum)
    n, r = divmod(v.numerator, v.denominator)
    if 2*r > v.denominator or (2*r == v.denominator and n & 1):
        n += 1
    if n >= 1 << p:
        n >>= 1
        quantum += 1
    if not n:
        return sign
    lead = quantum+p-1
    if lead > emax:
        return sign | ((emax+2-emin) << (p-1))
    if n < 1 << (p-1):
        return sign | n
    return sign | ((lead+1-emin) << (p-1)) | (n-(1 << (p-1)))

cases = [('0', Q(0), False), ('-0', Q(0), True)]
for radix in range(2, 37):
    for exp in [-3, 0, 4]:
        for neg in [False, True]:
            text = ('-' if neg else '') + f'{radix}r1.1e{exp}'
            cases.append((text, Q(radix+1,radix)*power(radix,exp), neg))
for text, value in [('1e-300', power(10,-300)), ('5e-324',5*power(10,-324)),
                    ('1e300',power(10,300)), ('0.1',Q(1,10)),
                    ('1'+'0'*500+'e-500',Q(1)),
                    ('0.'+'0'*500+'1e501',Q(1))]:
    cases.append((text,value,False))
rand=random.Random(112)
for _ in range(30):
    n=rand.randrange(1,1<<100); exp=rand.randrange(-80,30)
    cases.append((str(n)+'e'+str(exp),Q(n)*power(10,exp),False))
out=[]
for width,p,emin,emax in [(16,11,-14,15),(32,24,-126,127),(64,53,-1022,1023),(128,113,-16382,16383)]:
    local=list(cases)
    for exp in [emin-p,emin-p+1,emin-1,emin,0,emax,emax+1]:
        for digits in ['1','1.'+'0'*(p-1)+'1','1.'+'0'*(p-1)+'11']:
            parts=digits.split('.')
            fraction=parts[1] if len(parts)>1 else ''
            n=int(parts[0]+fraction,2)
            local.append(('2r'+digits+'e'+str(exp),Q(n)*power(2,exp-len(fraction)),False))
    for n,e in [((1<<p)-1,emax-p+1),((1<<(p+1))-1,emax-p)]:
        local.append(('2r'+bin(n)[2:]+'e'+str(e),Q(n)*power(2,e),False))
    # Guard/sticky after the implementation's retained 120-bit prefix.
    text='2r1.'+'0'*(p-1)+'1'+'0'*140+'1'
    frac=text.split('.')[1]
    local.append((text,Q(int('1'+frac,2),1<<len(frac)),False))
    for text,value,neg in local:
        bits=ieee(value,p,emin,emax,width,neg)
        if width==128:
            low=bits&((1<<64)-1); high=bits>>64
            def literal64(v):
                if v>=1<<63: v-=1<<64
                return str(v) if v!=-(1<<63) else '(-9223372036854775807-1)'
            out.append(f'test128("{text}",{literal64(low)},{literal64(high)},{str(text.startswith(("2r","4r","8r","16r","32r","-2r","-4r","-8r","-16r","-32r"))).lower()});')
            continue
        if bits >= 1<<63:
            bits-=1<<64
        literal=str(bits) if bits != -(1<<63) else '(-9223372036854775807-1)'
        out.append(f'test{width}("{text}",{literal});')
for width,p in [(16,11),(32,24),(64,53)]:
    value=Q(1)+power(2,-p)+power(10,-100)
    # Exactly render this terminating decimal using integer arithmetic.
    n=value.numerator*(10**100//value.denominator)
    text=str(n//10**100)+'.'+str(n%10**100).zfill(100)
    known=ieee(Q(1),p,-14 if width==16 else -126 if width==32 else -1022,
               15 if width==16 else 127 if width==32 else 1023,width)
    out.append(f'limit{width}("{text}",{known},{known+1});')
base=Path(__file__).resolve().parent.parent
(base/'build/float-cases.as').write_text('\n'.join(out)+'\n')
(base/'build/float-kernel-cases.as').write_text('\n'.join(l for l in out if l.startswith('test128('))+'\n')
(base/'build/float16-cases.as').write_text('\n'.join(l for l in out if l.startswith(('test16(', 'limit16(')))+'\n')
print(f'Float oracle: generated {len(out)} exact rational cases')
