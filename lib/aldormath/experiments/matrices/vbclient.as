---- vbclient.as: Separately compiled general builder composition.
#include "aldormath"
#library VectorValues "vector-values.ao"
import from VectorValues;

VectorBuilderClient(T: Type, V: Type, B: VectorBuilderType(T,V)): with {
    replaceEntry: (V, Int, T) -> V;
} == add {
    import from B;
    replaceEntry(v: V, i: Int, x: T): V == {
        b := fromValue v;
        set!(b,i,x);
        build! b;
    }
}
