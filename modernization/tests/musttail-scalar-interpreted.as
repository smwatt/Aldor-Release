#pile
#include "axllib.as"
import from SingleFloat, DoubleFloat

interpIdentity(x: SingleFloat): SingleFloat == x
interpApply(f: SingleFloat -> SingleFloat, x: SingleFloat): SingleFloat == f(x)
interpIdentityD(x: DoubleFloat): DoubleFloat == x
interpApplyD(f: DoubleFloat -> DoubleFloat, x: DoubleFloat): DoubleFloat == f(x)
main(): SingleFloat == interpIdentity(3.25)
