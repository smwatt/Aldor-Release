#pile
#include "axllib.as"
#library Provider "provider.ao"
import from Provider
macro SI == SingleInteger
import from SI, String

-- This activation owns no binding. Its imported callee introduces and cleans
-- its own nested binding, so this call may use the uniform tail ABI.
tailIntoBinding(value: SI): SI == bindChannel(value)

restoreOuterBinding(): SI == {
    fluid channel: SI := 40;
    value := tailIntoBinding(30);
    value * 100 + readBoundChannel()
}

print << restoreOuterBinding() << newline;
