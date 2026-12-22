#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI

-- The compiled target and this closure are passed as ordinary closure words.
interpretedB(compiledA: SI, self: SI, n: SI): SI ==
        { if n = 0 then return 42;
          return (compiledA pretend ((SI, SI) -> SI))(self, n - 1) }

main(): SI == 42
