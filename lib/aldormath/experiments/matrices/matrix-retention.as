---- matrix-retention.as: Nested immutable coefficients and builder transfer.
#include "aldormath"
#library MatrixTypes "matrix-type.ao"
#library MatrixValues "matrix-values.ao"
import from MatrixTypes,MatrixValues,Int,Integer,ClosedRange,SingleInteger,Natural;
import { as1Collect: () -> (); } from Foreign C;
Q==QuotientField Integer;
P==UnivariatePolynomial Q;
rb:ClosedRange==(-1@Int)..(0@Int);
cb:ClosedRange==(3@Int)..(4@Int);
M==Matrix(rb,cb,P);
B==Builder$M;
import from Q,P,M,B;
large:Q:=fraction(1234567890123456789012345678901234567890@Integer,17@Integer);
p:P:=monom(large,2)+monom(1@Q,0);
fill(i:Int,j:Int):P == { as1Collect(); p; }
v:M:=matrix(fill)$M;
b:B:=new(v)$B;
accumulator:B:=new()$B;
checks:SingleInteger:=0;
verify(ok:Bool):()=={free checks;if not ok then error "Matrix managed value changed";checks:=checks+1;}
filled:B:=new(p)$B;
as1Collect();
publishedFill:M:=build! filled;
as1Collect();
for i in rb repeat for j in cb repeat
    verify(elt(publishedFill,i,j)$M=p);
verify(build! filled=0$M);
for k:SingleInteger in (1@SingleInteger)..(5@SingleInteger) repeat {
    c:P:=coerce(coerce(coerce(coerce(k)$Int)$Integer)$Q)$P;
    set!(b,-1,3,c);
    w:M:=build! b;
    as1Collect();
    verify(elt(v,-1,3)$M=p);
    verify(elt(v,0,4)$M=p);
    verify(elt(w,-1,3)$M=c);
    verify(elt(w,0,4)$M = (if k=1 then p else 0$P));
    verify(build! b = 0$M);
    addMultiple!(accumulator,c+1$P+1$P,v);
    sub!(accumulator,v);
    as1Collect();
    accumulated:M:=build! accumulator;
    as1Collect();
    for i in rb repeat for j in cb repeat
        verify(elt(accumulated,i,j)$M=(c+1$P)*p);
    verify(build! accumulator=0$M);
    verify(elt(v,-1,3)$M=p);
}
print << "Matrix managed PASS=" << checks << " FAIL=0 SKIP=0" << newline;
