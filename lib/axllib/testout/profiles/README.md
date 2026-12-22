# Calling-convention-specific text references

Build43.4 adds explicit optimizer rollback references under `historical/`.
Set `ALDOR_TEST_OPTIMIZER_PROFILE=historical` together with the three rollback
compiler options (`-Qno-scalar-emit -Qno-cfold-new -Qno-peep-new`). The selector
does not alter compiler options. Absent historical overrides retain the base
reference. Existing calling-convention references keep their precedence; a
combined override, if needed, is `historical/PROFILE/NAME`. Unknown optimizer
reference profiles fail. Modern defaults use the base references.

Build43.4b brings the reviewed total to all38 selected generated outputs, with31
distinct generated-output historical overrides. Four paired compile-test AO
references also have independent historical variants (35 files total).
The generated-output gate compares literal bytes. It does not normalize differences
or make the AxlLib OK category ignore them. The older general testaldor helper's
CR/path-separator portability behavior is unchanged; it is not the new exact
reconciliation comparator.

See the [Build43.4 report](../../../../../dev/notes/04-values-ownership-and-optimization/build43-4-golden-and-diagnostic-reconciliation.md)
and its machine-readable ledger for semantic evidence, all old/new hashes,
unsupported hosted executions and remaining warnings.

The [Build43.4a report](../../../../../dev/notes/04-values-ownership-and-optimization/build43-4a-hosted-domain-bootstrap.md)
adds executable evidence for seven Lisp subjects in all eight hosted
combinations. Their modern/historical bytes equal the previously unresolved
Build43.4 candidates. The prior 23 references and 18 overrides are preserved.

The [Build43.4b report](../../../../../dev/notes/04-values-ownership-and-optimization/build43-4b-generated-output-acceptance.md)
closes the other eight generated outputs using their actual generation contracts
and supported independent controls. Optional Axiom/hosted foreign execution is
qualified separately. The original30 references/25 overrides are unchanged.
The testcomp decoder now rejects failed/missing output;195 other incompatible
legacy AO references remain untouched and unaccepted for wider validation.

`testaldor` selects an existing `profiles/n3v2/NAME` or `profiles/legacy/NAME`
when `ALDOR_CALLING_CONVENTION` explicitly names that profile. Otherwise it uses
the original reference. Outputs are compared byte for byte; generated programs
are not normalized between calling conventions. A library build silently emitting
legacy C under N3V2 therefore fails these comparisons.

The 49 N3V2 C references describe the already implemented N3V2 transport. Their
legacy counterparts are unchanged. Current-source explicit legacy compilation
matches every original C reference after the existing srcpos include-path rule.
Every N3V2 output contains its ABI guard, and corresponding typed FOAM format
struct definitions match legacy. Existing runtime and calling-convention gates
supply independent execution validation; these are textual generation tests.

The two C-containing script transcripts have separate N3V2 references. The response
file transcript records the exact injected option in each explicit profile.
The base transcript continues to describe the historical default profile.

Eighteen shared Lisp references outside this directory are separately corrected:
the token streams differ only at record declarations (`DDecl` -> `RecDDecl`).
Lexical environment declarations are retained. Production `gl0DefineFormat` and
both runtime/backend regression suites establish the record/environment contract.

Provenance and every original difference: `dev/notes/build40-d094q-primary-differences.json`
(relative to repository root). Full expected/observed controls, SHA256 review,
commands and logs: `/private/tmp/d094q-validation`. Both explicit consumer profiles
pass 77 generated-format comparisons and eight scripts (the original 75 cases
plus ten additional directives from the same sources). Their support libraries
are the preserved uniform D094P world; this is not a fresh legacy-world result.
The compiler's C and Lisp generators are unchanged from `ee288d490231d5cdc59bcc9eba4d5a064b138f64`.
