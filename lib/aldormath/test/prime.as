---- prime.as: Finite fields, deterministic sampling and external prime oracles.
#include "aldormath"
import from Integer, Natural, Nat, SingleInteger;
checks: SingleInteger := 0;
check(ok: Bool): () == {
    free checks;
    not ok => error "AldorMath prime assertion";
    checks := checks + 1;
}

sampleCursor: Nat := 0;
nextByte(): Nat == {
    free sampleCursor;
    value := sampleCursor rem 256;
    sampleCursor := sampleCursor + 1;
    value;
}
check(primeUniformBelow(1@Integer, nextByte) = 0);
check(sampleCursor = 0);
for j in 0..255 repeat
    check(primeUniformBelow(256@Integer, nextByte) = coerce(coerce(j)$Nat)$Integer);
check(sampleCursor = 256);
sampleCursor := 0;
counts := new(3@Nat)$Array(Nat);
import from Index, Array Nat;
for j in 0..2 repeat set!(counts, coerce(coerce(j)$Nat)$Index, 0@Nat);
for j in 1..192 repeat {
    x := primeUniformBelow(3@Integer, nextByte);
    i := coerce(toNat x)$Index;
    set!(counts, i, elt(counts, i) + 1);
}
for j in 0..2 repeat check(elt(counts, coerce(coerce(j)$Nat)$Index) = 64);
check(sampleCursor = 255);

rejectionCursor: SingleInteger := 0;
rejectionByte(): Nat == {
    free rejectionCursor;
    import from Tuple Nat;
    bytes: Tuple Nat := (1@Nat, 255@Nat, 0@Nat, 42@Nat);
    rejectionCursor := rejectionCursor + 1;
    element(bytes, rejectionCursor);
}
check(primeUniformBelow(257@Integer, rejectionByte) = 42);
check(rejectionCursor = 4);

F2 == PrimeField(2@Nat);
import from F2, Generator F2;
check(F2 has FiniteField);
check(characteristic$F2 = 2@Natural);
check(cardinality$F2 = 2@Natural);
check(1@F2 + 1@F2 = 0@F2);
check(inverse(1@F2) = 1@F2);
count: Natural := 0;
for e in generator()$F2 repeat {
    check(lift e = count);
    count := count + 1;
}
check(count = cardinality$F2);
check!()$F2;
check(true);

F211 == PrimeField(211@Natural);
import from F211, Generator F211;
count := 0;
for e in generator()$F211 repeat {
    check(lift e = count);
    count := count + 1;
}
check(count = cardinality$F211);
check!()$F211;
check(true);

#include "prime-oracles.as"
print << "AldorMath prime PASS=" << checks << " FAIL=0 SKIP=0" << newline;
