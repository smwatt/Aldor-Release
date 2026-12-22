-- B41.6a — Runtime Initialization and Category Lookup Timing
#include "axllib.as"
#library CategoryProvider "provider.ao"
import from CategoryProvider, Boolean, SingleInteger;
probe(T: Type): Boolean == T has BasicType;
-- Imported categories exercise the lazy pointer-category forwarding path.
print << probe(Token) << newline;
print << probe(Defaulted) << newline;
print << probe(Parent) << newline;
print << probe(Parametric SingleInteger) << newline;
SeedDomain(n: SingleInteger): Defaulted == add {
        Rep == SingleInteger;
        import from Rep;
        seed: % == per n;
        value(x: %): SingleInteger == rep x;
}
readSeed(T: Defaulted): SingleInteger == {
        import from T;
        fixed() ~= 123 => error "independent default";
        value make();
}
print << readSeed(SeedDomain 7) << newline;
print << readSeed(SeedDomain 9) << newline;
print << readSeed(SeedDomain 7) << newline;
-- Typed assignments and captured value reads still need their bindings.
capture(x: SingleInteger): () -> SingleInteger == (): SingleInteger +-> {
        y: SingleInteger := x;
        y;
}
f := capture 11;
print << f() << newline;
-- Dependent type references still participate in declaration analysis.
pass(T: Type, x: T): T == x;
print << pass(SingleInteger, 13) << newline;
