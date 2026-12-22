-- Small installed-provider control; no source-provider objects are linked.
#include "aldorstd"
import from Integer,Nat,SInt,SNat,Index,Boolean,String,Character,SingleInteger;
import from Array(Integer),Array(SNat);
inline from Integer,Nat,SInt,SNat;
import {pgc1Kind:(Word$MachineNew)->SNat;} from Foreign C;
import {UnboxGar:(Box$MachineNew)->Gar$MachineNew;StoForceGC:()->();} from Builtin;
checks:SingleInteger:=0;
check(ok:Boolean):()=={free checks;if not ok then error "PGC1 storage assertion";checks:=checks+1;}
kind(x:Integer):SNat==pgc1Kind(UnboxGar(x pretend Box$MachineNew) pretend Word$MachineNew);
-- Static machine layouts determine allocation class; Word stays ambiguous.
import {
 Arr__New:(T:Type,n:NatW$MachineNew)->Arr$MachineNew;
 Gar__New:(H:Type,T:Type,n:NatW$MachineNew,h:H)->Gar$MachineNew;
} from Builtin;
count==>(2@SingleInteger pretend NatW$MachineNew);
sa:=Arr__New(Bits64$MachineNew,count);
check(pgc1Kind(sa pretend Word$MachineNew)=28@SNat);
sn:=Arr__New(NatW$MachineNew,count);
check(pgc1Kind(sn pretend Word$MachineNew)=28@SNat);
wa:=Arr__New(Word$MachineNew,count);
check(pgc1Kind(wa pretend Word$MachineNew)~=28@SNat);
ba:=Arr__New(Box$MachineNew,count);
check(pgc1Kind(ba pretend Word$MachineNew)~=28@SNat);
sg:=Gar__New(NatW$MachineNew,NatW$MachineNew,count,count);
check(pgc1Kind(sg pretend Word$MachineNew)=28@SNat);
wg:=Gar__New(NatW$MachineNew,Word$MachineNew,count,count);
check(pgc1Kind(wg pretend Word$MachineNew)~=28@SNat);
hg:=Gar__New(Word$MachineNew,NatW$MachineNew,count,count pretend Word$MachineNew);
check(pgc1Kind(hg pretend Word$MachineNew)~=28@SNat);
x:Integer:=123456789012345678901234567890;
y:Integer:=987654321098765432109876543210;
check(kind(x)=28@SNat);check(kind(y)=28@SNat);
digits:=toDdigits(x,0@Nat);
check(pgc1Kind(digits pretend Word$MachineNew)=28@SNat);
check(fromDigits(0@Nat,digits)$Integer=x);
s:String:=format x;
check(pgc1Kind(s pretend Word$MachineNew)=28@SNat);
t:String:=new(64@SingleInteger,char(65@SingleInteger));
check(pgc1Kind(t pretend Word$MachineNew)=28@SNat);
a:Array(Integer):=new(1@Nat);set!(a,0@Index,x);
check(pgc1Kind(a pretend Word$MachineNew)~=28@SNat);
held:Record(value:Integer):=[y];
check(pgc1Kind(held pretend Word$MachineNew)~=28@SNat);
for i in 1@SingleInteger..3@SingleInteger repeat {
    StoForceGC();
    check(elt(a,0@Index)=x);check(held.value=y);
    check(x+1=123456789012345678901234567891@Integer);
    check(s="123456789012345678901234567890");check(#t=64@SingleInteger);
}
check(kind(x*y)=28@SNat);
print << "PGC1 STORAGE PASS " << checks << newline;
