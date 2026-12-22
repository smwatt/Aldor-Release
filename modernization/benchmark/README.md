# Installed release performance comparison

Normal `bash rebuild.sh` runs this existing benchmark once after the matrix.
The common reference is the installed native ARM64 Aldor v1.5.1 at
`/Users/smwatt/bin/aldor/arm64/v1.5.1`. Set
`ALDOR_BENCH_BASELINE_SUPPORT_ROOT` to select another compatible v1.5.1
installation. No historical compiler is built. An unavailable/broken baseline
prints NOT RUN, retains its diagnostic and lets the native rebuild finish.
A failed current benchmark remains a failure.

The input is the existing Algebra `sm_dmp0` distributed-polynomial test, seeded
with 1 before its four 1,000-polynomial zoos. Its actual mathematical checks
and identical historical/current output must pass. This is a representative
routine timing probe, not a comprehensive compiler performance survey.

Each root uses its own compiler, headers, AO libraries, native libraries,
`unicl` and `uniar`. Environment variables selecting another Aldor installation
or extra compiler flags/search paths are cleared. All generated files and
scratch directories live outside the installations. Each current root's native
C compiler comes from its build profile; the historical installation uses its
own native configuration. The associated support libraries intentionally vary
across releases: this measures installed release behavior, not an isolated
compiler-version bisection with a shared runtime ABI.

The same `-O -Qall` Aldor options apply to every root. Three compiler-only
`-Fc` samples exclude native C compilation/linking. Executable preparation is
recorded separately; it includes regeneration, native compilation and linking.
After one warmup, five program samples measure process CPU and wall time.
Medians and absolute samples are retained. Ratios are current/historical;
**below 1 is faster**. Historical samples are collected once and reused for
all selected current worlds. Roots execute serially under the same session;
there is no CPU-affinity requirement or elaborate statistical apparatus.
`BENCH_COMPILE_RUNS`, `BENCH_RUNS` and `BENCH_WARMUPS` can increase sampling.

For a targeted comparison without rebuilding:

```sh
bash distro/modernization/benchmark/run-generated-code-benchmark.sh \
  '/Users/smwatt/bin/aldor/arm64/v1.5.1' \
  '/tmp/aldor-timing-fresh-directory' \
  "$PWD/build/aldor-1.5.1-macos-arm64-gcc-lobox" \
  "$PWD/build/aldor-1.5.1-macos-arm64-clang-lobox"
```

The output directory must be empty or absent. `results.json` retains commands,
exit codes, timings, identities and hashes; per-command stdout/stderr stay in
its subdirectories. `timings.tsv` is the compact comparison. The matrix adds a
`four-world-summary.txt` with build/test time and actual primary results.

The pinned pre-fluid instruction comparison (`5b9b2d8982e7628665ed70499273c163e5f1a602`)
is a different optimization investigation. It remains available in full/stress
validation and is not needed for routine installed-release timing.
