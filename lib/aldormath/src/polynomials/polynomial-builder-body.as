---- polynomial-builder-body.as: Shared mutable builder over immutable values.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

-- Reincluded inside the distinct dense and sparse builder domains. R, E, P
-- and replace are bound by that constructor; no mutable polynomial is exposed.
    Rep == Record(value: P);
    import from Rep, P, R;
    new(): % == per [0];
    new(p: P): % == per [p];
    clear!(b: %): () == { rep(b).value := 0; }
    build!(b: %): P == { p := rep(b).value; clear! b; p; }
    coeff(b: %, k: E): R == coeff(rep(b).value, k)$P;
    setCoeff!(b: %, k: E, c: R): () == {
        rep(b).value := replace(rep(b).value, k, c);
    }
    addCoeff!(b: %, k: E, c: R): () == {
        setCoeff!(b, k, coeff(b, k) + c);
    }
    add!(b: %, p: P): () == { rep(b).value := rep(b).value + p; }
    sub!(b: %, p: P): () == { rep(b).value := (rep(b).value - p)@P; }
    addMultiple!(b: %, c: R, p: P): () == { add!(b, c * p); }
