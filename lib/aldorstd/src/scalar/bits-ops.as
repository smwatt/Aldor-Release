---- bits-ops.as: Statically selected bit operations. N is the mathematical
---- count domain;.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Statically selected bit operations. N is the mathematical count domain;
-- COUNT converts it to the primitive's specified Nat64 count representation.
-- WIDTH supplies the fixed width as N. Neither helper selects arithmetic at runtime.
BitsMathOps(R,N,COUNT,WIDTH,ZERO,ONES,EQ,NE,NOT,AND,OR,XOR,SHL,SHR,ROL,ROR) ==> {
    Rep == R;
    import from Bool;
    import {
        ZERO: () -> R; ONES: () -> R;
        Nat64__GE: (Nat64$MachineNew,Nat64$MachineNew) -> Bits1$MachineNew;
        Nat64__Sub: (Nat64$MachineNew,Nat64$MachineNew) -> Nat64$MachineNew;
        Nat64__One: () -> Nat64$MachineNew;
        EQ: (R,R) -> Bits1$MachineNew; NE: (R,R) -> Bits1$MachineNew;
        NOT: R -> R; AND: (R,R) -> R; OR: (R,R) -> R; XOR: (R,R) -> R;
        SHL: (R,Nat64$MachineNew) -> R;
        SHR: (R,Nat64$MachineNew) -> R;
        ROL: (R,Nat64$MachineNew) -> R;
        ROR: (R,Nat64$MachineNew) -> R;
    } from Builtin;
    (x:%) = (y:%): Bool == EQ(rep x,rep y) pretend Bool;
    (x:%) ~= (y:%): Bool == NE(rep x,rep y) pretend Bool;
    ~(x:%): % == per NOT(rep x);
    (x:%) /\ (y:%): % == per AND(rep x,rep y);
    (x:%) \/ (y:%): % == per OR(rep x,rep y);
    xor(x:%,y:%): % == per XOR(rep x,rep y);
    length(x:%): N == WIDTH();
    bit?(x:%,i:N):Bool == {
        at := COUNT(i); limit := COUNT(WIDTH());
        if Nat64__GE(at,limit) pretend Bool then error "bitstring: index out of range";
        unit := SHR(ONES(),Nat64__Sub(limit,Nat64__One()));
        NE(AND(SHR(rep x,at),unit),ZERO()) pretend Bool;
    }
    shiftLeft(x:%,n:N): % == per SHL(rep x,COUNT(n));
    shiftRight(x:%,n:N): % == per SHR(rep x,COUNT(n));
    rotateLeft(x:%,n:N): % == per ROL(rep x,COUNT(n));
    rotateRight(x:%,n:N): % == per ROR(rep x,COUNT(n));
}
