-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
#library PC "partial.ao"
#library Wide "provider.ao"
#library Access "access.ao"
import from Wide, Int128;
import from Access;
macro P == (Partial$PC)(Int128);
macro PP == (Partial$PC)(P);
macro PI == (Partial$PC)(Integer);
import from P, PP, PI, Boolean, Integer, SingleInteger;
import from DomainName, List(String), String, Pointer;
macro FRaw==DFlo$Machine;
macro PF==(Partial$PC)(FRaw);
import from PF;
import { 1:FRaw; max:FRaw; =:(FRaw,FRaw)->Bool$Machine; } from Machine;
import { Int128__MaxVal: () -> Int128$MachineNew;
         Int128__MinVal: () -> Int128$MachineNew;
         StoForceGC: () -> (); } from Builtin;

checks: SingleInteger := 0;
verify(b: Boolean): () == {
    free checks;
    checks := checks + 1;
    if not b then error "PARTIAL-DATATYPE value failure";
}
pass(T: DataType, x: T): T == {
    PT == (Partial$PC)(T);
    import from PT;
    p: PT := coerce x;
    if failed? p then error "PARTIAL-DATATYPE pass failure";
    retract p;
}
hi: Int128 := fromRaw(Int128__MaxVal());
lo: Int128 := fromRaw(Int128__MinVal());
verify(pass(Int128, hi) = hi);
verify(pass(Int128, lo) = lo);
verify(fetch(Int128, store(Int128, hi)) = hi);
verify(fetch(Int128, store(Int128, lo)) = lo);
verify(pass(SingleInteger, -17) = -17);
ordinary: Integer := 123456789012345678901234567890;
verify(pass(Integer, ordinary) = ordinary);

-- Natural floating values exercise their DataType entry and exact full width.
rawFloat:FRaw := 1;
floatPartial:PF := coerce rawFloat;
verify(not failed? floatPartial);
verify((coerce$Boolean)(retract(floatPartial)=rawFloat));
rawFloat := max;
floatPartial := coerce rawFloat;
verify((coerce$Boolean)(fetch(FRaw,store(FRaw,rawFloat))=rawFloat));

empty: P := failed;
wide: P := coerce hi;
outerEmpty: PP := failed;
innerEmpty: PP := coerce empty;
innerWide: PP := coerce wide;
verify(failed? empty);
verify(not failed? wide);
verify(retract(wide) = hi);
verify(failed? outerEmpty);
verify(not failed? innerEmpty);
verify(failed? retract innerEmpty);
verify(not failed? innerWide);
verify(not failed? retract innerWide);
verify(retract(retract innerWide) = hi);

saved: PI := coerce ordinary;
-- Rebuilding the bootstrap must retain the intended List(String) constructor,
-- despite the local Rep bracket overload inside DomainName.
parts: List(String) := fullName(new("rep1")$DomainName);
verify(#parts = 1);
verify(first(parts) = "rep1");
parts := fullName(other(nil$Pointer)$DomainName);
verify(#parts = 1);
verify(first(parts) = "??");
for i: SingleInteger in 1..3 repeat {
    StoForceGC();
    verify(retract(saved) = ordinary);
    verify((coerce$Boolean)(retract(floatPartial)=rawFloat));
    verify(retract(wide) = hi);
    verify(failed? retract innerEmpty);
    verify(retract(retract innerWide) = hi);
}
import from TextWriter, String, Character;
print << "PARTIAL-DATATYPE PASS=" << checks << newline;
