---- range-traversal.as: Ordered collection use without indexing.
#include "aldorstd"

RangeTraversal(T: Type, A: LinearAggregateType T): with {
    count: A -> Natural;
} == add {
    import from Natural;
    count(a: A): Natural == {
        n: Natural := 0;
        for value in generator a repeat n := n + 1;
        n;
    }
}
