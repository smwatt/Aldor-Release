-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
#library WP "wide.ao"
#library KP "kstore.ao"
import from WP, KP, SingleInteger, Boolean;
macro W == Int128$WP;
import from W;
import { Int128__MinVal: () -> Int128$MachineNew; StoForceGC: () -> (); } from Builtin;
local checks: SingleInteger := 0;
verify(b: Boolean): () == {
        free checks;
        if not b then error "CACHE-VALUES FAIL";
        checks := checks + 1;
}
lo: W := fromRaw(Int128__MinVal());
z: W := zero();
A == Saved(W, lo); A2 == Saved(W, lo); B == Saved(W, z);
verify(value$A = lo); verify(value$A2 = lo); verify(value$B = z);
verify(generation$A = generation$A2);
verify(generation$A ~= generation$B);
FixedLow == SavedFixed(lo); FixedLowAgain == SavedFixed(lo);
FixedZero == SavedFixed(z);
verify(value$FixedLow = lo); verify(value$FixedZero = z);
verify(generation$FixedLow = generation$FixedLowAgain);
verify(generation$FixedLow ~= generation$FixedZero);
local evaluations: SingleInteger := 0;
next(): W == { free evaluations; evaluations := evaluations + 1; lo; }
Computed == Saved(W, next());
verify(value$Computed = lo); verify(generation$Computed = generation$A);
verify(evaluations = 1);
I == Saved(SingleInteger, -17);
verify(value$I = -17);
R == Record(item: SingleInteger);
r: R := [7]; H == Saved(R, r);
s: R := value$H;
s.item := 29;
verify(r.item = 29);
verify(constructionCount() = 6);
for i in 1..3 repeat {
        StoForceGC();
        verify(value$A = lo); verify(value$B = z);
        verify((value$H).item = 29);
        verify(generation$A = generation$A2);
        verify(constructionCount() = 6);
        verify(value$FixedLow = lo); verify(value$FixedZero = z);
}
import from TextWriter, String, Character;
print << "CACHE-VALUES PASS checks=" << checks << newline;
