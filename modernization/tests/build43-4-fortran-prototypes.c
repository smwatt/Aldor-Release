#include "foam_c.h"
#include <string.h>
#include <stdlib.h>
extern FiSInt abiExportInt_(void);
#ifdef ABI_RETURN_STRUCT
extern FiComplexSF abiExportSC_(void);
extern FiComplexDF abiExportDC_(void);
#else
extern void abiExportSC_(FiComplexSF *);
extern void abiExportDC_(FiComplexDF *);
#endif
static void verify_exports(void) {
    FiComplexSF s;
    FiComplexDF d;
#ifdef ABI_RETURN_STRUCT
    s=abiExportSC_(); d=abiExportDC_();
#else
    abiExportSC_(&s); abiExportDC_(&d);
#endif
    if(abiExportInt_()!=42 || s.real!=1.5f || s.imag!=2.5f || d.real!=2.0 || d.imag!=3.0) abort();
}
FiSInt abiNull_(void) { if(atexit(verify_exports))abort(); return 42; }
FiSInt abiInt_(FiWord p) { return 2 * *(FiSInt *)p; }
FiSFlo abiSingle_(FiWord p) { return 2 * *(FiSFlo *)p; }
FiDFlo abiDouble_(FiWord p) { return 2 * *(FiDFlo *)p; }
FiSInt abiText_(FiWord c, FiWord s, FiSInt nc, FiSInt ns) {
    return nc == 1 && ns == 3 && *(char *)c == 'Q' &&
           memcmp((char *)s, "abc", 3) == 0 ? 42 : -1;
}
void abiChar_(char *result, FiSInt length) {
    if(length!=1)abort();
    *result='Z';
}
FiSInt abiCallback_(FiSInt (*f)(FiWord), FiWord p) { return f(p); }
#ifdef ABI_RETURN_STRUCT
FiComplexSF abiSC_(FiWord p) {
    FiComplexSF r = *(FiComplexSF *)p; r.real += 1; r.imag += 1; return r;
}
FiComplexDF abiDC_(FiWord p) {
    FiComplexDF r = *(FiComplexDF *)p; r.real += 1; r.imag += 1; return r;
}
#else
void abiSC_(FiComplexSF *r, FiWord p) {
    *r = *(FiComplexSF *)p; r->real += 1; r->imag += 1;
}
void abiDC_(FiComplexDF *r, FiWord p) {
    *r = *(FiComplexDF *)p; r->real += 1; r->imag += 1;
}
#endif
