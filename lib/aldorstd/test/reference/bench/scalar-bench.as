#include "axllib"
#include "scalars.as"
import from SingleInteger,String,Character,CommandLine,Array String;
n:SingleInteger == 20000;
scanBench():SingleInteger == {
 import from Int64;
 sum:SingleInteger:=0;
 for i in 1..n repeat {
  s:String:=if i rem 2=0 then "123456789012345" else "123456789012346";
  x:Int64:=scan(s); value:SingleInteger:=toSingle(x); sum:=sum+value;
 }
 sum;
}
digitBench():SingleInteger == {
 import from Nat;
 sum:SingleInteger:=0; divisor:Nat:=1009;
 s:String:=new(16*n,char "F");
 for i in 1..n repeat if i rem 2=1 then s.(16*i):=char "E";
 length:SingleInteger:=#s;
 for i in 1..n repeat {
  first:SingleInteger:=16*(i-1)+1;
  x:Nat:=scanDigits(s,first,first+16,16,length); r:Nat:=x rem divisor;
  sum:=sum+toSingle(r);
 }
 sum;
}
formatBench():SingleInteger == {
 import from Int64;
 sum:SingleInteger:=0;
 for i in 1..n repeat {
  x:Int64:=if i rem 2=0 then min else max;
  s:String:=format(x); sum:=sum+#s;
 }
 sum;
}
floatBench():SingleInteger == {
 import from Float16,Boolean;
 sum:SingleInteger:=0;
 a:Float16:=1.5; b:Float16:=2.5;
 for i in 1..n repeat {
  even?:Boolean:=i rem 2=0;
  s:String:=if even? then "16r1.8" else "2r10.1";
  x:Float16:=scan(s); expected:Float16:=if even? then a else b;
  good?:Boolean:=x=expected;
  if not good? then error "Float16 scan benchmark";
  sum:=sum+1;
 }
 sum;
}
args:=arguments$CommandLine;
mode:=args.1;
result:SingleInteger:=
 if mode="scan" then scanBench()
 else if mode="digits" then digitBench()
 else if mode="format" then formatBench()
 else if mode="float" then floatBench()
 else error "unknown scalar benchmark";
print << "PASS scalar benchmark " << mode << ": " << n << "; checksum " << result << newline;
