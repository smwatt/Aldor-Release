-- Test-only verification: never removed by Aldor's del-assert pass.
#include "axllib"
import from SingleInteger;
lang1Observed:SingleInteger:=0;
lang1Verify(ok:Boolean):()=={
    free lang1Observed;
    if not ok then error "LANG1 value verification failed";
    lang1Observed:=lang1Observed+1;
}
lang1Report(expected:SingleInteger):()=={
    if lang1Observed~=expected then error "LANG1 observation count mismatch";
    print << "LANG1 VALUES PASS=" << lang1Observed << " FAIL=0 SKIP=0" << newline;
}
