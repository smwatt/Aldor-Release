#include "axllib"
#library NumberScan "number-scan.ao"
import from NumberScan;
import from NumberSyntax,Boolean,SingleInteger,String,Character;
import from CommandLine,Array String;
args := arguments$CommandLine;
if #args > 0 then {
    (nn,rr,aa,bb,ff,ee,jj,tt) := lex(args.1,1);
    print << "UNEXPECTED SUCCESS for malformed input" << newline;
}
checks: SingleInteger := 0;
check(b: Boolean): () == {
    free checks;
    if not b then { print << "FAIL lexical check " << checks+1 << newline; error "number syntax"; }
    checks := checks+1;
}
verify(s: String,neg: Boolean,radix: SingleInteger,first: SingleInteger,
       limit: SingleInteger,frac: SingleInteger,exp: SingleInteger,
       next: SingleInteger,floating?: Boolean): () == {
    local n: Boolean; local t: Boolean;
    local r,a,b,f,e,j: SingleInteger;
    (n,r,a,b,f,e,j,t) := lex(s,1);
    check(n=neg); check(r=radix); check(a=first); check(b=limit);
    check(f=frac); check(e=exp); check(j=next); check(t=floating?);
}
verify("123",false,10,1,4,0,0,4,false);
verify("-16rFF",true,16,5,7,0,0,7,false);
verify("16r-FF",true,16,5,7,0,0,7,false);
verify(".25",false,10,1,4,2,0,4,true);
verify("3.",false,10,1,3,0,0,3,true);
verify("3e-2,",false,10,1,2,0,-2,5,true);
verify("3E+2",false,10,1,2,0,2,5,true);
verify("16rA.Be-2",false,16,4,7,1,-2,10,true);
verify("16rA.E",false,16,4,7,1,0,7,true);
verify("9..12",false,10,1,2,0,0,2,false);
verify("12__34",false,10,1,6,0,0,6,false);
verify("12__ 34",false,10,1,7,0,0,7,false);
for radix in 2..36 repeat {
    p: String := if radix<10 then new(1,digitCharacter radix)
                 else concat(new(1,digitCharacter(radix quo 10)),new(1,digitCharacter(radix rem 10)));
    s := concat(p,"r1.1e2!");
    start := #p+2; limit := start+3;
    verify(s,false,radix,start,limit,1,2,limit+2,true);
}
for i in 0..35 repeat check(digitValue(digitCharacter i)=i);
check(digitValue(char "a") = -1);
check(digitValue(char "__") = -1);
-- Independent cursors and repeated calls; no module-local position.
for i in 1..20 repeat {
    (n,r,a,b,f,e,j,t) := lex("xx  -8r7,16rA",3);
    check(n and r=8 and a=8 and b=9 and j=9);
    (n2,r2,a2,b2,f2,e2,j2,t2) := lex("xx  -8r7,16rA",10);
    check(not n2 and r2=16 and a2=13 and b2=14 and j2=14);
}
print << "PASS number syntax: " << checks << "; FAIL 0; SKIP 0" << newline;
