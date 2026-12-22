-- Installed-archive consumer. No source-provider objects are linked.
#include "aldorstd"
import from Integer,Natural,Int,Nat,Int16,Float16,Boolean,String,Index;
import from Array(Integer),Span(Integer),SpanRW(Integer),Array(Nat);
inline from Integer,Natural,Int,Nat;
import {as1Mode:()->Nat;as1Seed:()->Nat;as1Collect:()->();} from Foreign C;
checks:Nat:=0;
check(ok:Boolean):()=={free checks;if not ok then error "AS1 assertion failed";checks:=checks+1;}
mode:=as1Mode();
if mode=1 then ignore:=1@Integer quo 0@Integer;
else if mode=2 then ignoreN:Natural:=coerce(-1@Integer)$Natural;
else if mode=3 then {digits:Array(Nat):=new(0@Nat);ignore:=fromDigits(1@Nat,digits)$Integer;}
else if mode=4 then {digits:Array(Nat):=new(1@Nat);set!(digits,0@Index,10@Nat);ignore:=fromDigits(10@Nat,digits)$Integer;}
else if mode=5 then ignoreBits:=bits(1@Integer,0@Nat,max@Nat);
else if mode=6 then tooLarge:Array(Integer):=new(max@Nat);
else if mode=7 then ignore:=sqrt(-1@Integer);
else if mode=8 then ignore:=invMod(2@Integer,4@Integer);
else if mode~=0 then error "AS1 unknown mode";
if mode~=0 then error "AS1 error was not rejected";

seed:Integer:=coerce(as1Seed())$Integer;
check(seed>0);
check((123@Int+456@Int)=579@Int);
check((123@Nat*456@Nat)=56088@Nat);
-- Explicit bindings also work with 1.5.3's packed-map embedding restriction.
fixed:Int16:=300@Int16+23@Int16;fixedOK:Boolean:=fixed=323@Int16;check(fixedOK);
half:Float16:=1@Float16+1@Float16;halfOK:Boolean:=half=2@Float16;check(halfOK);
small:=seed*seed+seed+1;
check((small-seed-1) quo seed=seed);
check(toNat(seed)$Integer=as1Seed());

x:Integer:=123456789012345678901234567890+seed;
y:Integer:=987654321098765432109876543210-seed;
original:=format x;
check((x+y)-y=x);check((x-y)+y=x);check((x*y) quo x=y);
(q:Integer,r:Integer):=divide(-y,x);
check(q*x+r=-y);check(r<=0);check(abs(r)<x);
check((-13@Integer) mod (-5@Integer)=2@Integer);
check(gcd(48@Integer,18@Integer)=6@Integer);
check(invMod(3@Integer,11@Integer)=4@Integer);
check(powMod(7@Integer,37@Integer,101@Integer)=35@Integer);
check(sqrt(15241578750190521@Integer)=123456789@Integer);
check((2@Integer)^100=1267650600228229401496703205376@Integer);
check(bits(-511@Integer,3@Nat,5@Nat)=31@Nat);

digits:=toDdigits(x,10000000000000000000@Nat);
check(fromDigits(10000000000000000000@Nat,digits)$Integer=x);
binaryDigits:=toDdigits(x,0@Nat);
check(fromDigits(0@Nat,binaryDigits)$Integer=x);
check(scan(format(x,16@SingleInteger)$Integer)$Integer=x);
check(scan("16rABC_DEF")$Integer=11259375@Integer);
(scanned:Integer,next:SingleInteger):=scan("123 rest",1@SingleInteger)$Integer;
check(scanned=123@Integer);check(next=4@SingleInteger);
n:Natural:=coerce x;
check(coerce(n*n)$Natural=x*x);

a:Array(Integer):=new(3@Nat);
set!(a,0@Index,x);set!(a,1@Index,y);set!(a,coerce(2@Nat)$Index,small);
view:Span(Integer):=span(a,0@Index,coerce(3@Nat)$Index);
writeView:SpanRW(Integer):=span(a,1@Index,coerce(2@Nat)$Index);
check(length view=3@Nat);check(elt(view,0@Index)=x);
set!(writeView,1@Index,x+y);check(elt(a,1@Index)=x+y);
held:Record(value:Integer)==record(x*y);
keep():Integer==held.value;
i:Nat:=0;while i<3 repeat {as1Collect();check(elt(view,0@Index)=x);check(keep()=x*y);i:=i+1;}
check(format x=original);

-- Allocated classical/Karatsuba paths; NTT is covered in the installed oracle
-- and comprehensive target so normal distribution validation stays short.
u:=shiftUp(1@Integer,5120@Nat)-1;v:=shiftUp(1@Integer,6144@Nat)+seed;
check((u*v) quo u=v);check((u*v) rem u=0);
print << "VALUE " << small << newline;
print << "PASS AldorStd installed " << checks << newline;
