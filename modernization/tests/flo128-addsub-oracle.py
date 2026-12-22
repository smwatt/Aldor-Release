#!/usr/bin/env python3
# flo128-addsub-oracle.py: Independent exact binary128 arithmetic oracle
# for the portable C99 core.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Independent exact binary128 arithmetic oracle for the portable C99 core."""
import json, os, random, shlex, shutil, subprocess, tempfile
from fractions import Fraction
from math import isqrt
from pathlib import Path

MASK112=(1<<112)-1
SIGN=1<<127
BIAS=16383
EMIN=-16382
EMAX=16383

def value(bits):
    sign=-1 if bits&SIGN else 1
    exp=(bits>>112)&0x7fff
    frac=bits&MASK112
    sig=frac if exp==0 else (1<<112)|frac
    power=(EMIN if exp==0 else exp-BIAS)-112
    return sign*Fraction(sig)*(Fraction(2)**power)

def encode(x, zero_sign=0):
    x=Fraction(x)
    sign=int(x<0) if x else zero_sign
    x=abs(x)
    if not x:return sign*SIGN
    e=x.numerator.bit_length()-x.denominator.bit_length()
    if x<Fraction(2)**e:e-=1
    scale=max(e,EMIN)-112
    y=x/(Fraction(2)**scale)
    q,r=divmod(y.numerator,y.denominator)
    if 2*r>y.denominator or (2*r==y.denominator and q&1):q+=1
    if q>=1<<113:q>>=1;e+=1
    if e>EMAX:return (sign*SIGN)|(0x7fff<<112)
    if q<1<<112:exp=0
    else:exp=e+BIAS
    return (sign*SIGN)|(exp<<112)|(q-(1<<112) if exp else q)

def finite(bits):return ((bits>>112)&0x7fff)!=0x7fff

def oracle(a,b,subtract=False):
    aa=value(a);bb=value(b)
    effective_b=(b^SIGN) if subtract else b
    z=aa+(-bb if subtract else bb)
    zero_sign=0
    if z==0 and aa==0 and bb==0:
        sa=int(bool(a&SIGN));sb=int(bool(effective_b&SIGN))
        zero_sign=sa if sa==sb else 0
    return encode(z,zero_sign)

def oracle_mul(a,b):
    z=value(a)*value(b)
    return encode(z,int(bool((a^b)&SIGN)) if not z else 0)

def oracle_div(a,b):
    sign=int(bool((a^b)&SIGN))
    if (b&~SIGN)==0:
        return 0x7fff8000000000000000000000000000 if (a&~SIGN)==0 else (sign*SIGN)|(0x7fff<<112)
    return encode(value(a)/value(b),sign)

