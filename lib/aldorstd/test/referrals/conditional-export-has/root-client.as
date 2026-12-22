#include "axllib"
#library Roots "root-exports.ao"
import from Roots;
Base: with {sample: %; sqrt: % -> %;} == add {
    import from SingleInteger;
    sample: % == 25@SingleInteger pretend %;
    sqrt(x: %): % == x;
}
import from RootDomain Base;
print << (Base has (with {sqrt: % -> %;})) << newline;
print << rootAvailable?() << newline;
print << (RootDomain(Base) has (with {root: % -> Base;})) << newline;
