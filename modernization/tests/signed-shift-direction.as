-- Negative high-level counts select shiftDown with a positive magnitude.
-- No test asks a C signed shift to overflow or to use an out-of-range count.
#include "aldor"
import from MachineInteger, Boolean, String, Character, TextWriter;

negative1(x: MachineInteger): MachineInteger == shift(x, -1);
negative3(x: MachineInteger): MachineInteger == shift(x, -3);
negative8(x: MachineInteger): MachineInteger == shift(x, -8);
positive3(x: MachineInteger): MachineInteger == shift(x, 3);
zeroCount(x: MachineInteger): MachineInteger == shift(x, 0);
variableCount(x: MachineInteger, n: MachineInteger): MachineInteger == shift(x, n);

checks: MachineInteger := 0;
verify(ok: Boolean): () == {
        not ok => error "Signed shift direction failed";
        free checks := checks + 1;
}
verify(negative1(42) = 21);
verify(negative3(40) = 5);
verify(negative8(1024) = 4);
verify(positive3(5) = 40);
verify(zeroCount(42) = 42);
verify(variableCount(40, -3) = 5);
verify(variableCount(5, 3) = 40);
verify(variableCount(42, 0) = 42);
verify(variableCount(0, -8) = 0);
-- Preserve the legacy signed right-shift behavior on the qualified targets.
verify(negative1(-42) = -21);
verify(negative3(-40) = -5);
verify(negative3(-41) = -6);
verify(zeroCount(-42) = -42);
-- The largest valid right count; the left count remains in signed range.
width: MachineInteger := 8 * bytes;
verify(variableCount(1, 1 - width) = 0);
verify(variableCount(variableCount(1, width - 2), 2 - width) = 1);

calls: MachineInteger := 0;
count(): MachineInteger == {free calls := calls + 1; -3;}
verify(variableCount(40, count()) = 5);
verify(calls = 1);
stdout << "Signed shifts PASS=" << checks << " FAIL=0 SKIP=0" << newline;
