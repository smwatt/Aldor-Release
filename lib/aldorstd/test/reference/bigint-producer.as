-- Producer boundary is compiled independently of the ordinary consumer.
#include "axllib"
#include "storage.as"
#library BigLib "new-integer.ao"
import from BigLib;
BigProducer:with {
 signed:(seed:Nat)->NewInteger;
 natural:(seed:Nat)->NewNatural;
}==add {
 import from NewInteger,NewNatural,Nat,SingleInteger;
 inline from NewInteger,NewNatural,Nat;
 signed(seed:Nat):NewInteger==shiftUp(coerce(seed)@NewInteger,70@SingleInteger pretend Nat)+3;
 natural(seed:Nat):NewNatural==shiftUp(coerce(seed)@NewNatural,70@SingleInteger pretend Nat)+3;
}
