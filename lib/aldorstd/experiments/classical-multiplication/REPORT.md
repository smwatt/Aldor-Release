> Historical development record from `libdev/experiments/classical-multiplication/REPORT.md` at AS1 commit `b83f1ab978adec5a603c6f3c0aebeb5084fce520`. Original local paths and commands below describe that archived experiment, not active build instructions. Current builds/tests use `distro/lib/aldorstd`; see its AS1.1 preservation audit.

# Alternative classical multiplication kernels in Aldor

Standalone experiment, 30 November 2026. **No integration is authorized or
performed.** All task-owned files, snapshots, temporary products, executables,
measurements and reports are under this directory.

The most useful result is a four-digit row block with explicit, proved carry-bit
ranges. At the existing Karatsuba leaf cutoff 32 it improves representative
balanced prepared products by about 19–27% in speedup terms (1.19–1.27×), through
8,192 native digits. Comba also helps, especially larger balanced classical
overwrite products, but direct partial-product accumulation loses. Merely
unrolling the original carry arithmetic does not reproduce GMP's native loop.
The compiler/native lowering loses a carry-range fact; exposing that fact in
ordinary Aldor recovers much of the improvement.

## Evidence and reproduction

Start with [complete classical timings](classical-table.md),
[all classical curves and dispersion](all-classical-curves.csv),
[leaf-cutoff matrix](leaf-cutoff-matrix.md), [crossovers](crossovers.md),
[GMP ratios](gmp-ratios.md), [carry statistics](carry-table.md),
[correctness proofs](proofs.md), and [compiler findings](compiler-findings.md).
Raw per-sample JSON and exact commands/stdout/stderr are retained alongside
each cohort. No failed or unfavorable algorithm is discarded.

From this directory:

```sh
bash build.sh                 # local correctness/allocation/code/report gates
bash build.sh --measure       # also repeat all timing cohorts, serially
```

The local script checks the frozen source and installation hashes, builds all
dependencies here, validates Q3/Q0, runs exhaustive models, checks input aliases,
profiles carries, reproduces compiler findings, and propagates failures. It uses
neither shared build targets nor GitHub Actions. Runtime errors that exit zero
are caught by checking actual success output as well as exit codes.

Snapshot provenance: shared branch `staging`, initial HEAD
`8d2a0ee19422a403d04200e5629bbfd2d1d69314`; no branch or Git mutation by this task.
[snapshot-manifest.json](snapshot-manifest.json) records the original paths,
sizes and SHA256 of 245 source/document/driver/skill files, captured with repeated
reads and a successful end-to-end hash rescan. Seven historical environment and
generated-code references have a [separate manifest](historical-evidence-manifest.json).
All compilation uses these copies. Concurrent live-source changes cannot alter
an experiment build. The original L1.9/L1.10 reports, drivers, allocation hooks,
and linked-code evidence are retained as read-only references in the snapshot.

## Environment and measurement boundary

Stable Aldor **1.5.3**, resolved root
`/Users/smwatt/bin/aldor/arm64/aldor-1.5.3-macos-arm64-gcc-nanbox`;
`command -v aldor`, `aldor -v`, `aldor -V`, compiler/runtime/library/header hashes,
architecture and native compiler output are in
[environment/environment.json](environment/environment.json). All eight Aldor
and four GMP installation hashes are unchanged. Generated C uses Apple Clang
21.0.0, C99 `-O3`; Aldor uses `-laxllib -Q3 -Fao -Fc -Ffm`, plus Q0 correctness
controls. Actual architecture is ARM64/native64. The historical machine record
is M3 Max, 16 cores/128 GB; this run's detailed sysctl hardware query was
sandbox-denied and is recorded, not represented as a fresh hardware verification.

GMP **6.3.0** is the existing Homebrew installation at
`/opt/homebrew/Cellar/gmp/6.3.0`: 64-bit digits, zero nail bits, reported build
compiler `clang -std=gnu23`, flags `-O2 -pedantic -march=armv8-a`.
Header, libraries and receipt are hashed. No installation or configuration changes.
The executable's actual dylib dependencies and installed GMP machine code are
retained in [code-analysis/](code-analysis/).

Prepared arrays, span descriptors, operand construction, domain initialization,
closure resolution, reference calculations and validation are outside timing.
The timed Aldor entry is a cached native function/environment pair; the C export
initialization path is excluded. There is one call per complete multiplication,
not a foreign call per partial product. Every variant receives identical exact
operands and the same nonzero initial destination for each timing batch.
Overwrite algorithms perform their own required initialization. Accumulating
algorithms repeatedly add the product into the same destination; equivalent
GMP additions validate the final modular result and last overflow bit.

