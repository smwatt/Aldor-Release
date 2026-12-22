-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
-- Reference identity and retention; broader qualification remains in progress.
#include "aldorstd"
#library GP "generic.ao"
macro Adapt == Generic$GP;
R == Record(left: Integer, right: Integer);
G == Adapt(R);
GF == Adapt(Integer -> Integer);
import from Integer, R, G, GF, Boolean;
import { StoForceGC: () -> (); } from Builtin;
adaptRecord: R -> G == coerce;
extractRecord: G -> R == retract;
recordValue: G == coerce([123456789012345678901234567890, 7]@R);
recordRound(x: R): R == retract(coerce(x)@G);
recordControl(): () == {
    r: R := [123456789012345678901234567890, 7];
    s: R := recordRound r;
    s.left := 987654321098765432109876543210;
    assert(r.left = 987654321098765432109876543210);
    inc: Integer -> Integer == (n: Integer): Integer +-> n + r.right;
    transported: GF := coerce inc;
    recovered: Integer -> Integer := retract transported;
    assert(recovered(1) = 8);
    cycle: Integer := 0;
    while cycle < 3 repeat {
        StoForceGC();
        assert(s.right = 7);
        assert(r.left = s.left);
        assert(recovered(1) = 8);
        cycle := cycle + 1;
    }
}
recordControl();
import from TextWriter, String, Character;
print << "GENERIC-REFERENCE PASS" << newline;
