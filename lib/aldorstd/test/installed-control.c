#include <stdint.h>
#include <stdlib.h>
#include "foam_c.h"
FiWord as1Mode(void) {
    const char *s=getenv("AS1_MODE");
    return (FiWord)(uintptr_t)(s?strtoull(s,0,10):0);
}
FiWord as1Seed(void) {
    const char *s=getenv("AS1_SEED");
    return (FiWord)(uintptr_t)(s?strtoull(s,0,10):17);
}
void as1Collect(void) { fiStoForceGC(); }
