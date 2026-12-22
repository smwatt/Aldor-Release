/* Build 36.2: stream unsigned double-word divisions to an independent oracle. */
#include <limits.h>
#include <stdio.h>
#ifdef TEST_PORTABLE_DWORD
extern void xxDivideDouble(unsigned long *, unsigned long *, unsigned long *,
                           unsigned long, unsigned long, unsigned long);
#define divide(h,l,d,qh,ql,r) xxDivideDouble(qh,ql,r,h,l,d)
#else
#include "foam_c.h"
#define divide fiWordDivideDouble
#endif

int main(void)
{
    unsigned long hi, lo, divisor, qhi, qlo, remainder;
    int fields;
    printf("BITS %u\n", (unsigned)(sizeof(unsigned long)*CHAR_BIT));
    while ((fields = scanf("%lu %lu %lu", &hi, &lo, &divisor)) == 3) {
        if (!divisor) return 2; /* Zero-divisor contract remains unresolved. */
        divide(hi, lo, divisor, &qhi, &qlo, &remainder);
        printf("%lu %lu %lu\n", qhi, qlo, remainder);
    }
    return fields == EOF ? 0 : 3;
}
