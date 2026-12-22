-- Minimal source-only primitive lowering evidence; no library wrappers.
#include "axllib"
R ==> Bits64$MachineNew;
N ==> Nat64$MachineNew;
raw(x:R):R == x; box(x:R):R == x;
raw(x:N):N == x; box(x:N):N == x;
import {
 Bits64__ShL:(R,N)->R;
 Bits64__ShR:(R,N)->R;
 Chain64__MulSub:(R,R,R,R)->(R,R);
} from Builtin;
export {
 primitiveLeft:(R,N)->* R;
 primitiveRight:(R,N)->* R;
 primitiveSub:(R,R,R,R)->* R;
} to Foreign C;
primitiveLeft(a:R,k:N):* R == Bits64__ShL(a,k);
primitiveRight(a:R,k:N):* R == Bits64__ShR(a,k);
primitiveSub(c:R,a:R,b:R,d:R):* R == {
 (lo,hi):=Chain64__MulSub(c,a,b,d); lo;
}
