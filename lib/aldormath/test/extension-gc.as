---- extension-gc.as: Published extension values survive builder reuse and GC.
#include "aldormath"
#library PolynomialValues "univariate-values.ao"
#library ExtensionValues "algebraic-values.ao"
import from PolynomialValues,ExtensionValues,Integer,Natural,Nat,Index,SingleInteger;
import{extensionCollect:()->();}from Foreign C;
checks:SingleInteger:=0;
verify(ok:Bool):()=={
    free checks;
    if not ok then error "Algebraic extension retention mismatch";
    checks:=checks+1;
}

checkRationalRetention():()=={
    F==QuotientField Integer;P==UnivariatePolynomial F;B==Builder$P;
    import from F,P,B;
    p:P==monom(1@F,2@Natural)+1@P;
    Ext==SimpleAlgebraicExtension(F,P,p);import from Ext;
    c:F:=fraction(123456789012345678901234567890123456789@Integer,17@Integer);
    source:P:=monom(c,1@Natural)+1@P;
    held:Ext:=coerce source;
    builder:B:=new(lift held)$B;
    for i in 1..5 repeat{
        setCoeff!(builder,1@Natural,c+c);
        changed:P:=build! builder;
        extensionCollect();
        verify(lift held=source);
        verify(coeff(changed,1@Natural)=c+c);
        verify(coeff(source,1@Natural)=c);
        verify(held*inverse(held)=1@Ext);
        verify(p=monom(1@F,2@Natural)+1@P);
        verify(build! builder=0@P);
    }
}
checkFiniteRetention():()=={
    F==PrimeField(2@Nat);P==SparseUnivariatePolynomial(F,Natural);
    import from F,P;
    p:P==monom(1@F,3@Natural)+monom(1@F,1@Natural)+1@P;
    Ext==SimpleAlgebraicExtension(F,P,p);
    A==Array Ext;import from A,Ext;
    held:A:=new(8@Nat)$A;
    i:Nat:=0;
    for v in (generator()$Ext) repeat{set!(held,coerce(i)$Index,v);i:=i+1;}
    verify(i=8);
    for step in 1..5 repeat{
        extensionCollect();
        i:=0;
        while i<8 repeat{
            v:Ext:=elt(held,coerce(i)$Index);
            verify(zero?(lift v) or degree(lift v)<3@Natural);
            if not zero? v then verify(v*inverse(v)=1@Ext);
            i:=i+1;
        }
    }
}
checkRationalRetention();checkFiniteRetention();
print<<"Algebraic GC PASS="<<checks<<" FAIL=0 SKIP=0"<<newline;
