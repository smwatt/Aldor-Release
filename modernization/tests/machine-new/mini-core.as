-- B41.7b — out-of-line Aldor implementation and unchanged digit kernels.
-- Native W=64 integration profile; no new integer/runtime primitive.
-- No Integer/BInt/GMP arithmetic is used by this implementation.
#include "axllib"
-- Use the installed canonical interface. Loading a separately rebuilt copy of
-- machine-new.ao beside AxlLib creates a second nominal interface instance.
import from MachineNew;
import MachineNewScalarOperations from Builtin;
import MachineNewReferenceOperations from Builtin;
import MachineNewGarOperations from Builtin;
import MachineNewArrOperations from Builtin;

Digit: with { fromRaw: NatW -> %; raw: % -> NatW; } == add {
    Rep == NatW;
    fromRaw(x: NatW): % == per x;
    raw(x: %): NatW == rep x;
}
Index: with {
    fromRaw: NatW -> %; raw: % -> NatW;
    0: %; 1: %; next: % -> %; prev: % -> %;
    =: (%,%) -> Bool; ~=: (%,%) -> Bool; <: (%,%) -> Bool;
} == add {
    Rep == NatW;
    fromRaw(x: NatW): % == per x;
    raw(x: %): NatW == rep x;
    0: % == per NatW__Zero();
    1: % == per NatW__One();
    next(x: %): % == per NatW__Add(rep x,NatW__One());
    -- Private callers prove nonzero before decrement and no count overflow.
    prev(x: %): % == per NatW__Sub(rep x,NatW__One());
    (a: %) = (b: %): Bool == NatW__EQ(rep a,rep b) pretend Bool;
    (a: %) ~= (b: %): Bool == NatW__NE(rep a,rep b) pretend Bool;
    (a: %) < (b: %): Bool == NatW__LT(rep a,rep b) pretend Bool;
}

