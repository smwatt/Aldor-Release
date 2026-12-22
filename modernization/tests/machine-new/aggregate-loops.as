-- B41.7: real modern aggregate operations, with observable loop results.
#include "axllib"
import from MachineNew;
import MachineNewScalarOperations from Builtin;
import MachineNewReferenceOperations from Builtin;
import MachineNewArrOperations from Builtin;
import MachineNewHetOperations from Builtin;
import MachineNewGarOperations from Builtin;
z ==> NatW__Zero();
u ==> NatW__One();
lt(a:NatW,b:NatW):Bool == NatW__LT(a,b) pretend Bool;
two ==> NatW__Add(u,u);
three ==> NatW__Add(two,u);
four ==> NatW__Add(two,two);
eight ==> NatW__Add(four,four);
export {b417ArrRun:(NatW,NatW,NatW)->NatW;
        b417GarRun:(NatW,NatW,NatW)->NatW;
        b417HetRun:(NatW,NatW)->NatW;
        b417PairRun:(NatW,NatW)->NatW;} to Foreign C;
b417ArrRun(n:NatW,rounds:NatW,seed:NatW):NatW == {
    a:=Arr__New(NatW,n);i:=z;
    while lt(i,n) repeat {Arr__Set(NatW,a,i,NatW__Add(seed,i));i:=NatW__Add(i,u);}
    r:=z;sum:=z;
    while lt(r,rounds) repeat {
        i:=z;
        while lt(i,n) repeat {
            x:=NatW__Add(Arr__Elt(NatW,a,i),seed);
            Arr__Set(NatW,a,i,x);sum:=NatW__Add(sum,x);i:=NatW__Add(i,u);
        }
        r:=NatW__Add(r,u);
    }
    Arr__Dispose(a);sum;
}
b417GarRun(n:NatW,rounds:NatW,seed:NatW):NatW == {
    a:=Gar__New(NatW,NatW,n,seed);i:=z;
    while lt(i,n) repeat {Gar__Set(NatW,NatW,a,i,NatW__Add(seed,i));i:=NatW__Add(i,u);}
    r:=z;sum:=z;
    while lt(r,rounds) repeat {
        i:=z;
        while lt(i,n) repeat {
            x:=NatW__Add(Gar__Elt(NatW,NatW,a,i),Gar__Header(NatW,NatW,a));
            Gar__Set(NatW,NatW,a,i,x);sum:=NatW__Add(sum,x);i:=NatW__Add(i,u);
        }
        r:=NatW__Add(r,u);
    }
    sum;
}
b417HetRun(rounds:NatW,seed:NatW):NatW == {
    fmt:=Het__Fmt(eight,eight,u);a:=Het__New(fmt,three);
    Het__Set(NatW,a,fmt,z,seed);Het__Set(Bool,a,fmt,u,false);
    Het__Set(Bits4,a,fmt,two,Bits4__Zero());r:=z;
    while lt(r,rounds) repeat {
        x:=NatW__Add(Het__Elt(NatW,a,fmt,z),seed);
        Het__Set(NatW,a,fmt,z,x);
        Het__Set(Bool,a,fmt,u,Bits64__Trunc1(x pretend Bits64) pretend Bool);
        Het__Set(Bits4,a,fmt,two,Bits4__Xor(Het__Elt(Bits4,a,fmt,two),Bits64__Trunc4(u pretend Bits64)));
        r:=NatW__Add(r,u);
    }
    small:=Convert64__ZeroExtend4(Het__Elt(Bits4,a,fmt,two)) pretend NatW;
    NatW__Add(NatW__Add(Het__Elt(NatW,a,fmt,z),small),if Het__Elt(Bool,a,fmt,u) then u else z);
}
b417PairRun(rounds:NatW,seed:NatW):NatW == {
    initial:=Bits64__Trunc32(seed pretend Bits64) pretend Int32;
    p:=Pair__New(BoxInt32(Int32__Zero()),BoxInt32(initial));r:=z;
    while lt(r,rounds) repeat {
        a:=UnboxInt32(Pair__Car(p));b:=UnboxInt32(Pair__Cdr(p));
        Pair__SetCar(p,BoxInt32(b));Pair__SetCdr(p,BoxInt32(Int32__Add(a,b)));
        r:=NatW__Add(r,u);
    }
    Convert64__ZeroExtend32(UnboxInt32(Pair__Car(p)) pretend Bits32) pretend NatW;
}
