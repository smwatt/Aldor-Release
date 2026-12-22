> Historical development record from `libdev/experiments/classical-multiplication/carry-table.md` at AS1 commit `b83f1ab978adec5a603c6f3c0aebeb5084fce520`. Original local paths and commands below describe that archived experiment, not active build instructions. Current builds/tests use `distro/lib/aldorstd`; see its AS1.1 preservation audit.

# Native carry propagation profiles

Twelve independently seeded random operand pairs per balanced size. Length counts subsequent visited cells after the high-product addition. Length zero in accumulation is a carry escaping the supplied result extent, reported by the computational kernel. Profiles are untimed and checked digit-for-digit and histogram-for-histogram against Python.

| digits | mode | partial products | entries | frequency | length: occurrences |
|---|---|---|---|---|---|
| 8 | overwrite | 768 | 119 | 15.495% | {1: 119} |
| 8 | add | 768 | 199 | 25.911% | {1: 193, 0: 6} |
| 32 | overwrite | 12288 | 2848 | 23.177% | {1: 2848} |
| 32 | add | 12288 | 3051 | 24.829% | {0: 3, 1: 3048} |
| 64 | overwrite | 49152 | 11887 | 24.184% | {1: 11887} |
| 64 | add | 49152 | 12172 | 24.764% | {1: 12168, 0: 4} |
| 128 | overwrite | 196608 | 48522 | 24.680% | {1: 48522} |
| 128 | add | 196608 | 49549 | 25.202% | {1: 49545, 0: 4} |
| 256 | overwrite | 786432 | 192028 | 24.418% | {1: 192028} |
| 256 | add | 786432 | 193824 | 24.646% | {0: 4, 1: 193820} |

