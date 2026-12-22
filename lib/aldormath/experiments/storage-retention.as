---- storage-retention.as: Private transfer/copy with immutable managed components.
#include "aldormath"
#library StorageValues "linear-storage.ao"
import from StorageValues,Integer,Natural,Nat,Index,SingleInteger;
import {linearStorageCollect:()->();} from Foreign;
F==QuotientField Integer;P==UnivariatePolynomial F;
A==Array P;V==Record(values:A);import from F,P,A,V;
publish(a:A):V==[a];readStorage(v:V):A==v.values;
B==LinearStorageBuilder(P,V,2@Nat,publish,readStorage);import from B;
checks:SingleInteger:=0;
verify(ok:Bool):()=={free checks;if not ok then error "Managed storage mismatch";checks:=checks+1;}
large:F:=fraction(123456789012345678901234567890123456789012345678901234567890123456789@Integer,13@Integer);
p:P:=monom(large,2@Natural)+1@P;q:P:=monom(-large,1@Natural)+coerce(coerce(7@Integer)$F)$P;
b:B:=new(p)$B;v:V:=build! b;
set!(b,0,q);set!(b,1,p);w:V:=build! b;
c:B:=fromValue(v)$B;set!(c,1,q);x:V:=build! c;
j:Nat:=0;
while j<5 repeat{
 linearStorageCollect();
 verify(coeff(elt(v.values,0@Index),2@Natural)=large);
 verify(coeff(elt(w.values,0@Index),1@Natural)=-large);
 verify(coeff(elt(v.values,1@Index),2@Natural)=large);
 verify(coeff(elt(x.values,1@Index),1@Natural)=-large);
 verify(coeff(elt(x.values,0@Index),2@Natural)=large);
 j:=j+1;
}
print<<"Managed storage PASS="<<checks<<" FAIL=0 SKIP=0"<<newline;
