/* Copyright (C) 2026 Stephen M. Watt.
 * See legal/LICENSE in the Aldor distribution for licensing terms.
 * Shared-buffer policy witness. It intentionally fails against D094Q's
 * grow-only allocator; D095 must supply the caller preparation operation.
 */
#include <stdio.h>
#include "foam_c.h"

static unsigned passed, failed;
static void check(const char *name, int ok)
{
        printf("%s: %s\n", name, ok ? "PASS" : "FAIL");
        if (ok) ++passed; else ++failed;
}
static void prepare(unsigned long words)
{
#ifdef FI_GENERIC_CALLER_SPILL
        fiMustTailPrepareExtraBuffer(words);
#else
        fiMustTailEnsureExceptionalBuffer(words);
#endif
}
int main(void)
{
        unsigned i;
#ifdef FI_GENERIC_CALLER_SPILL
        check("caller-managed-spill-api", 1);
#else
        check("caller-managed-spill-api", 0);
#endif
        prepare(200);
        check("minimum-geometric-growth", fiThreadState.exceptionalCapacity == 256);
        for (i = 0; i < 31; ++i) prepare(101);
        check("H-minus-one-keeps-capacity", fiThreadState.exceptionalCapacity == 256);
        prepare(101);
        check("H-halves-capacity", fiThreadState.exceptionalCapacity == 128);
        for (i = 0; i < 96; ++i) prepare(101);
        check("minimum-capacity-floor", fiThreadState.exceptionalCapacity == 128);
        printf("Spill policy: %u PASS / %u FAIL / 0 SKIP\n", passed, failed);
        return failed != 0;
}
