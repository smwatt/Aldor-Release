> Historical development record from `libdev/experiments/classical-multiplication/gmp-ratios.md` at AS1 commit `b83f1ab978adec5a603c6f3c0aebeb5084fce520`. Original local paths and commands below describe that archived experiment, not active build instructions. Current builds/tests use `distro/lib/aldorstd`; see its AS1.1 preservation audit.

# Repeated interleaved GMP storage controls

9 samples. Selected configuration comes from the earlier cutoff matrix and is remeasured here. “Best/GMP” takes the fastest of the three Aldor controls here, divided by GMP with caller arena; >1 means Aldor takes more time. All methods use the same exact operands. Default GMP scratch allocations are profiled outside timing. Arena buffers are allocated outside timing; scratch requests remain inside GMP, served by bumping within caller storage.

| digits | Base32 ns | Comba32 ns | selected ns | GMP default ns | GMP arena ns | best/GMP time | default heap requests | arena peak bytes |
|---|---|---|---|---|---|---|---|---|
| 32 | 510.97 | 527.37 | 383.07 | 300.03 | 300.20 | 1.276× | 0 | 0 |
| 64 | 1,696.38 | 1,565.57 | 1,366.64 | 854.85 | 854.34 | 1.600× | 0 | 0 |
| 128 | 5,748.62 | 5,618.18 | 4,780.74 | 3,006.84 | 3,007.51 | 1.590× | 0 | 0 |
| 256 | 18,175 | 17,811 | 15,069 | 9,025.00 | 9,008.33 | 1.673× | 0 | 0 |
| 1024 | 174,042 | 162,584 | 145,500 | 64,250 | 64,167 | 2.268× | 0 | 0 |
| 4096 | 1,627,417 | 1,603,500 | 1,364,875 | 363,375 | 358,959 | 3.802× | 31 | 363296 |
| 8192 | 4,915,333 | 4,638,833 | 4,088,708 | 809,167 | 803,833 | 5.087× | 39 | 720000 |

