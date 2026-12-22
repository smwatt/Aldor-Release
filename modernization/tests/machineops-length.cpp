/* Exercise the actual compiler/runtime length entry points and zero conventions. */
#include "axlgen.h"
#include "bigint.h"
#include "foam_c.h"
#include <stdint.h>
#include <limits.h>
#include <stdio.h>
int main() {
    unsigned long checks=0;
    const unsigned long values[]={0,1,2,3,ULONG_MAX,ULONG_MAX-1,ULONG_MAX/2,ULONG_MAX/2+1};
    for(unsigned long v:values) {
        unsigned length=0;for(unsigned long x=v;x;x>>=1)++length;
        ++checks;if(uintLength(v)!=(Length)(length?length:1))return 1;
    }
    const long signed_values[]={0,1,-1,2,-2,LONG_MIN,LONG_MAX};
    for(long v:signed_values) {
        unsigned long magnitude=(unsigned long)v;if(v<0)magnitude=0UL-magnitude;
        unsigned length=0;for(unsigned long x=magnitude;x;x>>=1)++length;
        ++checks;if(fiSIntLength(v)!=(FiSInt)length)return 2;
        ++checks;if(intLength(v)!=(Length)(length?length:1))return 3;
    }
    printf("PASS %lu\n",checks);return 0;
}
