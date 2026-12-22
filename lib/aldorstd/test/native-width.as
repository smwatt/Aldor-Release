---- native-width.as: Full native scalar interfaces before small-scalar migration.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor. Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldorstd"
import from Int, Nat, Boolean, SingleInteger, String, TextWriter, Character;
import from SInt, SNat;

checks: SingleInteger := 0;
check(ok: Boolean): () == {
    free checks;
    if not ok then {
        print << "REP1 failed check " << (checks + 1) << newline;
        error "REP1 native-width mismatch";
    }
    checks := checks + 1;
}

-- Independent native64 decimal and hexadecimal references. Full unsigned
-- values must remain representable even in the 48-bit NanBox profile.
signedMax: Int := 9223372036854775807;
-- Unary minus follows literal construction; the positive magnitude of MIN
-- is outside Int. Use the existing signed scanner for this boundary.
signedMin: Int := scan("-9223372036854775808")$Int;
unsignedMax: Nat := 18446744073709551615;
highBit: Nat := 9223372036854775808;

check(signedMax = max@Int);
check(signedMin = min@Int);
check(unsignedMax = max@Nat);
check(min@Nat = 0);
check(signedMax + 1 = signedMin);
check(signedMin - 1 = signedMax);
check(unsignedMax + 1 = 0);
check(0@Nat - 1 = unsignedMax);
check(highBit + highBit = 0);
check(unsignedMax quo 2 = 9223372036854775807@Nat);
check(unsignedMax rem 2 = 1);
check((-13@Int) quo 5 = -2);
check((-13@Int) rem 5 = -3);
check((-13@Int) mod (-5) = 2);
check(signedMin rem (-1) = 0);
check(format(signedMin)$Int = "-9223372036854775808");
check(format(unsignedMax)$Nat = "18446744073709551615");
check(scan("16r7FFF_FFFF_FFFF_FFFF")$Int = signedMax);
check(scan("16rFFFF_FFFF_FFFF_FFFF")$Nat = unsignedMax);
check(scan("-9223372036854775808")$Int = signedMin);
(q: Nat, r: Nat) := divide(unsignedMax, 3@Nat);
check(q = 6148914691236517205@Nat and r = 0);
(sq: Int, sr: Int) := divide(-13@Int, 5@Int);
check(sq = -2 and sr = -3);
check(box(raw(unsignedMax)$Nat)$Nat = unsignedMax);
check(box(raw(signedMin)$Int)$Int = signedMin);

-- Public parameters return the full native domain, using FOAM facts rather
-- than a duplicated library profile table.
fixedBits: Int := SFixBits();
floatBits: Int := SFloBits();
check(fixedBits > 0 and fixedBits < 64);
check(floatBits > 0 and floatBits <= 53);
check(Int has IntegerType);
check(Nat has NaturalType);

-- Legacy names keep their current native behavior at this introduction
-- checkpoint. They are distinct domains, not aliases of the new names.
check((max$SInt)@SInt = 9223372036854775807@SInt);
check((max$SNat)@SNat = 18446744073709551615@SNat);

-- Full native bits survive storage, absolute indices and Integer transport.
-- These references are independent of the selected immediate payload width.
import from Index, Digit, Array(Digit), Span(Digit), SpanRW(Digit);
topDigit: Digit := coerce(unsignedMax)$Digit;
topIndex: Index := coerce(unsignedMax)$Index;
check(coerce(topDigit)$Digit = unsignedMax);
check(coerce(topIndex)$Index = unsignedMax);
check(topIndex - prev(topIndex) = 1@Int);
check(coerce((0@Index) - (-1@Int))$Index = 1@Nat);
check((0@Index) - coerce(highBit)$Index = signedMin);
check(coerce(signedMax pretend Nat)$Index - 0@Index = signedMax);
cells: Array(Digit) := new(4@Nat);
set!(cells,0@Index,topDigit);
set!(cells,1@Index,coerce(highBit)$Digit);
set!(cells,coerce(2@Nat)$Index,0@Digit);
set!(cells,coerce(3@Nat)$Index,1@Digit);
writeCells: SpanRW(Digit) := span(cells,1@Index,coerce(4@Nat)$Index);
readCells: Span(Digit) := coerce(writeCells);
check(length(cells) = 4@Nat);
check(length(readCells) = 3@Nat);
check(start(readCells) = 1@Index);
check(limit(readCells) = coerce(4@Nat)$Index);
check(coerce(elt(readCells,1@Index))$Digit = highBit);
set!(writeCells,coerce(2@Nat)$Index,topDigit);
check(coerce(elt(cells,coerce(2@Nat)$Index))$Digit = unsignedMax);
check(coerce(elt(cells,0@Index))$Digit = unsignedMax);

import from Integer, Natural;
nativeSigned: Integer := coerce(signedMin)$Integer;
nativeUnsigned: Natural := coerce(unsignedMax)$Natural;
check(toInt(nativeSigned)$Integer = signedMin);
check(toNat(nativeUnsigned)$Natural = unsignedMax);
check(format(nativeSigned)$Integer = "-9223372036854775808");
check(format(nativeUnsigned)$Natural = "18446744073709551615");
check(sgn(nativeSigned)$Integer = -1@Int);
check(sgn(0@Integer)$Integer = 0@Int);
check(sgn(nativeUnsigned)$Natural = 1@Int);
check(sgn(signedMin)$Int = -1);
check(sgn(0@Int)$Int = 0);
check(sgn(signedMax)$Int = 1);
check(sgn(unsignedMax)$Nat = 1@Int);
check(sgn(0@Nat)$Nat = 0@Int);
legacySigned: SInt := min;
legacyUnsigned: SNat := max;
check(toSInt(coerce(legacySigned)$Integer)$Integer = legacySigned);
check(toSNat(coerce(legacyUnsigned)$Natural)$Natural = legacyUnsigned);
check(sign(nativeSigned)$Integer = -1@SInt);

-- A returned view is the only surviving path to a fresh managed String.
import from Array(String), Span(String), SpanRW(String);
import { StoForceGC: () -> (); } from Builtin;
retained(): Span(String) == {
    values: Array(String) := new(2@Nat);
    set!(values,1@Index,new(48,char "q")@String);
    span(values,1@Index,coerce(2@Nat)$Index);
}
held: Span(String) := retained();
for cycle in 1..3 repeat {
    for pressure in 1..100 repeat {
        garbage: Array(String) := new(16@Nat);
        set!(garbage,0@Index,new(64,char "x")@String);
    }
    StoForceGC();
    text: String := elt(held,1@Index);
    check(#text = 48 and text.1 = char "q" and text.48 = char "q");
    check(start(held) = 1@Index and length(held) = 1@Nat);
}

print << "REP1 NATIVE-WIDTH PASS " << checks << newline;