Samples use CLOCK_MONOTONIC_RAW with rotating interleaved provider order, fixed
work per shape and warm calls. Nine samples are used for classical and repeated
GMP controls, seven for the cutoff matrix. JSON/CSV retains every sample,
median, MAD, minimum and maximum. No allocation or carry instrumentation runs
inside timed digit loops. Separate untimed allocation/profile builds include
runtime counters that see installed-library allocations. No forced collection,
GC-setting change, CPU pinning, frequency adjustment, or native architecture
specialization is used. Very small timings include the prepared function-call
cost; per-size minima or small cutoff differences are not universal policies.

The classical sweep includes all requested balanced sizes 1 through 256, both
random and all-maximum inputs, alternating and sparse balanced inputs, and
short-by-long/reversed products through 1×1024. Squaring is a separate cohort
using identical square operands for every method; Aldor still executes general
multiplication. Inner digit multiplication and multiply-add rows are separately
compared with mpn_mul_1/mpn_addmul_1. All methods use the same 64-bit mathematical
digits, with no timed conversion. “ns/partial product” for automatically selected
GMP algorithms is only an n×m normalization, not a count of actual GMP products.
Exact hexadecimal operands, products and actual significant bit lengths are
retained in [operands.json](operands.json). All 132 native per-shape carry traces
are independently reconstructed from those values. Structured inputs can have
high zero digits; CSV reports significant bits as well as supplied digit extents.

## Correctness, storage and allocation

All eight Aldor variants use existing Digit/Index/span/scalar interfaces and
existing wide-product/carry primitives. There is no Aldor 128-bit scalar domain,
result/workspace allocation inside Q3 kernels, or C computational implementation
behind an Aldor variant. See [proofs.md](proofs.md) for aliasing/extent contracts,
overwrite/accumulating identities and complete invariants.

Executed acceptance evidence:

|Gate|Observed result|
|---|---|
|Six original variants, Q3|672 cases, 8,064 calls, 2,099,952 checks; zero objects/runtime/requested bytes|
|Six original variants, Q0|440 cases, 5,280 calls, 525,972 checks; correct; setup allocations retained|
|Each four-digit variant, Q3/Q0|Same complete harness independently rerun; 1,344 Q3 and 880 Q0 calls specifically exercise its new overwrite/accumulating entries|
|Actual Karatsuba, six leaves × nine cutoffs × two operations, Q3|672 cases, 72,576 calls, 19,117,296 checks; zero kernel/query objects and bytes|
|Actual Karatsuba, Q0|440 cases, 47,520 calls, 4,876,308 checks; correct; setup allocations retained|
|Artificial-radix direct/three-digit models|80,910 in-contract algorithm checks, FAIL0/SKIP0|
|Four-digit regrouping exhaustive models|1,024 radix-2 and 1,048,576 radix-4 contracts, FAIL0/SKIP0|
|Native carry profiles|256 cases, 113,472 result/histogram checks; zero Q3 objects/bytes|
|Same physical input span as both operands|192 overwrite/accumulating calls, guards/input preservation/zero Q3 allocation pass|
|Independent carry-lowering controls|300,000 checked four-digit additions, FAIL0/SKIP0|

Native cases include empty and zero magnitudes, all requested unequal/one-digit/
random/maximal/alternating/sparse patterns, carry chains, nonzero destination
contents and initial accumulators, padded destinations, absolute starts both
zero and nonzero, operand preservation, destination guards and exact workspace
guards. Python integers provide exact expected answers; GMP independently
checks those answers. Positive allocation controls establish that counters work.

The radix-2 model also examines 768 cases outside the universal three-digit
accumulator contract. These are counted separately as unbounded column models;
one exceeds three digits, confirming the need for a bound. They are not labeled
passing three-digit kernels. The maximum universal column length is B+1 for
these two operations; addressable native arrays are far below that limit.

Q0 is a correctness control. Its allocation result is explicitly unfavorable:
the original/four-digit harness reaches 132,376 bytes/488 objects in a prepared
call, and the recursive Q0 harness 1,592,456 bytes/7,942 objects. Zero-allocation
acceptance applies to warmed Q3, not to unoptimized library/domain setup.

## Classical performance and generated code

![Overwrite curves](figures/overwrite.svg)

Also retained: [cost per partial product](figures/overwrite-per-product.svg),
[accumulation](figures/accumulate.svg),
[accumulation per partial product](figures/accumulate-per-product.svg),
[short-by-long curves](figures/short-long.svg), and [squaring](figures/squaring.svg).
The complete tables preserve dispersion and difficult inputs, including losses.

