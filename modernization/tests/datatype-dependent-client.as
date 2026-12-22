-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
#library Provider "provider.ao"
#library Dependent "dependent.ao"
import from Provider, Dependent;
wide(x: Int128): Int128 == {
        f: (U: DataType, y: U) -> U == storedValue();
        f(Int128, x);
}
narrow(x: Named64): Named64 == alphaIdentity(Named64, x);
ordinary(x: SingleInteger): SingleInteger == alphaType(SingleInteger, x);
pairWide(x: Int128, y: Named64): (Int128, Named64) == alphaPair(Int128, Named64, x, y);
selectWide(x: Int128, y: Int128, b: Boolean): Int128 == chooseValue(Int128, x, y, b);
applyWide(f: Int128 -> Int128, x: Int128): Int128 == apply(Int128, f, x);
composeWide(f: Int128 -> Int128, g: Int128 -> Int128, x: Int128): Int128 == composeApply(Int128, f, g, x);
wideCallee(x: Int128): Int128 == x;
makeWide(): (Int128 -> Int128) == alphaMaker(Int128);
makeConstantWide(x: Int128): (Int128 -> Int128) == makeConstant(Int128,x);
categoryWide(x: Named128): Named128 == alphaCategory(Named128,x);
categoryNarrow(x: Named64): Named64 == alphaCategory(Named64,x);
ordinaryResultWide(x: Int128, n: SingleInteger): SingleInteger == alphaOrdinaryResult(Int128,x,n);
wideResultCall(f: SingleInteger -> Int128, n: SingleInteger): Int128 == wideResult(Int128,f,n);
import { Int128__MaxVal: () -> Int128$MachineNew; } from Builtin;
-- A word-only argument signature with a genuinely two-word result.
fromWord(n: SingleInteger): Int128 == fromRaw(Int128__MaxVal())$Int128;
mixedCall(known: Int128, x: Named64, n: Integer, b: Boolean): (Int128, Named64, Integer, Boolean) ==
        mixed(Named64,known,x,n,b);
integerValue(): Integer == 123;
consumeWide(x: Int128): () == consume(Int128,x);
tailWide(x: Int128, n: SingleInteger): Int128 == tailIdentity(Int128,x,n);
addWide(x: Int128, y: Int128): Int128 == { import from Int128; x+y; }
twiceWide(x: Int128, y: Int128): Int128 == twiceApply(Int128,addWide,x,y);
floatCallee(x: Flo32$MachineNew): Flo32$MachineNew == x;
doubleCallee(x: Flo64$MachineNew): Flo64$MachineNew == x;
floatCall(x: Flo32$MachineNew): Flo32$MachineNew == apply(Flo32$MachineNew,floatCallee,x);
doubleCall(x: Flo64$MachineNew): Flo64$MachineNew == apply(Flo64$MachineNew,doubleCallee,x);
byteCall(x: Int8$MachineNew): Int8$MachineNew == identity(Int8$MachineNew,x);
divideWide(x: Int128, y: Int128): (Int128,Int128) == divide(x,y)$Int128;
divideCall(x: Int128, y: Int128): (Int128,Int128) == divideApply(Int128,divideWide,x,y);
selectedApply(b: Boolean, f: Int128 -> Int128, g: Int128 -> Int128, x: Int128): Int128 ==
        apply(Int128,if b then f else g,x);
lateCall(x: Int128, y: Named64): Named64 == lateKnown(x,Named64,y);
interleavedCall(x: Int128, y: Named64): (Int128,Named64) == interleaved(Int128,x,Named64,y);
orderWide(x: Int128, y: Int128): Int128 == {
        v: Int128 := x;
        (r,s) := pair(Int128,Int128,v,{v:=y;v;});
        r;
}
tripleCall(x: Int128, n: SingleInteger, y: Named64): (Int128,SingleInteger,Named64) ==
        triple(Int128,SingleInteger,Named64,x,n,y);
narrowCallee(x: Named64): Named64 == identity(x)$Named64;
applyNarrow(x: Named64): Named64 == apply(Named64,narrowCallee,x);

-- Actual result lookup/execution through the covariantly assigned closure.
Result: ResultBase == resultView();
import from SingleInteger;
assert(number(sample()$Result)$Result = 41);
