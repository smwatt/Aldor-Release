#include "axllib"
#library Model "scalar-model.ao"
#library Functions "scalar-functions.ao"
import from Model, Functions, SingleInteger;

checks: SingleInteger := 0;
check(b: Boolean): () == {
    free checks;
    checks := checks + 1;
    if not b then error "AS2 scalar capability result mismatch";
}

exercise(T: ScalarProbe, power: SingleInteger): () == {
    import from T;
    z: T := zero()$T; u: T := one()$T; two: T := u+u;
    check(identity(T,u)=u);
    check(alphaIdentity(T,u)=u);
    check(twice(T,u)=two);
    check(traitTwice(T,u)=two);
    x := u;
    for i in 1..power repeat x := twice(T,x);
    check(not(x=z));
    shifted := capture(T,x);
    check(shifted(u)=x+u);
    (q,r) := split(T,x+u,two);
    check(q*two+r=x+u);
    check(r=u);
    (a,b) := pair(T,T,x,u);
    check(a=x and b=u);
    for i in 1..power repeat {
        (q,r) := split(T,x,two);
        check(r=z);
        x := q;
    }
    check(x=u);
}

exercise(Probe64,40);
exercise(Probe128,100);
exercise(Probe128,100); -- repeated domain/export use after cold initialization
small: Probe64 := one()$Probe64;
wide: Probe128 := one()$Probe128;
for i in 1..100 repeat wide := twice(Probe128,wide);
(wordResult,wideResult) := pair(Probe64,Probe128,small,wide);
check((wordResult=small)$Probe64 and (wideResult=wide)$Probe128);
(wideAgain,wordAgain) := pair(Probe128,Probe64,wide,small);
check((wideAgain=wide)$Probe128 and (wordAgain=small)$Probe64);
check(initialisationCount()=2);
print << "PASS AS2 scalar capabilities " << checks << newline;
