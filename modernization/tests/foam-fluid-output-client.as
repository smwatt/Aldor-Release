#pile
#include "axllib.as"
#library Provider "provider.ao"
import from Provider;
import from SingleInteger, Character, Array Character, TextWriter, String
first: Array Character := empty(0);
second: Array Character := empty(0);
makePrinter(): () -> () == {
    fluid output: TextWriter := writer(first);
    runPrinter(): () == { output << "C"; emitDynamic(); }
    runPrinter
}
printer := makePrinter();
redirect(): () == {
    fluid output := writer(second);
    printer();
}
redirect();
for c in first repeat print << c;
for c in second repeat print << c;
print << newline;
-- Captured output goes to first; independently compiled output goes to second.
-- Expected: CD
