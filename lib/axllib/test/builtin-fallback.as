-- Regression for typed legacy fallback from N3V2 uniform closure calls.
--> testrun -l axllib
#pile
#include "axllib.as"

macro DF == BDFlo
import from SingleInteger, SingleFloat, DoubleFloat, Machine

identity(x: DF): DF == x
sumDF(x: DF, y: DF): DF == x + y
identitySF(x: SingleFloat): SingleFloat == x
sumSF(x: SingleFloat, y: SingleFloat): SingleFloat == x + y

print << identity(3.0::DF)::DoubleFloat << newline
print << sumDF(3.0::DF, 2.0::DF)::DoubleFloat << newline
print << identitySF(3.0::SingleFloat)::DoubleFloat << newline
print << sumSF(3.0::SingleFloat, 2.0::SingleFloat)::DoubleFloat << newline
