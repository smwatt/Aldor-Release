---- integer-ops.as: Shared scalar mathematics over statically selected
---- primitive bindings.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Shared scalar mathematics over statically selected primitive bindings.
-- This macro supplies no literals, text, historical native conversions, raw/box
-- protocol or constants. The caller chooses its currently supported map ABI.
-- Bool remains the existing compiler-recognized bootstrap identity.
IntegerMathOps(R,signed?,M,F1,F2,Z,O,LO,HI,ADD,SUB,MUL,QUO,REM,MOD,DIV,
               EQ,NE,LT,LE,GT,GE,MIN,MAX,MC,AC,SC) ==> {
    Rep == R;
    import from Bool;
    import {
        Z: () -> Rep; O: () -> Rep; LO: () -> Rep; HI: () -> Rep;
        ADD: (Rep,Rep) -> Rep; SUB: (Rep,Rep) -> Rep; MUL: (Rep,Rep) -> Rep;
        QUO: (Rep,Rep) -> Rep; REM: (Rep,Rep) -> Rep; MOD: (Rep,Rep) -> Rep;
        DIV: (Rep,Rep) -> (Rep,Rep);
        EQ: (Rep,Rep) -> Bits1$MachineNew; NE: (Rep,Rep) -> Bits1$MachineNew;
        LT: (Rep,Rep) -> Bits1$MachineNew; LE: (Rep,Rep) -> Bits1$MachineNew;
        GT: (Rep,Rep) -> Bits1$MachineNew; GE: (Rep,Rep) -> Bits1$MachineNew;
        MIN: (Rep,Rep) -> Rep; MAX: (Rep,Rep) -> Rep;
        MC: (Rep,Rep) -> (Rep,Bits1$MachineNew);
        AC: (Rep,Rep) -> (Rep,Bits1$MachineNew);
        SC: (Rep,Rep) -> (Rep,Bits1$MachineNew);
    } from Builtin;
    zero?: M(%,Bool) == F1(x,%,Bool,EQ(rep x,Z()) pretend Bool);
    one?: M(%,Bool) == F1(x,%,Bool,EQ(rep x,O()) pretend Bool);
    +: M((%,%),%) == F2(x,%,y,%,%,per ADD(rep x,rep y));
    -: M((%,%),%) == F2(x,%,y,%,%,per SUB(rep x,rep y));
    *: M((%,%),%) == F2(x,%,y,%,%,per MUL(rep x,rep y));
    quo: M((%,%),%) == F2(x,%,y,%,%,per QUO(rep x,rep y));
    rem: M((%,%),%) == F2(x,%,y,%,%,if signed? and EQ(rep y,SUB(Z(),O())) pretend Bool then per Z() else per REM(rep x,rep y));
    mod: M((%,%),%) == F2(x,%,y,%,%,per MOD(rep x,rep y));
    min: M((%,%),%) == F2(x,%,y,%,%,per MIN(rep x,rep y));
    max: M((%,%),%) == F2(x,%,y,%,%,per MAX(rep x,rep y));
    =: M((%,%),Bool) == F2(x,%,y,%,Bool,EQ(rep x,rep y) pretend Bool);
    ~=: M((%,%),Bool) == F2(x,%,y,%,Bool,NE(rep x,rep y) pretend Bool);
    <: M((%,%),Bool) == F2(x,%,y,%,Bool,LT(rep x,rep y) pretend Bool);
    <=: M((%,%),Bool) == F2(x,%,y,%,Bool,LE(rep x,rep y) pretend Bool);
    >: M((%,%),Bool) == F2(x,%,y,%,Bool,GT(rep x,rep y) pretend Bool);
    >=: M((%,%),Bool) == F2(x,%,y,%,Bool,GE(rep x,rep y) pretend Bool);
    if signed? then {
        -: M(%,%) == F1(x,%,%,per SUB(Z(),rep x));
        negative?: M(%,Bool) == F1(x,%,Bool,LT(rep x,Z()) pretend Bool);
        positive?: M(%,Bool) == F1(x,%,Bool,GT(rep x,Z()) pretend Bool);
        abs: M(%,%) == F1(x,%,%,if LT(rep x,Z()) pretend Bool then per SUB(Z(),rep x) else x);
    }
}

