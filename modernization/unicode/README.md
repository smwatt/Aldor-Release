# Unicode data provenance and identifier table generation

The single pinned Unicode source database is `16.0.0/`. UnicodeData,
CompositionExclusions and NormalizationTest retain their original URLs, byte
sizes and raw/compressed SHA-256 in SHA256.json, with the Unicode License V3.
Keep this provenance for compiler verification, historical evidence and future
AldorStd work; do not create a second separately maintained Unicode database.
Normal builds and regeneration require no network or external Unicode runtime.

The compiler uses simple Latin, Greek and mathematical ranges, arithmetic
mappings and explicit alphabet variants. Its generated header lists 33
additional Latin bases, 29 combining marks, 467 direct compositions and
14 Greek oxia aliases. ASCII Latin and the 55 Greek bases are recognized
by the existing ranges and variant list. A mark is optional on every one
of the 140 bases. Of 4,060 combinations, 3,593 stay as two scalars. Matching
a mark is independent of finding a composition.

The generated `greekWarnings` ranges classify letters for one optional
diagnostic. Each range gives the corresponding Latin letter, with zero
reserved for a distinctive Greek letter. The generator follows Greek
canonical decompositions and font mappings in the pinned data so a quoted
literal can use a wider repertoire than an ordinary identifier. These
ranges have no effect on lexical admission, interning or literal contents.

The 1,066 rows of `identifier-profile.tsv` describe the single-scalar
inventory and canonical mappings. The compiler does not load this file.
The generator reads explicit Unicode font relationships, collects direct
canonical letter decompositions from the listed bases and derives the
shared mark set from those pairs. The language specification and independent
tests fix the base and mark lists. A change in the input repertoire requires
review. General decomposition and combining-class ordering remain outside
the compiler.

Run `python3 distro/modernization/unicode/generate.py` at the repository root.
It writes `distro/aldor/src/unicode_data.h` and the reference inventory.
The active generation input is pinned UnicodeData plus its checksum manifest;
normal compiler builds consume the checked-in small header. CompositionExclusions
and NormalizationTest remain shared library-development/historical resources.
The conformance runner checks their preserved hashes but does not run full-NFC
relations or require a compiler NFC entry point.

Run `HOST_CXX=/usr/bin/clang++ python3 distro/modernization/tests/unicode-conformance.py BUILD_ROOT distro`.
The independent oracle uses explicit ranges/holes and the Python host UCD's
Latin and Greek decomposition facts. It reads no production table or generator code. It
exhaustively compares all Unicode scalars and the approved inventory, then tests
whole-identifier admissibility, mappings, all 4,060 letter and mark pairs, exceptional
prefix/infix/suffix cases and idempotence. Source/ABI/AO/FOAM/backend regressions
remain in the corresponding integrated Unicode suites.

General-purpose Unicode normalization belongs in AldorStd, implemented in Aldor
when needed. Future Aldor tables should extend the existing generator against
these same pinned sources. No AldorStd facility is implemented in this task.
The original full-NFC code/specification is recoverable at staging 82e3e860;
its 9,315,472 passing checks and official NFC evidence remain historical, not
acceptance of L1.1. See the
[permanent specification](../../../dev/notes/02-language-and-logic/aldor-unicode-language-specification.md)
and [L1.1 report](../../../dev/notes/02-language-and-logic/build46-l1-1-conditional-identifiers.md).