-- B41.7a: managed, non-owning digit spans. Native W=64 integration profile.
-- view requires a valid Gar with at least n digits; subspan checks its extent.
-- Indexed access has the usual span precondition 0 <= i < nDigits(span).
spanLimit(): NatW == {
    u:=NatW__One(); two:=NatW__Add(u,u); four:=NatW__Add(two,two);
    eight:=NatW__Add(four,four);
    NatW__Sub(NatW__Quo(NatW__MaxVal(),eight),u);
}
spanCheckCount(n: Index): () == {
    if NatW__GT(raw(n)$Index,spanLimit()) pretend Bool then error "DigitSpan: capacity overflow";
}
spanProductSize(a: Index,b: Index): Index == {
    spanCheckCount a; spanCheckCount b;
    if NatW__GT(raw(a)$Index,NatW__Sub(spanLimit(),raw(b)$Index)) pretend Bool then
        error "DigitSpan: product capacity overflow";
    fromRaw(NatW__Add(raw(a)$Index,raw(b)$Index))$Index;
}
-- Shared private layout; no public conversion exposes mutable operand storage.
SpanRecord ==> Record(data: Gar,start: Index,count: Index);
DigitSpan: with {
    view: (Gar,Index) -> %;
    nDigits: % -> Index;
    getDigit: (%,Index) -> Digit;
    subspan: (%,Index,Index) -> %;
} == add {
    Rep == SpanRecord;
    import from Rep, Index, Digit;
    view(g: Gar,n: Index): % == {spanCheckCount n; per [g,0$Index,n];}
    nDigits(s: %): Index == (rep s).count;
    getDigit(s: %,i: Index): Digit == {
        r:=rep s;
        k:=NatW__Add(raw(r.start)$Index,raw(i)$Index);
        fromRaw(Gar__Elt(NatW,NatW,r.data,k))$Digit;
    }
    subspan(s: %,i: Index,n: Index): % == {
        r:=rep s;
        if r.count < i then error "DigitSpan: subspan start";
        left:=NatW__Sub(raw(r.count)$Index,raw(i)$Index);
        if NatW__GT(raw(n)$Index,left) pretend Bool then error "DigitSpan: subspan length";
        at:=fromRaw(NatW__Add(raw(r.start)$Index,raw(i)$Index))$Index;
        per [r.data,at,n];
    }
}
MutableDigitSpan: with {
    new: Index -> %;
    -- Precondition: exclusive mutable ownership of valid managed storage.
    fromOwned: (Gar,Index) -> %;
    nDigits: % -> Index;
    getDigit: (%,Index) -> Digit;
    putDigit!: (%,Index,Digit) -> ();
    subspan: (%,Index,Index) -> %;
    readOnly: % -> DigitSpan;
    zero!: % -> ();
    addCarry!: (%,Digit) -> Digit;
    -- Only fresh, caller-owned workspace can reach this accessor. There is
    -- no conversion from a read-only span or published MiniBigInt to this type.
    storage: % -> Gar;
} == add {
    Rep == SpanRecord;
    import from Rep, Index, Digit;
    z ==> NatW__Zero();
    new(n: Index): % == {
        spanCheckCount n;
        per [Gar__New(NatW,NatW,raw(n)$Index,z),0$Index,n];
    }
    fromOwned(g: Gar,n: Index): % == {spanCheckCount n;per [g,0$Index,n];}
    nDigits(s: %): Index == (rep s).count;
    storage(s: %): Gar == (rep s).data;
    getDigit(s: %,i: Index): Digit == {
        r:=rep s;
        k:=NatW__Add(raw(r.start)$Index,raw(i)$Index);
        fromRaw(Gar__Elt(NatW,NatW,r.data,k))$Digit;
    }
    putDigit!(s: %,i: Index,d: Digit): () == {
        r:=rep s;
        k:=NatW__Add(raw(r.start)$Index,raw(i)$Index);
        Gar__Set(NatW,NatW,r.data,k,raw(d)$Digit);
    }
    subspan(s: %,i: Index,n: Index): % == {
        r:=rep s;
        if r.count < i then error "MutableDigitSpan: subspan start";
        left:=NatW__Sub(raw(r.count)$Index,raw(i)$Index);
        if NatW__GT(raw(n)$Index,left) pretend Bool then error "MutableDigitSpan: subspan length";
        at:=fromRaw(NatW__Add(raw(r.start)$Index,raw(i)$Index))$Index;
        per [r.data,at,n];
    }
    readOnly(s: %): DigitSpan == {
        r:=rep s;
        all:=view(r.data,fromRaw(NatW__Add(raw(r.start)$Index,raw(r.count)$Index))$Index)$DigitSpan;
        subspan(all,r.start,r.count)$DigitSpan;
    }
    zero!(s: %): () == {
        i: Index:=0;
        while i < nDigits s repeat {putDigit!(s,i,fromRaw(z)$Digit);i:=next i;}
    }
    addCarry!(s: %,d: Digit): Digit == {
        c:=raw(d)$Digit; i: Index:=0; n:=nDigits s;
        while (NatW__NE(c,z) pretend Bool) and i < n repeat {
            (lo,hi):=Bits64__AddCarry(Bits1__Zero(),raw(getDigit(s,i))$Digit pretend Bits64,c pretend Bits64);
            putDigit!(s,i,fromRaw(lo pretend NatW)$Digit);
            c:=Convert64__ZeroExtend1(hi) pretend NatW; i:=next i;
        }
        fromRaw(c)$Digit;
    }
}

-- All source views must be valid. Classical products require destination
-- storage disjoint from the operands. Exact r=y alias is allowed by this row
-- operation: both current values are loaded before the current store.
-- Only callers that own/validate these Gar views use the storage entry.
-- Splitting storage from the public descriptor entry needs no scratch records.
setAddSMulStorage!(r: Gar,rs: Index,x: Digit,y: Gar,ys: Index,n: Index): Digit == {
    import from Index,Digit;
    xx:=raw(x)$Digit; carry:=NatW__Zero();j: Index:=0;
    while j < n repeat {
        ri:=NatW__Add(raw(rs)$Index,raw(j)$Index);
        yi:=NatW__Add(raw(ys)$Index,raw(j)$Index);
        a:=Gar__Elt(NatW,NatW,r,ri);b:=Gar__Elt(NatW,NatW,y,yi);
        (lo,hi):=Chain64__MulAdd(carry pretend Bits64,a pretend Bits64,xx pretend Bits64,b pretend Bits64);
        Gar__Set(NatW,NatW,r,ri,lo pretend NatW);
        carry:=hi pretend NatW;j:=next j;
    }
    fromRaw(carry)$Digit;
}
setAddSMul!(r: MutableDigitSpan,x: Digit,y: DigitSpan): Digit == {
    import from SpanRecord,Index;
    rr:=r pretend SpanRecord;yy:=y pretend SpanRecord;
    if rr.count ~= yy.count then error "setAddSMul!: unequal spans";
    setAddSMulStorage!(rr.data,rr.start,x,yy.data,yy.start,yy.count);
}

