-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"

-- No earlier DataType argument may publish this fresh ordinary domain's layout.
ordinaryProducer(): Type == add;
dataProducer: () -> DataType == ordinaryProducer;
makeIdentity(T: DataType): T -> T == (x: T): T +-> x;
F: DataType == dataProducer();
f: F -> F == makeIdentity(F);

-- The same covariance must also support actual values and imported operations,
-- with an ordinary Generic representation proved by the producer's category.
define OrdinaryValue: Category == with {
        sample: () -> %;
        number: % -> SingleInteger;
}
DataValue ==> DataType with {
        sample: () -> %;
        number: % -> SingleInteger;
};
valueProducer(): OrdinaryValue == add {
        Rep == SingleInteger;
        import from Rep;
        sample(): % == per 73;
        number(x: %): SingleInteger == rep x;
}
dataValueProducer: () -> DataValue == valueProducer;
V: DataValue == dataValueProducer();
v: V -> V == makeIdentity(V);
import from SingleInteger;
assert(number(v(sample()$V))$V = 73);

import from TextWriter, String, Character;
print << "COVARIANT LAYOUT PASS" << newline;
