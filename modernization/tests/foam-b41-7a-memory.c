/* B41.7a: byte fill semantics, segment boundaries and unaligned destinations. */
#include "util.h"
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    static const ULong lengths[] = {0,1,2,7,8,15,16,63,64,31999,32000,32001,64001,96001};
    static const int values[] = {0,1,127,128,255,-1,-128,0x1234,INT_MIN,INT_MAX};
    const size_t capacity = 96001 + 64;
    unsigned char *storage = (unsigned char *)malloc(capacity);
    unsigned checks = 0;
    if (!storage) return 2;
    for (unsigned offset=0; offset<8; ++offset)
        for (unsigned n=0; n<sizeof(lengths)/sizeof(lengths[0]); ++n)
            for (unsigned v=0; v<sizeof(values)/sizeof(values[0]); ++v) {
                size_t start=16+offset, end=start+lengths[n];
                for (size_t i=0; i<capacity; ++i) storage[i]=0xa7;
                if (memlset(storage+start,values[v],lengths[n]) != storage+start) return 3;
                for (size_t i=0; i<capacity; ++i) {
                    unsigned char expected=i>=start && i<end ? (unsigned char)values[v] : 0xa7;
                    if (storage[i]!=expected) {
                        fprintf(stderr,"fill offset=%u length=%lu value=%d byte=%zu\n",
                                offset,(unsigned long)lengths[n],values[v],i);
                        return 4;
                    }
                }
                ++checks;
            }
    free(storage);
    printf("%u byte-fill cases passed\n",checks);
    return 0;
}