Representative random balanced overwrite medians from the masked-four cohort
(all methods in each row measured together), ns/multiplication:

|Digits|Existing row|Comba|Masked four-digit row|GMP classical basecase|
|---|---:|---:|---:|---:|
|4|13.50|15.02|9.94|8.47|
|8|41.26|39.75|28.98|22.94|
|16|149.26|126.59|98.20|87.12|
|32|511.99|476.83|389.76|362.46|
|64|2,129.18|1,846.91|1,694.07|1,613.90|
|96|5,627.11|4,174.35|3,896.89|4,275.92|
|128|9,514.00|7,347.34|7,221.99|6,743.85|
|256|37,640.27|27,443.07|28,066.67|29,000.00|

The unchanged baseline clears the full destination, then traverses classical
addMul! rows with the shorter operand controlling the row count. Each row stores
its final high carry. Its actual linked inner loop remains **12 instructions**.
It includes an outer-multiplier load on every partial product, unlike the
standalone **11-instruction** multiply-add row. Initialization alone is measured
as the separate `clear` provider; Comba avoids this pass by overwriting columns
directly. All whole-operation comparisons include the initialization they need.
The [initialization table](initialization.md) gives its absolute medians/MAD and
scale relative to complete baseline timings; it is not subtracted to invent a
separate inner-kernel measurement.

|Actual native main loop|Instructions/product|Hot-loop memory work|
|---|---:|---|
|Existing classical|12|3 loads, 1 store/product|
|Cached scalar row|11|2 loads, 1 store/product|
|Direct accumulation, no propagation|17|3 loads, 2 stores/product; propagation extra|
|Comba|10|2 input loads/product; no result access inside column|
|Naive row unroll 2|29/2 = 14.5|Paired result load but extra induction/copies|
|Comba unroll 2|19/2 = 9.5|Two paired loads for two products; scalar tail/setup extra|
|Regrouped row 4, unmasked overwrite/add|44/4 = 11; 42/4 = 10.5|Two carry networks; extra carry tests|
|Regrouped row 4, masked overwrite/add|35/4 = 8.75; 30/4 = 7.5|Carry chains recovered; no main-loop spills|
|GMP addmul_1|26/4 = 6.5|Four-way scheduled assembly, paired loads/stores|
|GMP mul_1|18/4 = 4.5|No old-result addition|

These counts include loop control and exclude row/column setup and tails.
Full source, optimized FOAM, generated C, native assembly and actual linked
functions are retained; see [code-analysis/aldor-functions.md](code-analysis/aldor-functions.md),
[additional loops](code-analysis/additional-functions.md), and
[GMP kernels](code-analysis/gmp-functions.md). Large containing-loop counts in
the machine-readable inventory are distinguished from the identified inner path.
No listed hot loop has a runtime arithmetic helper, generic dispatch, bounds
check, heap allocation or stack spill. Prologues and cold diagnostics can have
calls/saved registers; cached dispatch remains at algorithm boundaries.

Comba keeps all three accumulator digits in native registers and obtains
`adds; adcs; cinc`. The third digit is a full accumulator digit, not assumed to
be a bit. Column bounds are computed once per column, and indices advance in
opposite directions inside the loop. Per-column setup dominates short-by-long
cases: for example 1×64 is about twice as slow as the row baseline. The larger
balanced overwrite gains reflect both register carries and reduced result traffic.

Direct accumulation reduces neither total instructions nor the observed critical
dependency cost. Its next partial product reads the result digit just written
as the preceding high digit, so the loop still has a carried memory dependency,
plus two result stores and data-dependent propagation. This is a dependency
analysis corroborated by timings, not a measured microarchitectural latency
claim. Random 32×32 is roughly 2.8× slower than the baseline in the primary
cohort; 256×256 is over 4× slower. Accumulation can be worse. It is rejected as
a performance direction on this machine.

Two-way unrolling is mixed. The unmasked four-digit block is also unfavorable
at many useful sizes; at random 32×32 it is about 625 ns, versus a roughly
509 ns baseline in its own cohort. Explicit bit masks change only proved carry
ranges and bring that operation to about 390 ns in its own interleaved cohort.
They do not recover GMP's entire scheduling advantage. The masked row wins many
small/medium leaves; Comba wins the largest balanced classical cases. The
four-digit row preserves supplied operand order, whereas the production baseline
chooses the shorter outer operand; reversed unequal controls retain real order
sensitivity. The unchanged Karatsuba recursion orders operands before its leaves.

