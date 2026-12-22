---- packed-word.as: Private exact packed-exponent word kernels.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldorstd"

-- Natural is an exact reference word, not the selected finite representation.
-- The first tuple component occupies the least significant lane. Ordering
-- adapters and the public PackedExponentVector constructor remain separate.
PackedWordKernel(n: Natural, d: Natural, width: Nat): with {
    pack: Tuple Natural -> Natural;
    component: (Natural, Nat) -> Natural;
    grade: Natural -> Natural;
    valid?: Natural -> Bool;
    sum: (Natural, Natural) -> Natural;
    difference: (Natural, Natural) -> Partial Natural;
    divides?: (Natural, Natural) -> Bool;
    inf: (Natural, Natural) -> Natural;
    sup: (Natural, Natural) -> Natural;
} == add {
    import from Natural, Nat, SingleInteger, Tuple Natural, Partial Natural;
#include "packing-geometry.as"
    ;

    local b: Nat;
    local g: Nat;
    local total: Nat;
    (b, g, total) := packingGeometry(n, d, width);
    local fields: Nat == total - g;
    local ones(k: Nat): Natural == shiftUp(1, k) - 1;
    local mask: Natural == ones fields;
    local lane: Natural == if b = 0 or n = 0 then 0 else ones b;
    local unit: Natural == if lane = 0 then 0 else mask quo lane;
    local high: Natural == if b = 0 then 0 else shiftUp(unit, b - 1);
    local bound: Natural == d * unit;

    -- Set each lane's high bit exactly when its unsigned x lane is below y.
    -- Setting the minuend high bits prevents borrows between adjacent lanes.
    local less(x: Natural, y: Natural): Natural == {
        local t: Natural := (x \/ high) - (y /\ xor(mask, high));
        ((xor(mask, x) /\ y) \/
            (xor(mask, xor(x, y)) /\ xor(mask, t))) /\ high;
    }

    -- Fold pairs of blocks, doubling their width each time. No component loop;
    -- non-power-of-two counts keep the final partial low block in the mask.
    local sumLanes(x: Natural): Natural == {
        b = 0 or fields = 0 => 0;
        local k: Nat := b;
        while k < fields repeat {
            local block: Natural := ones k;
            if k >= fields - k then return (x /\ block) + shiftDown(x, k);
            -- Here 2*k < fields, so these native count operations cannot wrap.
            local period: Nat := k + k;
            local rest: Nat := fields rem period;
            local whole: Nat := fields - rest;
            local selection: Natural := (ones(whole) quo ones(period)) * block;
            if rest ~= 0 then
                selection := selection + shiftUp(ones(min(rest, k)), whole);
            x := (x /\ selection) + (shiftDown(x, k) /\ selection);
            k := period;
        }
        x;
    }

    local publish(x: Natural): Natural == x + shiftUp(sumLanes x, fields);
    valid?(x: Natural): Bool == {
        shiftDown(x, total) ~= 0 => false;
        local low: Natural := x /\ mask;
        less(bound, low) ~= 0 => false;
        shiftDown(x, fields) = sumLanes low;
    }
    local check!(x: Natural): () == {
        if not valid? x then error "Packed exponent: invalid packed word";
    }

    pack(values: Tuple Natural): Natural == {
        coerce(coerce(length values)$Nat)$Natural ~= n =>
            error "Packed exponent: component count";
        local value: Natural := 0;
        local degree: Natural := 0;
        local offset: Nat := 0;
        for i in 1..length values repeat {
            local v: Natural := element(values, i);
            if v > d then error "Packed exponent: component overflow";
            value := value + shiftUp(v, offset);
            degree := degree + v;
            offset := offset + b;
        }
        value + shiftUp(degree, fields);
    }
    component(x: Natural, i: Nat): Natural == {
        check! x;
        coerce(i)$Natural >= n => error "Packed exponent: component index";
        -- Geometry proves i*b < fields when b>0; b=0 returns zero directly.
        b = 0 => 0;
        shiftDown(x, i*b) /\ lane;
    }
    grade(x: Natural): Natural == { check! x; shiftDown(x, fields); }

    sum(x: Natural, y: Natural): Natural == {
        check! x; check! y;
        local a: Natural := x /\ mask;
        local c: Natural := y /\ mask;
        local s: Natural := a + c;
        local carry: Natural := ((a /\ c) \/
            ((a \/ c) /\ xor(mask, s /\ mask))) /\ high;
        if carry ~= 0 or less(bound, s /\ mask) ~= 0 then
            error "Packed exponent: component overflow";
        x + y;
    }
    difference(x: Natural, y: Natural): Partial Natural == {
        check! x; check! y;
        less(x /\ mask, y /\ mask) ~= 0 => undefined;
        coerce(x - y)$Partial(Natural);
    }
    divides?(x: Natural, y: Natural): Bool == {
        check! x; check! y;
        less(y /\ mask, x /\ mask) = 0;
    }
    local selectLanes(x: Natural, y: Natural): (Natural, Natural) == {
        local a: Natural := x /\ mask;
        local c: Natural := y /\ mask;
        local flags: Natural := less(a, c);
        local take: Natural := if b = 0 then 0 else
            shiftUp(flags, 1) - shiftDown(flags, b - 1);
        ((a /\ take) \/ (c /\ xor(mask, take)),
         (c /\ take) \/ (a /\ xor(mask, take)));
    }
    inf(x: Natural, y: Natural): Natural == {
        check! x; check! y;
        (lo, hi) := selectLanes(x, y);
        publish lo;
    }
    sup(x: Natural, y: Natural): Natural == {
        check! x; check! y;
        (lo, hi) := selectLanes(x, y);
        publish hi;
    }
}
