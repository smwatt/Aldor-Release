---- storage-probe.as: Internal storage transfer/copy/reuse controls, not public API.
#include "aldorstd"
#library StorageValues "linear-storage.ao"
import from StorageValues, Integer, Nat, Index, SingleInteger;
A == Array Integer;
V == Record(values: A);
import from A, V;
publish(a: A): V == [a];
readStorage(v: V): A == v.values;
B == LinearStorageBuilder(Integer,V,3@Nat,publish,readStorage);
import from B;
checks: SingleInteger := 0;
verify(ok: Bool): () == { free checks; if not ok then error "Linear storage mismatch"; checks := checks+1; }
b: B := new(7@Integer)$B;
alias: B := b;
v: V := build! b;
verify(length(v.values)=3);
verify(elt(v.values,0@Index)=7);
set!(alias,0,11@Integer);set!(alias,1,12@Integer);set!(alias,2,13@Integer);
w: V := build! alias;
verify(elt(v.values,0@Index)=7);verify(elt(w.values,0@Index)=11);
c: B := fromValue(v)$B;
set!(c,1,19@Integer);
x: V := build! c;
verify(elt(v.values,1@Index)=7);verify(elt(x.values,1@Index)=19);
clear! b;
set!(b,2,23@Integer);set!(b,0,21@Integer);set!(b,1,22@Integer);
y: V := build! b;
verify(elt(y.values,coerce(2@Nat)$Index)=23);
E == LinearStorageBuilder(Integer,V,0@Nat,publish,readStorage);
empty: E := new()$E;
z: V := build!(empty)$E;
verify(length(z.values)=0);
print << "Linear storage PASS=" << checks << " FAIL=0 SKIP=0" << newline;
