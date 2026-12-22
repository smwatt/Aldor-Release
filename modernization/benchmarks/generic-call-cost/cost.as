#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI, String
import { clock: () -> SI } from Foreign C;

makeTargets(): (() -> SI, SI -> SI, (SI, SI) -> SI, (SI, SI, SI) -> SI, (SI, SI, SI, SI) -> SI) == {
    local counter: SI := 0;
    local f0(): SI == { free counter; counter := counter + 1; counter };
    local f1(a: SI): SI == a + 1;
    local f2(a: SI, b: SI): SI == a + b;
    local f3(a: SI, b: SI, c: SI): SI == a + b + c;
    local f4(a: SI, b: SI, c: SI, d: SI): SI == a + b + c + d;
    (f0, f1, f2, f3, f4)
}

run0(c: () -> SI): SI == { batch: SI := 0; s: SI := 0; t0: SI := 0; t1: SI := 0; i: SI := 0;
    for batch: SI in 1..7 repeat { s := 0; t0 := clock(); i := 0;
        while i < 2000000 repeat { s := s + c(); i := i + 1 };
        t1 := clock(); print << "R 0 " << batch << " " << (t1-t0) << " " << s << newline }
    0 }
run1(c: SI -> SI): SI == { batch: SI := 0; s: SI := 0; t0: SI := 0; t1: SI := 0; i: SI := 0;
    for batch: SI in 1..7 repeat { s := 0; t0 := clock(); i := 0;
        while i < 2000000 repeat { s := s + c(i); i := i + 1 };
        t1 := clock(); print << "R 1 " << batch << " " << (t1-t0) << " " << s << newline }
    0 }
run2(c: (SI, SI) -> SI): SI == { batch: SI := 0; s: SI := 0; t0: SI := 0; t1: SI := 0; i: SI := 0;
    for batch: SI in 1..7 repeat { s := 0; t0 := clock(); i := 0;
        while i < 2000000 repeat { s := s + c(i, i+1); i := i + 1 };
        t1 := clock(); print << "R 2 " << batch << " " << (t1-t0) << " " << s << newline }
    0 }
run3(c: (SI, SI, SI) -> SI): SI == { batch: SI := 0; s: SI := 0; t0: SI := 0; t1: SI := 0; i: SI := 0;
    for batch: SI in 1..7 repeat { s := 0; t0 := clock(); i := 0;
        while i < 2000000 repeat { s := s + c(i, i+1, i+2); i := i + 1 };
        t1 := clock(); print << "R 3 " << batch << " " << (t1-t0) << " " << s << newline }
    0 }
run4(c: (SI, SI, SI, SI) -> SI): SI == { batch: SI := 0; s: SI := 0; t0: SI := 0; t1: SI := 0; i: SI := 0;
    for batch: SI in 1..7 repeat { s := 0; t0 := clock(); i := 0;
        while i < 2000000 repeat { s := s + c(i, i+1, i+2, i+3); i := i + 1 };
        t1 := clock(); print << "R 4 " << batch << " " << (t1-t0) << " " << s << newline }
    0 }

runBase0(): SI == { batch: SI := 0; s: SI := 0; t0: SI := 0; t1: SI := 0; i: SI := 0; count: SI := 0;
    for batch: SI in 1..7 repeat { s := 0; t0 := clock(); i := 0;
        while i < 2000000 repeat { count := count + 1; s := s + count; i := i + 1 };
        t1 := clock(); print << "B 0 " << batch << " " << (t1-t0) << " " << s << newline }
    0 }
runBase1(): SI == { batch: SI := 0; s: SI := 0; t0: SI := 0; t1: SI := 0; i: SI := 0; v: SI := 0;
    for batch: SI in 1..7 repeat { s := 0; t0 := clock(); i := 0;
        while i < 2000000 repeat { v := i + 1; s := s + v; i := i + 1 };
        t1 := clock(); print << "B 1 " << batch << " " << (t1-t0) << " " << s << newline }
    0 }
runBase2(): SI == { batch: SI := 0; s: SI := 0; t0: SI := 0; t1: SI := 0; i: SI := 0; v: SI := 0;
    for batch: SI in 1..7 repeat { s := 0; t0 := clock(); i := 0;
        while i < 2000000 repeat { v := i + (i+1); s := s + v; i := i + 1 };
        t1 := clock(); print << "B 2 " << batch << " " << (t1-t0) << " " << s << newline }
    0 }
runBase3(): SI == { batch: SI := 0; s: SI := 0; t0: SI := 0; t1: SI := 0; i: SI := 0; v: SI := 0;
    for batch: SI in 1..7 repeat { s := 0; t0 := clock(); i := 0;
        while i < 2000000 repeat { v := i + (i+1) + (i+2); s := s + v; i := i + 1 };
        t1 := clock(); print << "B 3 " << batch << " " << (t1-t0) << " " << s << newline }
    0 }
runBase4(): SI == { batch: SI := 0; s: SI := 0; t0: SI := 0; t1: SI := 0; i: SI := 0; v: SI := 0;
    for batch: SI in 1..7 repeat { s := 0; t0 := clock(); i := 0;
        while i < 2000000 repeat { v := i + (i+1) + (i+2) + (i+3); s := s + v; i := i + 1 };
        t1 := clock(); print << "B 4 " << batch << " " << (t1-t0) << " " << s << newline }
    0 }

main(): () == { (c0, c1, c2, c3, c4) := makeTargets(); run0(c0); runBase0(); run1(c1); runBase1(); run2(c2); runBase2(); run3(c3); runBase3(); run4(c4); runBase4(); () }
main()
