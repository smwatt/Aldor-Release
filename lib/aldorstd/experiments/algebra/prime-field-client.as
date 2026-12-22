-- Compile separately against the two prototype provider modules.
#include "aldorstd"
#library AlgebraTypes "algebra-types.ao"
#library PrimeFields "prime-field.ao"

checkField(F: PrimeFieldProbe$PrimeFields): () == {
    import from F, Integer, SInt, SingleInteger, Bool;
    p: Integer := modulus$F;
    for a: SingleInteger in 0..7 repeat for b: SingleInteger in 0..7 repeat {
        ai: Integer := coerce(coerce(a)$SInt)$Integer;
        bi: Integer := coerce(coerce(b)$SInt)$Integer;
        x: F := encode(ai)$F;
        y: F := encode(bi)$F;
        if decode(x+y)$F ~= (ai+bi) mod p then error "field addition";
        if decode(x-y)$F ~= (ai-bi) mod p then error "field subtraction";
        if decode(x*y)$F ~= (ai*bi) mod p then error "field multiplication";
        if decode(-x)$F ~= (-ai) mod p then error "field negation";
        if not zero? y and (x/y)*y ~= x then error "field inverse";
    }
}

import from Nat, Integer, SingleInteger;
checkField(PrimeField(211@Nat)$PrimeFields);
checkField(PrimeField(65537@Nat)$PrimeFields);
checkField(PrimeField(281474976710339@Nat)$PrimeFields);
checkField(PrimeField(211@Integer)$PrimeFields);
checkField(PrimeField(65537@Integer)$PrimeFields);
checkField(PrimeField(281474976710339@Integer)$PrimeFields);
checkField(PrimeField(2@Nat)$PrimeFields);
checkField(PrimeField(2@Integer)$PrimeFields);
checkField(PrimeField((2@Integer)^127-1)$PrimeFields);
print << "PASS ordinary prime field constructor probes" << newline;
