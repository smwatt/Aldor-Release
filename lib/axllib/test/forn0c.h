/* Typed native boundary for the mixed C/Lisp foreign-import regression.
 * Machine Arr/Ptr are C pointers; Machine SInt is C long, not C int.
 * Keep libc's own declarations authoritative rather than redeclaring them
 * with abstract Aldor String/SingleInteger (Word) signatures.
 */
#ifndef ALDOR_TEST_FORN0_C_H
#define ALDOR_TEST_FORN0_C_H
#include "foam_c.h"
#include <stdio.h>
#include <stdlib.h>

/* name is a nonnull NUL-terminated String.data array. The nullable result
 * belongs to the C environment: do not modify/free it or retain it across
 * subsequent getenv calls or environment changes. It is deliberately not
 * returned as an Aldor String.
 */
static inline FiPtr forn0GetEnvBorrowed(FiArr name)
{
        return getenv((const char *) name);
}

/* text must be nonnull and NUL-terminated. Preserve puts' native int result,
 * including negative EOF, by signed promotion to the declared Machine SInt.
 */
static inline FiSInt forn0Puts(FiPtr text)
{
        return (FiSInt) puts((const char *) text);
}
#endif
