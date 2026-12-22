/* Build 42: defaults, explicit rollback, and independence from Q levels. */
#include "optfoam.h"
#include <cstdio>
#include <initializer_list>

static unsigned passed, failed;
static void expect(bool condition) { condition ? ++passed : ++failed; }
static void mode(bool modern) {
    expect(optIsScalarEmitWanted() == modern);
    expect(optIsNewConstantFolderWanted() == modern);
    expect(optIsNewPeepholeWanted() == modern);
}

int main() {
    for (const char *level : {"0", "1", "2", "3", "4", "9"}) {
        optSetInit();
        mode(true);
        expect(!optIsMustTailWanted());
        optSetOptimization(level);
        mode(true);
        for (const char *flag : {"no-scalar-emit", "no-cfold-new", "no-peep-new"})
            expect(optSetOptimization(flag) == 0);
        mode(false);
        optSetOptimization(level);
        mode(false);
        optSetOptimization("all");
        mode(false);
        optSetOptimization("no-all");
        mode(false);
        for (const char *flag : {"scalar-emit", "cfold-new", "peep-new"})
            expect(optSetOptimization(flag) == 0);
        mode(true);
        optSetOptimization("no-scalar-emit");
        expect(!optIsScalarEmitWanted() && optIsNewConstantFolderWanted() &&
               optIsNewPeepholeWanted());
        optSetInit();
        mode(true);
        expect(!optIsMustTailWanted());
    }
    std::printf("UNIT %u PASS %u FAIL\n", passed, failed);
    return failed != 0;
}
