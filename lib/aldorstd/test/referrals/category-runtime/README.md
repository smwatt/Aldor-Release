# Runtime Category-argument marker referral

Separate from category-valued parent export substitution. Each fixture defines
`Marker(C:Category)` without inheriting C, so it needs no parent-export repair.
The domain has the marker at compile time; its dynamic `has` query is wrong for
Join(A,B) and crashes for an anonymous `with`. Named A passes. With unconditional checks,
the same failures also occur at Q3; earlier bare-assert Q3 positives were vacuous. Both the sealed1.5.10 ClangLo compiler and the current frontend
trial reproduce the same results, including two spurious `Nil` compiler-output
lines for the anonymous argument. A failed runtime assertion returns exit0 in
this runtime: the exact `PASS` stdout must also be checked.

Exact sources, commands, compiler hashes and outputs are retained in
`dev/notes/lib1-evidence/category-parent-next/runtime-marker/`.
These are inherited unsupported runtime paths, not passing frontend controls.
No library cast, marker replacement or nominal alias conceals them. Reproduce
with Q0/Q3 native C99 and interpreter using AxlLib; no Std dependency is needed.
The separately registered category-parent gate tests inherited operations for
anonymous/compound arguments, and dynamic marker identity for named arguments.
It makes no claim that this independent runtime failure is fixed.
