-- B41.7: empty/singleton format arity and exactly-once size evaluation.
#include "axllib"
import from MachineNew;
import MachineNewScalarOperations from Builtin;
import MachineNewHetOperations from Builtin;
import MachineNewReferenceOperations from Builtin;
import {StoForceGC: () -> ();} from Builtin;
import {b417HetSize: NatW -> NatW;} from Foreign C;
z ==> NatW__Zero();
u ==> NatW__One();
two ==> NatW__Add(u,u);
four ==> NatW__Add(two,two);
eight ==> NatW__Add(four,four);
export {b417HetOne: NatW -> NatW;
        b417HetOneEffect: NatW -> NatW;
        b417HetEmpty: () -> Bool;} to Foreign C;
b417HetOne(x:NatW):NatW == {
    fmt:=Het__Fmt(eight);
    h:=Het__New(fmt,u);
    Het__Set(NatW,h,fmt,z,x);
    Het__Elt(NatW,h,fmt,z);
}
b417HetOneEffect(x:NatW):NatW == {
    fmt:=Het__Fmt(b417HetSize(eight));
    h:=Het__New(fmt,u);
    Het__Set(NatW,h,fmt,z,x);
    Het__Elt(NatW,h,fmt,z);
}
b417HetEmpty():Bool == {
    fmt:=Het__Fmt();
    h:=Het__New(fmt,z);
    b:=BoxHet(h);
    StoForceGC();
    IsBoxHet(BoxHet(UnboxHet(b)));
}
