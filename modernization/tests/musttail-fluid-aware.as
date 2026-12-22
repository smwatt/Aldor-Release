#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI, String
import { StoForceGC: () -> () } from Builtin

makeFluidReaders(): (() -> SI, () -> SI) == {
    probeReader(): SI == probeFluid;
    fluid probeFluid: SI := 10;

    -- This procedure accesses a dynamically scoped fluid but introduces no
    -- DFluid binding. Its return call can transfer directly while preserving
    -- the current cell and its updated value.
    probeTail(): SI == {
        free probeFluid;
        probeFluid := probeFluid + 1;
        probeReader()
    }

    (probeReader, probeTail)
}

(readerValue, tailValue) := makeFluidReaders();
StoForceGC();
print << readerValue() << newline;
print << tailValue() << newline;
print << readerValue() << newline;
