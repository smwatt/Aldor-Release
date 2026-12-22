/* B41.7: the actual generated C determines the native primitive carriers. */
#include "het-format-shapes.c"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
static unsigned size_calls;
FiBits64 b417HetSize(FiBits64 n) { ++size_calls; assert(n == 8); return n; }
int main(void) {
    fiInitialiseFpu();
    const FiBits64 values[] = {0, 1, UINT64_C(0x8000000000000000), UINT64_MAX};
    for (unsigned i=0; i<sizeof(values)/sizeof(values[0]); ++i) {
        assert(b417HetOne(values[i]) == values[i]);
        size_calls=0;
        assert(b417HetOneEffect(values[i]) == values[i]);
        assert(size_calls == 1);
    }
    assert(b417HetEmpty() == 1);
    puts("13 Het shape/value/evaluation checks passed");
    return 0;
}
