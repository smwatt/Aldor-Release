---- algebraic-check.as: Source client for independent finite irreducibility oracles.
#include "aldormath"
#library PolynomialValues "univariate-values.ao"
#library ExtensionValues "algebraic-values.ao"
import from PolynomialValues,ExtensionValues,Natural,Nat,Int,SingleInteger;
import{caseCode:()->SingleInteger;caseDegree:()->SingleInteger;casePrime:()->SingleInteger;}from Foreign C;
checkPolynomial(F:FiniteField,code:Nat,n:Natural):()=={
 P==UnivariatePolynomial F;import from P,F;
 local coefficient(c:Nat):F=={
  value:F:=0;while c>0 repeat{value:=value+1;c:=c-1;}value;
 }
 local definingPolynomial():P=={
  value:P:=monom(1@F,n);k:Natural:=0;c:Nat:=code;q:Nat:=toNat(characteristic$F)$Natural;
  while k<n repeat{
   value:=value+monom(coefficient(c rem q),k);c:=c quo q;k:=k+1;
  }
  value;
 }
 p:P==definingPolynomial();
 Ext==SimpleAlgebraicExtension(F,P,p);
 check!()$Ext;
 print<<"IRREDUCIBLE"<<newline;
}
code:Nat:=coerce(caseCode())$Nat;
n:Natural:=coerce(coerce(caseDegree())$Nat)$Natural;
if casePrime()=2 then checkPolynomial(PrimeField(2@Nat),code,n);
else checkPolynomial(PrimeField(3@Nat),code,n);
