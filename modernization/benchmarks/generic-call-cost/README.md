# Generic closure call cost experiments

These two small experiments preserve the Build 39D typed-versus-uniform
comparison and isolate the N=3 closure compatibility check. The production
ABI and compiler/runtime sources are not modified by these benchmarks.

## Old typed versus uniform N=3

`cost.as` is the single Aldor input used for the original experiment. It
defines generic closures of arities 0 through 4, has ordinary non-tail calls,
accumulates every result, and gives the nullary closure an observable captured
counter effect. The source contains matched no-call loops. `aldormain.c` is the
small Aldor-generated entry driver for this input.

Reproduce with a verified N3V2 build root:

```sh
ALDORROOT=/path/to/aldor-root \
  distro/modernization/benchmarks/generic-call-cost/run-old-vs-uniform.sh
```

The script generates separate old and uniform C/FOAM products, checks the FOAM
files byte-for-byte, compiles both generated C units using C99 `-O2` without
LTO, and runs three balanced process pairs. Observed compiler: Aldor 1.5.1
for macOS. The Aldor options are:

```text
Old:     -Qno-musttail -Qno-inline -Qno-self-tail
Uniform: -Qmusttail    -Qno-inline -Qno-self-tail
```

Generated C uses `-std=c99 -O2 -fno-builtin -fno-lto`; linking uses the
matching build root's `libaxllib` and `libfoam`. Each process reports seven
timing batches per arity, each with 2,000,000 calls and a checksum. A batch
times only the Aldor loop body between calls to the C `clock()` function; build,
startup, and output occur outside the batch.

The retained raw source-batch files are in `evidence/old-vs-uniform/`, with a
combined machine-readable version in `old-vs-uniform-raw.csv`. The FOAM hash
for both modes is
`c9f26a39dd9b41026a077fdf922094ae5bf0d13d36fcf76bd4dea288d5dbf448`.
`generated-c-call-sites.txt` preserves representative typed, uniform and
arity-four buffer call-site excerpts. The timing table below reports whole
loop time; the paired baseline difference is an estimate of target-call
contribution, not an isolated instruction cost.

| Arity | Old ns/call (MAD) | Uniform N=3 ns/call (MAD) | Ratio | Increase |
|---:|---:|---:|---:|---:|
| 0 | 20.602 (0.047) | 22.938 (0.986) | 1.113× | 11.34% |
| 1 | 20.328 (0.038) | 21.707 (0.052) | 1.068× | 6.79% |
| 2 | 20.949 (0.089) | 22.581 (0.080) | 1.078× | 7.79% |
| 3 | 31.869 (0.210) | 34.307 (0.276) | 1.077× | 7.65% |
| 4 | 42.622 (0.249) | 44.828 (0.194) | 1.052× | 5.17% |

There were 21 internal batches per cell (3 processes × 7 batches). Paired
call-minus-baseline medians were approximately 0.55 ns old versus 1.56 ns new
at arity 0, 0.24 versus 0.53 ns at arity 1, 0.32 versus 0.62 ns at arity 2,
0.39 versus 0.63 ns at arity 3, and 0.25 versus 1.10 ns at arity 4. Those
subtractions are approximate because removing a closure call also changes
compiler scheduling and code shape. The uniform calls at arities 0–3 do not
touch transfer storage; arity 4 publishes one word in the fixed buffer.

## Direct, unchecked indirect, checked indirect

`targets.c` and `bench.c` use the runtime `FiEnv`, `FiProg`, `FiClos`,
`FiGenericEntry`, and production `fiCallUniform3_0` through `_3` macros from
`foam_c.h`. The generated-C `_4` adapter is reproduced in the harness because
the runtime header does not define that generated macro. The same non-inlined
target symbol is called by all three paths:

1. Direct: call `targetN` with its exact uniform physical signature.
2. Unchecked indirect: load `.prog->fcall` and call it as `FiGenericEntry`.
3. Checked indirect: call through the production checked closure macro, which
   tests `.fcall` and retains the legacy typed fallback.

All paths receive the same words and return the same observable result. The
target and caller are separate translation units, built with Apple Clang C99
`-O2 -fno-lto`; targets are `noinline`. Each batch makes 2,000,000 calls. The
loop order rotates the three paths on every trial. Three process runs give 45
trials per cell. `target0` increments a volatile counter. Arity 4 writes the
fourth argument to `fiThreadState.argBuffer[0]` before each call; this fixed
buffer cost is common to all paths. Raw results and ARM64 assembly excerpts
are under `evidence/closure-check/`.

This small ABI harness defines one zero-initialized TLS `FiThreadState` in the
caller executable rather than linking or starting the full Aldor runtime. It
exercises the production C data types and call macros, not GC, allocation or
interpreter behavior.

Run it with:

```sh
distro/modernization/benchmarks/generic-call-cost/run-three-paths.sh
distro/modernization/benchmarks/generic-call-cost/summarize-three-paths.py
```

The runner prints its artifact directory. To preserve new measurements, copy
its `raw.csv`, `bench.s`, `targets.s`, and `compiler.txt` there as separate
run files. `preliminary-no-arity4-check.csv` is retained for provenance but
excluded from the following summary because its initial arity-four checked
path preceded the compatibility-fallback macro correction.

Apple Clang 21.0.0 (`clang-2100.1.1.101`) on macOS ARM64 produced:

| Arity | Direct ns/call | Unchecked indirect ns/call | Checked indirect ns/call | Check overhead | Indirect minus direct |
|---:|---:|---:|---:|---:|---:|
| 0 | 0.838 ± 0.008 | 0.837 ± 0.008 | 0.841 ± 0.013 | 0.004 ns | −0.001 ns |
| 1 | 0.836 ± 0.005 | 0.835 ± 0.006 | 0.837 ± 0.005 | 0.002 ns | −0.001 ns |
| 2 | 0.834 ± 0.006 | 0.835 ± 0.005 | 0.834 ± 0.006 | −0.001 ns | 0.001 ns |
| 3 | 0.834 ± 0.006 | 0.835 ± 0.005 | 0.836 ± 0.007 | 0.001 ns | 0.002 ns |
| 4 | 1.393 ± 0.008 | 1.394 ± 0.009 | 1.397 ± 0.007 | 0.003 ns | 0.001 ns |

Values are median ± MAD across 45 trials. The per-cell full ranges are in the
raw evidence and include occasional scheduler/clock outliers. Differences are
within the observed spread; negative estimates are noise, not a speedup claim.
The checked ARM64 call path does contain a `cbz` on the loaded `fcall` and a
branch around the fallback body. The unchecked path still loads the closure
program and entry and executes `blr`; direct calls use `bl`. The null test is
one conditional branch instruction, but its measured marginal cost is not
distinguishable here. The arity-four buffer store and TLS lookup are shared by
all paths, so they do not explain checked-minus-unchecked cost.

The legacy compatibility path was separately exercised using a closure with
`fcall == NULL` and a correctly typed one-argument `.fun`; the checked macro
returned 49 for input 14. Thus the test did not remove production fallback
semantics. No specialization is justified by these measurements; leave the
implementation unchanged unless a broader representative workload shows a
repeatable benefit.
