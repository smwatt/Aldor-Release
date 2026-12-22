# Scalar capability fixtures — AS2.2

`../foundation.py` compiles the opt-in `intrinsic-scalars.as` profile and the
independently compiled `generic.as`. Its Python integer and exact rational binary16/32/64/128 references
construct bit patterns outside the mathematical operations under test. The
profile uses the installed shared mathematical headers; it is not another
library or an independent implementation of arithmetic.

The profile supplies diagnostic pattern/range constructors because the selected
compiler rejects non-Word DataType value exports, including `0` and `1`.
These functions are **not** a proposed replacement for ordinary numeric notation.
The accepted public scalar implementation retains that notation.

`names.as` checks identity-compatible aliases, native/unrestricted category
membership, general writable spans and canonical Bool/Char generators.
`member-{domain,extension,client}.as` tests a separate extension reusing original
exports, an inherited default, static `has`, runtime `has`, and a generic client.
`probes/cases.json` distinguishes successful controls, diagnosed implementation
limits, and the documented rule requiring explicit named-category membership.
Generator rejections reflect the existing `Generator(T: Type)` contract; they
are not evidence that the language should prohibit scalar generators.

Extra diagnostic sources are not automatic positive acceptance tests:

- `probes/native-{alias,use}.as` reproduce the native-alias reflection failure.
- `probes/view-{alias,use}.as` are a passing reduced constructor-alias control;
  the earlier broader failure does not establish a general view-alias defect.
- `probes/configured-{domain,client}.as` retains a dependent algorithm-domain
  experiment that compiled but signalled during native execution. Compile
  the domain to AO/object, then link the client with that object and the profile
  object. The AS2.1 report records the actual commands and limitations.

BitStringType uses the mathematical Nat count interface. Its current identity
is the accepted ordinary SNat, adapted internally to the primitive Nat64
count. The separate unboxed Nat profile is not silently substituted for that
identity. Count migration and removal of the historical dependency remain open. Native Bits and Flo are qualified only on this native64,
binary64 target. Bool/Char names retain historical identities; these fixtures
do not implement Unicode Strings or a new Generator.

`../foundation-inspect.py` records FOAM, C, assembly, linked disassembly and
allocation evidence. `--inline-generic` enables the imported generic body as a
controlled comparison. Runtime `stoBytesAlloc` complements generated-code
hooks: zero instrumented allocations alone misses lazy imports in libfoam.

New active controls use explicit error branches and dynamically tallied counters.
They do not rely on Aldor Assert operations that optimized compilation may remove.
`member-unextended.as` verifies that the later extension does not leak into a
client that imports only the original domain.


The profile now lists every requested width. Narrow Int/Nat1/2/4/8 implement
only the actual comparison/predicate/range primitives and do not claim
IntegralType. Int1 has no representable positive one; one? is always false.
The shared mathematical bodies remain the installed family headers, with
static primitive binding. Constants and extension inheritance still block a
complete default intrinsic replacement. Raw pattern input is test support,
not a proposed literal or numerical conversion interface.

`foundation.py` splits domain clients into separate translation units, keeping
compilation bounded. Full mode exhausts all small-width comparison/Boolean
input pairs; `--quick` is the routine subset. Tests initialize profile metadata
by checking family membership before input construction. The isolated
`probes/cold-input.as` deliberately omits that preparation: foundation-cold.py
records its Q3 missing input-helper initialization failure and its Q0 and
Q3/no-inline positive controls. This is not reported as a passing cold Q3
configuration. Mathematical oracles and exact bit-index error checks remain
separate from those diagnostic outcomes.

I1 integration uses the installed 1.5.7 compiler and profile-matched private library
products. The inspection driver records allocation/code only, with no clock or
timing output. The routine gate selects `--quick --variants Q3`; full native64
intrinsic/profile and capability diagnostics remain explicit qualification commands.
Cold/dependent generic failures remain compiler referrals, not qualified by warmed
mathematical fixtures. See the I1 contribution/referral ledger for current scope.
