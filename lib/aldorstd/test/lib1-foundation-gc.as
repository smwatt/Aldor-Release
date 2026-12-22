#include "aldorstd"
import { as1Collect: () -> (); } from Foreign C;
import from Integer;

L == List Integer;
IB == Builder$Integer;
P == Pair(Integer, L);
import from L, IB, P;

builder := new(123456789012345678901234567890@Integer);
published := build! builder;
base := cons(published, empty);
xs := cons(2@Integer, base);
saved := pair(published, xs);
add!(builder, 17@Integer);
as1Collect();
if first saved ~= 123456789012345678901234567890 then error "Pair GC retention";
if head tail second saved ~= 123456789012345678901234567890 then error "List GC retention";
if build! builder ~= 17 then error "Builder reuse after GC";
print << "LIB1 GC PASS=3 FAIL=0 SKIP=0" << newline;
