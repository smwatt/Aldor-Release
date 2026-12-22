#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI
import { StoForceGC: () -> () } from Builtin

macro Step == (SI, SI, SI) -> SI
macro CapturedStep == (Step, Step, SI) -> SI

makeInterpretedStepsTuple(seed: SI): (CapturedStep, SI -> SI, SI -> SI) == {
        local outerCell: SI := seed;
        inner(seed2: SI): (CapturedStep, SI -> SI, SI -> SI) == {
                local innerCell: SI := seed2;
                interpretedCapturedStep(other: Step, self: Step, n: SI): SI == {
                        free outerCell, innerCell;
                        if n = 0 then return outerCell;
                        outerCell := n;
                        innerCell := n;
                        return other(self pretend SI, other pretend SI, n - 1)
                }
                readOuter(dummy: SI): SI == { free outerCell; outerCell }
                readInner(dummy: SI): SI == { free innerCell; innerCell }
                (interpretedCapturedStep, readOuter, readInner)
        }
        inner(seed)
}

makeInterpretedSteps(seed: SI): CapturedStep == {
        (step, readOuter, readInner) := makeInterpretedStepsTuple(seed);
        step
}
