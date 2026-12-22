-- Opt-in intrinsic capability profile. Not installed in libaldorstd.al.
-- Constants/extensions currently block replacement of the accepted public domains.
-- Probe construction/observation below is test-only; it is not a proposed API.
#include "axllib"
#library FoundationNames "foundation-names.ao"
#library MathTypes "math-types.ao"
import from FoundationNames, MathTypes;
import from SingleInteger,Boolean;
#include "aldorstd-internal/integer-ops.as"
#include "aldorstd-internal/bits-ops.as"
#include "aldorstd-internal/flo-ops.as"
#include "inputs.as"
#library NativeCounts "fixed-integer.ao"
Count ==> SNat$NativeCounts;
OMap(A,B) ==> A -> B;
OFn1(X,T,R,E) ==> (X:T):R +-> E;
OFn2(X,T,Y,U,R,E) ==> (X:T,Y:U):R +-> E;
ProbeInteger ==> with {
    probeRead: String -> %;
    probeBits?: (%,String) -> Bool;
    probeMin: () -> %;
    probeMax: () -> %;
}


Int: DataType with Join(IntegerType,CheckedArithmetic) with {probeRead:String->%;probeBits?:(%,String)->Bool;probeMin:()->%;probeMax:()->%; checkedNegate:%->(value:%,valid?:Bool);checkedAbs:%->(value:%,valid?:Bool); } == add {
    IntegerMathOps(IntW$MachineNew,true,OMap,OFn1,OFn2,
      IntW__Zero,IntW__One,IntW__MinVal,IntW__MaxVal,IntW__Add,IntW__Sub,IntW__Mul,IntW__Quo,IntW__Rem,IntW__Mod,IntW__Div,IntW__EQ,IntW__NE,IntW__LT,IntW__LE,IntW__GT,IntW__GE,IntW__Min,IntW__Max,IntW__MulChk,IntW__AddChk,IntW__SubChk);
    IntegerDivisionOps(IntW__Div);
    IntegerCheckedOps(IntW__AddChk,IntW__SubChk,IntW__MulChk);
    IntegerCheckedUnaryOps(IntW__NegChk,IntW__AbsChk);
    import { Bits128__Trunc64: Bits128$MachineNew -> Bits64$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc64(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per IntW__MinVal();
    probeMax():% == per IntW__MaxVal();
}

Int1: DataType with Comparison with {probeRead:String->%;probeBits?:(%,String)->Bool;probeMin:()->%;probeMax:()->%;zero?:%->Bool;one?:%->Bool;negative?:%->Bool;positive?:%->Bool;} == add {
    import { Bits1__Ones:()->Bits1$MachineNew;
      Bits1__ShR:(Bits1$MachineNew,Nat64$MachineNew)->Bits1$MachineNew; } from Builtin;
    local numericalOne():Int1$MachineNew == error "Int1: positive one is not representable";
    NarrowIntegerOps(Int1$MachineNew,true,1,numericalOne,
      Int1__EQ,Int1__NE,Int1__LT,Int1__LE,Int1__GT,Int1__GE,Int1__IsZero,Int1__MinVal,Int1__MaxVal);
    NarrowSignedOps(Int1__IsNeg,Int1__IsPos);
    import { Bits128__Trunc1: Bits128$MachineNew -> Bits1$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc1(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per Int1__MinVal();
    probeMax():% == per Int1__MaxVal();
}

Int2: DataType with Comparison with {probeRead:String->%;probeBits?:(%,String)->Bool;probeMin:()->%;probeMax:()->%;zero?:%->Bool;one?:%->Bool;negative?:%->Bool;positive?:%->Bool;} == add {
    import { Bits2__Ones:()->Bits2$MachineNew;
      Bits2__ShR:(Bits2$MachineNew,Nat64$MachineNew)->Bits2$MachineNew; } from Builtin;
    local numericalOne():Int2$MachineNew == Bits2__ShR(Bits2__Ones(),1@SingleInteger pretend Nat64$MachineNew) pretend Int2$MachineNew;
    NarrowIntegerOps(Int2$MachineNew,true,2,numericalOne,
      Int2__EQ,Int2__NE,Int2__LT,Int2__LE,Int2__GT,Int2__GE,Int2__IsZero,Int2__MinVal,Int2__MaxVal);
    NarrowSignedOps(Int2__IsNeg,Int2__IsPos);
    import { Bits128__Trunc2: Bits128$MachineNew -> Bits2$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc2(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per Int2__MinVal();
    probeMax():% == per Int2__MaxVal();
}

Int4: DataType with Comparison with {probeRead:String->%;probeBits?:(%,String)->Bool;probeMin:()->%;probeMax:()->%;zero?:%->Bool;one?:%->Bool;negative?:%->Bool;positive?:%->Bool;} == add {
    import { Bits4__Ones:()->Bits4$MachineNew;
      Bits4__ShR:(Bits4$MachineNew,Nat64$MachineNew)->Bits4$MachineNew; } from Builtin;
    local numericalOne():Int4$MachineNew == Bits4__ShR(Bits4__Ones(),3@SingleInteger pretend Nat64$MachineNew) pretend Int4$MachineNew;
    NarrowIntegerOps(Int4$MachineNew,true,4,numericalOne,
      Int4__EQ,Int4__NE,Int4__LT,Int4__LE,Int4__GT,Int4__GE,Int4__IsZero,Int4__MinVal,Int4__MaxVal);
    NarrowSignedOps(Int4__IsNeg,Int4__IsPos);
    import { Bits128__Trunc4: Bits128$MachineNew -> Bits4$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc4(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per Int4__MinVal();
    probeMax():% == per Int4__MaxVal();
}

Int8: DataType with Comparison with {probeRead:String->%;probeBits?:(%,String)->Bool;probeMin:()->%;probeMax:()->%;zero?:%->Bool;one?:%->Bool;negative?:%->Bool;positive?:%->Bool;} == add {
    import { Bits8__Ones:()->Bits8$MachineNew;
      Bits8__ShR:(Bits8$MachineNew,Nat64$MachineNew)->Bits8$MachineNew; } from Builtin;
    local numericalOne():Int8$MachineNew == Bits8__ShR(Bits8__Ones(),7@SingleInteger pretend Nat64$MachineNew) pretend Int8$MachineNew;
    NarrowIntegerOps(Int8$MachineNew,true,8,numericalOne,
      Int8__EQ,Int8__NE,Int8__LT,Int8__LE,Int8__GT,Int8__GE,Int8__IsZero,Int8__MinVal,Int8__MaxVal);
    NarrowSignedOps(Int8__IsNeg,Int8__IsPos);
    import { Bits128__Trunc8: Bits128$MachineNew -> Bits8$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc8(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per Int8__MinVal();
    probeMax():% == per Int8__MaxVal();
}

Int16: DataType with Join(IntegerType,CheckedArithmetic) with {probeRead:String->%;probeBits?:(%,String)->Bool;probeMin:()->%;probeMax:()->%; checkedNegate:%->(value:%,valid?:Bool);checkedAbs:%->(value:%,valid?:Bool); } == add {
    IntegerMathOps(Int16$MachineNew,true,OMap,OFn1,OFn2,
      Int16__Zero,Int16__One,Int16__MinVal,Int16__MaxVal,Int16__Add,Int16__Sub,Int16__Mul,Int16__Quo,Int16__Rem,Int16__Mod,Int16__Div,Int16__EQ,Int16__NE,Int16__LT,Int16__LE,Int16__GT,Int16__GE,Int16__Min,Int16__Max,Int16__MulChk,Int16__AddChk,Int16__SubChk);
    IntegerDivisionOps(Int16__Div);
    IntegerCheckedOps(Int16__AddChk,Int16__SubChk,Int16__MulChk);
    IntegerCheckedUnaryOps(Int16__NegChk,Int16__AbsChk);
    import { Bits128__Trunc16: Bits128$MachineNew -> Bits16$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc16(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per Int16__MinVal();
    probeMax():% == per Int16__MaxVal();
}

Int32: DataType with Join(IntegerType,CheckedArithmetic) with {probeRead:String->%;probeBits?:(%,String)->Bool;probeMin:()->%;probeMax:()->%; checkedNegate:%->(value:%,valid?:Bool);checkedAbs:%->(value:%,valid?:Bool); } == add {
    IntegerMathOps(Int32$MachineNew,true,OMap,OFn1,OFn2,
      Int32__Zero,Int32__One,Int32__MinVal,Int32__MaxVal,Int32__Add,Int32__Sub,Int32__Mul,Int32__Quo,Int32__Rem,Int32__Mod,Int32__Div,Int32__EQ,Int32__NE,Int32__LT,Int32__LE,Int32__GT,Int32__GE,Int32__Min,Int32__Max,Int32__MulChk,Int32__AddChk,Int32__SubChk);
    IntegerDivisionOps(Int32__Div);
    IntegerCheckedOps(Int32__AddChk,Int32__SubChk,Int32__MulChk);
    IntegerCheckedUnaryOps(Int32__NegChk,Int32__AbsChk);
    import { Bits128__Trunc32: Bits128$MachineNew -> Bits32$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc32(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per Int32__MinVal();
    probeMax():% == per Int32__MaxVal();
}

Int64: DataType with Join(IntegerType,CheckedArithmetic) with {probeRead:String->%;probeBits?:(%,String)->Bool;probeMin:()->%;probeMax:()->%; checkedNegate:%->(value:%,valid?:Bool);checkedAbs:%->(value:%,valid?:Bool); } == add {
    IntegerMathOps(Int64$MachineNew,true,OMap,OFn1,OFn2,
      Int64__Zero,Int64__One,Int64__MinVal,Int64__MaxVal,Int64__Add,Int64__Sub,Int64__Mul,Int64__Quo,Int64__Rem,Int64__Mod,Int64__Div,Int64__EQ,Int64__NE,Int64__LT,Int64__LE,Int64__GT,Int64__GE,Int64__Min,Int64__Max,Int64__MulChk,Int64__AddChk,Int64__SubChk);
    IntegerDivisionOps(Int64__Div);
    IntegerCheckedOps(Int64__AddChk,Int64__SubChk,Int64__MulChk);
    IntegerCheckedUnaryOps(Int64__NegChk,Int64__AbsChk);
    import { Bits128__Trunc64: Bits128$MachineNew -> Bits64$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc64(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per Int64__MinVal();
    probeMax():% == per Int64__MaxVal();
}

Int128: DataType with Join(IntegerType,CheckedArithmetic) with {probeRead:String->%;probeBits?:(%,String)->Bool;probeMin:()->%;probeMax:()->%; checkedNegate:%->(value:%,valid?:Bool);checkedAbs:%->(value:%,valid?:Bool); } == add {
    IntegerMathOps(Int128$MachineNew,true,OMap,OFn1,OFn2,
      Int128__Zero,Int128__One,Int128__MinVal,Int128__MaxVal,Int128__Add,Int128__Sub,Int128__Mul,Int128__Quo,Int128__Rem,Int128__Mod,Int128__Div,Int128__EQ,Int128__NE,Int128__LT,Int128__LE,Int128__GT,Int128__GE,Int128__Min,Int128__Max,Int128__MulChk,Int128__AddChk,Int128__SubChk);
    IntegerDivisionOps(Int128__Div);
    IntegerCheckedOps(Int128__AddChk,Int128__SubChk,Int128__MulChk);
    IntegerCheckedUnaryOps(Int128__NegChk,Int128__AbsChk);
    probeRead(s:String):% == per(pattern(s) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per Int128__MinVal();
    probeMax():% == per Int128__MaxVal();
}

Nat: DataType with Join(NaturalType,CheckedArithmetic) with ProbeInteger == add {
    IntegerMathOps(NatW$MachineNew,false,OMap,OFn1,OFn2,
      NatW__Zero,NatW__One,NatW__MinVal,NatW__MaxVal,NatW__Add,NatW__Sub,NatW__Mul,NatW__Quo,NatW__Rem,NatW__Mod,NatW__Div,NatW__EQ,NatW__NE,NatW__LT,NatW__LE,NatW__GT,NatW__GE,NatW__Min,NatW__Max,NatW__MulChk,NatW__AddChk,NatW__SubChk);
    IntegerDivisionOps(NatW__Div);
    IntegerCheckedOps(NatW__AddChk,NatW__SubChk,NatW__MulChk);
    import { Bits128__Trunc64: Bits128$MachineNew -> Bits64$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc64(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per NatW__MinVal();
    probeMax():% == per NatW__MaxVal();
}

Nat1: DataType with Comparison with {probeRead:String->%;probeBits?:(%,String)->Bool;probeMin:()->%;probeMax:()->%;zero?:%->Bool;one?:%->Bool;} == add {
    import { Bits1__Ones:()->Bits1$MachineNew;
      Bits1__ShR:(Bits1$MachineNew,Nat64$MachineNew)->Bits1$MachineNew; } from Builtin;
    local numericalOne():Nat1$MachineNew == Bits1__ShR(Bits1__Ones(),0@SingleInteger pretend Nat64$MachineNew) pretend Nat1$MachineNew;
    NarrowIntegerOps(Nat1$MachineNew,false,1,numericalOne,
      Nat1__EQ,Nat1__NE,Nat1__LT,Nat1__LE,Nat1__GT,Nat1__GE,Nat1__IsZero,Nat1__MinVal,Nat1__MaxVal);
    import { Bits128__Trunc1: Bits128$MachineNew -> Bits1$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc1(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per Nat1__MinVal();
    probeMax():% == per Nat1__MaxVal();
}

Nat2: DataType with Comparison with {probeRead:String->%;probeBits?:(%,String)->Bool;probeMin:()->%;probeMax:()->%;zero?:%->Bool;one?:%->Bool;} == add {
    import { Bits2__Ones:()->Bits2$MachineNew;
      Bits2__ShR:(Bits2$MachineNew,Nat64$MachineNew)->Bits2$MachineNew; } from Builtin;
    local numericalOne():Nat2$MachineNew == Bits2__ShR(Bits2__Ones(),1@SingleInteger pretend Nat64$MachineNew) pretend Nat2$MachineNew;
    NarrowIntegerOps(Nat2$MachineNew,false,2,numericalOne,
      Nat2__EQ,Nat2__NE,Nat2__LT,Nat2__LE,Nat2__GT,Nat2__GE,Nat2__IsZero,Nat2__MinVal,Nat2__MaxVal);
    import { Bits128__Trunc2: Bits128$MachineNew -> Bits2$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc2(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per Nat2__MinVal();
    probeMax():% == per Nat2__MaxVal();
}

Nat4: DataType with Comparison with {probeRead:String->%;probeBits?:(%,String)->Bool;probeMin:()->%;probeMax:()->%;zero?:%->Bool;one?:%->Bool;} == add {
    import { Bits4__Ones:()->Bits4$MachineNew;
      Bits4__ShR:(Bits4$MachineNew,Nat64$MachineNew)->Bits4$MachineNew; } from Builtin;
    local numericalOne():Nat4$MachineNew == Bits4__ShR(Bits4__Ones(),3@SingleInteger pretend Nat64$MachineNew) pretend Nat4$MachineNew;
    NarrowIntegerOps(Nat4$MachineNew,false,4,numericalOne,
      Nat4__EQ,Nat4__NE,Nat4__LT,Nat4__LE,Nat4__GT,Nat4__GE,Nat4__IsZero,Nat4__MinVal,Nat4__MaxVal);
    import { Bits128__Trunc4: Bits128$MachineNew -> Bits4$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc4(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per Nat4__MinVal();
    probeMax():% == per Nat4__MaxVal();
}

Nat8: DataType with Comparison with {probeRead:String->%;probeBits?:(%,String)->Bool;probeMin:()->%;probeMax:()->%;zero?:%->Bool;one?:%->Bool;} == add {
    import { Bits8__Ones:()->Bits8$MachineNew;
      Bits8__ShR:(Bits8$MachineNew,Nat64$MachineNew)->Bits8$MachineNew; } from Builtin;
    local numericalOne():Nat8$MachineNew == Bits8__ShR(Bits8__Ones(),7@SingleInteger pretend Nat64$MachineNew) pretend Nat8$MachineNew;
    NarrowIntegerOps(Nat8$MachineNew,false,8,numericalOne,
      Nat8__EQ,Nat8__NE,Nat8__LT,Nat8__LE,Nat8__GT,Nat8__GE,Nat8__IsZero,Nat8__MinVal,Nat8__MaxVal);
    import { Bits128__Trunc8: Bits128$MachineNew -> Bits8$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc8(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per Nat8__MinVal();
    probeMax():% == per Nat8__MaxVal();
}

Nat16: DataType with Join(NaturalType,CheckedArithmetic) with ProbeInteger == add {
    IntegerMathOps(Nat16$MachineNew,false,OMap,OFn1,OFn2,
      Nat16__Zero,Nat16__One,Nat16__MinVal,Nat16__MaxVal,Nat16__Add,Nat16__Sub,Nat16__Mul,Nat16__Quo,Nat16__Rem,Nat16__Mod,Nat16__Div,Nat16__EQ,Nat16__NE,Nat16__LT,Nat16__LE,Nat16__GT,Nat16__GE,Nat16__Min,Nat16__Max,Nat16__MulChk,Nat16__AddChk,Nat16__SubChk);
    IntegerDivisionOps(Nat16__Div);
    IntegerCheckedOps(Nat16__AddChk,Nat16__SubChk,Nat16__MulChk);
    import { Bits128__Trunc16: Bits128$MachineNew -> Bits16$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc16(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per Nat16__MinVal();
    probeMax():% == per Nat16__MaxVal();
}

Nat32: DataType with Join(NaturalType,CheckedArithmetic) with ProbeInteger == add {
    IntegerMathOps(Nat32$MachineNew,false,OMap,OFn1,OFn2,
      Nat32__Zero,Nat32__One,Nat32__MinVal,Nat32__MaxVal,Nat32__Add,Nat32__Sub,Nat32__Mul,Nat32__Quo,Nat32__Rem,Nat32__Mod,Nat32__Div,Nat32__EQ,Nat32__NE,Nat32__LT,Nat32__LE,Nat32__GT,Nat32__GE,Nat32__Min,Nat32__Max,Nat32__MulChk,Nat32__AddChk,Nat32__SubChk);
    IntegerDivisionOps(Nat32__Div);
    IntegerCheckedOps(Nat32__AddChk,Nat32__SubChk,Nat32__MulChk);
    import { Bits128__Trunc32: Bits128$MachineNew -> Bits32$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc32(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per Nat32__MinVal();
    probeMax():% == per Nat32__MaxVal();
}

Nat64: DataType with Join(NaturalType,CheckedArithmetic) with ProbeInteger == add {
    IntegerMathOps(Nat64$MachineNew,false,OMap,OFn1,OFn2,
      Nat64__Zero,Nat64__One,Nat64__MinVal,Nat64__MaxVal,Nat64__Add,Nat64__Sub,Nat64__Mul,Nat64__Quo,Nat64__Rem,Nat64__Mod,Nat64__Div,Nat64__EQ,Nat64__NE,Nat64__LT,Nat64__LE,Nat64__GT,Nat64__GE,Nat64__Min,Nat64__Max,Nat64__MulChk,Nat64__AddChk,Nat64__SubChk);
    IntegerDivisionOps(Nat64__Div);
    IntegerCheckedOps(Nat64__AddChk,Nat64__SubChk,Nat64__MulChk);
    import { Bits128__Trunc64: Bits128$MachineNew -> Bits64$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc64(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per Nat64__MinVal();
    probeMax():% == per Nat64__MaxVal();
}

Nat128: DataType with Join(NaturalType,CheckedArithmetic) with ProbeInteger == add {
    IntegerMathOps(Nat128$MachineNew,false,OMap,OFn1,OFn2,
      Nat128__Zero,Nat128__One,Nat128__MinVal,Nat128__MaxVal,Nat128__Add,Nat128__Sub,Nat128__Mul,Nat128__Quo,Nat128__Rem,Nat128__Mod,Nat128__Div,Nat128__EQ,Nat128__NE,Nat128__LT,Nat128__LE,Nat128__GT,Nat128__GE,Nat128__Min,Nat128__Max,Nat128__MulChk,Nat128__AddChk,Nat128__SubChk);
    IntegerDivisionOps(Nat128__Div);
    IntegerCheckedOps(Nat128__AddChk,Nat128__SubChk,Nat128__MulChk);
    probeRead(s:String):% == per(pattern(s) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
    probeMin():% == per Nat128__MinVal();
    probeMax():% == per Nat128__MaxVal();
}

Bits: DataType with BitStringType with {
    probeRead:String->%; probeBits?:(%,String)->Bool;
} == add {
    local count(n:Count):Nat64$MachineNew == raw(n)$Count pretend Nat64$MachineNew;
    local width():Count == coerce(64@SingleInteger)$Count;
    BitsMathOps(Bits64$MachineNew,Count,count,width,Bits64__Zero,Bits64__Ones,
      Bits64__EQ,Bits64__NE,Bits64__Not,Bits64__And,Bits64__Or,Bits64__Xor,Bits64__ShL,Bits64__ShR,Bits64__RotL,Bits64__RotR);
    import { Bits128__Trunc64: Bits128$MachineNew -> Bits64$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc64(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
}

Bits1: DataType with BitStringType with {
    probeRead:String->%; probeBits?:(%,String)->Bool;
} == add {
    local count(n:Count):Nat64$MachineNew == raw(n)$Count pretend Nat64$MachineNew;
    local width():Count == coerce(1@SingleInteger)$Count;
    BitsMathOps(Bits1$MachineNew,Count,count,width,Bits1__Zero,Bits1__Ones,
      Bits1__EQ,Bits1__NE,Bits1__Not,Bits1__And,Bits1__Or,Bits1__Xor,Bits1__ShL,Bits1__ShR,Bits1__RotL,Bits1__RotR);
    import { Bits128__Trunc1: Bits128$MachineNew -> Bits1$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc1(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
}

Bits2: DataType with BitStringType with {
    probeRead:String->%; probeBits?:(%,String)->Bool;
} == add {
    local count(n:Count):Nat64$MachineNew == raw(n)$Count pretend Nat64$MachineNew;
    local width():Count == coerce(2@SingleInteger)$Count;
    BitsMathOps(Bits2$MachineNew,Count,count,width,Bits2__Zero,Bits2__Ones,
      Bits2__EQ,Bits2__NE,Bits2__Not,Bits2__And,Bits2__Or,Bits2__Xor,Bits2__ShL,Bits2__ShR,Bits2__RotL,Bits2__RotR);
    import { Bits128__Trunc2: Bits128$MachineNew -> Bits2$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc2(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
}

Bits4: DataType with BitStringType with {
    probeRead:String->%; probeBits?:(%,String)->Bool;
} == add {
    local count(n:Count):Nat64$MachineNew == raw(n)$Count pretend Nat64$MachineNew;
    local width():Count == coerce(4@SingleInteger)$Count;
    BitsMathOps(Bits4$MachineNew,Count,count,width,Bits4__Zero,Bits4__Ones,
      Bits4__EQ,Bits4__NE,Bits4__Not,Bits4__And,Bits4__Or,Bits4__Xor,Bits4__ShL,Bits4__ShR,Bits4__RotL,Bits4__RotR);
    import { Bits128__Trunc4: Bits128$MachineNew -> Bits4$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc4(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
}

Bits8: DataType with BitStringType with {
    probeRead:String->%; probeBits?:(%,String)->Bool;
} == add {
    local count(n:Count):Nat64$MachineNew == raw(n)$Count pretend Nat64$MachineNew;
    local width():Count == coerce(8@SingleInteger)$Count;
    BitsMathOps(Bits8$MachineNew,Count,count,width,Bits8__Zero,Bits8__Ones,
      Bits8__EQ,Bits8__NE,Bits8__Not,Bits8__And,Bits8__Or,Bits8__Xor,Bits8__ShL,Bits8__ShR,Bits8__RotL,Bits8__RotR);
    import { Bits128__Trunc8: Bits128$MachineNew -> Bits8$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc8(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
}

Bits16: DataType with BitStringType with {
    probeRead:String->%; probeBits?:(%,String)->Bool;
} == add {
    local count(n:Count):Nat64$MachineNew == raw(n)$Count pretend Nat64$MachineNew;
    local width():Count == coerce(16@SingleInteger)$Count;
    BitsMathOps(Bits16$MachineNew,Count,count,width,Bits16__Zero,Bits16__Ones,
      Bits16__EQ,Bits16__NE,Bits16__Not,Bits16__And,Bits16__Or,Bits16__Xor,Bits16__ShL,Bits16__ShR,Bits16__RotL,Bits16__RotR);
    import { Bits128__Trunc16: Bits128$MachineNew -> Bits16$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc16(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
}

Bits32: DataType with BitStringType with {
    probeRead:String->%; probeBits?:(%,String)->Bool;
} == add {
    local count(n:Count):Nat64$MachineNew == raw(n)$Count pretend Nat64$MachineNew;
    local width():Count == coerce(32@SingleInteger)$Count;
    BitsMathOps(Bits32$MachineNew,Count,count,width,Bits32__Zero,Bits32__Ones,
      Bits32__EQ,Bits32__NE,Bits32__Not,Bits32__And,Bits32__Or,Bits32__Xor,Bits32__ShL,Bits32__ShR,Bits32__RotL,Bits32__RotR);
    import { Bits128__Trunc32: Bits128$MachineNew -> Bits32$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc32(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
}

Bits64: DataType with BitStringType with {
    probeRead:String->%; probeBits?:(%,String)->Bool;
} == add {
    local count(n:Count):Nat64$MachineNew == raw(n)$Count pretend Nat64$MachineNew;
    local width():Count == coerce(64@SingleInteger)$Count;
    BitsMathOps(Bits64$MachineNew,Count,count,width,Bits64__Zero,Bits64__Ones,
      Bits64__EQ,Bits64__NE,Bits64__Not,Bits64__And,Bits64__Or,Bits64__Xor,Bits64__ShL,Bits64__ShR,Bits64__RotL,Bits64__RotR);
    import { Bits128__Trunc64: Bits128$MachineNew -> Bits64$MachineNew; } from Builtin;
    probeRead(s:String):% == per(Bits128__Trunc64(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
}

Bits128: DataType with BitStringType with {
    probeRead:String->%; probeBits?:(%,String)->Bool;
} == add {
    local count(n:Count):Nat64$MachineNew == raw(n)$Count pretend Nat64$MachineNew;
    local width():Count == coerce(128@SingleInteger)$Count;
    BitsMathOps(Bits128$MachineNew,Count,count,width,Bits128__Zero,Bits128__Ones,
      Bits128__EQ,Bits128__NE,Bits128__Not,Bits128__And,Bits128__Or,Bits128__Xor,Bits128__ShL,Bits128__ShR,Bits128__RotL,Bits128__RotR);
    probeRead(s:String):% == per(pattern(s) pretend Rep);
    probeBits?(x:%,s:String):Bool == x=probeRead(s);
}

Flo:DataType with FloatingPointType with {probeRead:String->%;probeBits?:(%,String)->Bool;} == add {
    FloMathOps(FloW$MachineNew,OMap,OFn1,OFn2,
      DFlo0,DFlo1,FloW__MinVal,DFloMax,DFloEpsilon,DFloMin,FloW__Add,FloW__Sub,FloW__Mul,FloW__Div,FloW__Neg,FloW__Abs,FloW__EQ,FloW__NE,FloW__LT,FloW__LE,FloW__GT,FloW__GE,FloW__Min,FloW__Max,FloW__IsFinite,FloW__IsInf,FloW__IsNaN,FloW__SignBit);
    import {
      Bits128__Trunc64:Bits128$MachineNew->Bits64$MachineNew;
      Bits64__BitcastFlo64:Bits64$MachineNew->Flo64$MachineNew;
      Flo64__BitcastBits64:Flo64$MachineNew->Bits64$MachineNew;
      Bits64__EQ:(Bits64$MachineNew,Bits64$MachineNew)->Bits1$MachineNew;
    } from Builtin;
    probeRead(s:String):% == per(Bits64__BitcastFlo64(Bits128__Trunc64(pattern(s))) pretend Rep);
    probeBits?(x:%,s:String):Bool == Bits64__EQ(Flo64__BitcastBits64(rep x pretend Flo64$MachineNew),Bits128__Trunc64(pattern(s))) pretend Bool;
}

Flo16:DataType with FloatingPointType with {probeRead:String->%;probeBits?:(%,String)->Bool;} == add {
    FloMathOps(Flo16$MachineNew,OMap,OFn1,OFn2,
      Flo16__Zero,Flo16__One,Flo16__MinVal,Flo16__MaxVal,Flo16__Eps,Flo16__MinNorm,Flo16__Add,Flo16__Sub,Flo16__Mul,Flo16__Div,Flo16__Neg,Flo16__Abs,Flo16__EQ,Flo16__NE,Flo16__LT,Flo16__LE,Flo16__GT,Flo16__GE,Flo16__Min,Flo16__Max,Flo16__IsFinite,Flo16__IsInf,Flo16__IsNaN,Flo16__SignBit);
    import {
      Bits128__Trunc16:Bits128$MachineNew->Bits16$MachineNew;
      Bits16__BitcastFlo16:Bits16$MachineNew->Flo16$MachineNew;
      Flo16__BitcastBits16:Flo16$MachineNew->Bits16$MachineNew;
      Bits16__EQ:(Bits16$MachineNew,Bits16$MachineNew)->Bits1$MachineNew;
    } from Builtin;
    probeRead(s:String):% == per(Bits16__BitcastFlo16(Bits128__Trunc16(pattern(s))) pretend Rep);
    probeBits?(x:%,s:String):Bool == Bits16__EQ(Flo16__BitcastBits16(rep x pretend Flo16$MachineNew),Bits128__Trunc16(pattern(s))) pretend Bool;
}

Flo32:DataType with FloatingPointType with {probeRead:String->%;probeBits?:(%,String)->Bool;} == add {
    FloMathOps(Flo32$MachineNew,OMap,OFn1,OFn2,
      SFlo0,SFlo1,Flo32__MinVal,SFloMax,SFloEpsilon,SFloMin,Flo32__Add,Flo32__Sub,Flo32__Mul,Flo32__Div,Flo32__Neg,Flo32__Abs,Flo32__EQ,Flo32__NE,Flo32__LT,Flo32__LE,Flo32__GT,Flo32__GE,Flo32__Min,Flo32__Max,Flo32__IsFinite,Flo32__IsInf,Flo32__IsNaN,Flo32__SignBit);
    import {
      Bits128__Trunc32:Bits128$MachineNew->Bits32$MachineNew;
      Bits32__BitcastFlo32:Bits32$MachineNew->Flo32$MachineNew;
      Flo32__BitcastBits32:Flo32$MachineNew->Bits32$MachineNew;
      Bits32__EQ:(Bits32$MachineNew,Bits32$MachineNew)->Bits1$MachineNew;
    } from Builtin;
    probeRead(s:String):% == per(Bits32__BitcastFlo32(Bits128__Trunc32(pattern(s))) pretend Rep);
    probeBits?(x:%,s:String):Bool == Bits32__EQ(Flo32__BitcastBits32(rep x pretend Flo32$MachineNew),Bits128__Trunc32(pattern(s))) pretend Bool;
}

Flo64:DataType with FloatingPointType with {probeRead:String->%;probeBits?:(%,String)->Bool;} == add {
    FloMathOps(Flo64$MachineNew,OMap,OFn1,OFn2,
      DFlo0,DFlo1,Flo64__MinVal,DFloMax,DFloEpsilon,DFloMin,Flo64__Add,Flo64__Sub,Flo64__Mul,Flo64__Div,Flo64__Neg,Flo64__Abs,Flo64__EQ,Flo64__NE,Flo64__LT,Flo64__LE,Flo64__GT,Flo64__GE,Flo64__Min,Flo64__Max,Flo64__IsFinite,Flo64__IsInf,Flo64__IsNaN,Flo64__SignBit);
    import {
      Bits128__Trunc64:Bits128$MachineNew->Bits64$MachineNew;
      Bits64__BitcastFlo64:Bits64$MachineNew->Flo64$MachineNew;
      Flo64__BitcastBits64:Flo64$MachineNew->Bits64$MachineNew;
      Bits64__EQ:(Bits64$MachineNew,Bits64$MachineNew)->Bits1$MachineNew;
    } from Builtin;
    probeRead(s:String):% == per(Bits64__BitcastFlo64(Bits128__Trunc64(pattern(s))) pretend Rep);
    probeBits?(x:%,s:String):Bool == Bits64__EQ(Flo64__BitcastBits64(rep x pretend Flo64$MachineNew),Bits128__Trunc64(pattern(s))) pretend Bool;
}

Flo128:DataType with FloatingPointType with {probeRead:String->%;probeBits?:(%,String)->Bool;} == add {
    FloMathOps(Flo128$MachineNew,OMap,OFn1,OFn2,
      Flo128__Zero,Flo128__One,Flo128__MinVal,Flo128__MaxVal,Flo128__Eps,Flo128__MinNorm,Flo128__Add,Flo128__Sub,Flo128__Mul,Flo128__Div,Flo128__Neg,Flo128__Abs,Flo128__EQ,Flo128__NE,Flo128__LT,Flo128__LE,Flo128__GT,Flo128__GE,Flo128__Min,Flo128__Max,Flo128__IsFinite,Flo128__IsInf,Flo128__IsNaN,Flo128__SignBit);
    import {
      Bits128__BitcastFlo128:Bits128$MachineNew->Flo128$MachineNew;
      Flo128__BitcastBits128:Flo128$MachineNew->Bits128$MachineNew;
      Bits128__EQ:(Bits128$MachineNew,Bits128$MachineNew)->Bits1$MachineNew;
    } from Builtin;
    probeRead(s:String):% == per(Bits128__BitcastFlo128(pattern(s)) pretend Rep);
    probeBits?(x:%,s:String):Bool == Bits128__EQ(Flo128__BitcastBits128(rep x pretend Flo128$MachineNew),pattern(s)) pretend Bool;
}
