#include "axllib"

-- Exercise the actual type-directed Literal -> Word/Char-array ABI.
Utf8Transport: with {
        string: Literal -> %;
        bytes: % -> String;
} == add {
        Rep == String;
        string(s: Literal): % == per(s pretend String);
        bytes(s: %): String == rep s;
}

import from Boolean, SingleInteger, Character, String, TextWriter, Utf8Transport;
check(b: Boolean): () == { if not b then error "UNICODE LITERAL FAIL"; }
t: Utf8Transport == "Aé_U01F600__u0041";
s: String == bytes t;
check(#s = 13);
check(ord(s.1) = 65);
check(ord(s.2) = 195); check(ord(s.3) = 169);
check(ord(s.4) = 240); check(ord(s.5) = 159);
check(ord(s.6) = 152); check(ord(s.7) = 128);
check(ord(s.8) = 95); check(ord(s.9) = 117);
check(ord(s.10) = 48); check(ord(s.11) = 48);
check(ord(s.12) = 52); check(ord(s.13) = 49);
u: Utf8Transport == "e_u0301";
d: String == bytes u;
check(#d = 3); check(ord(d.1) = 101);
check(ord(d.2) = 204); check(ord(d.3) = 129);
v: Utf8Transport == "_u0022_u005F_u000A--++";
e: String == bytes v;
check(#e = 7); check(ord(e.1) = 34);
check(ord(e.2) = 95); check(ord(e.3) = 10);
w: Utf8Transport == "_u00017";
f: String == bytes w;
check(#f = 2); check(ord(f.1) = 1); check(ord(f.2) = 55);
print << s << newline;
print << d << newline;
print << s.1 << s.2 << s.3 << s.4 << s.5 << s.6 << s.7;
print << s.8 << s.9 << s.10 << s.11 << s.12 << s.13;
print << newline;
write!(print, s, 1, 3);
write!(print, s, 3, 0);
print << newline;
print << "UNICODE LITERAL PASS" << newline;
