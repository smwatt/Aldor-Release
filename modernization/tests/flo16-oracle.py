#!/usr/bin/env python3
# flo16-oracle.py: Independent exact binary16 oracle for the portable C99
# implementation.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Independent exact binary16 oracle for the portable C99 implementation."""
import json,random,subprocess,tempfile
from fractions import Fraction
from math import isqrt
from pathlib import Path

SIGN=0x8000;QNAN=0x7e00;POSINF=0x7c00;NEGINF=0xfc00

def finite(a):return ((a>>10)&31)!=31
def nan(a):return ((a>>10)&31)==31 and (a&1023)!=0
def inf(a):return (a&0x7fff)==POSINF
def zero(a):return (a&0x7fff)==0
def value(a):
    e=(a>>10)&31;f=a&1023;m=f if e==0 else 1024+f;p=(-14 if e==0 else e-15)-10
    x=Fraction(m)*(Fraction(2)**p)
    return -x if a&SIGN else x

def encode(x,zero_sign=0):
    x=Fraction(x);sign=int(x<0) if x else zero_sign;x=abs(x)
    if not x:return SIGN if sign else 0
    e=x.numerator.bit_length()-x.denominator.bit_length()
    if x<Fraction(2)**e:e-=1
    scale=max(e,-14)-10;y=x/(Fraction(2)**scale)
    q,r=divmod(y.numerator,y.denominator)
    if 2*r>y.denominator or (2*r==y.denominator and q&1):q+=1
    if q>=2048:q>>=1;e+=1
    if q>=1024 and e < -14:e=-14
    if e>15:return (SIGN if sign else 0)|POSINF
    return (SIGN if sign else 0)|(q if q<1024 else ((e+15)<<10)|(q-1024))

def add(a,b):
    if nan(a) or nan(b):return QNAN
    if inf(a) or inf(b):
        if inf(a) and inf(b) and ((a^b)&SIGN):return QNAN
        return a if inf(a) else b
    if zero(a) and zero(b):return SIGN if (a&SIGN and b&SIGN) else 0
    return encode(value(a)+value(b))
def mul(a,b):
    sign=int(bool((a^b)&SIGN))
    if nan(a) or nan(b) or (zero(a) and inf(b)) or (inf(a) and zero(b)):return QNAN
    if inf(a) or inf(b):return (SIGN if sign else 0)|POSINF
    if zero(a) or zero(b):return SIGN if sign else 0
    return encode(value(a)*value(b))
def div(a,b):
    sign=int(bool((a^b)&SIGN))
    if nan(a) or nan(b) or (zero(a) and zero(b)) or (inf(a) and inf(b)):return QNAN
    if inf(a) or zero(b):return (SIGN if sign else 0)|POSINF
    if inf(b) or zero(a):return SIGN if sign else 0
    return encode(value(a)/value(b))
