---- number-scan.as: Common Aldor numeric lexing. Positions are 1-based;
---- limits are exclusive.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Common Aldor numeric lexing. Positions are 1-based; limits are exclusive.
-- No scanner state, numeric allocation, or host-language number conversion.
#include "axllib"

NumberSyntax: with {
    digitValue: Character -> SingleInteger;
    digitCharacter: SingleInteger -> Character;
    checkRadix: SingleInteger -> ();
    advance: (String, SingleInteger) -> SingleInteger;
    advance: (String, SingleInteger, SingleInteger) -> SingleInteger;
    +++ Bound the historical ScanBInt decimal prefix, without converting it.
    +++ Cached length must equal #text. Positions are1-based/exclusive. Accept
    +++ ASCII whitespace and an optional minus; radix prefixes, plus and
    +++ underscores stop this legacy token. Return token start, first unconsumed
    +++ position and whether a decimal digit occurred. Preserve text; allocate
    +++ nothing. Error "number: invalid input position" for an invalid position.
    decimalPrefix:(text:String,position:SingleInteger,cachedLength:SingleInteger)
                   ->(first:SingleInteger,next:SingleInteger,hasDigits?:Boolean);
    -- negative, radix, digits-start, digits-limit, fractional digit count,
    -- radix exponent, first unconsumed position, floating syntax?
    lex: (String, SingleInteger) ->
        (Boolean,SingleInteger,SingleInteger,SingleInteger,
         SingleInteger,SingleInteger,SingleInteger,Boolean);
} == add {
    import from Boolean, Character, SingleInteger, String;
    digitValue(c: Character): SingleInteger == {
        c >= char "0" and c <= char "9" => ord(c)-ord(char "0");
        c >= char "A" and c <= char "Z" => ord(c)-ord(char "A")+10;
        -1;
    }
    digitCharacter(n: SingleInteger): Character == {
        if n < 0 or n >= 36 then error "number: invalid digit";
        char(if n < 10 then ord(char "0")+n else ord(char "A")+n-10);
    }
    checkRadix(r: SingleInteger): () ==
        if r < 2 or r > 36 then error "number: radix must be 2..36";
    space?(c: Character): Boolean ==
        c = char " " or ord(c) = 9 or ord(c) = 10 or ord(c) = 13 or
        ord(c) = 11 or ord(c) = 12;
    at(s: String, i: SingleInteger, n: SingleInteger): Character ==
        if i <= n then s.i else char 0;
    advance(s: String, i: SingleInteger): SingleInteger == advance(s,i,#s);
    advance(s: String, i: SingleInteger, n: SingleInteger): SingleInteger == {
        i := i+1;
        while i <= n and s.i = char "__" repeat {
            i := i+1;
            while i <= n and space?(s.i) repeat i := i+1;
            if i > n then error "number: unfinished continuation";
        }
        i;
    }
    decimal?(c: Character): Boolean == c >= char "0" and c <= char "9";
    radixDigit?(c: Character): Boolean == digitValue(c) >= 0;
    decimalPrefix(s:String,pos:SingleInteger,n:SingleInteger):(SingleInteger,SingleInteger,Boolean)=={
        if pos<1 or pos>n+1 then error "number: invalid input position";
        i:=pos;while i<=n and space?(s.i) repeat i:=i+1;
        first:=i;if i<=n and s.i=char "-" then i:=i+1;
        begin:=i;while i<=n and decimal?(s.i) repeat i:=i+1;
        (first,i,i>begin);
    }
    lex(s: String, pos: SingleInteger):
        (Boolean,SingleInteger,SingleInteger,SingleInteger,
         SingleInteger,SingleInteger,SingleInteger,Boolean) == {
        n := #s;
        if pos < 1 or pos > n+1 then error "number: invalid input position";
        i := pos;
        while i <= n and space?(s.i) repeat i := i+1;
        neg: Boolean := false;
        signed: Boolean := false;
        if at(s,i,n) = char "+" or at(s,i,n) = char "-" then {
            neg := s.i = char "-"; signed := true; i := advance(s,i,n);
        }
        first := i;
        -- Read a possible decimal radix prefix without overflowing a counter.
        r: SingleInteger := 0;
        while decimal?(at(s,i,n)) repeat {
            if r <= 36 then r := r*10+digitValue(s.i);
            i := advance(s,i,n);
        }
        explicit?: Boolean := at(s,i,n) = char "r";
        if explicit? then {
            if i = first then error "number: missing radix";
            checkRadix r;
            i := advance(s,i,n);
            -- Historical general-input scanners also accept 16r-FF.
            if at(s,i,n) = char "+" or at(s,i,n) = char "-" then {
                if signed then error "number: repeated sign";
                neg := s.i = char "-"; i := advance(s,i,n);
            }
            first := i;
        }
        else { r := 10; i := first; }
        nd: SingleInteger := 0; frac: SingleInteger := 0;
        point?: Boolean := false;
        while radixDigit?(at(s,i,n)) and (explicit? or decimal?(at(s,i,n))) repeat {
            if digitValue(s.i) >= r then error "number: digit outside radix";
            nd := nd+1; i := advance(s,i,n);
        }
        if at(s,i,n) = char "." and at(s,i+1,n) ~= char "." then {
            point? := true; i := advance(s,i,n);
            while radixDigit?(at(s,i,n)) and (explicit? or decimal?(at(s,i,n))) repeat {
                if digitValue(s.i) >= r then error "number: digit outside radix";
                nd := nd+1; frac := frac+1; i := advance(s,i,n);
            }
        }
        if nd = 0 then error "number: missing digits";
        limit := i;
        exp: SingleInteger := 0;
        exponent?: Boolean := at(s,i,n) = char "e" or at(s,i,n) = char "E";
        if exponent? then {
            i := advance(s,i,n);
            eneg: Boolean := false;
            if at(s,i,n) = char "+" or at(s,i,n) = char "-" then {
                eneg := s.i = char "-"; i := advance(s,i,n);
            }
            if not decimal?(at(s,i,n)) then error "number: missing exponent";
            -- Beyond input length + 20000, cancellation by fractional digits
            -- cannot bring a Float128 exponent into its representable range.
            bound := n+20000;
            while decimal?(at(s,i,n)) repeat {
                d := digitValue(s.i);
                if exp <= (bound-d) quo 10 then exp := exp*10+d;
                else exp := bound;
                i := advance(s,i,n);
            }
            if eneg then exp := -exp;
        }
        (neg,r,first,limit,frac,exp,i,point? or exponent?);
    }
}
