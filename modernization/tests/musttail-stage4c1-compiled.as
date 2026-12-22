#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI
PairClos == Record(a: SI, b: SI)

makeCounter(seed: SI): (SI -> SI, SI -> SI, SI -> SI, SI -> SI) == {
        local value: SI := seed;
        local other: SI := seed;
        read: SI -> SI == (dummy: SI): SI +-> { free value; value };
        write: SI -> SI == (next: SI): SI +-> { free value; value := next; value };
        readOther: SI -> SI == (dummy: SI): SI +-> { free other; other };
        writeOther: SI -> SI == (next: SI): SI +-> { free other; other := next; other };
        (read, write, readOther, writeOther)
}

makeNested(seed: SI): (SI -> SI, SI -> SI, SI -> SI, SI -> SI) == {
        local outer: SI := seed;
        inner(seed2: SI): (SI -> SI, SI -> SI, SI -> SI, SI -> SI) == {
                local innerValue: SI := seed2;
                outerRead: SI -> SI == (dummy: SI): SI +-> { free outer; outer };
                outerWrite: SI -> SI == (next: SI): SI +-> { free outer; outer := next; outer };
                innerRead: SI -> SI == (dummy: SI): SI +-> { free innerValue; innerValue };
                innerWrite: SI -> SI == (next: SI): SI +-> { free innerValue; innerValue := next; innerValue };
                (outerRead, outerWrite, innerRead, innerWrite)
        }
        inner(seed)
}

counterApply(f: SI -> SI, x: SI): SI == f(x)

storeClosures(f: SI -> SI, g: SI -> SI): SI -> SI == {
        a: Array SI := new(2, f pretend SI);
        a.2 := g pretend SI;
        import from PairClos;
        r: PairClos := [a.1, a.2];
        h: SI -> SI := r.b pretend (SI -> SI);
        h
}
