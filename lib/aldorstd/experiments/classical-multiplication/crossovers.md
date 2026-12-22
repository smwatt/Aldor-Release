> Historical development record from `libdev/experiments/classical-multiplication/crossovers.md` at AS1 commit `b83f1ab978adec5a603c6f3c0aebeb5084fce520`. Original local paths and commands below describe that archived experiment, not active build instructions. Current builds/tests use `distro/lib/aldorstd`; see its AS1.1 preservation audit.

# Measured grid crossover points

Counts are native digits per balanced operand. “Sustained” means >=5% faster at this and every larger measured balanced grid point of the same pattern. Retuned columns choose the best measured recursive cutoff per size and are optimistic in-sample estimates. No public dispatch is changed.

| leaf | pattern | KM32 first win | KM32 sustained 5% | retuned first win | retuned sustained 5% |
|---|---|---|---|---|---|
| Base | 0 | 48 | 48 | 48 | 48 |
| Base | 1 | 48 | 48 | 48 | 48 |
| Comba | 0 | 48 | 64 | 32 | 64 |
| Comba | 1 | 48 | 64 | 32 | 64 |
| CombaTwo | 0 | 48 | 48 | 48 | 48 |
| CombaTwo | 1 | 48 | 64 | 48 | 64 |
| Direct | 0 | 48 | 64 | 48 | 48 |
| Direct | 1 | 48 | 192 | 24 | 24 |
| MaskedFour | 0 | 48 | 48 | 32 | 48 |
| MaskedFour | 1 | 48 | 48 | 32 | 48 |
| RowsTwo | 0 | 48 | 48 | 24 | 32 |
| RowsTwo | 1 | 48 | 48 | 32 | 32 |

