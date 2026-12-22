# Aldor modernization validation

Normal rebuilds select `ALDOR_TEST_LEVEL=routine`. The existing aggregate assigns
regressions explicitly to native world, boxing representation, compiler family
or session scope, and records omitted campaigns as DEFERRED. All registered primary
results still execute in every world. Use `full` for comprehensive campaigns and
`stress` for extended searches/scaling. Full and routine aggregate result pointers
are separate; actual per-run directories retain commands, counts and diagnostics.
Independent bounded lanes use private products, and historical timing runs after
all workers join. See the source sets in `primitive-regressions.py` for the
operational inventory; the development Build43.6 report records its evidence.

## Test products

Use `bash rebuild.sh` for routine validation. Select
`ALDOR_TEST_LEVEL=full bash rebuild.sh` for comprehensive validation or
`ALDOR_TEST_LEVEL=stress bash rebuild.sh` for the extended campaign.
To inspect successful intermediates, set `ALDOR_KEEP_TEST_ARTIFACTS=1`
on the same command. This setting also works with focused primitive runs.

The primitive controller and core gates allocate private work directories.
After a successful gate they release disposable files. Counts, timings,
commands where recorded, stdout and stderr remain under
`modernization-validation`. Paths in command logs describe the original
execution. Failed and incomplete gates retain their private work. The
four-backend coverage inventory stays available. The aggregate owns only
its own hosted link cache. A caller-supplied cache remains caller-owned.
Routine AldorStd and AldorMath keep their summaries in the usual library
directories and retain failed work under `testout/lib/primary-logs`.
Direct fixture scripts still use their original paths when run alone.

The routine chain tests keep explicit boundary vectors and eight seeded
examples for each carry, multiply-add and reduction sweep previously using
96, 32 and 64 random vectors respectively. Full and stress keep the original
vectors. The automatic suite reuses successful explicit nullable and
unused-result checks within the same invocation. Build43.2 can supply the
Q0/Q3 Boolean roundtrip for the routine hosted scalar sample. When either
producer is absent, fails or skips checks, the consumer runs its own controls.

This directory contains the current release-validation machinery shipped
with the public Aldor distribution. Historical development, checkpoint,
triage and audit material is maintained outside the standalone distribution.

Top-level files
---------------

- `validate.sh` -- master post-build modernization/release gate.
- `make-test-report.sh` -- consolidated primary-test and gate report.
- `classify-results.sh` -- classification helper for test results.
- `runtime-smoke.sh` -- generated-runtime smoke tests for AxlLib, Salli and
  Algebra release/debug/GMP configurations.
- `algebra-matrix.sh` -- Algebra release/debug/GMP validation matrix.
- `generated-c-compare.sh` -- optional compiler-to-compiler generated-C
  comparison.

Subdirectories
--------------

- `baselines/` -- current baseline/reference data consumed by validation.
- `benchmark/` -- generated-code performance benchmark and historical-support
  bridge used for relative timing.
- `tests/` -- focused regression gates and their source fixtures.

The current primary test registration has **877 result cases**: 29 compiler
self-test cases, 762 AxlLib directive-level cases, 12 libaldor cases, 72
Algebra cases and two AldorStd installed-archive configurations (Q0/Q3).
Those two configurations currently perform 184 checks, including exact
errors, forced-GC retention and eight distribution-orchestration contracts;
checks are not counted as extra census rows.
Extensive AldorStd mathematical and allocation qualification is separate from
routine distribution testing. The AxlLib runner selects 688 file/category groups; embedded
directives expand those selections into 762 individual result rows. There are
397 expected AxlLib reference outputs for OK-category selections, a subset of
the registrations. One selected AxlLib source (`examples-v1.5.1.as`) has no test
directive and contributes no result case.

The release report checks that each registered result case has exactly one
record, with no unknown tests, duplicates or incomplete statuses. The standalone
test inventory is derived from the compiler script lists, AxlLib arrays and
embedded `ALDORTEST` sources and AldorStd's explicit registrations rather than
inferred from a past success total.

The older **870** total is a historical v1.5.0rc1 scope: 29 compiler, 761
AxlLib, 8 libaldor and 72 Algebra results. The Build 38 recovery report's **875**
is a later observed run: 29 compiler, 762 AxlLib, 12 libaldor and 72 Algebra.
These are dated execution scopes; 870 is not the current release target.

The intended current release condition is a warning/error-clean build, all 877
registered primary result cases complete and successful, all generated-runtime
smokes passing, and every named modernization release gate passing.
