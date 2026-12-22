#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI
fluid cleanupLevel: SI;
CleanupFailure: Category == Exception with;
CleanupFailure: CleanupFailure@Category == add;

-- Force a real interpreter DFluid activation at the mixed-mode boundary.
interpEcho(x: SI): SI == {
    fluid y: SI := x;
    y
}
interpCleanup(): SI == {
    print << "interpreted-cleanup-" << cleanupLevel << newline;
    17
}
interpCleanupThrow(): SI == {
    print << "interpreted-cleanup-throw" << newline;
    throw CleanupFailure;
    0
}
main(): SI == interpEcho(7)
