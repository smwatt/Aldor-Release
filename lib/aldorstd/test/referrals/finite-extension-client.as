#include "aldorstd"
#library FiniteExtension "finite-extension.ao"
import from FiniteExtension;
import from Natural, Generator Bool;
for b in generator()$Bool repeat {
    if b then print << "true" << newline;
}
