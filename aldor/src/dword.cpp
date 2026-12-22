/******************************************************************************
 *
 * :: Double Word operations.
 *
 *****************************************************************************/

#include "axlgen.h"
#include "dword.h"
#include "machineops.h"
#ifdef BIGINT_TEST_BASE
# define BASE_BITS 6
# define BASE_MINUS_1 ((ULong(1)<<BASE_BITS)-1)
# define MODB(x) ((x)&BASE_MINUS_1)
#else
# define BASE_BITS (CHAR_BIT*sizeof(ULong))
# define BASE_MINUS_1 ULONG_MAX
# define MODB(x) (x)
#endif

void
xxTestGtDouble(int *pb, ULong AH, ULong AL, ULong BH, ULong BL)
{
        *pb = AH > BH || (AH == BH && AL > BL);
}

#ifndef OPT_NoDoubleOps

void
xxTimesDouble(ULong *pH,ULong *pL,ULong a,ULong b)
{
        uint64_t high,low=machine_mul64(a,b,&high);
        unsigned bits=BASE_BITS;
        if(bits<64) high=(low>>bits)&BASE_MINUS_1;
        *pH=(ULong)high;
        *pL=(ULong)MODB(low);
}
#endif

void
xxPlusStep(ULong *pko, ULong *pr, ULong a, ULong b, ULong ki)
{
        ULong  ko, r;

        r  = MODB(a + b);
        ko = r < a;
        r  = MODB(r + ki);
        ko+= r < ki;

        *pko = ko;
        *pr  = r;
}

void
xxTimesStep(ULong *pko, ULong *pr, ULong a, ULong b, ULong c, ULong ki)
{
        ULong   h, l, k, r;

        xxTimesDouble(&h, &l, a, b);

        r    = MODB(l + c);
        k    = r < l;
        r    = MODB(r + ki);
        k   += r < ki;
        *pr  = r;
        r    = MODB(h + k);
        *pko = r;
}

#ifndef OPT_NoDoubleOps

void
xxDivideDouble(ULong *pqh,ULong *pql,ULong *pr,ULong nh,ULong nl,ULong d)
{
        unsigned bits=BASE_BITS;
        uint64_t q,r;
        if (d == 1) {
                *pqh = nh;
                *pql = nl;
                *pr = 0;
                return;
        }
        if(bits<64) {
                uint64_t n=((uint64_t)nh<<bits)|nl;
                q = n / d;
                r = n % d;
                *pqh = (ULong) (q >> bits);
                *pql = (ULong) (q & BASE_MINUS_1);
        } else {
                *pqh=nh/d;
                *pql=(ULong)machine_divstep64(nh%d,nl,d,&r);
        }
        *pr=(ULong)r;
}
ULong
xxModDouble(ULong nh,ULong nl,ULong d)
{
        unsigned bits=BASE_BITS;
        uint64_t r;
        if(d==1) return 0;
        if(bits<64) return (ULong)((((uint64_t)nh<<bits)|nl)%d);
        machine_divstep64(nh%d,nl,d,&r);
        return (ULong)r;
}
#endif
