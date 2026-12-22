#include "foamlib.as"
#pile
macro B32 == Bits32$Machine
macro BX == Box$Machine
macro BO == Bool$Machine
macro B128 == Bits128$Machine
macro SI == SingleInteger
import from Machine
import from PrimitiveArray B32, SI
import {
  Bits32__Zero: () -> B32; Bits32__Ones: () -> B32;
  Bits32__EQ: (B32, B32) -> BO; Bits128__Ones: () -> B128;
  BoolNot: BO -> BO; SIntEQ: (SInt$Machine, SInt$Machine) -> BO;
  BoxBits128: (B128) -> BX; BoxBits32: (B32) -> BX;
  BoxArr: (BArr) -> BX; UnboxArr: (BX) -> BArr; IsBoxArr: (BX) -> BO;
  Halt: SInt$Machine -> Exit; SInt1: () -> SInt$Machine; SIntPlus: (SInt$Machine, SInt$Machine) -> SInt$Machine;
} from Builtin
eq32(x: B32, y: B32): BO == SIntEQ(Bits32__EQ(x,y) pretend SInt$Machine, SInt1())
check(b: BO): () == if BoolNot(b) pretend Boolean then Halt(SInt1())
a: PrimitiveArray B32 := new((SIntPlus(SInt1(), SInt1())) pretend SingleInteger, Bits32__Zero())
a.1 := Bits32__Ones()
a.2 := Bits32__Ones()
b: BX := BoxArr(a pretend BArr)
c: PrimitiveArray B32 := UnboxArr(b) pretend PrimitiveArray B32
check(IsBoxArr(b))
check(eq32(a.1, c.1))
check(BoolNot(IsBoxArr(BoxBits128(Bits128__Ones()))))
