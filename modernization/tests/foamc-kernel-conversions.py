#!/usr/bin/env python3
# foamc-kernel-conversions.py: Independent bit-exact nearest-even
# conversion and payload oracles.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Independent bit-exact nearest-even conversion and payload oracles."""
import ctypes as C
import random
import struct
import sys
import math
from fractions import Fraction
l=C.CDLL(sys.argv[1]);r=random.Random(0xFADE128)
class B(C.Structure):_fields_=[('lo',C.c_uint64),('hi',C.c_uint64)]
def b(x):return B(x&((1<<64)-1),(x>>64)&((1<<64)-1))
def check(a,e,label):
    global checks
    checks+=1
    if a!=e:raise AssertionError((label,a,e))
checks=0
for typ,ft,rawfmt,pack in [(32,C.c_float,'<I','<f'),(64,C.c_double,'<Q','<d')]:
    f=getattr(l,'foamc_int_to_float'+str(typ))
    f.argtypes=[B,C.c_uint,C.c_int,C.POINTER(ft)];f.restype=C.c_int
    for w in (1,2,4,8,16,32,64,128):
        mask=(1<<w)-1
        cases=[0,1,2,3,mask,(1<<(w-1)),(1<<(w-1))-1]
        cases.extend(r.getrandbits(w) for _ in range(1400))
        for x in cases:
            x &= mask
            for sign in (0,1):
                raw=(x-(1<<w) if sign and x>>(w-1) else x)
                out=ft();st=f(b(x),w,sign,C.byref(out))
                if typ==32:
                    try: val=struct.unpack('<I',struct.pack('<f',raw))[0]
                    except (OverflowError, struct.error):val=0xff800000 if raw<0 else 0x7f800000
                else:
                    val=struct.unpack('<Q',struct.pack('<d',raw))[0]
                actual=struct.unpack(rawfmt,C.string_at(C.byref(out),typ//8))[0]
                check((st,actual),(0,val),(typ,w,sign,raw))
# exact IEEE bitcast, including payloads/signalling NaN bits
for typ in (32,64):
    src=C.c_uint32 if typ==32 else C.c_uint64
    flt=C.c_float if typ==32 else C.c_double
    un=getattr(l,f'foamc_bits{typ}_bitcast_float');un.argtypes=[src];un.restype=flt
    to=getattr(l,f'foamc_float{typ}_bitcast_bits');to.argtypes=[flt];to.restype=src
    # ctypes call boundary may quiet sNaNs and change payload; use quiet NaNs only.
    samples=[0,1,(1<<(typ-1)),(1<<typ)-1]
    samples.extend(r.getrandbits(typ) for _ in range(500))
    samples.extend([0x7fc00005] if typ==32 else [0x7ff8000000000005])
    for x in samples:
        expo=(x>> (23 if typ==32 else 52))& (255 if typ==32 else 2047)
        mant=x & ((1<<(23 if typ==32 else 52))-1)
        if expo==(255 if typ==32 else 2047) and mant and not (mant>>(22 if typ==32 else 51)):continue
        check(to(un(src(x))),x,('bitcast',typ,x))
def exact_ieee(value,width,mode=1):
    value=Fraction(value);negative=value<0;x=abs(value)
    p,eb={16:(11,5),32:(24,8),64:(53,11),128:(113,15)}[width]
    if not x:return int(negative)<<(width-1)
    emin=2-(1<<(eb-1));emax=(1<<(eb-1))-1
    e=x.numerator.bit_length()-x.denominator.bit_length()
    if x<Fraction(2)**e:e-=1
    scale=max(e,emin)-(p-1);y=x/Fraction(2)**scale;q,rem=divmod(y.numerator,y.denominator)
    inc=(mode==1 and (2*rem>y.denominator or (2*rem==y.denominator and q&1))) or (mode==2 and not negative and rem) or (mode==3 and negative and rem)
    q+=bool(inc)
    if q>=1<<p:q>>=1;e+=1
    sign=int(negative)<<(width-1)
    if e>emax:
        to_inf=mode==1 or (mode==2 and not negative) or (mode==3 and negative)
        return sign|(((1<<eb)-1)<<(p-1)) if to_inf else sign|(((1<<eb)-2)<<(p-1))|((1<<(p-1))-1)
    if q<1<<(p-1):return sign|q
    return sign|((max(e,emin)-emin+1)<<(p-1))|(q-(1<<(p-1)))

tofloat=l.foamc_integer_to_float_bits
tofloat.argtypes=[B,C.c_uint,C.c_int,C.c_uint,C.c_int,C.c_int,C.POINTER(C.c_uint64)]
tofloat.restype=C.c_int
for fw in (32,64):
    for iw in (16,32,64,128):
        vals={0,1,(1<<iw)-1,1<<(iw-1),(1<<(iw-1))-1}
        vals.update(r.getrandbits(iw) for _ in range(300))
        for bits in vals:
            bits &= (1<<iw)-1
            for signed in (0,1):
                value=bits-(1<<iw) if signed and bits>>(iw-1) else bits
                for mode in range(4):
                    out=C.c_uint64();st=tofloat(b(bits),iw,signed,fw,mode,0,C.byref(out))
                    check((st,out.value),(0,exact_ieee(value,fw,mode)),('integer-float',iw,signed,fw,mode,value))

fconv=l.foamc_float_convert_bits
fconv.argtypes=[C.c_uint64,C.c_uint,C.c_uint,C.c_int,C.c_int,C.POINTER(C.c_uint64)];fconv.restype=C.c_int
for half in range(1 << 16):
    exponent=(half >> 10) & 31
    fraction=half & 1023
    out=C.c_uint64()
    st=fconv(half,16,32,1,0,C.byref(out))
    if exponent==31 and fraction:
        expected=((half >> 15) << 31) | 0x7fc00000
    else:
        value=struct.unpack('<e',struct.pack('<H',half))[0]
        expected=struct.unpack('<I',struct.pack('<f',value))[0]
    check((st,out.value),(0,expected),('f16-f32',half))
for raw in [0,1,0x8000000000000000,0x3ff0000010000000,0x380fffffe0000000,0x7fefffffffffffff,
            0x7ff0000000000000,0xfff0000000000000,0x7ff8000000000001]+[r.getrandbits(64) for _ in range(1200)]:
    exponent=(raw>>52)&0x7ff;fraction=raw&((1<<52)-1)
    if exponent==0x7ff:
        continue
    value=Fraction(struct.unpack('<d',struct.pack('<Q',raw))[0])
    for mode in range(4):
        out=C.c_uint64();st=fconv(raw,64,32,mode,0,C.byref(out))
        expected=exact_ieee(value,32,mode)
        if value==0:expected=(raw>>32)&0x80000000
        check((st,out.value),(0,expected),('f64-f32',raw,mode))

def f128_fraction(raw):
    sign=-1 if raw>>127 else 1
    exponent=(raw>>112)&0x7fff;fraction=raw&((1<<112)-1)
    if exponent==0x7fff:return None
    if exponent==0:significand=fraction;power=1-16383-112
    else:significand=(1<<112)|fraction;power=exponent-16383-112
    return sign*Fraction(significand)*(Fraction(2)**power)

f128to=l.foamc_float128_to_float_bits
f128to.argtypes=[B,C.c_uint,C.POINTER(C.c_uint64)];f128to.restype=C.c_int
to128=l.foamc_float_bits_to_float128
to128.argtypes=[C.c_uint64,C.c_uint,C.POINTER(B)];to128.restype=C.c_int
special128=[0,1,1<<127,(1<<127)|1,0x7fff<<112,(1<<127)|(0x7fff<<112),
            (0x7fff<<112)|1,(1<<127)|(0x7fff<<112)|1,
            (0x7fff<<112)|(1<<111)|5,(1<<127)|(0x7fff<<112)|(1<<111)|5]
for raw in special128+[r.getrandbits(128) for _ in range(5000)]:
    exp=(raw>>112)&0x7fff;frac=raw&((1<<112)-1);sign=raw>>127
    for width in (16,32,64):
        out=C.c_uint64();st=f128to(b(raw),width,C.byref(out))
        if exp==0x7fff:
            p,eb={16:(11,5),32:(24,8),64:(53,11)}[width]
            expected=(sign<<(width-1))|(((1<<eb)-1)<<(p-1))
            if frac:expected|=1<<(p-2)
        else:
            expected=exact_ieee(f128_fraction(raw),width)
            if exp==0 and frac==0:expected=sign<<(width-1)
        check((st,out.value),(0,expected),('f128-narrow',raw,width))

for width,raws in ((16,range(1<<16)),
                   (32,[r.getrandbits(32) for _ in range(4000)]),
                   (64,[r.getrandbits(64) for _ in range(4000)])):
    eb,p={16:(5,11),32:(8,24),64:(11,53)}[width];expmask=(1<<eb)-1;fracmask=(1<<(p-1))-1
    for raw in raws:
        out=B();st=to128(raw,width,C.byref(out));actual=out.lo|(out.hi<<64)
        exp=(raw>>(p-1))&expmask;frac=raw&fracmask;sign=raw>>(width-1)
        if exp==expmask:
            expected=(sign<<127)|(0x7fff<<112)
            if frac:expected|=1<<111
        elif exp==0 and frac==0:expected=sign<<127
        else:
            fmt={16:('<e','<H'),32:('<f','<I'),64:('<d','<Q')}[width]
            value=Fraction(struct.unpack(fmt[0],struct.pack(fmt[1],raw))[0])
            expected=exact_ieee(value,128)
            if value==0:expected=sign<<127
        check((st,actual),(0,expected),('ieee-widen',width,raw))

toint=l.foamc_float_to_integer_bits
toint.argtypes=[C.c_uint64,C.c_uint,C.c_uint,C.c_int,C.c_int,C.c_int,C.POINTER(B)];toint.restype=C.c_int
def rounded_integer(x,mode):
    if mode==0:return abs(x.numerator)//x.denominator * (-1 if x<0 else 1)
    if mode==1:
        neg=x<0;a=abs(x);q,rem=divmod(a.numerator,a.denominator)
        return (-1 if neg else 1)*(q+(2*rem>a.denominator or (2*rem==a.denominator and q&1)))
    return -((-x.numerator)//x.denominator) if mode==2 and x<0 else (x.numerator//x.denominator+bool(x.numerator%x.denominator)) if mode==2 else (x.numerator//x.denominator)
float_inputs=[0,0x80000000,0x3f800000,0xbf800000,0x3f000000,0xbf000000,0x3fc00000,0xbfc00000,
              0x7f800000,0xff800000,0x7fc00000]+[r.getrandbits(32) for _ in range(2000)]
for raw in float_inputs:
    ex=(raw>>23)&255;fr=raw&0x7fffff
    if ex==255: value=None
    else:value=Fraction(struct.unpack('<f',struct.pack('<I',raw))[0])
    for iw in (16,32,64,128):
      for signed in (0,1):
       for mode in range(4):
        rounded=None if value is None else rounded_integer(value,mode)
        lo=-(1<<(iw-1)) if signed else 0;hi=(1<<(iw-1))-1 if signed else (1<<iw)-1
        st_expected=0 if rounded is not None and lo<=rounded<=hi else 7
        if st_expected==0:expected=rounded%(1<<iw)
        out=B();st=toint(raw,32,iw,signed,mode,0,C.byref(out))
        actual=out.lo|(out.hi<<64)
        check((st,actual),(st_expected,expected if st_expected==0 else actual),('float-int',raw,iw,signed,mode))

# Exact binary64 values around every fixed-integer range boundary. The source
# value is decoded from its interchange bits before checking the independent
# rational oracle; `nextafter` supplies adjacent binary64 values.
f64_values={0.0,-0.0,0.5,-0.5,1.5,-1.5}
for iw in (16,32,64,128):
    signed_edge=math.ldexp(1.0,iw-1)
    nat_edge=math.ldexp(1.0,iw)
    for edge in (signed_edge,nat_edge):
        f64_values.update((edge,-edge,math.nextafter(edge,0.0),
                           math.nextafter(edge,math.inf),
                           math.nextafter(-edge,0.0),
                           math.nextafter(-edge,-math.inf)))
    if iw<=53:
        f64_values.update((float((1<<(iw-1))-1),float(-((1<<(iw-1)))),
                           float((1<<iw)-1)))
f64_values.update((math.inf,-math.inf,math.nan))
for value in f64_values:
    raw=struct.unpack('<Q',struct.pack('<d',value))[0]
    exponent=(raw>>52)&0x7ff;fraction=raw&((1<<52)-1)
    exact=None if exponent==0x7ff else Fraction(value)
    for iw in (16,32,64,128):
      for signed in (0,1):
       lo=-(1<<(iw-1)) if signed else 0
       hi=(1<<(iw-1))-1 if signed else (1<<iw)-1
       for mode in range(4):
        rounded=None if exact is None else rounded_integer(exact,mode)
        fits=rounded is not None and lo<=rounded<=hi
        out=B();st=toint(raw,64,iw,signed,mode,0,C.byref(out))
        check(st,0 if fits else 7,('f64-int-status',raw,iw,signed,mode))
        if fits:check(out.lo|(out.hi<<64),rounded%(1<<iw),('f64-int-value',raw,iw,signed,mode))
        out=B();st=toint(raw,64,iw,signed,mode,1,C.byref(out))
        sat_valid=exact is not None or exponent==0x7ff and fraction==0
        check(st,0 if sat_valid else 7,('f64-int-sat-status',raw,iw,signed,mode))
        if sat_valid:
            if exponent==0x7ff: sat_value=lo if value<0 else hi
            else: sat_value=max(lo,min(hi,rounded))
            check(out.lo|(out.hi<<64),sat_value%(1<<iw),('f64-int-sat-value',raw,iw,signed,mode))
print('PASS',checks,'bit-exact numeric and representation conversion checks')
