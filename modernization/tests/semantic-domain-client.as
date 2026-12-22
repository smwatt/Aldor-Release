#include "axllib"
#library P4Provider "provider.ao"
import from P4Provider;
inline from P4Provider;
P4Cases:with {
  crossAdd:(DoubleFloat,DoubleFloat)->DoubleFloat;
  direct:(DoubleFloat,DoubleFloat)->DoubleFloat;
  functionAdd:(DoubleFloat,DoubleFloat)->DoubleFloat;
  domainAdd:(DoubleFloat,DoubleFloat)->DoubleFloat;
  functionMad:(DoubleFloat,DoubleFloat,DoubleFloat)->DoubleFloat;
  domainMad:(DoubleFloat,DoubleFloat,DoubleFloat)->DoubleFloat;
  nestedMad:(DoubleFloat,DoubleFloat,DoubleFloat)->DoubleFloat;
  functionReduce:(Array DoubleFloat,DoubleFloat)->DoubleFloat;
  domainReduce:(Array DoubleFloat,DoubleFloat)->DoubleFloat;
  directReduce:(Array DoubleFloat,DoubleFloat)->DoubleFloat;
  runtimeOp:((DoubleFloat,DoubleFloat)->DoubleFloat,DoubleFloat,DoubleFloat)->DoubleFloat;
  rawRuntimeOp:((DFlo$Machine,DFlo$Machine)->DFlo$Machine,DFlo$Machine,DFlo$Machine)->DFlo$Machine;
  runtimeDomain:Ring->Boolean;
  selectedDomain:Boolean->Boolean;
}==add {
  import from DoubleFloat,SingleInteger,Array DoubleFloat;
  inline from DoubleFloat,P4Ops(DoubleFloat),P4Nested(DoubleFloat);
  crossAdd(x:DoubleFloat,y:DoubleFloat):DoubleFloat==p41Cross(DoubleFloat,x,y);
  direct(x:DoubleFloat,y:DoubleFloat):DoubleFloat==x+y;
  functionAdd(x:DoubleFloat,y:DoubleFloat):DoubleFloat==p4Add(DoubleFloat,x,y);
  domainAdd(x:DoubleFloat,y:DoubleFloat):DoubleFloat==plus(x,y)$P4Ops(DoubleFloat);
  functionMad(x:DoubleFloat,y:DoubleFloat,z:DoubleFloat):DoubleFloat==p4Mad(DoubleFloat,x,y,z);
  domainMad(x:DoubleFloat,y:DoubleFloat,z:DoubleFloat):DoubleFloat==mad(x,y,z)$P4Ops(DoubleFloat);
  nestedMad(x:DoubleFloat,y:DoubleFloat,z:DoubleFloat):DoubleFloat==step(x,y,z)$P4Nested(DoubleFloat);
  functionReduce(a:Array DoubleFloat,seed:DoubleFloat):DoubleFloat==p4Reduce(DoubleFloat,a,seed);
  domainReduce(a:Array DoubleFloat,seed:DoubleFloat):DoubleFloat==reduce(a,seed)$P4Ops(DoubleFloat);
  directReduce(a:Array DoubleFloat,seed:DoubleFloat):DoubleFloat=={s:=seed;for i:SingleInteger in 1..#a repeat s:=s+a.i;s;}
  runtimeOp(op:(DoubleFloat,DoubleFloat)->DoubleFloat,x:DoubleFloat,y:DoubleFloat):DoubleFloat==op(x,y);
  rawRuntimeOp(op:(DFlo$Machine,DFlo$Machine)->DFlo$Machine,x:DFlo$Machine,y:DFlo$Machine):DFlo$Machine==op(x,y);
  runtimeDomain(T:Ring):Boolean=={import from T;x:T:=1;(x+x)-(x+x)=0;}
  selectedDomain(flag:Boolean):Boolean=={T:Ring:=DoubleFloat;if not flag then T:=SingleInteger;runtimeDomain(T);}
}
import from DoubleFloat,SingleInteger,Array DoubleFloat,Boolean,TextWriter;
x:DoubleFloat:=2.0;y:DoubleFloat:=3.0;z:DoubleFloat:=5.0;
if direct(x,y)$P4Cases~=5.0 then error "direct";
if functionAdd(x,y)$P4Cases~=5.0 then error "function addition";
if domainAdd(x,y)$P4Cases~=5.0 then error "domain addition";
if functionMad(x,y,z)$P4Cases~=11.0 then error "function multiply add";
if domainMad(x,y,z)$P4Cases~=11.0 then error "domain multiply add";
if nestedMad(x,y,z)$P4Cases~=11.0 then error "nested multiply add";
a:Array DoubleFloat:=[1.0,2.0,3.0];
if functionReduce(a,0.0)$P4Cases~=6.0 then error "function reduce";
if domainReduce(a,0.0)$P4Cases~=6.0 then error "domain reduce";
if directReduce(a,0.0)$P4Cases~=6.0 then error "direct reduce";
if runtimeOp(+,x,y)$P4Cases~=5.0 then error "runtime plus";
if runtimeOp(*,x,y)$P4Cases~=6.0 then error "runtime times";
if not (runtimeDomain(DoubleFloat)$P4Cases) then error "runtime float";
if not (runtimeDomain(SingleInteger)$P4Cases) then error "runtime integer";
if not (selectedDomain(true)$P4Cases) or not (selectedDomain(false)$P4Cases) then error "selected domain";
rawPlus(x:DFlo$Machine,y:DFlo$Machine):DFlo$Machine=={import from Machine;x+y;}
rawTimes(x:DFlo$Machine,y:DFlo$Machine):DFlo$Machine=={import from Machine;x*y;}
rawA:DoubleFloat:=(rawRuntimeOp(rawPlus,x::DFlo$Machine,y::DFlo$Machine)$P4Cases)::DoubleFloat;
rawB:DoubleFloat:=(rawRuntimeOp(rawTimes,x::DFlo$Machine,y::DFlo$Machine)$P4Cases)::DoubleFloat;
if rawA~=5.0 then error "raw runtime plus";
if rawB~=6.0 then error "raw runtime times";


P41A: P41Tagged == P41Tag(11);
P41B: P41Tagged == P41Tag(22);
P41W: with { wrap: SingleInteger -> %; take: % -> SingleInteger; } == P41Wrap(SingleInteger);
import from P41W;
if p41Two(P41A, P41B) ~= 1122 then error "distinct domain identity";
if p41Two(P41B, P41A) ~= 2211 then error "reversed domain identity";
if p41Swap(P41A, P41B) ~= 2211 then error "grouped domain reassignment";
if p41Nested(DoubleFloat, x, y, z) ~= 11.0 then error "nested generic function";
if p41Dependent(SingleInteger, P41W, wrap(42)$P41W) ~= 42 then error "dependent signature";
if p41Recur(DoubleFloat, 3, x) ~= 16.0 then error "recursive domain argument";
if p41Even(DoubleFloat, 3, x) ~= 16.0 then error "mutually recursive domain argument";
if not p41Conditional(SingleInteger, 3) then error "conditional ring export";
if not p41Conditional(String, "unchanged") then error "conditional basic export";
if p41Overload(DoubleFloat, x, y) ~= -3.0 then error "overloaded dependent exports";
if p41Selected(true) ~= 1111 then error "runtime constant domain left";
if p41Selected(false) ~= 2222 then error "runtime constant domain right";
if p41Captured(P41A, P41B) ~= 2222 then error "captured reassigned domain";
if crossAdd(x,y)$P4Cases ~= 5.0 then error "three-AO semantic rename";
inline from P41Method(SingleInteger);
if step(DoubleFloat, 7, x, y)$P41Method(SingleInteger) ~= 5.0 then error "domain and function argument contexts";
if p41Across(P41A,P41B) ~= 1122 then error "rename before and after reassignment";
if p41Across(P41B,P41A) ~= 2211 then error "reverse rename before and after reassignment";
if p41ConditionalCapture(P41StaticLeft,P41StaticRight,false) ~= 1122 then error "conditional capture initial domain";
if p41ConditionalCapture(P41StaticLeft,P41StaticRight,true) ~= 2222 then error "conditional capture replaced domain";
(bothFloat, bothInt) := p41Both(DoubleFloat,SingleInteger,x,7);
if bothFloat ~= 4.0 then error "first dependent domain";
if bothInt ~= 14 then error "second dependent domain";
if not p41Equal(String,"same","same") then error "generic nonnumeric equality";
if p41Equal(String,"left","right") then error "generic nonnumeric inequality";
if p41ImmutableCapture(DoubleFloat,x,y) ~= 5.0 then error "immutable type-dependent capture";
if p41RuntimeConstant(true) ~= 11 then error "runtime-selected immutable domain left operation";
if p41RuntimeConstant(false) ~= 22 then error "runtime-selected immutable domain right operation";
print << "SEMANTIC DOMAIN PASS 43" << newline;
