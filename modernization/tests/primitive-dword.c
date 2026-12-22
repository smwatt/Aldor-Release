/* Build 36.2: test the current portable dword.cpp, independently of installed
 * runtime/compopt target selection. No reduced-division precondition. */
#include <limits.h>
#include <stdio.h>

extern void xxDivideDouble(unsigned long *, unsigned long *, unsigned long *,
                           unsigned long, unsigned long, unsigned long);

int main(void)
{
    const unsigned long cases[][3] = {
        {0,13,5}, {1,0,1}, {1,0,2}, {1,1,2}, {3,7,2}, {1,0,3},
        {ULONG_MAX,ULONG_MAX,2}, {ULONG_MAX,ULONG_MAX,ULONG_MAX},
        {0,ULONG_MAX,2}, {0,ULONG_MAX,ULONG_MAX}
    };
    unsigned i;
    for (i = 0; i < sizeof(cases)/sizeof(cases[0]); ++i) {
        unsigned long h, l, r;
        xxDivideDouble(&h, &l, &r, cases[i][0], cases[i][1], cases[i][2]);
        printf("W %u %lu %lu %lu %lu %lu %lu\n",
               (unsigned)(sizeof(unsigned long)*CHAR_BIT),
               cases[i][0], cases[i][1], cases[i][2], h, l, r);
    }
    return 0;
}
