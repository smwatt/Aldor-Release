#include "aldorstd"

FoundationOrder(T: ClosedTotalOrderType): with {
    between?: T -> Bool;
} == add {
    import from T;
    between?(x: T): Bool == min <= x and x <= max;
}

CollectionClient(T: Type, G: LinearAggregateType T): with {
    fold: ((T, T) -> T, T, G) -> T;
} == add {
    import from G;
    fold(op: (T, T) -> T, zero: T, xs: G): T == {
        result := zero;
        for x in xs repeat result := op(result, x);
        result;
    }
}

BuilderClient(T: Type, B: BuilderType T): with {
    publish!: B -> T;
} == add {
    import from B;
    publish!(builder: B): T == build! builder;
}