-- One algorithm, with a carry policy resolved once per outer row. The Bool
-- is constant at ordinary callers, and never dispatched inside the digit loop.
mulLoop!(r: MutableDigitSpan,x: DigitSpan,y: DigitSpan,augment?: Bool): Digit == {
    import from DigitSpan,Index;
    if nDigits y < nDigits x then mulRows!(r,y,x,augment?)
    else mulRows!(r,x,y,augment?);
}
-- Choosing views at the call boundary keeps their fields available for scalar
-- replacement. One row algorithm implements both statically selected policies.
mulRows!(r: MutableDigitSpan,xx: DigitSpan,yy: DigitSpan,augment?: Bool): Digit == {
    import from Index,Digit,DigitSpan,MutableDigitSpan;
    nx:=nDigits xx;ny:=nDigits yy;nr:=nDigits r;
    if nx ~= 0$Index then {
        need:=spanProductSize(nx,ny);
        if nr < need then error "mulLoop!: insufficient result capacity";
    }
    if not augment? then zero! r;
    overflow:=NatW__Zero(); i: Index:=0;
    while i < nx repeat {
        row:=subspan(r,i,ny);
        c:=setAddSMul!(row,getDigit(xx,i),yy);
        at:=fromRaw(NatW__Add(raw(i)$Index,raw(ny)$Index))$Index;
        if augment? then {
            left:=fromRaw(NatW__Sub(raw(nr)$Index,raw(at)$Index))$Index;
            tail:=subspan(r,at,left);
            beyond:=addCarry!(tail,c);
            overflow:=NatW__Add(overflow,raw(beyond)$Digit);
        }
        else putDigit!(r,at,c);
        i:=next i;
    }
    fromRaw(overflow)$Digit;
}
setMul!(r: MutableDigitSpan,x: DigitSpan,y: DigitSpan): () == {
    ignore:=mulLoop!(r,x,y,false);
}
-- Returns overflow beyond the supplied destination; never silently drops it.
-- If r has nr digits, original(r)+x*y = updated(r)+returnValue*B^nr.
augAddMul!(r: MutableDigitSpan,x: DigitSpan,y: DigitSpan): Digit ==
    mulLoop!(r,x,y,true);

