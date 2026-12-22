#pile
-- Ordinary Aldor Builtin imports for agreed cross-format scalar conversions.
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro F16 == Flo16$Machine
macro F32 == Flo32$Machine
macro F64 == Flo64$Machine
macro F128 == Flo128$Machine
import {
 Flo32ToFlo16: F32 -> F16; Flo64ToFlo16: F64 -> F16; Flo128ToFlo16: F128 -> F16;
 Flo128ToFlo32: F128 -> F32; Flo16ToFlo64: F16 -> F64; Flo128ToFlo64: F128 -> F64;
 Flo16ToFlo128: F16 -> F128; Flo32ToFlo128: F32 -> F128; Flo64ToFlo128: F64 -> F128;
} from Builtin;
to16From32(x:F32):F16 == Flo32ToFlo16(x);
to16From64(x:F64):F16 == Flo64ToFlo16(x);
to16From128(x:F128):F16 == Flo128ToFlo16(x);
to32From128(x:F128):F32 == Flo128ToFlo32(x);
to64From16(x:F16):F64 == Flo16ToFlo64(x);
to64From128(x:F128):F64 == Flo128ToFlo64(x);
to128From16(x:F16):F128 == Flo16ToFlo128(x);
to128From32(x:F32):F128 == Flo32ToFlo128(x);
to128From64(x:F64):F128 == Flo64ToFlo128(x);