-- Mathematical multiple-result division; the historical scanner is not here.
IntegerDivisionOps(DIV) ==> {
    divide(x: %, y: %): (%, %) == {
        (q, r) := DIV(rep x, rep y);
        (per q, per r);
    }
}

-- Ordinary typed maps for the intrinsic capability profile. These add no
-- operations to a compatibility domain unless its declared interface asks for them.
IntegerCheckedOps(AC,SC,MC) ==> {
    checkedAdd(x: %, y: %): (value: %, valid?: Bool) == {
        (v, ok) := AC(rep x, rep y); (per v, ok pretend Bool);
    }
    checkedSub(x: %, y: %): (value: %, valid?: Bool) == {
        (v, ok) := SC(rep x, rep y); (per v, ok pretend Bool);
    }
    checkedMul(x: %, y: %): (value: %, valid?: Bool) == {
        (v, ok) := MC(rep x, rep y); (per v, ok pretend Bool);
    }
}

-- Checked unary operations are a signed-domain capability, not another category.
IntegerCheckedUnaryOps(NEG,ABS) ==> {
    import { NEG: Rep -> (Rep,Bits1$MachineNew);
             ABS: Rep -> (Rep,Bits1$MachineNew); } from Builtin;
    checkedNegate(x: %): (value: %, valid?: Bool) == {
        (v,ok) := NEG(rep x); (per v,ok pretend Bool);
    }
    checkedAbs(x: %): (value: %, valid?: Bool) == {
        (v,ok) := ABS(rep x); (per v,ok pretend Bool);
    }
}

-- The registry supplies narrow comparison/predicates/endpoints, but no narrow
-- numerical Add/Sub/Mul/Div/Zero/One operations. Do not claim IntegralType.
NarrowIntegerOps(R,SIGNED,WIDTH,ONE,EQ,NE,LT,LE,GT,GE,IZ,LO,HI) ==> {
    Rep == R;
    import { EQ:(R,R)->Bits1$MachineNew; NE:(R,R)->Bits1$MachineNew;
      LT:(R,R)->Bits1$MachineNew; LE:(R,R)->Bits1$MachineNew;
      GT:(R,R)->Bits1$MachineNew; GE:(R,R)->Bits1$MachineNew;
      IZ:R->Bits1$MachineNew; LO:()->R; HI:()->R; } from Builtin;
    (x:%) = (y:%):Bool == EQ(rep x,rep y) pretend Bool;
    (x:%) ~= (y:%):Bool == NE(rep x,rep y) pretend Bool;
    (x:%) < (y:%):Bool == LT(rep x,rep y) pretend Bool;
    (x:%) <= (y:%):Bool == LE(rep x,rep y) pretend Bool;
    (x:%) > (y:%):Bool == GT(rep x,rep y) pretend Bool;
    (x:%) >= (y:%):Bool == GE(rep x,rep y) pretend Bool;
    zero?(x:%):Bool == IZ(rep x) pretend Bool;
    -- ONE is an internal statically bound helper, used only when one is representable.
    one?(x:%):Bool == if SIGNED and WIDTH=1 then false else EQ(rep x,ONE()) pretend Bool;
 }
NarrowSignedOps(ISNEG,ISPOS) ==> {
    import { ISNEG:Rep->Bits1$MachineNew; ISPOS:Rep->Bits1$MachineNew; } from Builtin;
    negative?(x:%):Bool == ISNEG(rep x) pretend Bool;
    positive?(x:%):Bool == ISPOS(rep x) pretend Bool;
}
