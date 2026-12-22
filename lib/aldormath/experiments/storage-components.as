---- storage-components.as: Private builder with nonnumeric elements.
#include "aldorstd"
#library StorageValues "linear-storage.ao"
import from StorageValues,String,Nat,Index,SingleInteger;
A==Array String;V==Record(values:A);import from A,V;
publish(a:A):V==[a];readStorage(v:V):A==v.values;
B==LinearStorageBuilder(String,V,2@Nat,publish,readStorage);import from B;
checks:SingleInteger:=0;
verify(ok:Bool):()=={free checks;if not ok then error "String storage mismatch";checks:=checks+1;}
b:B:=new("alpha"@String)$B;v:V:=build! b;
verify(elt(v.values,0@Index)="alpha");
set!(b,0,"beta"@String);set!(b,1,"gamma"@String);w:V:=build! b;
verify(elt(v.values,0@Index)="alpha");verify(elt(w.values,0@Index)="beta");
c:B:=fromValue(v)$B;set!(c,1,"delta"@String);x:V:=build! c;
verify(elt(v.values,1@Index)="alpha");verify(elt(x.values,1@Index)="delta");
set!(b,0,"first"@String);set!(b,0,"second"@String);
verify(elt(b,0)="second");set!(b,1,"last"@String);y:V:=build! b;
verify(elt(y.values,0@Index)="second");
E==LinearStorageBuilder(String,V,0@Nat,publish,readStorage);empty:E:=new()$E;
z:V:=build!(empty)$E;verify(length(z.values)=0);
print<<"String storage PASS="<<checks<<" FAIL=0 SKIP=0"<<newline;
