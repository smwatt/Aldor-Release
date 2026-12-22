---- algebraic-enumeration.as: Independent coordinates for finite enumerations.
#include "aldormath"
#library PolynomialValues "univariate-values.ao"
#library ExtensionValues "algebraic-values.ao"
import from PolynomialValues,ExtensionValues,Natural,Nat;

enumerateBinary():()=={
    F==PrimeField(2@Nat);P==UnivariatePolynomial F;
    import from F,P;
    p:P==monom(1@F,3@Natural)+monom(1@F,1@Natural)+1@P;
    Ext==SimpleAlgebraicExtension(F,P,p);
    for v in (generator()$Ext) repeat{
        a:P:=lift(v)$Ext;
        print<<"E2 "<<(lift(coeff(a,0@Natural))$F)<<" "
             <<(lift(coeff(a,1@Natural))$F)<<" "
             <<(lift(coeff(a,2@Natural))$F)<<newline;
    }
}
enumerateTernary():()=={
    F==PrimeField(3@Nat);P==SparseUnivariatePolynomial(F,Natural);
    import from F,P;
    p:P==monom(2@F,2@Natural)+coerce(2@F)$P;
    Ext==SimpleAlgebraicExtension(F,P,p);
    for v in (generator()$Ext) repeat{
        a:P:=lift(v)$Ext;
        print<<"E3 "<<(lift(coeff(a,0@Natural))$F)<<" "
             <<(lift(coeff(a,1@Natural))$F)<<newline;
    }
}
enumerateBinary();enumerateTernary();
