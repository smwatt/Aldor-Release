#pile
#include "axllib.as"
import from SingleFloat, DoubleFloat

compiledIdentity(x: SingleFloat): SingleFloat == x
compiledApply(f: SingleFloat -> SingleFloat, x: SingleFloat): SingleFloat == f(x)

compiledIdentityD(x: DoubleFloat): DoubleFloat == x
compiledApplyD(f: DoubleFloat -> DoubleFloat, x: DoubleFloat): DoubleFloat == f(x)
