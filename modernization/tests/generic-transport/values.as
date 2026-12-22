-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
#library GP "generic.ao"
macro Adapt == Generic$GP;

VBool == Bool$MachineNew;
GBool == Adapt(VBool);
import from GBool;
rBool(x: VBool): VBool == retract(coerce(x)@GBool);

VChar == Char$Machine;
GChar == Adapt(VChar);
import from GChar;
rChar(x: VChar): VChar == retract(coerce(x)@GChar);

VByte == XByte$Machine;
GByte == Adapt(VByte);
import from GByte;
rByte(x: VByte): VByte == retract(coerce(x)@GByte);

VHInt == HInt$Machine;
GHInt == Adapt(VHInt);
import from GHInt;
rHInt(x: VHInt): VHInt == retract(coerce(x)@GHInt);

VSInt == SInt$Machine;
GSInt == Adapt(VSInt);
import from GSInt;
rSInt(x: VSInt): VSInt == retract(coerce(x)@GSInt);

VSFlo == SFlo$Machine;
GSFlo == Adapt(VSFlo);
import from GSFlo;
rSFlo(x: VSFlo): VSFlo == retract(coerce(x)@GSFlo);

VDFlo == DFlo$Machine;
GDFlo == Adapt(VDFlo);
import from GDFlo;
rDFlo(x: VDFlo): VDFlo == retract(coerce(x)@GDFlo);

VBits1 == Bits1$MachineNew;
GBits1 == Adapt(VBits1);
import from GBits1;
rBits1(x: VBits1): VBits1 == retract(coerce(x)@GBits1);

VBits2 == Bits2$MachineNew;
GBits2 == Adapt(VBits2);
import from GBits2;
rBits2(x: VBits2): VBits2 == retract(coerce(x)@GBits2);

VBits4 == Bits4$MachineNew;
GBits4 == Adapt(VBits4);
import from GBits4;
rBits4(x: VBits4): VBits4 == retract(coerce(x)@GBits4);

VBits8 == Bits8$MachineNew;
GBits8 == Adapt(VBits8);
import from GBits8;
rBits8(x: VBits8): VBits8 == retract(coerce(x)@GBits8);

VBits16 == Bits16$MachineNew;
GBits16 == Adapt(VBits16);
import from GBits16;
rBits16(x: VBits16): VBits16 == retract(coerce(x)@GBits16);

VBits32 == Bits32$MachineNew;
GBits32 == Adapt(VBits32);
import from GBits32;
rBits32(x: VBits32): VBits32 == retract(coerce(x)@GBits32);

VBits64 == Bits64$MachineNew;
GBits64 == Adapt(VBits64);
import from GBits64;
rBits64(x: VBits64): VBits64 == retract(coerce(x)@GBits64);

VBits128 == Bits128$MachineNew;
GBits128 == Adapt(VBits128);
import from GBits128;
rBits128(x: VBits128): VBits128 == retract(coerce(x)@GBits128);