def oracle_sqrt(a):
    if (a&~SIGN)==0:return a
    if not finite(a) or (a&SIGN):return 0x7fff8000000000000000000000000000
    x=value(a)
    e=x.numerator.bit_length()-x.denominator.bit_length()
    if x<Fraction(2)**e:e-=1
    out_e=e//2
    scale=230-2*out_e
    scaled=x*(2**scale if scale>=0 else Fraction(1,2**(-scale)))
    q=isqrt(scaled.numerator//scaled.denominator)
    if q*q*scaled.denominator!=scaled.numerator:q|=1
    return encode(Fraction(q)*Fraction(2)**(out_e-115))

def cases(seed=128003,count=2048):
    rng=random.Random(seed)
    samples=[0,SIGN,1,SIGN|1,(1<<112)-1,1<<112,
             ((1<<112)-1)<<0, ((1<<112)-1)|(1<<112),
             (1<<112),SIGN|(1<<112),
             (1<<112)|(1<<112),
             (1<<112)|1, SIGN|((0x7ffe)<<112)|MASK112,
             (0x7ffe<<112)|MASK112, (1<<112),
             (0x0001<<112), (0x3ffe<<112)|MASK112,
             (0x3fff<<112),SIGN|(0x3fff<<112)]
    # Add exponent-transition, cancellation and ties around one ulp.
    for e in (0,1,2,0x3ffe,0x3fff,0x4000,0x7ffd,0x7ffe):
        for frac in (0,1,MASK112,(1<<111), (1<<111)-1):
            samples.extend(((e<<112)|frac,SIGN|(e<<112)|frac))
    pairs=[(a,b) for a in samples for b in samples]
    for _ in range(count):
        def randfinite():
            x=rng.getrandbits(128)
            if ((x>>112)&0x7fff)==0x7fff:x^=1<<112
            return x
        pairs.append((randfinite(),randfinite()))
    return [(a,b,oracle(a,b),oracle(a,b,True),oracle_mul(a,b),oracle_div(a,b),oracle_sqrt(a)) for a,b in pairs
            if finite(a) and finite(b)]

def main():
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    a=ap.parse_args();root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='flo128-addsub-',dir=scratch))
    rows=cases();(out/'cases.json').write_text(json.dumps(rows))
    lines=['#include <stdio.h>','#include "foamc_float128_arith.h"',
           'struct row{unsigned long long al,ah,bl,bh,el,eh,sl,sh,ml,mh,dl,dh,rl,rh;};',
           'static const struct row rows[]={']
    lines += [f'{{{x&((1<<64)-1)}ULL,{x>>64}ULL,{y&((1<<64)-1)}ULL,{y>>64}ULL,{z&((1<<64)-1)}ULL,{z>>64}ULL,{w&((1<<64)-1)}ULL,{w>>64}ULL,{m&((1<<64)-1)}ULL,{m>>64}ULL,{d&((1<<64)-1)}ULL,{d>>64}ULL,{s&((1<<64)-1)}ULL,{s>>64}ULL}},' for x,y,z,w,m,d,s in rows]
    lines += ['};','int main(void){unsigned long i;for(i=0;i<sizeof(rows)/sizeof(rows[0]);++i){',
              'const struct row*r=&rows[i];foamc_float128 a=foamc_f128_bits(r->al,r->ah),b=foamc_f128_bits(r->bl,r->bh);',
              'foamc_float128 x=foamc_f128_add(a,b),y=foamc_f128_sub(a,b),z=foamc_f128_mul(a,b),d=foamc_f128_div(a,b),s=foamc_f128_sqrt(a);',
              'if(x.lo!=r->el||x.hi!=r->eh||y.lo!=r->sl||y.hi!=r->sh||z.lo!=r->ml||z.hi!=r->mh||d.lo!=r->dl||d.hi!=r->dh||s.lo!=r->rl||s.hi!=r->rh){fprintf(stderr,"row %lu mismatch add=%d sub=%d mul=%d div=%d sqrt=%d expected=%016llx%016llx actual=%016llx%016llx\\n",i,x.lo!=r->el||x.hi!=r->eh,y.lo!=r->sl||y.hi!=r->sh,z.lo!=r->ml||z.hi!=r->mh,d.lo!=r->dl||d.hi!=r->dh,s.lo!=r->rl||s.hi!=r->rh,r->rh,r->rl,s.hi,s.lo);return 1;}}',
              'printf("FLO128_ADDSUBMULDIVSQRT PASS=%lu FAIL=0\\n",(unsigned long)(sizeof(rows)/sizeof(rows[0]))*5);return 0;}']
    (out/'check.c').write_text('\n'.join(lines)+'\n')
    compilers=[]
    for name,candidate in [('clang',os.environ.get('ALDOR_F128_CLANG','/usr/bin/clang')),
                           ('gcc',os.environ.get('ALDOR_F128_GCC','/opt/local/bin/gcc-mp-14'))]:
        binary=shutil.which(candidate) if not Path(candidate).is_absolute() else candidate
        if binary and Path(binary).is_file():compilers.append((name,shlex.split(binary)))
    results={}
    for name,cc in compilers:
        compile_run=subprocess.run(cc+['-std=c99','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(src/'aldor/src'),str(out/'check.c'),str(src/'aldor/src/foamc_core.c'),'-o',str(out/name)],capture_output=True,text=True)
        (out/(name+'.compile.out')).write_text(compile_run.stdout);(out/(name+'.compile.err')).write_text(compile_run.stderr)
        if compile_run.returncode:
            results[name]=dict(passed=0,failed=1,reason='strict C99 compile failed')
            continue
        run=subprocess.run([str(out/name)],capture_output=True,text=True)
        (out/(name+'.run.out')).write_text(run.stdout);(out/(name+'.run.err')).write_text(run.stderr)
        results[name]=dict(passed=5*len(rows) if run.returncode==0 else 0,failed=0 if run.returncode==0 else 1,
                           reason='' if run.returncode==0 else run.stderr[-500:])
    if not results:results['compiler-availability']=dict(passed=0,failed=0,skipped=1,reason='GCC14 and Clang unavailable')
    report=dict(results=results,cases=len(rows),seed=128003,oracle='exact Python Fraction; RN-even binary128',artifact_dir=str(out))
    encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    target=os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE')
    if target:Path(target).write_text(encoded)
    totals=[sum(v.get(k,0) for v in results.values()) for k in ('passed','failed','skipped')]
    print(f'Flo128 Add/Sub/Mul/Div/Sqrt exact: PASS={totals[0]} FAIL={totals[1]} SKIP={totals[2]}')
    print('Artifacts: '+str(out));return int(totals[1]!=0)

if __name__=='__main__':raise SystemExit(main())
