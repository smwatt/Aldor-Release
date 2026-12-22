-- Native entries for generated-code inspection and allocation measurements.
#include "axllib"
#include "storage.as"
#library AccessKernel "access-kernel.ao"
import from AccessKernel;
import from Index, Digit, Nat, NewArray(Digit), DigitSpan, DigitSpanRW, StorageKernels;
inline from Index, Digit, Nat, NewArray(Digit), DigitSpan, DigitSpanRW, StorageKernels;
export {
    storageIndex: (Index, Int) -> Index;
    storageDifference: (Index, Index) -> Int;
    storageDigit: Digit -> Nat;
    storageNew: Nat -> NewArray(Digit);
    storageLength: NewArray(Digit) -> Nat;
    storageGet: (NewArray(Digit), Index) -> Digit;
    storagePut: (NewArray(Digit), Index, Digit) -> Digit;
    storageWhole: NewArray(Digit) -> DigitSpanRW;
    storageSlice: (DigitSpanRW, Index, Index) -> DigitSpanRW;
    storageReadOnly: DigitSpanRW -> DigitSpan;
    storageArrayKernel: (NewArray(Digit), NewArray(Digit), NewArray(Digit), Index, Index) -> ();
    storageSpanKernel: (DigitSpan, DigitSpan, DigitSpanRW) -> ();
    storageViewKernel: (NewArray(Digit), NewArray(Digit), NewArray(Digit), Index, Index) -> ();
} to Foreign C;
storageIndex(i: Index, d: Int): Index == i+d;
storageDifference(i: Index, j: Index): Int == i-j;
storageDigit(d: Digit): Nat == coerce(d);
storageNew(n: Nat): NewArray(Digit) == new(n);
storageLength(a: NewArray(Digit)): Nat == length(a);
storageGet(a: NewArray(Digit), i: Index): Digit == elt(a,i);
storagePut(a: NewArray(Digit), i: Index, d: Digit): Digit == set!(a,i,d);
storageWhole(a: NewArray(Digit)): DigitSpanRW == span(a);
storageSlice(s: DigitSpanRW, first: Index, last: Index): DigitSpanRW == subspan(s,first,last);
storageReadOnly(s: DigitSpanRW): DigitSpan == coerce(s);
storageArrayKernel(a: NewArray(Digit), b: NewArray(Digit), c: NewArray(Digit), first: Index, last: Index): () ==
    direct!(a,b,c,first,last);
storageSpanKernel(a: DigitSpan, b: DigitSpan, c: DigitSpanRW): () == spans!(a,b,c);
storageViewKernel(a: NewArray(Digit), b: NewArray(Digit), c: NewArray(Digit), first: Index, last: Index): () ==
    views!(a,b,c,first,last);
