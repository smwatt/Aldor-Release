#include "aldorstd"
#library V "boxvalue.ao"
#library A "boxaccess.ao"
#library R "boxref.ao"
import from V,A,BoxValue,SingleInteger;
verify(b:Boolean):()=={if not b then error "Box carrier value mismatch";}
D == BoxAccess(BoxValue); import from D;
for n in -17..17 repeat {
 x := fromInt(n);y:=fromInt(1);z:=fromInt(2);
 verify(toInt(pass x)=n);
 verify(toInt(middle(y,x,z))=n);
 verify(toInt(obtain(():BoxValue +-> x))=n);
 verify(toInt(genericRound x)=n);
 verify(toInt(partialRound x)=n);
}
import from TextWriter,String,Character;
import from R,BoxRef,Integer,Nat;
DR == BoxAccess(BoxRef); G == Generic(BoxRef); P == Partial(BoxRef);
AG == NewArray(G); import from G,P,AG,Index;
import {StoForceGC:()->();} from Builtin;
expected:Integer == 123456789012345678901234567890123456789;
reference:BoxRef == wrap(expected);
stored:G == coerce(reference);
values:AG := new(2@Nat);
set!(values,0@Index,stored); set!(values,1@Index,stored);
part:P := [reference];
saved:()->BoxRef == ():BoxRef +-> reference;
-- Factory-created records have no original client BoxRef binding.
makeStored():AG == {
    holder:AG := new(1@Nat);
    set!(holder,0@Index,coerce(wrap(expected))@G); holder;
}
makePartial():P == [wrap(expected)];
makeClosure():()->BoxRef == {
    value:BoxRef == wrap(expected); ():BoxRef +-> value;
}
onlyStored:AG == makeStored();
onlyPartial:P == makePartial();
onlyClosure:()->BoxRef == makeClosure();
for cycle in 1..5 repeat {
 StoForceGC();
 verify(unwrap(pass(reference)$DR)=expected);
 verify(unwrap(middle(reference,reference,reference)$DR)=expected);
 verify(unwrap(genericRound(reference)$DR)=expected);
 verify(unwrap(retract(elt(values,0@Index))@BoxRef)=expected);
 verify(unwrap(retract(part)@BoxRef)=expected);
 verify(unwrap(saved())=expected);
 verify(unwrap(retract(elt(onlyStored,0@Index))@BoxRef)=expected);
 verify(unwrap(retract(onlyPartial)@BoxRef)=expected);
 verify(unwrap(onlyClosure())=expected);
}
print << "BOX-CARRIER PASS 175 REF 45" << newline;
