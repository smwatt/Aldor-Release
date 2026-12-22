# Anonymous export detection boundary

Compile root-exports.as separately with -laxllib -Fao -Fo, then root-client.as
with root-exports.o. Sealed and current compilers at Q0 both print false three
times, even though Base explicitly exports sqrt. This probes anonymous-category
`has` detection and its conditional export; it is not yet assigned a compiler
fix or an accepted public semantic change. Actual Integer's public Math view
reports a square-root export, while generic Complex's conditional abs is absent.

Exact commands/results: dev/notes/lib1-evidence/conditional-export-has/results.json.
No public SquareRoot capability category is introduced to hide this boundary.

Matched LoBox follow-up uses read-only original installed c8 compiler (SHA
asserted against initial verified manifest), current rebuilt LoBox compiler,
recorded AxlLib archive hashes, and Q0/Q3. A direct static `needsRoot` requirement
compiles/executes positively. Three independent Boolean assertions then report
direct/generic/conditional `has false` in every run; no chained display is the
only oracle. Exact generated controls, commands, outputs and hashes are retained
in `dev/notes/lib1-evidence/conditional-export-has/matched-assertions.json`. This
is an inherited boundary observation, not a new regression or approved semantic
change. Complex stays unregistered pending proper support.

The [identity/diagnostic audit](../../../../../../dev/notes/lib1-evidence/conditional-export-has/provenance.md)
links existing installed/compiler/native/runtime receipts. All12 false guards
are diagnostic failures despite exit0. Current native AxlLib/per-run ALDORROOT
provenance gaps remain explicit; no compiler-versus-runtime cause is assigned.
No rerun or new qualification is made for this acknowledgement.