def sqrt(a):
    if zero(a):return a
    if nan(a) or a&SIGN:return QNAN
    if inf(a):return a
    x=value(a);e=x.numerator.bit_length()-x.denominator.bit_length()
    if x<Fraction(2)**e:e-=1
    oe=e//2;scaled=x*Fraction(2)**(26-2*oe)
    q=isqrt(scaled.numerator//scaled.denominator)
    if q*q*scaled.denominator!=scaled.numerator:q|=1
    return encode(Fraction(q)*Fraction(2)**(oe-13))

def next_value(a):
    if nan(a) or a==POSINF:return a
    if zero(a):return 1
    return a-1 if a&SIGN else a+1

def prev_value(a):
    if nan(a) or a==NEGINF:return a
    if zero(a):return SIGN|1
    return a+1 if a&SIGN else a-1

def classification(a):
    return (int(zero(a)),int(not nan(a) and not zero(a) and bool(a&SIGN)),
            int(not nan(a) and not zero(a) and not(a&SIGN)),int(finite(a)),
            int(inf(a)),int(nan(a)),int(bool(a&SIGN)))

def main():
    import argparse,os
    ap=argparse.ArgumentParser();ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);a=ap.parse_args()
    root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='flo16-oracle-',dir=scratch))
    rng=random.Random(160051)
    special=[0,SIGN,1,SIGN|1,0x03ff,0x0400,0x3bff,0x3c00,0x3c01,0x4000,0x7bff,0xfbff,POSINF,NEGINF,QNAN,0x7fff]
    pairs=[(x,y) for x in special for y in special]
    pairs += [(rng.randrange(65536),rng.randrange(65536)) for _ in range(4096)]
    rows=[(x,y,add(x,y),add(x,y^SIGN),mul(x,y),div(x,y)) for x,y in pairs]
    (out/'cases.json').write_text(json.dumps(rows))
    h=['#include <stdio.h>','#include "foamc_float16.h"',
       'struct row{unsigned short a,b,ad,su,mu,di;};','static const struct row rows[]={']
    h += [f'{{{x},{y},{z},{s},{m},{d}}},' for x,y,z,s,m,d in rows]
    h += ['};','static const unsigned short sqrt_expected[65536]={']
    h += [','.join(str(sqrt(x)) for x in range(i,min(i+256,65536)))+',' for i in range(0,65536,256)]
    h += ['};','static const unsigned short next_expected[65536]={']
    h += [','.join(str(next_value(x)) for x in range(i,min(i+256,65536)))+',' for i in range(0,65536,256)]
    h += ['};','static const unsigned short prev_expected[65536]={']
    h += [','.join(str(prev_value(x)) for x in range(i,min(i+256,65536)))+',' for i in range(0,65536,256)]
    h += ['};','static const unsigned char class_expected[65536]={']
    h += [','.join(str(sum(v<<j for j,v in enumerate(classification(x)))) for x in range(i,min(i+256,65536)))+',' for i in range(0,65536,256)]
    h += ['};','int main(void){unsigned i;unsigned long unary=0,binary=0;for(i=0;i<65536u;++i){unsigned short a=(unsigned short)i;unsigned char c=class_expected[i];if(foamc_f16_neg(a)!=(unsigned short)(a^0x8000u)||foamc_f16_abs(a)!=(unsigned short)(a&0x7fffu)||foamc_f16_sqrt(a)!=sqrt_expected[i]||foamc_f16_next(a)!=next_expected[i]||foamc_f16_prev(a)!=prev_expected[i]||foamc_f16_zero(a)!=(int)((c>>0)&1u)||foamc_f16_is_negative(a)!=(int)((c>>1)&1u)||foamc_f16_is_positive(a)!=(int)((c>>2)&1u)||foamc_f16_is_finite(a)!=(int)((c>>3)&1u)||foamc_f16_inf(a)!=(int)((c>>4)&1u)||foamc_f16_nan(a)!=(int)((c>>5)&1u)||foamc_f16_signbit(a)!=(unsigned)((c>>6)&1u))return 1;++unary;}']
    h += ['if(foamc_f16_zero_value()!=0||foamc_f16_one()!=0x3c00u||foamc_f16_neg_zero()!=0x8000u||foamc_f16_neg_one()!=0xbc00u||foamc_f16_min_val()!=0xfbffu||foamc_f16_max_val()!=0x7bffu||foamc_f16_eps()!=0x1400u||foamc_f16_min_norm()!=0x0400u)return 1;']
    h += ['for(i=0;i<sizeof(rows)/sizeof(rows[0]);++i){const struct row*r=&rows[i];unsigned short a=foamc_f16_add(r->a,r->b),s=foamc_f16_sub(r->a,r->b),m=foamc_f16_mul(r->a,r->b),d=foamc_f16_div(r->a,r->b);if(a!=r->ad||s!=r->su||m!=r->mu||d!=r->di){fprintf(stderr,"row %u operands=%04x,%04x add=%04x/%04x sub=%04x/%04x mul=%04x/%04x div=%04x/%04x\\n",i,r->a,r->b,a,r->ad,s,r->su,m,r->mu,d,r->di);return 1;}++binary;}printf("Flo16 exact oracle PASS=%lu FAIL=0\\n",unary*12+binary*4+8);return 0;}']
    (out/'check.c').write_text('\n'.join(h)+'\n')
    cc=os.environ.get('HOST_CC','/usr/bin/clang');binary=out/'check'
    c=subprocess.run([cc,'-std=c99','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(src/'aldor/src'),str(out/'check.c'),'-o',str(binary)],capture_output=True,text=True)
    (out/'compile.err').write_text(c.stderr)
    def publish(passed,failed,reason=''):
        path=os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE')
        if path:
            label='exact-binary16-oracle/'+Path(cc).name
            row=dict(passed=passed,failed=failed,skipped=0)
            if reason:row['reason']=reason
            Path(path).write_text(json.dumps(dict(results={label:row},artifact_dir=str(out)),indent=2)+'\n')
    if c.returncode:
        print(c.stderr);publish(0,1,'strict C99 oracle compilation failed');return 1
    r=subprocess.run([str(binary)],capture_output=True,text=True);(out/'run.out').write_text(r.stdout);(out/'run.err').write_text(r.stderr)
    print(r.stdout.strip());
    if r.returncode:print(r.stderr.strip())
    passed=803848 if r.returncode==0 else 0
    publish(passed,int(r.returncode!=0),'oracle executable failed' if r.returncode else '')
    print('Artifacts: '+str(out));return r.returncode
if __name__=='__main__':raise SystemExit(main())
