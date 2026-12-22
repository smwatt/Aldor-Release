#!/usr/bin/env python3
# foamc-kernel-differential.py: Independent mathematical oracle for the
# portable primitive kernel.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Independent mathematical oracle for the portable primitive kernel."""
import ctypes as C
import math
import random
import sys
from pathlib import Path

LIB = C.CDLL(sys.argv[1])
R = random.Random(0xA1D036)
CHECKS = 0
WIDTHS=(1,2,4,8,16,32,64,128)

class B(C.Structure):
    _fields_=[('lo',C.c_uint64),('hi',C.c_uint64)]
class AR(C.Structure):
    _fields_=[('value',B),('overflow',C.c_uint)]
class DR(C.Structure):
    _fields_=[('quotient',B),('remainder',B)]
class WD(C.Structure):
    _fields_=[('low',C.c_uint64),('high',C.c_uint64),('remainder',C.c_uint64)]
class WS(C.Structure):
    _fields_=[('quotient',C.c_uint64),('remainder',C.c_uint64)]
class WP(C.Structure):
    _fields_=[('low',C.c_uint64),('high',C.c_uint64)]

def bind(name, restype, *args):
    f=getattr(LIB,name);f.argtypes=args;f.restype=restype;return f

def value(x):return B(x&((1<<64)-1),(x>>64)&((1<<64)-1))
def number(b):return int(b.lo)|(int(b.hi)<<64)
def expect(ok, info):
    global CHECKS
    CHECKS+=1
    if not ok:raise AssertionError(info)
def signed(x,w):return x-(1<<w) if x>>(w-1) else x

add=bind('foamc_integer_add',C.c_int,B,B,C.c_uint,C.c_int,C.c_int,C.POINTER(AR))
sub=bind('foamc_integer_sub',C.c_int,B,B,C.c_uint,C.c_int,C.c_int,C.POINTER(AR))
mul=bind('foamc_integer_mul',C.c_int,B,B,C.c_uint,C.c_int,C.c_int,C.POINTER(AR))
div=bind('foamc_integer_div',C.c_int,B,B,C.c_uint,C.c_int,C.POINTER(DR))
mod=bind('foamc_integer_mod',C.c_int,B,B,C.c_uint,C.c_int,C.POINTER(B))
shl=bind('foamc_shl',B,B,C.c_uint,C.c_uint)
shr=bind('foamc_shr',B,B,C.c_uint,C.c_uint)
sar=bind('foamc_sar',B,B,C.c_uint,C.c_uint)
rotl=bind('foamc_rotl',B,B,C.c_uint,C.c_uint)
rotr=bind('foamc_rotr',B,B,C.c_uint,C.c_uint)
compress=bind('foamc_compress',B,B,B,C.c_uint)
expand=bind('foamc_expand',B,B,B,C.c_uint)
reverse=bind('foamc_reverse_bits',B,B,C.c_uint)
rev8=bind('foamc_reverse_bytes',C.c_int,B,C.c_uint,C.POINTER(B))
extract=bind('foamc_extract',C.c_int,B,C.c_uint,C.c_uint,C.c_uint,C.POINTER(B))
insert=bind('foamc_insert',C.c_int,B,B,C.c_uint,C.c_uint,C.c_uint,C.POINTER(B))
concat=bind('foamc_concat',C.c_int,B,B,C.c_uint,C.POINTER(B))
pc=bind('foamc_popcount',C.c_uint,B,C.c_uint)
clz=bind('foamc_clz',C.c_uint,B,C.c_uint)
ctz=bind('foamc_ctz',C.c_uint,B,C.c_uint)
mi=bind('foamc_mod_inv',C.c_int,C.c_uint64,C.c_uint64,C.POINTER(C.c_uint64))
mm=bind('foamc_mod_mul',C.c_int,C.c_uint64,C.c_uint64,C.c_uint64,C.POINTER(C.c_uint64))
mp=bind('foamc_mod_pow',C.c_int,C.c_uint64,C.c_uint64,C.c_uint64,C.POINTER(C.c_uint64))
md=bind('foamc_mod_div',C.c_int,C.c_uint64,C.c_uint64,C.c_uint64,C.POINTER(C.c_uint64))
wd=bind('foamc_word_divhilo',C.c_int,C.c_uint64,C.c_uint64,C.c_uint64,C.POINTER(WD))
ws=bind('foamc_word_divstep',C.c_int,C.c_uint64,C.c_uint64,C.c_uint64,C.POINTER(WS))
wm=bind('foamc_word_mul',WP,C.c_uint64,C.c_uint64)
wma=bind('foamc_word_muladd',WP,C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint64)

