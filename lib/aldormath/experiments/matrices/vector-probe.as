---- vector-probe.as: Ordinary components, absolute bounds and inherited algebra.
#include "aldormath"
#library VectorValues "vector-values.ao"
#library VectorClients "vbclient.ao"
import from VectorValues, VectorClients, ClosedRange, Int, Integer, Natural, SingleInteger, String;
checks:SingleInteger:=0;
verify(ok:Bool):()=={free checks;if not ok then {print << "Vector check " << checks << newline;error "Vector verification failed";}checks:=checks+1;}
r:ClosedRange==(-1@Int)..(1@Int);
Z==Vector(r,Integer);import from Z;
a:Z:=vector((i:Int):Integer +-> coerce(i)$Integer)$Z;
b:Z:=vector((i:Int):Integer +-> 3)$Z;
verify(Z has LinearAggregateType(Integer));verify(Z has AbelianGroup);
verify(length(a)$Z=3@Natural);
verify(elt(a,-1)$Z = -1);verify(elt(a,1)$Z=1);
verify(a+(-a)=0$Z);verify(a+b-b=a);
verify(elt((2@Integer)*a,-1)$Z = -2);
verify(elt(a*(3@Integer),1)$Z=3);
verify((a+b+a)=b+(2@Integer)*a);
B==Builder$Z;import from B;
u:B:=new(7@Integer)$B;alias:B:=u;
x:Z:=build! u;
verify(elt(x,-1)$Z=7);
set!(alias,-1,11@Integer);set!(alias,0,12@Integer);set!(alias,1,13@Integer);
y:Z:=build! alias;
verify(elt(x,-1)$Z=7);verify(elt(y,1)$Z=13);
v:B:=fromValue(x)$B;set!(v,0,19@Integer);z:Z:=build! v;
verify(elt(x,0)$Z=7);verify(elt(z,0)$Z=19);
G==VectorBuilderClient(Integer,Z,B);
replaced:Z:=replaceEntry(x,0,29@Integer)$G;
verify(elt(replaced,0)$Z=29);verify(elt(x,0)$Z=7);
clear! v;set!(v,1,23@Integer);set!(v,-1,21@Integer);set!(v,0,22@Integer);
verify(elt(build! v,0)$Z=22);
N==Vector(r,Natural);import from N,Partial N;
n:N:=vector((i:Int):Natural +-> coerce(coerce(i+2)$Integer)$Natural)$N;
m:N:=vector((i:Int):Natural +-> 2)$N;
verify(N has CancellationAbelianMonoid);verify(N has Lattice);
verify(not (N has AbelianGroup));
verify(not defined?((n-m)@Partial(N)));
pn:Partial N := (n+n-n)@Partial(N);
verify(defined? pn);verify(retract(pn)=n);
verify(elt(inf(n,m)$N,-1)$N=1@Natural);
verify(elt(sup(n,m)$N,1)$N=3@Natural);
S==Vector(r,String);import from S;
s:S:=vector((i:Int):String +-> {i=0=>"middle";"edge";})$S;
verify(elt(s,0)$S="middle");
SB==Builder$S;import from SB;
sb:SB:=fromValue(s)$SB;set!(sb,0,"changed");ss:S:=build! sb;
verify(elt(s,0)$S="middle");verify(elt(ss,0)$S="changed");
count:SingleInteger:=0;
for text in generator(s)$S repeat count:=count+1;
verify(count=3);
e:ClosedRange==(9@Int)..(8@Int);
E==Vector(e,Integer);import from E;
ev:E:=vector((i:Int):Integer +-> error "empty Vector callback")$E;
verify(length(ev)$E=0);verify(ev=0$E);
EB==Builder$E;import from EB;
eb:EB:=new()$EB;
verify(build! eb=ev);verify(build! eb=ev);
print << "Vector PASS=" << checks << " FAIL=0 SKIP=0" << newline;
