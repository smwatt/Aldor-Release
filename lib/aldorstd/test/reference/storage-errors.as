#include "axllib"
#include "storage.as"
import from CommandLine, Array(String), String, SingleInteger, Nat, Index, Digit;
import from NewArray(Digit), DigitSpan, DigitSpanRW;
import { SizeOfWord: () -> SingleInteger; } from Builtin;
idx(n: SingleInteger): Index == coerce(coerce(n)$Nat)$Index;
a: NewArray(Digit) := new(8@Nat);
s: DigitSpan := span(a,idx 2,idx 6);
w: DigitSpanRW := span(a,idx 2,idx 6);
mode := (arguments$CommandLine).1;
if mode = "array-capacity" then {
    a := new(max@Nat);
}
else if mode = "array-bytes" then {
    bytes: Nat := (max$Int)@Int pretend Nat;
    a := new(bytes quo coerce(SizeOfWord())$Nat);
}
else if mode = "ro-reversed" then { s := span(a,idx 5,idx 4); }
else if mode = "rw-reversed" then { w := span(a,idx 5,idx 4); }
else if mode = "ro-limit" then { s := span(a,idx 0,idx 9); }
else if mode = "rw-limit" then { w := span(a,idx 0,idx 9); }
else if mode = "ro-empty-outside" then { s := span(a,idx 9,idx 9); }
else if mode = "rw-empty-outside" then { w := span(a,idx 9,idx 9); }
else if mode = "ro-sub-left" then { s := subspan(s,idx 1,idx 4); }
else if mode = "rw-sub-left" then { w := subspan(w,idx 1,idx 4); }
else if mode = "ro-sub-right" then { s := subspan(s,idx 3,idx 7); }
else if mode = "rw-sub-right" then { w := subspan(w,idx 3,idx 7); }
else if mode = "ro-sub-reversed" then { s := subspan(s,idx 5,idx 4); }
else if mode = "rw-sub-reversed" then { w := subspan(w,idx 5,idx 4); }
else if mode = "ro-sub-empty-outside" then { s := subspan(s,idx 7,idx 7); }
else if mode = "rw-sub-empty-outside" then { w := subspan(w,idx 7,idx 7); }
else if mode = "ro-high" then { s := span(a,0@Index,(max@Nat)::Index); }
else if mode = "rw-high" then { w := span(a,0@Index,(max@Nat)::Index); }
else error "unknown storage error case";
print << "UNEXPECTED SUCCESS" << newline;
