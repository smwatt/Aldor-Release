> Historical development record from `libdev/experiments/classical-multiplication/initialization.md` at AS1 commit `b83f1ab978adec5a603c6f3c0aebeb5084fce520`. Original local paths and commands below describe that archived experiment, not active build instructions. Current builds/tests use `distro/lib/aldorstd`; see its AS1.1 preservation audit.

# Isolated destination initialization

Clear writes nx+ny destination digits. Medians/MAD from nine interleaved samples. The percentage is a scale comparison against the complete baseline; separate warm-cache timings are not an additive decomposition or a subtraction-based estimate of inner-kernel time.

| balanced input digits | clear ns | clear MAD ns | clear / complete baseline |
|---|---|---|---|
| 1 | 3.08 | 0.02 | 60.47% |
| 2 | 3.62 | 0.03 | 39.89% |
| 3 | 4.18 | 0.04 | 35.79% |
| 4 | 1.93 | 0.00 | 14.09% |
| 6 | 1.93 | 0.00 | 7.58% |
| 8 | 1.94 | 0.00 | 4.59% |
| 12 | 2.81 | 0.03 | 3.02% |
| 16 | 3.55 | 0.09 | 2.39% |
| 24 | 4.37 | 0.06 | 1.52% |
| 32 | 5.55 | 0.21 | 1.09% |
| 48 | 9.36 | 1.73 | 0.63% |
| 64 | 9.82 | 0.09 | 0.46% |
| 96 | 14.59 | 0.19 | 0.27% |
| 128 | 19.12 | 0.34 | 0.20% |
| 256 | 37.50 | 0.00 | 0.10% |

