#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI
fluid cleanupLevel: SI;

-- SI transports the closure pointer as a machine word for this C ABI test.
applyInterpreted(f: SI, x: SI): SI == (f pretend (SI -> SI))(x)
applyTwice(f: SI, x: SI): SI == applyInterpreted(f, applyInterpreted(f, x))
compiledCleanup(): SI == {
    print << "compiled-cleanup-" << cleanupLevel << newline;
    23
}
