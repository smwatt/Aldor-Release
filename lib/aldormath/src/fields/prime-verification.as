---- prime-verification.as: Strong probable-prime checks and unbiased sampling.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldormath"

-- Internal numerical support, not a final public random-number API.
primeUniformBelow(bound: Integer, byte: () -> Nat): Integer == {
    import from Integer, Nat;
    bound <= 0 => error "PrimeField: nonpositive sampling bound";
    bits := bitLength(bound - 1);
    top := bits rem 8;
    bytes := bits quo 8;
    if top ~= 0 then bytes := bytes + 1;
    mask: Nat := 1;
    j: Nat := 0;
    while j < top repeat { mask := mask + mask; j := j + 1; }
    repeat {
        value: Integer := 0;
        i: Nat := 0;
        while i < bytes repeat {
            chunk := byte();
            if chunk > 255 then error "PrimeField: invalid byte source";
            if i = 0 and top ~= 0 then chunk := chunk rem mask;
            value := value * 256 + coerce(chunk)$Integer;
            i := i + 1;
        }
        if value < bound then return value;
    }
    never;
}

local strongPrimeWitness?(p: Integer, d: Integer, s: Nat, a: Integer): Bool == {
    import from Integer, Nat;
    a := a mod p;
    zero? a => true;
    x := powMod(a, d, p);
    x = 1 or x = p - 1 => true;
    j: Nat := 1;
    while j < s repeat {
        x := (x * x) mod p;
        x = p - 1 => return true;
        x = 1 => return false;
        j := j + 1;
    }
    false;
}

primeCheck!(p: Integer): () == {
    import from Integer, SingleInteger, Nat, Tuple Integer, StdByteSource;
    p < 2 => error "PrimeField: modulus below two";
    small: Tuple Integer := (2@Integer, 3@Integer, 5@Integer, 7@Integer, 11@Integer, 13@Integer, 17@Integer, 19@Integer, 23@Integer, 29@Integer, 31@Integer, 37@Integer);
    for i in 1..length small repeat {
        q := element(small, i);
        if zero?(p rem q) then {
            p = q => return;
            error "PrimeField: composite modulus";
        }
    }
    d: Integer := p - 1;
    s: Nat := 0;
    while even? d repeat { d := d quo 2; s := s + 1; }
    -- Same deterministic n<2^64 witness set as the retained input oracle.
    bases: Tuple Integer := (2@Integer, 325@Integer, 9375@Integer, 28178@Integer, 450775@Integer, 9780504@Integer, 1795265022@Integer);
    for i in 1..length bases repeat {
        if not strongPrimeWitness?(p, d, s, element(bases, i)) then
            error "PrimeField: composite modulus";
    }
    p < 18446744073709551616 => return;

    -- Owner decision: 32 independent uniform bases in [2,p-2]. Rejection
    -- sampling introduces no modulo bias. The standard 4^-32 bound is 2^-64,
    -- conditional on independent uniform operating-system source bytes.
    source := open("/dev/urandom")$StdByteSource;
    nextByte(): Nat == byte!(source)$StdByteSource;
    for i in 1..32 repeat {
        a := primeUniformBelow(p - 3, nextByte) + 2;
        if not strongPrimeWitness?(p, d, s, a) then {
            close!(source)$StdByteSource;
            error "PrimeField: composite modulus";
        }
    }
    close!(source)$StdByteSource;
}
