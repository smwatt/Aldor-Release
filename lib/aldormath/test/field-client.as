---- field-client.as: A separately compiled generic Field consumer.
#include "aldormath"
FieldClient(F: Field): with {
    evaluate: (F, F) -> (F, F);
} == add {
    import from F;
    evaluate(x: F, y: F): (F, F) == (x / y, inverse y);
}
