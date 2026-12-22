#!/usr/bin/env python3
# flo128-int-conversion-oracle.py: Independent Fraction oracle for the
# portable Flo128/integer kernels.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Independent Fraction oracle for the portable Flo128/integer kernels."""
import argparse
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CORE = ROOT / "distro/aldor/src/foamc_core.c"
HEADER = ROOT / "distro/aldor/src"
DRIVER = r'''#include <stdio.h>
#include <inttypes.h>
#include "foamc_core.h"
int main(void) {
    char op; unsigned width, is_signed; uint64_t hi,lo;
    while (scanf(" %c %u %u %" SCNx64 " %" SCNx64, &op,&width,&is_signed,&hi,&lo)==5) {
        foamc_bits128 in={lo,hi},out={0,0}; foamc_status status;
        if (op=='I') status=foamc_integer_to_float128_bits(in,width,
            is_signed?FOAMC_SIGNED:FOAMC_UNSIGNED,&out);
        else status=foamc_float128_to_integer_bits(in,width,
            is_signed?FOAMC_SIGNED:FOAMC_UNSIGNED,&out);
        printf("%u %016" PRIx64 " %016" PRIx64 "\n",(unsigned)status,out.hi,out.lo);
    }
    return 0;
}'''

def f128_integer(value):
    sign = value < 0
    n = abs(value)
    if n == 0:
        return 0
    length = n.bit_length()
    shift = max(0, length - 113)
    q, rem = divmod(n, 1 << shift)
    if shift and (2*rem > (1 << shift) or
                  (2*rem == (1 << shift) and (q & 1))):
        q += 1
    if q == 1 << 113:
        q >>= 1
        length += 1
    if length < 113:
        q <<= 113-length
    exp = length - 1 + 16383
    bits = ((int(sign) << 127) | (exp << 112) | (q & ((1 << 112)-1)))
    return bits

def decode(bits):
    sign = -1 if bits >> 127 else 1
    exp = (bits >> 112) & 0x7fff
    frac = bits & ((1 << 112)-1)
    if exp == 0x7fff:
        return None
    if exp == 0 and frac == 0:
        return Fraction(0)
    sig = frac if exp == 0 else (1 << 112) | frac
    power = (1-16383-112) if exp == 0 else exp-16383-112
    value = Fraction(sig * (1 << power)) if power >= 0 else Fraction(sig,1 << -power)
    return sign * value

def integer_cases():
    cases=[]
    for width in (16,32,64,128):
        signed_values = {0,1,-1,-(1 << (width-1)),(1 << (width-1))-1}
        unsigned_values = {0,1,(1 << width)-1}
        if width==128:
            signed_values.update((1 << 113, (1 << 113)+1, (1 << 113)+3,
                                  (1 << 127)-1))
            unsigned_values.update((1 << 113, (1 << 113)+1, (1 << 113)+3))
        for signed, values in ((1,signed_values),(0,unsigned_values)):
            for n in sorted(values):
                raw=n & ((1<<width)-1)
                cases.append(('I',width,signed,raw,f128_integer(n)))
    return cases

def float_cases():
    cases=[]
    finite={0,1<<127, f128_integer(1), f128_integer(-1),
            1, (1<<112), ((1<<112)-1),
            f128_integer(1<<15), f128_integer(-(1<<15)),
            f128_integer(1<<31), f128_integer(-(1<<31)),
            f128_integer(1<<63), f128_integer(-(1<<63)),
            f128_integer(1<<127), f128_integer(-(1<<127)),
            f128_integer((1<<127)-(1<<14)),
            f128_integer((1<<128)-(1<<15)), f128_integer(1<<128),
            f128_integer(Fraction(-1,2)) if False else (0xBFFE<<112),
            f128_integer(Fraction(-1,4)) if False else (0xBFFD<<112)}
    # Explicit binary128 encodings for finite fractions and boundary values.
    finite.update((0x3ffe<<112, 0xbffe<<112, 0x3ffd<<112, 0xbffd<<112,
                   0x3fff<<112 | 1, 0x4000<<112, 0x407e<<112,
                   0x7ffe<<112 | ((1<<112)-1), 0xfffe<<112 | ((1<<112)-1),
                   0x7fff<<112, 0xffff<<112, 0x7fff<<112 | (1<<111) | 0x123,
                   0xffff<<112 | (1<<111) | 0x456))
    for width in (16,32,64,128):
        for signed in (1,0):
            lo=-(1<<(width-1)) if signed else 0
            hi=(1<<(width-1))-1 if signed else (1<<width)-1
            for bits in sorted(finite):
                value=decode(bits)
                valid=value is not None
                if valid:
                    integer=abs(value.numerator)//value.denominator
                    if value<0: integer=-integer
                    valid=lo<=integer<=hi
                    expected=integer & ((1<<width)-1) if valid else 0
                else: expected=0
                cases.append(('F',width,signed,bits,(valid,expected)))
    return cases

def run(compiler):
    cases=integer_cases()+float_cases()
    with tempfile.TemporaryDirectory(prefix="flo128-int-oracle-") as td:
        td=Path(td); (td/"oracle.c").write_text(DRIVER)
        subprocess.run([compiler,"-std=c99","-pedantic-errors","-Wall","-Wextra","-Werror",
                        "-I",str(HEADER),str(td/"oracle.c"),str(CORE),"-o",str(td/"oracle")],check=True)
        text="".join(f"{op} {w} {sg} {val>>64:016x} {val&((1<<64)-1):016x}\n"
                     for op,w,sg,val,_ in cases)
        lines=subprocess.run([str(td/"oracle")],input=text,text=True,capture_output=True,check=True).stdout.splitlines()
        if len(lines)!=len(cases): raise AssertionError(f"expected {len(cases)} results, got {len(lines)}")
        errors=[]
        for i,((op,w,sg,_,want),line) in enumerate(zip(cases,lines),1):
            status,hi,lo=line.split(); got=(int(hi,16)<<64)|int(lo,16); status=int(status)
            if op=='I': ok=status==0 and got==want
            else: ok=(status==0 and got==want[1]) if want[0] else status==7
            if not ok and len(errors)<10: errors.append(f"case {i}: {op} width={w} signed={sg}, got status={status} bits={got:032x}, want={want}")
        if errors: raise AssertionError("\n".join(errors))
    print(f"{compiler}: PASS {len(cases)} exact-oracle cases")

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("compiler");run(parser.parse_args().compiler)
