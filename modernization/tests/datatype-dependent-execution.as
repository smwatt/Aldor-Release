-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
#library Provider "provider.ao"
#library Dependent "dependent.ao"
#library Client "client.ao"
import from Provider, Dependent, Client, Int128, SingleInteger;
import { Int128__MaxVal: () -> Int128$MachineNew; } from Builtin;
hi: Int128 == fromRaw(Int128__MaxVal());
lo: Int128 == -hi;
assert(wide hi = hi);
assert(ordinary(-17) = -17);
assert(apply(Int128,wideCallee,hi) = hi);
assert(composeApply(Int128,wideCallee,wideCallee,hi) = hi);
assert(twiceApply(Int128,addWide,hi,lo) = hi);
(a,b) := pair(Int128,SingleInteger,hi,-17);
assert(a = hi); assert(b = -17);
(aa,bb,cc) := triple(Int128,SingleInteger,Int128,hi,-17,lo);
assert(aa = hi); assert(bb = -17); assert(cc = lo);
assert(lateKnown(hi,Int128,lo) = lo);
(dd,ee) := interleaved(Int128,hi,SingleInteger,-17);
assert(dd = hi); assert(ee = -17);
assert(orderWide(hi,lo) = hi);
assert(chooseValue(Int128,hi,lo,true) = lo);
assert(chooseValue(Int128,hi,lo,false) = hi);
f: Int128 -> Int128 := makeIdentity(Int128);
g: Int128 -> Int128 := makeConstant(Int128,hi);
assert(f lo = lo); assert(g lo = hi);
assert(apply(Int128,f,lo) = lo);
assert(composeApply(Int128,g,f,lo) = hi);
assert(ordinaryResult(Int128,hi,-17) = -17);
assert(wideResult(Int128,fromWord,9) = hi);
(q,r) := divideApply(Int128,divideWide,hi,one()+one());
assert(q*(one()+one())+r = hi);
assert(selectedApply(true,f,g,lo) = lo);
assert(selectedApply(false,f,g,lo) = hi);
(c,d,e,h) := mixed(SingleInteger,hi,-17,123,true);
assert(c = hi); assert(d = -17);
import from Integer;
assert(e = 123); assert h;
consume(Int128,hi);
assert(tailIdentity(Int128,hi,17) = hi);
import from TextWriter, String, Character;
print << "DATATYPE-DEPENDENT PASS" << newline;
