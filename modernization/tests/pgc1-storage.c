/* Test-only allocation classification observation. No allocator is replaced. */
#include "foam_c.h"
extern unsigned stoCode(void *);
FiWord pgc1Kind(FiWord p) { return (FiWord)stoCode((void *)(uintptr_t)p); }
