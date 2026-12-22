#include "foam_c.h"
extern FiSFlo ftnSample_(FiWord);
extern FiSFlo ftnComplex_(FiWord);
extern FiDFlo ftnDouble_(FiWord);
struct SinglePair { FiSFlo real, imag; };
struct DoublePair { FiDFlo real, imag; };
FiWord ftnProbe(void) {
        FiSInt n=21;
        struct SinglePair s={1.5f,2.5f};
        struct DoublePair d={2.0,3.0};
        if (ftnSample_((FiWord)&n)!=42.0f) return 90;
        if (ftnComplex_((FiWord)&s)!=4.0f) return 91;
        if (ftnDouble_((FiWord)&d)!=5.0) return 92;
        if (n!=21 || s.real!=1.5f || s.imag!=2.5f || d.real!=2.0 || d.imag!=3.0) return 93;
        return 42;
}
