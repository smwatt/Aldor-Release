#include "axllib"
#library V "boxvalue.ao"
#library A "boxaccess.ao"
#library R "boxref.ao"
#library GP "generic.ao"
macro Adapt == Generic$GP;
import from V,A,R,BoxValue,BoxRef,SingleInteger,Boolean;
verify(b:Boolean):()=={if not b then error "Box carrier value mismatch";}
D == BoxAccess(BoxValue); import from D;
for n in -17..17 repeat {
 x:=fromInt(n);y:=fromInt(1);z:=fromInt(2);
 verify(toInt(pass x)=n);
 verify(toInt(middle(y,x,z))=n);
 verify(toInt(obtain((():BoxValue +-> x)))=n);
 verify(toInt(genericRound x)=n);
 verify(toInt(partialRound x)=n);
}
DR == BoxAccess(BoxRef); G == Adapt(BoxRef); P == Partial(BoxRef);
VR == Record(value:G); import from G,P,VR;
import {StoForceGC:()->();} from Builtin;
reference:BoxRef == wrap(17);
values:VR := [coerce(reference)@G];
part:P := [reference];
saved:()->BoxRef == ():BoxRef +-> reference;
for cycle in 1..5 repeat {
 ignore:=update!(reference,cycle);StoForceGC();
 verify(unwrap(retract(values.value)@BoxRef)=cycle);
 verify(unwrap(retract(part)@BoxRef)=cycle);
 verify(unwrap(saved())=cycle);
 verify(unwrap(genericRound(reference)$DR)=cycle);
}
import from TextWriter,String,Character;
print << "BOX-HOSTED PASS 175 REF 20" << newline;
