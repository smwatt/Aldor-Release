#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI
import { StoForceGC: () -> () } from Builtin

macro Step == (SI, SI, SI) -> SI
macro CapturedStep == (Step, Step, SI) -> SI

makeCapturedSteps(seed: SI): (CapturedStep, SI -> SI, SI -> SI) == {
        local outerCell: SI := seed;
        inner(seed2: SI): (CapturedStep, SI -> SI, SI -> SI) == {
                local innerCell: SI := seed2;
                capturedStep(other: Step, self: Step, n: SI): SI == {
                        free outerCell, innerCell;
                        if n = 0 then return outerCell;
                        outerCell := n;
                        innerCell := n;
                        if n = 4000000 then StoForceGC();
                        if n = 3500000 then StoForceGC();
                        if n = 3000000 then StoForceGC();
                        if n = 2500000 then StoForceGC();
                        if n = 2000000 then StoForceGC();
                        if n = 1500000 then StoForceGC();
                        if n = 1000000 then StoForceGC();
                        if n = 500000 then StoForceGC();
                        return other(self pretend SI, other pretend SI, n - 1)
                }
                readOuter(dummy: SI): SI == { free outerCell; outerCell }
                readInner(dummy: SI): SI == { free innerCell; innerCell }
                (capturedStep, readOuter, readInner)
        }
        inner(seed)
}