## Carry propagation

Instrumentation is separate from timing and is checked against an independent
Python simulation. Twelve random operand pairs per size give overwrite entry
frequencies of 23.18% at 32×32, 24.18% at 64×64, 24.68% at 128×128 and 24.42%
at 256×256. All these random overwrite entries visit one subsequent digit.
Accumulating entries are about 25%, with occasional length-zero entries when
carry immediately escapes the result extent; the computational interface returns
the correct overflow bit. No rarity assumption is justified.

All-maximum 256×256 has only **509 entries / 65,536 partial products**, yet
lengths extend to **255 subsequent digits**: lengths 1..254 occur twice and
255 once. Low frequency therefore does not imply negligible total propagation.
Alternating and sparse cases have different histograms; complete distributions
are in [profiles/results.json](profiles/results.json) and the per-timed-operand
[statistics](measurements/carry-statistics.json). The length definition excludes
the initial high-product-digit addition. Input distributions and changing
accumulators also change branch histories; no hardware branch-miss counter was
collected, so branch prediction explanations remain inferences.

## Actual Karatsuba sensitivity

![Karatsuba curves](figures/karatsuba.svg)

[Retuned curves](figures/karatsuba-retuned.svg) use one cutoff per leaf family,
selected by the balanced-shape geometric-mean criterion described below.

The private copies preserve the actual libdev Karatsuba recurrence, asymmetric
split, difference products, recombination, checks and workspace planner. Only
leaf domain/library names change; cutoff is the existing constructor argument.
The exact differences are retained in KQ3/source-diffs.json. Leaves are original,
direct, Comba, Comba2, row2 and masked-four. The rejected descriptor-allocating
adapter is retained separately and excluded from timings. No replacement
Karatsuba algorithm is introduced.

The matrix covers cutoffs 4,8,12,16,24,32,48,64, plus classical-only controls;
balanced sizes 8..8192 and unequal products through 2048×8192, both random and
all-maximum. **2,970 configurations / 20,790 checked samples** pass. At unchanged
cutoff 32, random masked-four speedups over the existing leaf are 1.271× at 64,
1.231× at 128, 1.237× at 1024, 1.233× at 4096 and 1.193× at 8192 digits.
Comba's improvements are smaller and shape-dependent; direct leaves are poor
at 32 and need much smaller cutoffs to reduce the damage.

The full [cutoff matrix](leaf-cutoff-matrix.md) and
[scores](cutoff-scores.json) separate fixed-cutoff gains from retuning. For
masked-four, the geometric-mean excess over each balanced shape's best measured
cutoff is 0.35% for 32, 2.68% for 48, 3.05% for 24 and 5.64% for 16. Cutoff 32
remains the strongest overall candidate; choosing the best cutoff per shape
would overstate practical gains. The repeated GMP-control cohort remeasures
matrix-selected candidates, so unfavorable selection noise also remains visible.

The measured balanced classical-to-recursive crossover is 48 digits for the
existing leaf and masked-four at cutoff 32, sustained by at least 5% through all
larger measured points for both distributions. Comba first wins at 48 but has
that sustained margin only from 64. Retuning can produce first small wins at 32
for masked-four, while its sustained boundary remains 48. These are sampled
prepared-kernel crossover points, not new public dispatch recommendations.

Linker-map-resolved inspection of the actual recursive cores finds a
30-instruction/four-product masked leaf, 23-instruction/two-product row2 leaf,
10-instruction Comba loop and 19-instruction/two-product Comba2 block. All are
free of calls and stack/frame accesses inside their main multiply loops;
recursive setup and saved state remain outside them. These context-specific
counts are retained in [linked recursive cores](code-analysis/karatsuba-functions.md).

Every leaf needs zero workspace. For a fixed recursive cutoff, workspace queries
are identical across leaves and match an independent planner calculation.
Changing cutoff changes the existing recursion depth and workspace bound;
there is no new leaf workspace or recursive allocation. Source-matched Q3
recursion/queries are allocation-free for every accepted leaf/cutoff.

## GMP comparison and remaining gap

GMP's exported basecase symbol is discovered at runtime and independently
validated; availability is not assumed portable. Its installed implementation
uses mul_1 for the first row and addmul_1 thereafter, avoiding a separate zero
pass. Automatic mpn_mul_n/mpn_mul and mpn_sqr results are labeled separately
and may use different algorithms. Squaring is never silently compared with a
general product of different operands.

