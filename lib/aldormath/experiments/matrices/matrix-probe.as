#include "aldormath"
#library MatrixTypes "matrix-type.ao"
#library MatrixValues "matrix-values.ao"
import from MatrixTypes,MatrixValues,Int,Integer,ClosedRange,SingleInteger;
rows:ClosedRange == (-1@Int)..(0@Int);
columns:ClosedRange == (3@Int)..(5@Int);
M == Matrix(rows,columns,Integer);
N == Matrix(columns,rows,Integer);
S == Matrix(rows,rows,Integer);
import from M,N,S;
checks:SingleInteger := 0;
verify(ok:Bool):() == { free checks; if not ok then { print << "Matrix verification index " << checks << newline; error "Matrix verification failed"; } checks:=checks+1; }
a:M := matrix((i:Int,j:Int):Integer +-> coerce(i*10+j)$Integer)$M;
verify(elt(a,-1,3)$M = -7);
verify(elt(a,0,5)$M = 5);
c:S := matrix((i:Int,j:Int):Integer +-> coerce((i+2)*(j+2))$Integer)$S;
verify(a + (-a) = 0$M);
verify((2@Integer)*a = a+a);
B==Builder$M;import from B;
u:B:=new()$B;alias:B:=u;
verify(elt(u,-1,3)$B=0);
set!(u,-1,3,17@Integer);
x:M:=build! u;
verify(elt(x,-1,3)$M=17);
verify(elt(u,-1,3)$B=0);
set!(alias,-1,3,19@Integer);
y:M:=build! alias;
verify(elt(x,-1,3)$M=17);
verify(elt(y,-1,3)$M=19);
v:B:=new(x)$B;
addElt!(v,-1,3,5@Integer);
z:M:=build! v;
verify(elt(z,-1,3)$M=22);
verify(elt(x,-1,3)$M=17);
add!(v,a);sub!(v,a);addMultiple!(v,3@Integer,x);
verify(build!(v)$B = (3@Integer)*x);
clear! v;verify(build!(v)$B=0$M);
filling:Integer:=123456789012345678901234567890@Integer;
filled:B:=new(filling)$B;filledAlias:B:=filled;
for i in rows repeat for j in columns repeat
    verify(elt(filled,i,j)$B=filling);
set!(filled,-1,3,41@Integer);
publishedFill:M:=build! filledAlias;
verify(elt(publishedFill,-1,3)$M=41);
verify(elt(publishedFill,0,5)$M=filling);
verify(elt(filled,-1,3)$B=0);
set!(filledAlias,-1,3,43@Integer);
reusedFill:M:=build! filled;
verify(elt(publishedFill,-1,3)$M=41);
verify(elt(reusedFill,-1,3)$M=43);
verify(elt(reusedFill,0,5)$M=0);
zeroFilled:B:=new(0@Integer)$B;
verify(build!(zeroFilled)$B=0$M);
verify(S has Ring);
if S has Ring then {
    import from S;
    verify((1$S)*c=c);verify(c*(1$S)=c);
    verify(elt(c*c,-1,-1)$S=5);
    verify(elt(c*c,0,0)$S=20);
}
emptyBounds:ClosedRange == (8@Int)..(7@Int);
E==Matrix(emptyBounds,columns,Integer);import from E;
e:E:=matrix((i:Int,j:Int):Integer +-> error "empty callback called")$E;
verify(e=0$E);
print << "Matrix PASS=" << checks << " FAIL=0 SKIP=0" << newline;
