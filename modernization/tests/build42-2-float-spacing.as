-- Build42.2: public Float formatting, not a duplicate padding implementation.
#include "axllib"
import from Float, Integer, SingleInteger, String, List Float, List SingleInteger;
values: List Float := [0.0, -0.0, 1.0, -1.0, 12.0, -12.0, 123.0, -123.0,
 1234.0, -1234.0, 1234567890.0, -1234567890.0,
 12345678901234567890.0, -12345678901234567890.0,
 0.12345678901234567890123456789, -0.12345678901234567890123456789,
 1e-30, -1e-30, 1e30, -1e30, 9.99999999999999999999];
-- Verify the unmodified default before changing a setting.
defaultValue: Float := 4e10;
print << "DEFAULT|" << defaultValue << newline;
for mode: SingleInteger in 0..7 repeat {
 if mode = 0 then outputGeneral(-1);
 if mode = 1 then outputGeneral(7);
 if mode = 2 then outputFixed(-1);
 if mode = 3 then outputFixed(0);
 if mode = 4 then outputFixed(7);
 if mode = 5 then outputFixed(30);
 if mode = 6 then outputFloating(-1);
 if mode = 7 then outputFloating(7);
 for spacing in [0, 1, 2, 3, 10]$List(SingleInteger) repeat {
  outputSpacing spacing;
  k: SingleInteger := 0;
  for f in values repeat {
   print << spacing << "|" << mode << "|" << k << "|" << f << newline;
   k := k + 1;
  }
 }
}