MiniBigIntCore: with {
    fromIntW: IntW -> %;
    -- Exact signed two-word result, high word first; native W=64 profile.
    -- Cold representation/result boundaries; callers establish preconditions.
    heapFromIntW: IntW -> %;
    heapFromDoubleWord: (NatW,NatW) -> %;
    addNonImmediate: (%,%) -> %;
    multiplyNonImmediate: (%,%) -> %;
    -- Test construction copies the source; published values remain immutable.
    fromDigits: (Bool, Arr, Index) -> %;
    negative?: % -> Bool;
    nDigits: % -> Index;
    getDigit: (%, Index) -> Digit;
} == add {
    Rep == Box$MachineNew;
    import from Digit, Index;
    z ==> NatW__Zero();
    u ==> NatW__One();
    two ==> NatW__Add(u,u);
    eq(a: NatW,b: NatW): Bool == NatW__EQ(a,b) pretend Bool;
    lt(a: NatW,b: NatW): Bool == NatW__LT(a,b) pretend Bool;
    small?(x: %): Bool == IsBoxIData(rep x);
    smallValue(x: %): IntW == UnboxIData(rep x) pretend IntW;
    magnitude(x: IntW): NatW == {
        b := x pretend NatW;
        if IntW__IsNeg(x) pretend Bool then NatW__Sub(z,b) else b;
    }
    negative?(x: %): Bool == {
        if small? x then return IntW__IsNeg(smallValue x) pretend Bool;
        h := Gar__Header(NatW,NatW,UnboxGar(rep x));
        notZero := NatW__NE(NatW__Rem(h,two),z);
        notZero pretend Bool;
    }
    nDigits(x: %): Index == {
        if small? x then return fromRaw(if eq(magnitude smallValue x,z) then z else u)$Index;
        fromRaw(NatW__Quo(Gar__Header(NatW,NatW,UnboxGar(rep x)),two))$Index;
    }
    getDigit(x: %,i: Index): Digit == {
        if small? x then return fromRaw(if eq(raw(i)$Index,z) then magnitude smallValue x else z)$Digit;
        fromRaw(Gar__Elt(NatW,NatW,UnboxGar(rep x),raw(i)$Index))$Digit;
    }
    putDigit!(a: Gar,i: Index,d: Digit): () == {
        Gar__Set(NatW,NatW,a,raw(i)$Index,raw(d)$Digit);
    }
    -- Gar header packs the nonnegative count and sign; the tail contains
    -- base-2^W digits, least significant first. BoxGar retains managed storage.
    -- Owned magnitude words are normalized and already known not to fit IData.
    heapFromWords(lo: NatW,hi: NatW,neg: Bool): % == {
        n:=if eq(hi,z) then u else two;
        a:=Gar__New(NatW,NatW,n,z);
        Gar__Set(NatW,NatW,a,z,lo);
        if not eq(hi,z) then Gar__Set(NatW,NatW,a,u,hi);
        Gar__SetHeader(NatW,NatW,a,NatW__Add(NatW__Mul(n,two),if neg then u else z));
        per BoxGar a;
    }
    heapFromIntW(x: IntW): % == heapFromWords(magnitude x,z,IntW__IsNeg(x) pretend Bool);
    -- Signed two-word two's-complement result. No recomputation, temporary
    -- BigInts or signed negation; even the minimum double word is safe.
    heapFromDoubleWord(hi: NatW,lo: NatW): % == {
        neg:=IntW__IsNeg(hi pretend IntW) pretend Bool;
        if neg then {
            hi:=NatW__Add(NatW__Sub(NatW__MaxVal(),hi),if eq(lo,z) then u else z);
            lo:=NatW__Sub(z,lo);
        }
        heapFromWords(lo,hi,neg);
    }
    finish(a: Gar,n: Index,neg: Bool): % == {
        while n ~= 0$Index repeat {
            last := prev n;
            if not eq(Gar__Elt(NatW,NatW,a,raw(last)$Index),z) then break;
            n := last;
        }
        if n = 0$Index then return fromIntW(IntW__Zero());
        if n = 1$Index then {
            d := Gar__Elt(NatW,NatW,a,z);
            x := (if neg then NatW__Sub(z,d) else d) pretend IntW;
            if (IntW__IsNeg(x) pretend Bool) = neg then {
                (b,valid):=TryBoxIData(x pretend Word);
                if valid then return per b;
            }
        }
        header := NatW__Add(NatW__Mul(raw(n)$Index,two),if neg then u else z);
        Gar__SetHeader(NatW,NatW,a,header);
        per BoxGar(a);
    }
    fromIntW(x: IntW): % == {
        (b,valid):=TryBoxIData(x pretend Word);
        if valid then per b else heapFromIntW x;
    }
    fromDigits(neg: Bool,a: Arr,n: Index): % == {
        b := Gar__New(NatW,NatW,raw(n)$Index,z);
        i: Index := 0;
        while i < n repeat {
            Gar__Set(NatW,NatW,b,raw(i)$Index,Arr__Elt(NatW,a,raw(i)$Index));
            i := next i;
        }
        finish(b,n,neg);
    }
    -- Box validation is an operand-preparation operation. The storage loops
    -- consume typed Gar values; they never rediscover a Box on each digit.
    heapDigit(a: Gar,i: Index): Digit ==
        fromRaw(Gar__Elt(NatW,NatW,a,raw(i)$Index))$Digit;
    heapSize(a: Gar): Index ==
        fromRaw(NatW__Quo(Gar__Header(NatW,NatW,a),two))$Index;
    compareStorage(a: Gar,na: Index,b: Gar,nb: Index): IntW == {
        if na < nb then return IntW__Neg(IntW__One());
        if nb < na then return IntW__One();
        while na ~= 0$Index repeat {
            na := prev na;
            x := raw(heapDigit(a,na))$Digit; y := raw(heapDigit(b,na))$Digit;
            if lt(x,y) then return IntW__Neg(IntW__One());
            if lt(y,x) then return IntW__One();
        }
        IntW__Zero();
    }
    compareMag(a: %,b: %): IntW == {
        na := nDigits a; nb := nDigits b;
        if na < nb then return IntW__Neg(IntW__One());
        if nb < na then return IntW__One();
        if na = 0$Index then return IntW__Zero();
        -- A one-digit value may use either representation. Larger canonical
        -- magnitudes must be heap values, so validate their storage once.
        if na = 1$Index then {
            x := raw(getDigit(a,0$Index))$Digit;
            y := raw(getDigit(b,0$Index))$Digit;
            if lt(x,y) then return IntW__Neg(IntW__One());
            if lt(y,x) then return IntW__One();
            return IntW__Zero();
        }
        compareStorage(UnboxGar(rep a),na,UnboxGar(rep b),nb);
    }
    addDigits(a: Digit,b: Digit,carry: Bits1): (Digit,Bits1) == {
        (d,c) := Bits64__AddCarry(carry,raw(a)$Digit pretend Bits64,raw(b)$Digit pretend Bits64);
        (fromRaw(d pretend NatW)$Digit,c);
    }
    subDigits(a: Digit,b: Digit,borrow: Bits1): (Digit,Bits1) == {
        (d,c) := Bits64__SubBorrow(borrow,raw(a)$Digit pretend Bits64,raw(b)$Digit pretend Bits64);
        (fromRaw(d pretend NatW)$Digit,c);
    }
    addTail!(out: Gar,a: Gar,k: Index,n: Index,c: Bits1): Bits1 == {
        while k < n repeat {
            (d,c1) := addDigits(heapDigit(a,k),fromRaw(z)$Digit,c);
            putDigit!(out,k,d); c := c1; k := next k;
        }
        c;
    }
    subTail!(out: Gar,a: Gar,k: Index,n: Index,c: Bits1): Bits1 == {
        while k < n repeat {
            (d,c1) := subDigits(heapDigit(a,k),fromRaw(z)$Digit,c);
            putDigit!(out,k,d); c := c1; k := next k;
        }
        c;
    }
    addHeap(a: Gar,na: Index,b: Gar,nb: Index,neg: Bool): % == {
        -- Precondition na >= nb. Both prefix operands exist, then only A
        -- remains. These separate ranges prove each access is in bounds.
        out := Gar__New(NatW,NatW,raw(next na)$Index,z);
        c: Bits1 := Bits1__Zero(); k: Index := 0;
        while k < nb repeat {
            (d,c1) := addDigits(heapDigit(a,k),heapDigit(b,k),c);
            putDigit!(out,k,d); c := c1; k := next k;
        }
        c := addTail!(out,a,k,na,c);
        Gar__Set(NatW,NatW,out,raw(na)$Index,Convert64__ZeroExtend1(c) pretend NatW);
        finish(out,next na,neg);
    }
    addSmall(a: Gar,n: Index,b: Digit,neg: Bool): % == {
        -- A is a nonzero canonical heap magnitude; its first digit exists.
        out := Gar__New(NatW,NatW,raw(next n)$Index,z);
        (d,c) := addDigits(heapDigit(a,0$Index),b,Bits1__Zero());
        putDigit!(out,0$Index,d);
        c := addTail!(out,a,1$Index,n,c);
        Gar__Set(NatW,NatW,out,raw(n)$Index,Convert64__ZeroExtend1(c) pretend NatW);
        finish(out,next n,neg);
    }
    subHeap(a: Gar,na: Index,b: Gar,nb: Index,neg: Bool): % == {
        -- Precondition |a| > |b|. Borrow is arithmetic, never an Index.
        out := Gar__New(NatW,NatW,raw(na)$Index,z);
        c: Bits1 := Bits1__Zero(); k: Index := 0;
        while k < nb repeat {
            (d,c1) := subDigits(heapDigit(a,k),heapDigit(b,k),c);
            putDigit!(out,k,d); c := c1; k := next k;
        }
        c := subTail!(out,a,k,na,c);
        finish(out,na,neg);
    }
    subSmall(a: Gar,n: Index,b: Digit,neg: Bool): % == {
        out := Gar__New(NatW,NatW,raw(n)$Index,z);
        (d,c) := subDigits(heapDigit(a,0$Index),b,Bits1__Zero());
        putDigit!(out,0$Index,d);
        c := subTail!(out,a,1$Index,n,c);
        finish(out,n,neg);
    }
    addMag(a: %,b: %,neg: Bool): % == {
        -- The public immediate/immediate path has already returned.
        if small? a then {
            bb := UnboxGar(rep b);
            return addSmall(bb,heapSize bb,fromRaw(magnitude smallValue a)$Digit,neg);
        }
        aa := UnboxGar(rep a); na := heapSize aa;
        if small? b then
            return addSmall(aa,na,fromRaw(magnitude smallValue b)$Digit,neg);
        bb := UnboxGar(rep b); nb := heapSize bb;
        if na < nb then addHeap(bb,nb,aa,na,neg) else addHeap(aa,na,bb,nb,neg);
    }
    subMag(a: %,b: %,neg: Bool): % == {
        -- Callers prove strict |a| > |b| and not both immediate. Canonical
        -- a must therefore be heap-backed. Exact cancellation returns earlier.
        aa := UnboxGar(rep a); na := heapSize aa;
        if small? b then
            return subSmall(aa,na,fromRaw(magnitude smallValue b)$Digit,neg);
        bb := UnboxGar(rep b); nb := heapSize bb;
        subHeap(aa,na,bb,nb,neg);
    }

    addNonImmediate(a: %,b: %): % == {
        sa := negative? a; sb := negative? b;
        if sa = sb then return addMag(a,b,sa);
        c := compareMag(a,b);
        if IntW__IsZero(c) pretend Bool then return fromIntW(IntW__Zero());
        if IntW__IsNeg(c) pretend Bool then subMag(b,a,sb) else subMag(a,b,sa);
    }
    multiplyHeap(a: Gar,na: Index,b: Gar,nb: Index,neg: Bool): % == {
        import from MutableDigitSpan,DigitSpan;
        n:=spanProductSize(na,nb);
        g:=Gar__New(NatW,NatW,raw(n)$Index,z);
        out:=fromOwned(g,n)$MutableDigitSpan;
        aa:=view(a,na)$DigitSpan;bb:=view(b,nb)$DigitSpan;
        setMul!(out,aa,bb);
        finish(storage(out),n,neg);
    }
    multiplySmall(a: Gar,na: Index,b: Digit,neg: Bool): % == {
        import from MutableDigitSpan,DigitSpan;
        n:=spanProductSize(na,1$Index);
        g:=Gar__New(NatW,NatW,raw(n)$Index,z);
        out:=fromOwned(g,n)$MutableDigitSpan;zero! out;
        c:=setAddSMulStorage!(g,0$Index,b,a,0$Index,na);
        putDigit!(out,na,c)$MutableDigitSpan;
        finish(storage(out),n,neg);
    }

    multiplyNonImmediate(a: %,b: %): % == {
        na:=nDigits a; nb:=nDigits b;
        if na=0$Index or nb=0$Index then return fromIntW(IntW__Zero());
        neg:=negative?(a) ~= negative?(b);
        if small? a then return multiplySmall(UnboxGar(rep b),nb,fromRaw(magnitude smallValue a)$Digit,neg);
        if small? b then return multiplySmall(UnboxGar(rep a),na,fromRaw(magnitude smallValue b)$Digit,neg);
        multiplyHeap(UnboxGar(rep a),na,UnboxGar(rep b),nb,neg);
    }
}
