-- Use the ordinary generated Aldor main/exception handler for error diagnostics.
#include "aldorstd"
#library DA "digit-arithmetic.ao"
import from DA,Natural,Nat,Index,Digit,DigitSpan,DigitSpanRW,Array(Digit),DigitArithmetic;
import {as1Mode:()->Nat;} from Foreign C;
if as1Mode()=1 then {
    badNatural:Natural:=1@Natural-2@Natural;
}
else if as1Mode()=4 then {
    badNatural:Natural:=scan("340282366920938463463374607431768211457")$Natural-
                         scan("340282366920938463463374607431768211459")$Natural;
}
else if as1Mode()=5 then {
    badNatural:Natural:=0@Natural-scan("340282366920938463463374607431768211456")$Natural;
}
else if as1Mode()=6 then {
    badNatural:Natural:=1@Natural-scan("340282366920938463463374607431768211456")$Natural;
}
#if G21Before
else error "pre-change kernel diagnostic is unavailable";
#else
else {
    a:Array(Digit):=new(1@Nat);set!(a,0@Index,1@Digit);
    r:DigitSpanRW:=span(a,0@Index,0@Index);
    x:DigitSpan:=span(a);
    if as1Mode()=2 then badAdd:Digit:=setAdd!(r,x,1@Digit);
    else if as1Mode()=3 then badSub:Digit:=setSub!(r,x,1@Digit);
    else if as1Mode()=7 then badUp:Digit:=setShiftUp!(r,x,1@Nat,0@Digit);
    else if as1Mode()=8 then badUp:Digit:=setShiftUp!(span(a),x,64@Nat,0@Digit);
    else if as1Mode()=9 then badUp:Digit:=setShiftUp!(span(a),x,0@Nat,1@Digit);
    else if as1Mode()=10 then badUp:Digit:=setShiftUp!(span(a),x,1@Nat,coerce(2@Nat)$Digit);
    else if as1Mode()=11 then badDown:Digit:=setShiftDown!(r,x,1@Nat,0@Digit);
    else if as1Mode()=12 then badDown:Digit:=setShiftDown!(span(a),x,64@Nat,0@Digit);
    else if as1Mode()=13 then badDown:Digit:=setShiftDown!(span(a),x,0@Nat,1@Digit);
    else badDown:Digit:=setShiftDown!(span(a),x,1@Nat,coerce(2@Nat)$Digit);
}
#endif
