# Associated builder captured extent — current-only diagnostic

bcapture.as is a small independent ordinary-Type domain-constructor case.
MakeBuilder(T,V,extent) must return extent through count(). Container(T) exports
that associated domain with extent3. At old LIB compiler sourcef480, ClangLo Q0
native compiles/links, then prints a different number and an explicit error.
Halt can return exit0; exact output/diagnostics are the oracle, not process status.
No mathematical category, custom storage/tag, Partial or natural DataType is used.

This came from the new Vector builder source: the associated wrapper's Nat
extent contains an uninitialized-looking value and its first allocation rejects
capacity. Actual value-only Vector checks pass22 native/interpreter at Q0,
which does not qualify its builder or complete frozen Vector contract.
An eager local count, private parameter renaming and source-level interface
variants did not repair the runtime problem; these are rejected experiments.

No compiler fix or inherited/new-REP attribution is made. Recheck against the
new accepted REP matched compiler/runtime/bootstrap/Std/Math closure before
further diagnosis. Direct source/diagnostic handoff is sent to REP1, whose
value/entry/capture work may cross this boundary. Preserve ordinary Type and
private constructor semantics; no library signature/representation workaround.

Compile in an own scratch directory with source-matched products:

    "$ALDORROOT/bin/aldor" -laldorstd -laxllib -Q0 -Fao -Fx=bcapture bcapture.as

Expected stdout is exactly `captured 3` with no exception. Q3/interpreter and
matched sealed controls have not yet run at this precise reduced boundary.

## New matching REP closure

Accepted d180/8f ClangLo compilerSHA f921ddef62d74f60c8a265719ca1e25d6b18edc86eda601384cee02297000388
and matching bootstrap/Std/Math reproduce the failure at Q0/Q3 native/interpreter.
Q0 native/interpreter print12884968856/5812; Q3 print12884969960/4880. All then
emit the explicit mismatch and RuntimeError/Halt, despite exit0. No sealed result
is claimed. Raw commands/outputs and generated Q0 C/FM are retained under
dev/notes/lib1-evidence/vector-first/partial-intake.

REP inspected generated C/FM and found the associated MakeBuilder call before
local n's initialization; the count environment then correctly reads its supplied
argument. REP owns further codegen diagnosis/correction. LIB makes no compiler
edit or library-signature workaround. This failure is not attributed to Partial.
