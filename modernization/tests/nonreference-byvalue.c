/* Portable C99 fallback: call and return two limbs without the Aldor allocator.
 * No compiler-specific 128-bit scalar or runtime library is linked here. */
#include "foam_c.h"

typedef char Bits128IsTwoLimbs[sizeof(FiBits128) == 16 ? 1 : -1];

FiBits128 byvalue(FiBits128 a, FiBits128 b)
{
        return fiBitsOperation(128, 2, 128, a, b);
}

int main(void)
{
        FiBits128 a = {UINT64_C(0x0123456789abcdef), UINT64_C(0xfedcba9876543210)};
        FiBits128 b = {UINT64_C(0x1111111111111111), UINT64_C(0x8888888888888888)};
        FiBits128 v = byvalue(a, b);
        return v.lo == (a.lo ^ b.lo) && v.hi == (a.hi ^ b.hi) ? 0 : 1;
}
