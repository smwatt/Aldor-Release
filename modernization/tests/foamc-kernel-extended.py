#!/usr/bin/env python3
# foamc-kernel-extended.py: Pure Python differential oracle for new v2
# helpers, no Aldor dependency.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Pure Python differential oracle for new v2 helpers, no Aldor dependency."""
import ctypes as C
import math
import random
import sys
from pathlib import Path
L = C.CDLL(sys.argv[1]); r = random.Random(0x36A229)
class B(C.Structure): _fields_ = [('lo',C.c_uint64),('hi',C.c_uint64)]
class WP(C.Structure): _fields_ = [('low',C.c_uint64),('high',C.c_uint64)]

def bits(x): return B(x&((1<<64)-1), (x>>64)&((1<<64)-1))
def num(x):return int(x.lo)|(int(x.hi)<<64)
def bind(name, restype,*args):
    f=getattr(L,name);f.restype=restype;f.argtypes=args;return f
ptr=C.POINTER(B)
func={}
for op,n in [('neg',2),('inv',2),('add',3),('sub',3),('mul',3),('div',3),('pow',3)]:
    func[op]=bind('foamc_bits_mod_'+op,C.c_int,*([B]*n),C.c_uint,ptr)
# gcd / integer length
fg=bind('foamc_integer_gcd',C.c_int,B,B,C.c_uint,C.c_int,ptr)
fl=bind('foamc_integer_length',C.c_int,B,C.c_uint,C.c_int,C.POINTER(C.c_uint))
fa=bind('foamc_word_addstep',WP,C.c_uint64,C.c_uint64,C.c_uint64)
fs=bind('foamc_word_substep',WP,C.c_uint64,C.c_uint64,C.c_uint64)
fw=bind('foamc_word_shift',WP,C.c_uint64,C.c_uint64,C.c_uint,C.c_int,C.c_int)
checks=0

def expect(ok, info):
    global checks; checks+=1
    if not ok: raise AssertionError(info)

for w in (1,2,4,8,16,32,64,128):
    mask=(1<<w)-1
    for i in range(85):
        x=r.getrandbits(w); y=r.getrandbits(w)
        output=B();s=fg(bits(x),bits(y),w,0,C.byref(output))
        expect(s==0 and num(output)==math.gcd(x,y),('gcd',w,x,y,s,num(output)))
        length=C.c_uint();s=fl(bits(x),w,0,C.byref(length))
        expect(s==0 and length.value==x.bit_length(),('length',w,x,length.value))
        if w<=2:continue
        m=r.getrandbits(w) or 2
        if m<=1:m=2
        if m>mask:m=mask
        if m<=1:continue
        e=r.getrandbits(min(w,40))
        arguments={'neg':(x,m),'add':(x,y,m),'sub':(x,y,m),
                   'mul':(x,y,m),'pow':(x,e,m),'inv':(x,m),'div':(x,y,m)}
        for op,args in arguments.items():
            status=func[op](*[bits(v) for v in args],w,C.byref(output))
            if op=='neg':exp=(-x)%m
            elif op=='add':exp=(x+y)%m
            elif op=='sub':exp=(x-y)%m
            elif op=='mul':exp=(x*y)%m
            elif op=='pow':exp=pow(x,e,m)
            elif op=='inv':
                if math.gcd(x,m)!=1:
                    expect(status==5,('inv-nonunit',w,x,m,status));continue
                exp=pow(x,-1,m)
            else:
                if math.gcd(y,m)!=1:
                    expect(status==5,('div-nonunit',w,x,y,m,status));continue
                exp=(x*pow(y,-1,m))%m
            expect(status==0 and num(output)==exp,
                   ('mod',op,w,x,y,m,status,num(output),exp))

for i in range(1200):
    x,y,z=[r.getrandbits(64) for _ in range(3)]
    v=fa(x,y,z);n=x+y+z
    expect((v.high,v.low)==(n>>64,n&((1<<64)-1)),('step+',x,y,z,v.high,v.low))
    v=fs(x,y,z);n=x-y-z
    expect((v.high,v.low)==(((-n+(1<<64)-1)>>64) if n<0 else 0,n&((1<<64)-1)),('step-',x,y,z,v.high,v.low,n))
    hi,lo=x,y
    signed=((hi<<64)|lo)
    if signed>>127:signed-=1<<128
    for count in (0,1,63,64,65,127,128,129,255):
        for direction,arithmetic in [(0,0),(0,1),(1,0)]:
            v=fw(hi,lo,count,direction,arithmetic)
            n=(hi<<64)|lo
            exp = (n<<count) if direction else (signed>>count if arithmetic else n>>count)
            expect((v.high<<64)|v.low==exp&((1<<128)-1),('wide-shift',hi,lo,count,direction,arithmetic))
print('PASS',checks,'extended oracle checks')