for w in WIDTHS:
    mask=(1<<w)-1
    vals=[x&mask for x in (0,1,2,3,mask,mask-1,1<<(w-1))]
    vals.extend(R.getrandbits(w) for _ in range(110))
    for a in vals:
        for b in (R.choice(vals),R.getrandbits(w)):
            for sign in (0,1):
                x=signed(a,w) if sign else a
                y=signed(b,w) if sign else b
                minval=-(1<<(w-1)) if sign else 0
                maxval=(1<<(w-1))-1 if sign else mask
                for op,func,real in (('add',add,x+y),('sub',sub,x-y),('mul',mul,x*y)):
                    for mode in (0,1,2):
                        out=AR()
                        status=func(value(a),value(b),w,sign,mode,C.byref(out))
                        overflow=int(not(minval<=real<=maxval))
                        expected=(minval if real<minval else maxval if real>maxval else real) if mode==1 else real
                        expect(status==0 and out.overflow==overflow and number(out.value)==(expected&mask),
                               ('arith',w,sign,mode,op,a,b,real,status,number(out.value),out.overflow,expected&mask))
                if y and not(sign and x==minval and y==-1):
                    out=DR();status=div(value(a),value(b),w,sign,C.byref(out))
                    q=(abs(x)//abs(y))*(-1 if (x<0) != (y<0) else 1)
                    remainder=x-y*q
                    expect(status==0 and number(out.quotient)==(q&mask)
                           and number(out.remainder)==(remainder&mask),
                           ('div',w,sign,a,b,q,remainder,number(out.quotient),number(out.remainder)))
                if y:
                    out=B();status=mod(value(a),value(b),w,sign,C.byref(out))
                    expect(status==0 and number(out)==x%abs(y),('mod',w,sign,a,b,x%abs(y),number(out)))
            for count in (0,1,w-1,w,w+1,127,128,129):
                k=count%w
                expect(number(shl(value(a),count,w))==((a<<count)&mask),('shl',w,a,count))
                expect(number(shr(value(a),count,w))==(a>>count),('shr',w,a,count))
                expect(number(sar(value(a),count,w))==(signed(a,w)>>count)&mask,('sar',w,a,count))
                expect(number(rotl(value(a),count,w))==(((a<<k)|(a>>(w-k if k else 0)))&mask),('rotl',w,a,count))
                expect(number(rotr(value(a),count,w))==(((a>>k)|(a<<(w-k if k else 0)))&mask),('rotr',w,a,count))
            v=R.getrandbits(w)
            selected=[i for i in range(w) if v>>i&1]
            gathered=sum(((a>>bit)&1)<<j for j,bit in enumerate(selected))
            deposited=sum(((a>>j)&1)<<bit for j,bit in enumerate(selected))
            expect(number(compress(value(a),value(v),w))==gathered,('compress',w,a,v))
            expect(number(expand(value(a),value(v),w))==deposited,('expand',w,a,v))
            expect(number(reverse(value(a),w))==int(f'{a:0{w}b}'[::-1],2),('rev',w,a))
            if w>=8:
                out=B();status=rev8(value(a),w,C.byref(out))
                expect(status==0 and number(out)==int.from_bytes(a.to_bytes(w//8,'little'),'big'),('rev8',w,a))
            expect(pc(value(a),w)==bin(a).count('1'),('pc',w,a))
            expect(clz(value(a),w)==w-a.bit_length(),('clz',w,a))
            expect(ctz(value(a),w)==(w if a==0 else (a&-a).bit_length()-1),('ctz',w,a))
            start=R.randrange(w+1);count=R.randrange(w+2)
            n=min(count,w-start)
            out=B();s=extract(value(a),w,start,count,C.byref(out))
            expect(s==0 and number(out)==((a>>start)&((1<<n)-1)),('extract',w,a,start,count))
            out=B();s=insert(value(a),value(b),w,start,count,C.byref(out))
            region=((1<<n)-1)<<start
            e=((a&~region)|((b<<start)&region))&mask
            expect(s==0 and number(out)==e,('insert',w,a,b,start,count,number(out),e))
            if w<=64:
                out=B();status=concat(value(a),value(b),w,C.byref(out))
                expect(status==0 and number(out)==(a<<w)|b,('concat',w,a,b))

for _ in range(300):
    a=R.getrandbits(64);b=R.getrandbits(64);c=R.getrandbits(64);k=R.getrandbits(64)
    r=wm(a,b);exp=a*b
    expect((r.high<<64)|r.low==exp,('wide-mul',a,b))
    r=wma(a,b,c,k);exp=a+b*c+k
    expect((r.high<<64)|r.low==exp,('wide-muladd',a,b,c,k))
    d=R.getrandbits(64) or 1
    out=WD(); status=wd(a,b,d,C.byref(out))
    q,rem=divmod((a<<64)|b,d)
    expect(status==0 and out.high==(q>>64) and out.low==(q&((1<<64)-1)) and out.remainder==rem,('wide-div',a,b,d))
    reduced_hi=a%d
    step=WS();status=ws(reduced_hi,b,d,C.byref(step))
    qstep,rstep=divmod((reduced_hi<<64)|b,d)
    expect(status==0 and step.quotient==qstep and step.remainder==rstep
           and d*step.quotient+step.remainder==(reduced_hi<<64)|b and step.remainder<d,
           ('reduced-div',b,reduced_hi,d,status,step.quotient,step.remainder))
zero=WD();expect(wd(0,1,0,C.byref(zero))==3,('wide-div-zero-status',))
step=WS();expect(ws(0,1,0,C.byref(step))==3,('reduced-div-zero-status',))
expect(ws(1,0,1,C.byref(step))==2,('reduced-div-precondition-status',))

for _ in range(400):
    a=R.getrandbits(64);b=R.getrandbits(64);m=R.getrandbits(64) or 1
    out=C.c_uint64();s=mm(a,b,m,C.byref(out))
    expect(s==0 and out.value==a*b%m,('mulmod',a,b,m,out.value))
    ex=R.getrandbits(16)
    s=mp(a,ex,m,C.byref(out))
    expect(s==0 and out.value==pow(a,ex,m),('powmod',a,ex,m,out.value))
    s=mi(a,m,C.byref(out))
    gcd=math.gcd(a,m)
    expect((s==0)==(gcd==1),('inv-status',a,m,s,gcd))
    if s==0:
        expect((a*out.value)%m==1%m,('inv-value',a,m,out.value))
        s=md(b,a,m,C.byref(out))
        expect(s==0 and (a*out.value)%m==b%m,('divmod',a,b,m,out.value))

fma=bind('foamc_float64_muladd',C.c_double,C.c_double,C.c_double,C.c_double)
expect(fma(1+2**-27,1-2**-27,-1)==-(2.0**-54),'fma64')
charvalid=bind('foamc_char_valid',C.c_int,C.c_uint32)
charstep=bind('foamc_char_next',C.c_int,C.c_uint32,C.POINTER(C.c_uint32))
out=C.c_uint32()
expect(charvalid(0xd800)==0 and charvalid(0x10ffff)==1,'unicode-valid')
expect(charstep(0xd7ff,C.byref(out))==0 and out.value==0xe000,'unicode-next')
print('PASS',CHECKS,'mathematical oracle checks, widths',WIDTHS)
