#pile
-- Ordinary Builtin imports for all fixed-width integer/Flo128 conversions.
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro I16 == Int16$Machine
macro N16 == Nat16$Machine
macro I32 == Int32$Machine
macro N32 == Nat32$Machine
macro I64 == Int64$Machine
macro N64 == Nat64$Machine
macro I128 == Int128$Machine
macro N128 == Nat128$Machine
macro F128 == Flo128$Machine
import {
 Int16ToFlo128: I16 -> F128; Nat16ToFlo128: N16 -> F128;
 Int32ToFlo128: I32 -> F128; Nat32ToFlo128: N32 -> F128;
 Int64ToFlo128: I64 -> F128; Nat64ToFlo128: N64 -> F128;
 Int128ToFlo128: I128 -> F128; Nat128ToFlo128: N128 -> F128;
 Flo128ToInt16: F128 -> I16; Flo128ToNat16: F128 -> N16;
 Flo128ToInt32: F128 -> I32; Flo128ToNat32: F128 -> N32;
 Flo128ToInt64: F128 -> I64; Flo128ToNat64: F128 -> N64;
 Flo128ToInt128: F128 -> I128; Flo128ToNat128: F128 -> N128;
} from Builtin;
toFlo128I16(x:I16):F128 == Int16ToFlo128(x);
toFlo128N16(x:N16):F128 == Nat16ToFlo128(x);
toFlo128I32(x:I32):F128 == Int32ToFlo128(x);
toFlo128N32(x:N32):F128 == Nat32ToFlo128(x);
toFlo128I64(x:I64):F128 == Int64ToFlo128(x);
toFlo128N64(x:N64):F128 == Nat64ToFlo128(x);
toFlo128I128(x:I128):F128 == Int128ToFlo128(x);
toFlo128N128(x:N128):F128 == Nat128ToFlo128(x);
fromFlo128I16(x:F128):I16 == Flo128ToInt16(x);
fromFlo128N16(x:F128):N16 == Flo128ToNat16(x);
fromFlo128I32(x:F128):I32 == Flo128ToInt32(x);
fromFlo128N32(x:F128):N32 == Flo128ToNat32(x);
fromFlo128I64(x:F128):I64 == Flo128ToInt64(x);
fromFlo128N64(x:F128):N64 == Flo128ToNat64(x);
fromFlo128I128(x:F128):I128 == Flo128ToInt128(x);
fromFlo128N128(x:F128):N128 == Flo128ToNat128(x);
