/* Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
 * Test-only p=211 subset of the benchmark's native modular C ABI. The
 * mathematical oracle is independent Python arithmetic, not these helpers. */
#include "foam_c.h"
#include <assert.h>
#include <stdlib.h>
#include <stdio.h>

void sgGcdRootPass(void) { puts("GCD array root PASS"); }
FiWord sgModularPrime(FiWord p) { return p == 211; }
FiWord sgModularOp(FiWord p, FiWord code, FiWord a, FiWord b)
{
        FiWord result = 1;
        assert(p == 211 && a < p);
        switch (code) {
        case 1: assert(b < p); return (a + b) % p;
        case 2: assert(b < p); return (a + p - b) % p;
        case 3: assert(b < p); return (a * b) % p;
        case 5: assert(a != 0); b = p - 2; /* fall through */
        case 4:
                for (; b; b >>= 1, a = a * a % p)
                        if (b & 1) result = result * a % p;
                return result;
        default: abort();
        }
}
