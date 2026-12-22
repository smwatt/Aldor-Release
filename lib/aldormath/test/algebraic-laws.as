---- algebraic-laws.as: Rational/finite extensions, sparse input and nonmonic p.
#include "aldormath"
#library PolynomialValues "univariate-values.ao"
#library ExtensionValues "algebraic-values.ao"
import from PolynomialValues,ExtensionValues,Natural,Nat,Int,Integer,SingleInteger;
checks:SingleInteger:=0;
verify(ok:Bool):()=={free checks;if not ok then error "Simple extension mismatch";checks:=checks+1;}
checkRational():()=={
 F==QuotientField Integer;P==UnivariatePolynomial F;
 import from F,P;
 p:P==monom(1@F,2@Natural)+1@P;
 Ext==SimpleAlgebraicExtension(F,P,p);import from Ext;
 a:Ext:=root;verify(a*a+1=0);verify(inverse a=-a);verify(lift(a*a)=-1@P);
 verify(not (Ext has FiniteField));
 b:Ext:=coerce(monom(1@F,7@Natural)$P);verify(b=-a);
 verify((a+1)*(a-1)=-coerce((1+1)@F)$Ext);
}
checkFinite():()=={
 F==PrimeField(2@Nat);P==UnivariatePolynomial F;
 import from F,P;
 p:P==monom(1@F,3@Natural)+monom(1@F,1@Natural)+1@P;
 Ext==SimpleAlgebraicExtension(F,P,p);import from Ext;
 verify(Ext has FiniteField);verify(cardinality$Ext=8);verify(characteristic$Ext=2);
 check!()$Ext;a:Ext:=root;verify(a*a*a=a+1);
 n:Natural:=0;
 for v in (generator()$Ext) repeat {
  verify(zero?(lift v) or degree(lift v)<3@Natural);
  if not zero? v then verify(v*inverse(v)=1);
  n:=n+1;
 }
 verify(n=8);
}
checkSparseFinite():()=={
 F==PrimeField(3@Nat);P==SparseUnivariatePolynomial(F,Natural);
 import from F,P;
 p:P==monom(2@F,2@Natural)+coerce(2@F)$P;
 Ext==SimpleAlgebraicExtension(F,P,p);import from Ext;
 verify(not (P has EuclideanDomain));verify(cardinality$Ext=9);
 check!()$Ext;verify(root*root=coerce(2@F)$Ext);
 n:Natural:=0;
 for v in (generator()$Ext) repeat {
  verify(zero?(lift v) or degree(lift v)<2@Natural);
  if not zero? v then verify(v*inverse(v)=1);
  n:=n+1;
 }
 verify(n=9);
}
checkLinear():()=={
 F==PrimeField(2@Nat);P==UnivariatePolynomial F;
 import from F,P;
 p:P==monom(1@F,1@Natural)+1@P;
 Ext==SimpleAlgebraicExtension(F,P,p);import from Ext;
 check!()$Ext;verify(root=1);verify(cardinality$Ext=2);
}
checkRational();checkFinite();checkSparseFinite();checkLinear();

print<<"Simple extension PASS="<<checks<<" FAIL=0 SKIP=0"<<newline;
