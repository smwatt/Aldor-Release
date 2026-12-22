# Explicit Generic transport regression fixtures

The scalar/Word runner and hosted runner are registered in normal primitive
validation. First-world Clang/LoBox passes6011 native/interpreter checks and18
hosted checks in the initial scalar tranche. The follow-up includes record and
closure reference/GC controls and default-inlining DataAccess clients. Public
Std clients now run in Std's normal gate. Final frozen four-world acceptance is
pending. The original Record capability failure is retained in dev/notes.

An independent DataAccess constructor uses no new Builtin and exposes captured
DataType identity and result-only methods. The prior alias compiler crashes on
its separate client; retain that regression alongside Generic.

The client must compile against separate AO providers at Q0 and Q3. Use the
existing datatype-int128 provider and independent 128-bit oracle corpus. Check
exact nominal typing, ordinary Integer identity, full-width value round trips,
nested Generic, ordinary NewArray storage and a returned closure retaining a
boxed wide value through repeated GC. Measure adaptation/extraction separately:
ordinary Word transport has zero allocation; wide adaptation may allocate one
leaf scalar cell, and extraction must allocate none. Repeated extraction must
not depend on specialization or cross-AO inlining.

Malformed private Builtin signatures and Generic(T)/Generic(U) nominal confusion
are negative source tests. Side effects in source expressions must execute once.
The final runner must be included in normal validation with observed counts and
failure propagation before these facilities are accepted.

Transport allocation samples bind the operation exports once during module
initialization. Also record complete source wrapper calls separately: constructor
cache keys and lazy import work can allocate at Q0, even when adaptation itself
preserves ordinary Word identity. Keep those adverse costs visible; do not call
operation-only samples proof that every source wrapper is allocation-free.
Wide extraction and live-value retention are separate assertions. No BoxType
allocation acceptance is implied before the verified restricted types exist.
