-- Storage/optimization exercise only: select one of two existing digits.
#include "axllib"
#include "storage.as"
StorageKernels: with {
    direct!: (NewArray(Digit), NewArray(Digit), NewArray(Digit), Index, Index) -> ();
    spans!: (DigitSpan, DigitSpan, DigitSpanRW) -> ();
    views!: (NewArray(Digit), NewArray(Digit), NewArray(Digit), Index, Index) -> ();
} == add {
    import from Index, Digit, NewArray(Digit), DigitSpan, DigitSpanRW;
    inline from Index, Digit, NewArray(Digit), DigitSpan, DigitSpanRW;
    direct!(a: NewArray(Digit), b: NewArray(Digit), c: NewArray(Digit),
            first: Index, last: Index): () == {
        i := first;
        while i < last repeat {
            x := elt(a,i); y := elt(b,i);
            set!(c,i,if x < y then y else x);
            i := next i;
        }
    }
    -- Preconditions: equal absolute bounds; initialized inputs. Exact aliases
    -- are safe (both operands are read before each store); shifted overlap
    -- follows ordinary forward traversal, without snapshot semantics.
    spans!(a: DigitSpan, b: DigitSpan, c: DigitSpanRW): () == {
        i := start c; last := limit c;
        while i < last repeat {
            x := elt(a,i); y := elt(b,i);
            set!(c,i,if x < y then y else x);
            i := next i;
        }
    }
    views!(a: NewArray(Digit), b: NewArray(Digit), c: NewArray(Digit),
           first: Index, last: Index): () == {
        aw: DigitSpanRW := span(a);
        ar: DigitSpan := coerce(aw);
        br: DigitSpan := span(b);
        cw: DigitSpanRW := span(c);
        asub := subspan(ar,first,last);
        bsub := subspan(br,first,last);
        csub := subspan(cw,first,last);
        spans!(asub,bsub,csub);
    }
}
