-- Qualification prototype, not the installed PrimeField API.
-- Preconditions: caller supplies a mathematically certified prime.
-- Both overloads use the same native field domain, without an extra
-- representation wrapper on the arbitrary-precision selector path.
#include "aldorstd"
#library AlgebraTypes "algebra-types.ao"
import from SingleInteger, Bool, Nat, Integer;

+++ Temporary experiment interface. Encode reduces any signed integer.
+++ Decode returns the canonical nonnegative residue.
define PrimeFieldProbe: Category == Field$AlgebraTypes with {
    modulus: Integer;
    encode: Integer -> %;
    decode: % -> Integer;
}

BigPrimeFieldProbe(p: Integer): PrimeFieldProbe == add {
    Rep == Integer;
    import from Rep;
    if p < 2 then error "PrimeField: modulus below two";
    modulus: Integer == p;
    encode(x: Integer): % == per (x mod p);
    decode(x: %): Integer == rep x;
    0: % == per 0;
    1: % == per 1;
    zero?(x: %): Bool == zero?(rep x);
    (x: %) = (y: %): Bool == rep x = rep y;
    (x: %) ~= (y: %): Bool == not (x = y);
    (x: %) + (y: %): % == encode(rep x + rep y);
    (x: %) - (y: %): % == encode(rep x - rep y);
    -(x: %): % == encode(-(rep x));
    (x: %) * (y: %): % == encode(rep x * rep y);
    inverse(x: %): % == {
        if zero? x then error "PrimeField: inverse of zero";
        per invMod(rep x, p);
    }
    (x: %) / (y: %): % == x * inverse y;
}

+++ Ordinary native residues; compare other existing reduction backends in
+++ a separate treatment, rather than changing both selector and arithmetic.
NativePrimeFieldProbe(p: Nat): PrimeFieldProbe == add {
    import { SizeOfWord: () -> SingleInteger; } from Builtin;
    if SizeOfWord() ~= 8 then error "PrimeField probe: native64 required";
    if p < 3 or p rem (2@Nat) = 0 then error "PrimeField probe: odd prime required";
    local M == OrdinaryResidues(p, 64@Nat)$AldorStd;
    Rep == M;
    import from Rep;
    inline from Rep;
    modulus: Integer == coerce(p)$Integer;
    encode(x: Integer): % == per encode(toSNat(x mod modulus))$M;
    decode(x: %): Integer == coerce(decode(rep x)$M)$Integer;
    0: % == per (0$M);
    1: % == per (1$M);
    zero?(x: %): Bool == decode(rep x)$M = 0@Nat;
    (x: %) = (y: %): Bool == decode(rep x)$M = decode(rep y)$M;
    (x: %) ~= (y: %): Bool == not (x = y);
    (x: %) + (y: %): % == per (rep x + rep y);
    (x: %) - (y: %): % == per (rep x - rep y);
    -(x: %): % == 0 - x;
    (x: %) * (y: %): % == per (rep x * rep y);
    inverse(x: %): % == per inverse(rep x)$M;
    (x: %) / (y: %): % == x * inverse y;
}

PrimeField(p: Nat): PrimeFieldProbe == {
    if p = 2 then BigPrimeFieldProbe(coerce(p)$Integer)
    else NativePrimeFieldProbe(p)
}

PrimeField(p: Integer): PrimeFieldProbe == {
    import { SizeOfWord: () -> SingleInteger; } from Builtin;
    if p < 2 then error "PrimeField: modulus below two";
    if SizeOfWord() = 8 and p <= coerce(max$Nat)$Integer then
        PrimeField(toSNat p)
    else BigPrimeFieldProbe(p)
}
