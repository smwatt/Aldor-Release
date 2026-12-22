#include "axllib"
#include "storage.as"
#library BigLibrary "new-integer.ao"
#library Producer "category-producer.ao"
import from BigLibrary,Producer;
import from Boolean,SingleInteger,TextWriter,NewInteger,NewNatural,PackedArray(NewInteger),PackedArray(NewNatural),NewArray(Nat),Nat,Index;
import {StoForceGC:()->();} from Builtin;
a:PackedArray(NewInteger):=integers()$OrderProducer;
b:PackedArray(NewNatural):=naturals()$OrderProducer;
for i in 1..8 repeat {
 for j in 1..1000 repeat {temp:NewArray(Nat):=new(4@Nat);set!(temp,0@Index,0@Nat);set!(temp,1@Index,0@Nat);set!(temp,coerce(2@Nat)$Index,0@Nat);set!(temp,coerce(3@Nat)$Index,0@Nat);}
 StoForceGC();
 if a.1~=0 or a.2~=1 or a.3~=-1 or a.4~=2^130+7 or a.5~=-((2@NewInteger)^259+19) or a.6~=2^63 then error "category Integer storage";
 if b.1~=0 or b.2~=1 or b.3~=2^130+7 or b.4~=2^259+19 then error "category Natural storage";
}
if not (NewInteger has Order) or not (NewNatural has Order) then error "category conformance";
if not (NewInteger has Logic) then error "Integer Logic conformance";
if NewNatural has Ring then error "Natural must not claim Ring";
if sample$NewInteger~=0 or sample$NewNatural~=0 then error "category sample";
print<<"PASS category storage"<<newline;
