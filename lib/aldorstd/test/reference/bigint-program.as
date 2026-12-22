-- Ordinary Aldor main, linked by aldor -Fx against independently compiled AOs.
#include "axllib"
#include "storage.as"
#library BigLib "new-integer.ao"
#library Producer "bigint-producer.ao"
import from BigLib,Producer;
import from CommandLine,Array(String),String,SingleInteger,Nat,NewInteger,NewNatural;
inline from Nat,NewInteger,NewNatural;
args:=arguments$CommandLine;
x:NewInteger:=scan(args.1)$NewInteger;n:Nat:=scan(args.2)$Nat;
if signed(1@Nat)$BigProducer~=1180591620717411303427@NewInteger then error "producer boundary";
constant:NewNatural:=16r123456789ABCDEF0123456789ABCDEF;
if format(constant,16)$NewNatural~="16r123456789ABCDEF0123456789ABCDEF" then error "Natural literal";
i:Nat:=0;
while i<n repeat {x:=x*x+x+1;i:=i+1;}
print<<format(x)$NewInteger<<newline;
