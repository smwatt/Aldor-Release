#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI, String

ScopeFailure: Category == Exception with;
ScopeFailure: ScopeFailure@Category == add;
OtherFailure: Category == Exception with;
OtherFailure: OtherFailure@Category == add;

readX(): SI == { fluid x: SI; x }
readY(): SI == { fluid y: SI; y }
trace: SI := 0;
mark(n: SI): () == { free trace; trace := trace * 10 + n; }

-- No binding obligations, including beneath a surviving ancestor binding.
plain(n: SI): SI == n;
last(): SI == readX();
chain(n: SI): SI == { if n = 0 then return last(); return chain(n-1); }
owned(): SI == { fluid x: SI := 8; return chain(100); }
shadow(): SI == { fluid x: SI := 9; readX() }
recursive(n: SI): SI == {
    fluid x: SI := n;
    if n = 0 then return readX();
    child := recursive(n-1);
    assert(child = n-1); assert(readX() = n);
    readX()
}
multiple(): (SI, SI) == { fluid x: SI := 8; (readX(), 9) }
thrower(): SI == { throw ScopeFailure; 0 }
throwBound(): SI == { fluid x: SI := 8; thrower() }
inside(): SI == {
    fluid x: SI := 8;
    try thrower() catch e in { mark(1); readX() } finally { assert(readX() = 8); mark(2); }
}
outside(): SI == {
    try throwBound() catch e in { mark(3); readX() } finally { assert(readX() = 10); mark(4); }
}
finallyInside(): SI == {
    fluid x: SI := 8;
    try readX() catch e in { throw e; never; } finally { assert(readX() = 8); mark(5); }
}
finallyOutside(): SI == {
    try owned() catch e in { throw e; never; } finally { assert(readX() = 10); mark(6); }
}
yThrow(): SI == { fluid y: SI := 9; assert(readX() = 8); assert(readY() = 9); thrower() }
nested(): SI == {
    fluid x: SI := 8;
    try yThrow() catch e in {
        assert(readX() = 8); assert(readY() = 20); mark(7); 17
    } finally { assert(readX() = 8); assert(readY() = 20); mark(8); }
}
finallyBinding(): SI == {
    try 42 catch e in { throw e; never; } finally {
        assert(shadow() = 9); assert(readX() = 10); mark(9);
    }
}
cleanupThrows(): SI == {
    try throwBound() catch e in { throw e; never; } finally {
        assert(readX() = 10); mark(1); throw OtherFailure;
    }
}
catchCleanup(): SI == {
    try cleanupThrows() catch e in {
        assert(readX() = 10); assert(e has OtherFailure); mark(2); 42
    } finally { assert(readX() = 10); mark(3); }
}
run(): () == {
    free trace;
    fluid x: SI := 10;
    fluid y: SI := 20;
    print << plain(42) << "," << readX() << newline;
    print << owned() << "," << readX() << newline;
    print << shadow() << "," << readX() << newline;
    print << recursive(15) << "," << readX() << newline;
    (a,b) := multiple(); print << a << "," << b << "," << readX() << newline;
    trace := 0; print << inside() << "," << readX() << "," << trace << newline;
    trace := 0; print << outside() << "," << readX() << "," << trace << newline;
    trace := 0; print << finallyInside() << "," << readX() << "," << trace << newline;
    trace := 0; print << finallyOutside() << "," << readX() << "," << trace << newline;
    trace := 0; print << nested() << "," << readX() << "," << readY() << "," << trace << newline;
    trace := 0; print << finallyBinding() << "," << readX() << "," << trace << newline;
    trace := 0; print << catchCleanup() << "," << readX() << "," << trace << newline;
}
run();
