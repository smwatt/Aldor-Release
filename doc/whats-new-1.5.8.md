# Aldor 1.5.8

Aldor 1.5.8 integrates the accepted I1 AldorStd consolidation, retaining the
shared Integer/Natural implementation and its reviewed one-pass addition and
subtraction kernels. AldorStd is the mathematical library for continuing joint
library, compiler and runtime development. Existing historical libraries remain
available for compatibility.

Application runtimes use the existing non-generational Store with at least
100 MiB of free backing capacity before the first application allocation. This
is a backing-pool capacity, not a claim about live data or process RSS. The
existing collector page size, subsequent heap-growth policy, object and scalar
allocation representations and compiler heap initialization are preserved.
Generational collector experiments and deferred representation work are excluded.

Two owner-operated `i1-heap100` standard campaigns completed successfully:
`20261207T144558153780Z` and `20261207T163537592704Z`. Each passed1659 measurement
records over553 qualified rows, following a553-cell correctness run. They retain
separate indicative qualifications and ordinary-GC measurement boundaries;
they are not collection-free or definitive reportable research results.
The first campaign was published at `11fe8f40`; the second's original raw data and
report are preserved separately in the release evidence. No new campaign is
required to seal this release.

The normal GCC/Clang and LoBox/NaNBox release qualification, installation identities
and remaining qualifications are recorded in the
[release acceptance report](../../dev/notes/07-build-portability-packaging-and-repository/release-1.5.8.md).
The inherited Mini reference generated-code quality assertion remains an explicit
outstanding qualification; no assertion or historical result is weakened.