GMP's 26-instruction addmul_1 block processes four digits, versus four executions
of Aldor's 11-instruction row (44). The 18-instruction reduction consists of six
fewer carry instructions, six fewer load/store instructions through paired
accesses, and six fewer loop-control instructions. Unrolling enables the layout,
but arithmetic regrouping and native flag scheduling are additional advantages.
The multiply instruction count itself is unchanged.

The masked Aldor row is close to GMP classical at representative leaves:
about 1.08× its time at 32 and 1.05× at 64 in that cohort. At 96 it is faster
than that particular GMP classical basecase, and at 256 Comba is about 5% faster
than the same basecase. Automatic GMP remains faster: best remeasured Aldor/GMP
time ratios are roughly 1.28× at 32, 1.60× at 64, 1.59× at 128, 1.67× at 256,
2.27× at 1024, 3.80× at 4096 and 5.09× at 8192. See
[the repeated absolute timings and ratios](gmp-ratios.md).

Allocation fairness matters at larger sizes. Separate official GMP allocator
hooks find no heap scratch allocation in the classical-size comparisons, but
automatic balanced multiplication requests heap scratch at 2048 (one request),
4096 (31), and 8192 (39) digits. Those default mpn timings are retained as full
automatic-operation controls. A separate interleaved prepared control serves
GMP scratch requests from a 16 MiB caller-allocated arena, with setup outside
timing and no timed heap allocation. Actual arena consumption is reported
(about 363 KB at 4096 and 720 KB at 8192), not the reserved 16 MiB as a live
requirement. Requests/free calls within GMP remain part of its computation;
the arena reset is included. No installed GMP code or global settings outside
the experimental process are changed. Default and arena timings are similar,
so internal heap allocation does not explain the large arithmetic gap.

The remaining classical gap has concrete instruction scheduling, carry and
memory organization components. The increasing large-product gap also reflects
GMP's automatically selected multiplication algorithms and tuned assembly,
versus this fixed serial Karatsuba. This experiment does not attribute the whole
gap to Aldor abstraction, nor extrapolate prepared gains to allocating Integer
arithmetic with its existing GC costs.

## Recommendation and limitations

The **masked four-digit row merits a subsequent integration proposal**, with
its carry-bit proof, full regression gates and code-generation qualification.
The present evidence supports retaining a recursive leaf cutoff near 32 rather
than changing it. Comba merits further consideration for balanced classical
overwrite products and larger leaves; it needs shape-sensitive treatment because
short-by-long products can lose. Direct partial-product accumulation does not
merit integration on this evidence. Naive unrolling and the unmasked block
should remain unfavorable controls.

A general compiler opportunity is to retain proved carry ranges across C
lowering; globally weakening the full-carry AddStep contract would be wrong.
Local span scalar replacement and multiplier hoisting are separate findings.
Minimal reproducers and native evidence are in [compiler-findings.md](compiler-findings.md).
No compiler improvement is implemented here.

Support is this stable native64/macOS/Clang toolchain. Artificial radices are
mathematical models, not execution on 16/32-bit targets. Other architectures,
hosted backends, public Integer integration, public cutoff changes and broader
algorithm changes are outside this experiment. No elaborate tiling, generated
size specializations or architecture-specific Aldor implementation is introduced.

## Isolation and final audit

**I modified no existing repository files. All task-owned changes are confined
to `libdev/experiments/classical-multiplication/`.** No staging, commit, push,
stash, reset, clean, branch change, Git pager, compiler/runtime edit, production
library integration or stable/GMP installation modification was performed.

The repository is shared and live files did change concurrently. The audit
identifies six snapshot-original files changed outside this task (L1.11 status,
documents and replacement benchmark drivers); builds use the frozen copies.
The repository-wide `git --no-pager diff --check` exits 2 on trailing whitespace
in concurrent `distro/lib/axllib/test/{swap,swap1,type2}.as` changes. Those files
were not edited by this task. The experiment's handwritten files pass its own
whitespace gate. Exact output is retained in [git-diff-check.txt](git-diff-check.txt).
Installation hashes, per-cohort actual execution counts, source changes and
artifact hashes are in [final-audit.json](final-audit.json) and
[artifact-manifest.json](artifact-manifest.json).

Earlier exported-C-boundary measurements, the first cutoff cohort, the rejected
span-swap adapter and an exploratory timing run that overlapped Q0 validation
are retained in explicitly named directories. The overlapping run is excluded
from conclusions. Final published cohorts ran serially and exclude C export
initialization. This report does not relabel preliminary or unexecuted work as
accepted performance evidence.
