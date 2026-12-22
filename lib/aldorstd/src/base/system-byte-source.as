---- system-byte-source.as: Internal binary input through existing runtime hooks.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldorstd"

-- Internal support, not the final public reader or random-generator hierarchy.
-- Prime-field verification selects the operating system's random byte source.
StdByteSource: with {
    open: String -> %;
    byte!: % -> Nat;
        ++: Returns one byte in 0..255; closes and errors on EOF/read failure.
    close!: % -> ();
        ++: Idempotent. All aliases share the closed state.
} == add {
    Rep == Record(stream: Pointer, active?: Bool);
    import from Rep, Pointer, String, SingleInteger, Nat;
    import {
        fiFopen: (String, String) -> Pointer;
        fiFgetc: Pointer -> SingleInteger;
        fiFclose: Pointer -> SingleInteger;
    } from Foreign C;

    open(path: String): % == {
        stream := fiFopen(path, "rb");
        nil? stream => error "Byte source: cannot open input";
        per [stream, true];
    }
    close!(source: %): () == {
        if rep(source).active? then {
            status := fiFclose rep(source).stream;
            rep(source).active? := false;
            rep(source).stream := nil;
            if status ~= 0 then error "Byte source: close failed";
        }
    }
    byte!(source: %): Nat == {
        not rep(source).active? => error "Byte source: closed";
        value := fiFgetc rep(source).stream;
        if value < 0 or value > 255 then {
            close! source;
            error "Byte source: end of input or read failure";
        }
        coerce(value)$Nat;
    }
}
