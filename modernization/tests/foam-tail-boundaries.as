#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI, String

readFluid(): SI == { fluid x: SI; x }

define TailFailure: Category == Exception with;
TailFailure: TailFailure@Category == add;

throwStep(n: SI): SI == {
    fluid x: SI := n;
    if n = 0 then throw TailFailure;
    return throwStep(n - 1);
}

-- The closure returned through a tail call captures the replaced frame.
passClosure(f: () -> SI): () -> SI == f;
makeClosure(n: SI): () -> SI == {
    local value: SI := n;
    return passClosure((): SI +-> value);
}
f := makeClosure(42);
print << f() << newline;

-- Both handlers and both finally clauses remain active around the chain.
-- The inner handler rethrows; each must see its own restored fluid baseline.
inner(): SI == {
    fluid x: SI := 1;
    -- Each activation owns a fluid binding and a live exception continuation.
    -- This chain deliberately retains those frames through exceptional exit.
    try throwStep(1000) catch e in {
        print << readFluid() << newline;
        throw e;
        never;
    } finally {
        print << "2" << newline;
    }
}
outer(): SI == {
    fluid x: SI := 3;
    try inner() catch e in {
        e has TailFailure => readFluid();
        true => throw e;
        never;
    } finally {
        -- Evaluate a returned call while this binding is still active too.
        assert(readFluid() = 3);
    }
}
print << outer() << newline;

-- Distinct names must coexist across successive replacements, then disappear
-- together on normal return to the original two-binding baseline.
readPair(): SI == { fluid x: SI; fluid y: SI; x + y }
withY(value: SI): SI == { fluid y: SI := value; return readPair() }
withX(): SI == { fluid x: SI := 17; return withY(25) }
pairTest(): SI == {
    fluid x: SI := 1;
    fluid y: SI := 2;
    print << withX() << newline;
    readPair()
}
print << pairTest() << newline;

-- A finalizer exception replaces the protected normal result and is handled
-- by the enclosing scope; nested cleanup still runs exactly once in order.
raiseFromFinalizer(): SI == {
    try 5 catch e in {
        true => throw e;
        never;
    } finally {
        print << "inner-finally" << newline;
        throw TailFailure;
    }
}
finalizerThrowTest(): SI == {
    try raiseFromFinalizer() catch e in {
        e has TailFailure => 17;
        true => throw e;
        never;
    } finally {
        print << "outer-finally" << newline;
    }
}
print << finalizerThrowTest() << newline;

cleanupValues(): (SI, SI) == (99, 100)
protectedValues(): (SI, SI) == {
    try (11, 22) catch e in {
        true => throw e;
        never;
    } finally {
        cleanupValues();
    }
}
(protectedFirst, protectedSecond) := protectedValues()
print << protectedFirst << "," << protectedSecond << newline;
