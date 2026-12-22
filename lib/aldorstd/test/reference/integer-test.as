#include "axllib"
#include "scalars.as"
import from SingleInteger,Boolean,String;
checks: SingleInteger := 0;
check(b: Boolean): () == {
    free checks;
    if not b then { print << "FAIL integer check " << checks+1 << newline; error "integer test"; }
    checks := checks+1;
}
-- Separate expressions exercise real packed boundaries. Nested packed calls
-- have their own minimal compiler referral, rather than contaminating this test.
exercise(N,T,lo,hi) ==> {
 N(): () == {
    import from T;
    eq(x:T,y:T): () == { b:Boolean := x=y; check b; }
    a:T := 7; b:T := 3; ten:T := 10; four:T := 4; product:T := 21;
    two:T := 2; one:T := 1; zero:T := 0;
    low:T := min; high:T := max;
    eq(scan(lo),low); eq(scan(hi),high);
    check(zero? zero); check(one? one);
    eq(a+b,ten); eq(a-b,four); eq(a*b,product);
    eq(a quo b,two); eq(a rem b,one); eq(a mod b,one);
    check(a>b); check(b<a); check(a>=b); check(b<=a);
    check(a~=b); check(a=a);
    eq(min(a,b),b); eq(max(a,b),a);
    eq(high+one,low); eq(low-one,high);
    check(toSingle(a)=7);
    fortyTwo:T := 42;
    eq(scan("16r2A"),fortyTwo); eq(scan("2r101010"),fortyTwo);
    eq(scan("8r52"),fortyTwo); eq(scan("36r16"),fortyTwo);
    eq(scan("4__2"),fortyTwo);
    v:T := 123; eq(scanDigits("--12345++",3,6,10),v);
    eq(scanDigits("--12345++",3,6,10,9),v);
    for radix in 2..36 repeat {
        s := format(low,radix); eq(scan(s),low);
        s := format(high,radix); eq(scan(s),high);
        s := format(zero,radix); eq(scan(s),zero);
        s := format(a,radix); eq(scan(s),a);
    }
    check(format(low)=lo); check(format(high)=hi);
 }
 N();
}
exercise(testI16,Int16,"-32768","32767");
exercise(testI32,Int32,"-2147483648","2147483647");
exercise(testI64,Int64,"-9223372036854775808","9223372036854775807");
exercise(testN16,Nat16,"0","65535");
exercise(testN32,Nat32,"0","4294967295");
exercise(testN64,Nat64,"0","18446744073709551615");
exercise(testIW,Int,"-9223372036854775808","9223372036854775807");
exercise(testNW,Nat,"0","18446744073709551615");
more(): () == {
 import from Int16;
 eq(x:Int16,y:Int16): () == { b:Boolean := x=y; check b; }
 x:Int16 := 16r7FFF; eq(x,max$Int16);
 check(positive? x); n := -x; check(negative? n); eq(abs(n),x);
 n := -1; check(toSingle(n) = -1);
 check(toSingle(min$Int16) = -32768);
 a := scan("-7")$Int16; b:Int16 := 3; c:Int16 := scan("-2"); eq(a quo b,c);
 c := -1; eq(a rem b,c); c := 2; eq(a mod b,c);
 a := 7; b := -3; c := 1; eq(a mod b,c);
}
more();
groups(): () == {
 import from Nat;
 eq(x:Nat,y:Nat): () == { b:Boolean := x=y; check b; }
 eq(scanDigits("FFFFFFFFFFFFFFFF",1,17,16),max$Nat);
 z:Nat:=0; eq(scan("-0"),z);
 v:Nat := 16r123; eq(scanDigits("123FFFFFFFFFFFFFFFF!",1,4,16),v);
 eq(scanDigits("123FFFFFFFFFFFFFFFF!",4,20,16),max$Nat);
 eq(scanDigits("1777777777777777777777",1,23,8),max$Nat);
 eq(scanDigits("1111111111111111111111111111111111111111111111111111111111111111",1,65,2),max$Nat);
 s:String:="123FFFFFFFFFFFFFFFF0000000000000001!"; length:SingleInteger:=#s;
 eq(scanDigits(s,1,4,16,length),v);
 eq(scanDigits(s,4,20,16,length),max$Nat);
 one:Nat:=1; eq(scanDigits(s,20,36,16,length),one);
 eq(scanDigits(s,1,4,16,length),v);
 (q:Nat,r:Nat) := divide(max$Nat,3@Nat);
 check(q*3+r = max$Nat);
 (x:Nat,i:SingleInteger) := scan("xx  +16r2A, rest",3)$Nat;
 check(x=42@Nat); check(i=11);
 (y:Nat,j:SingleInteger) := scan("7!",1)$Nat;
 check(y=7@Nat); check(j=2);
 (x,i) := scan("xx  +16r2A, rest",3)$Nat;
 check(x=42@Nat); check(i=11);
}
groups();
widen():()== {
 import from Int16,Int32,Int64,Nat16,Nat32,Nat64;
 a:Int16 := min; b:Int32 := coerce(a)$Int32; c:Int64 := coerce(b)$Int64;
 check(format(c)="-32768");
 a:=max; b:=coerce(a)$Int32; c:=coerce(b)$Int64; check(format(c)="32767");
 b:=min; c:=coerce(b)$Int64; check(format(c)="-2147483648");
 u:Nat16 := 16rFFFF; v:Nat32 := coerce(u)$Nat32; w:Nat64 := coerce(v)$Nat64;
 check(format(w)="65535");
 v:=16rFFFFFFFF; w:=coerce(v)$Nat64; check(format(w)="4294967295");
 w:=16rFFFFFFFFFFFFFFFF; flag:Boolean := w=max$Nat64; check flag;
 a:=min; z:Int16 := -1; r:=a mod z; flag:=zero? r; check flag;
 a:=min; r:=abs(a); flag:=r=a; check flag;
 r:=-a; flag:=r=a; check flag;
 a:=scan("16r-FF"); check(format(a)="-255");
}
widen();
signedWordResults():()== {
 import from Int;
 one:Int:=1; zero:Int:=0; low:Int:=min;
 (q:Int,r:Int):=divide(low,one); check(q=low); check(r=zero);
 a:Int:=-7; b:Int:=3; expectedQ:Int:=-2; expectedR:Int:=-1;
 (q,r):=divide(a,b); check(q=expectedQ); check(r=expectedR);
 a:=7; b:=-3; expectedR:=1;
 (q,r):=divide(a,b); check(q=expectedQ); check(r=expectedR);
 (x:Int,n:SingleInteger):=scan("xx-9223372036854775808!",3)$Int;
 check(x=low); check(n=23);
 (x,n):=scan("x 16r-FF!",2)$Int;
 check(format(x)="-255"); check(n=9);
}
signedWordResults();
oracleCase(N,T) ==> {
 N(a:String,b:String,addText:String,subText:String,mulText:String,
   quoText:String,remText:String,modText:String):()== {
  import from T;
  x:T:=scan(a); y:T:=scan(b);
  z:T:=x+y; check(format(z)=addText);
  z:=x-y; check(format(z)=subText);
  z:=x*y; check(format(z)=mulText);
  z:=x quo y; check(format(z)=quoText);
  z:=x rem y; check(format(z)=remText);
  z:=x mod y; check(format(z)=modText);
 }
}
oracleCase(oracleInt16,Int16);
oracleCase(oracleInt32,Int32);
oracleCase(oracleInt64,Int64);
oracleCase(oracleNat16,Nat16);
oracleCase(oracleNat32,Nat32);
oracleCase(oracleNat64,Nat64);
oracleCase(oracleSInt,Int);
oracleCase(oracleSNat,Nat);
#include "integer-cases.as"
streamCase(N,T) ==> {
 N():()== {
  import from T;
  x:T:=min; print << x; print << newline;
  x:=max; print << x; print << newline;
 }
 N();
}
print << "BEGIN integer streams" << newline;
streamCase(streamI16,Int16);
streamCase(streamI32,Int32);
streamCase(streamI64,Int64);
streamCase(streamN16,Nat16);
streamCase(streamN32,Nat32);
streamCase(streamN64,Nat64);
streamCase(streamIW,Int);
streamCase(streamNW,Nat);
print << "END integer streams" << newline;
print << "PASS integers: " << checks << "; FAIL 0; SKIP 0" << newline;
