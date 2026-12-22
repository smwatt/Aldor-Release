---- flo-ops.as: Shared floating arithmetic/classification, with static
---- primitive selection.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Shared floating arithmetic/classification, with static primitive selection.
-- No text, Literal, SingleInteger conversion, raw/box or constant exports.
-- IEEE comparison and arithmetic laws are specified by FloatingPointType.
FloMathOps(R,M,F1,F2,Z,O,LO,HI,EPS,MN,ADD,SUB,MUL,DIV,NEG,ABS,
             EQ,NE,LT,LE,GT,GE,MIN,MAX,FIN,INF,NAN,SIGN) ==> {
    Rep == R;
    import from Bool;
    import {
        Z: () -> R; O: () -> R; LO: () -> R; HI: () -> R;
        EPS: () -> R; MN: () -> R;
        ADD: (R,R) -> R; SUB: (R,R) -> R;
        MUL: (R,R) -> R; DIV: (R,R) -> R;
        NEG: R -> R; ABS: R -> R;
        EQ: (R,R) -> Bits1$MachineNew; NE: (R,R) -> Bits1$MachineNew;
        LT: (R,R) -> Bits1$MachineNew; LE: (R,R) -> Bits1$MachineNew;
        GT: (R,R) -> Bits1$MachineNew; GE: (R,R) -> Bits1$MachineNew;
        MIN: (R,R) -> R; MAX: (R,R) -> R;
        FIN: R -> Bits1$MachineNew;
        INF: R -> Bits1$MachineNew; NAN: R -> Bits1$MachineNew;
        SIGN: R -> Bits1$MachineNew;
    } from Builtin;
    +: M((%,%),%) == F2(a,%,b,%,%,per ADD(rep a,rep b));
    -: M((%,%),%) == F2(a,%,b,%,%,per SUB(rep a,rep b));
    *: M((%,%),%) == F2(a,%,b,%,%,per MUL(rep a,rep b));
    /: M((%,%),%) == F2(a,%,b,%,%,per DIV(rep a,rep b));
    min: M((%,%),%) == F2(a,%,b,%,%,per MIN(rep a,rep b));
    max: M((%,%),%) == F2(a,%,b,%,%,per MAX(rep a,rep b));
    =: M((%,%),Bool) == F2(a,%,b,%,Bool,EQ(rep a,rep b) pretend Bool);
    ~=: M((%,%),Bool) == F2(a,%,b,%,Bool,NE(rep a,rep b) pretend Bool);
    <: M((%,%),Bool) == F2(a,%,b,%,Bool,LT(rep a,rep b) pretend Bool);
    <=: M((%,%),Bool) == F2(a,%,b,%,Bool,LE(rep a,rep b) pretend Bool);
    >: M((%,%),Bool) == F2(a,%,b,%,Bool,GT(rep a,rep b) pretend Bool);
    >=: M((%,%),Bool) == F2(a,%,b,%,Bool,GE(rep a,rep b) pretend Bool);
    -: M(%,%) == F1(a,%,%,per NEG(rep a));
    abs: M(%,%) == F1(a,%,%,per ABS(rep a));
    finite?: M(%,Bool) == F1(a,%,Bool,FIN(rep a) pretend Bool);
    infinite?: M(%,Bool) == F1(a,%,Bool,INF(rep a) pretend Bool);
    nan?: M(%,Bool) == F1(a,%,Bool,NAN(rep a) pretend Bool);
    signBit?: M(%,Bool) == F1(a,%,Bool,SIGN(rep a) pretend Bool);
    zero?: M(%,Bool) == F1(a,%,Bool,EQ(rep a,Z()) pretend Bool);
    negative?: M(%,Bool) == F1(a,%,Bool,LT(rep a,Z()) pretend Bool);
}
