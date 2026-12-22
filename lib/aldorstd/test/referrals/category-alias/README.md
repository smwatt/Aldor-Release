# Producer-bound inferred category alias through AO

The provider exports Family, AliasFamily==Family and two consumers. A separate
client supplies D:Family(SingleInteger). Canonical accepts it; ThroughAlias
rejects it as not AliasFamily(SingleInteger). Both provider and canonical-only
positive client compile Q0/Q3; the alias client fails Q0/Q3. Defining consumer
maps in the client instead does not reproduce this failure.

This is the reduced Module/LeftModule membership boundary. Math's public
include currently supplies an exact source alias, so separately compiled AO
clients bind canonical LeftModule. REP1 owns common compiler alias resolution;
no new category identity or library-level compiler patch is introduced here.
Exact commands, diagnostics and compiler hash are retained under
`dev/notes/lib1-evidence/category-alias/results.json`. Matched sealed/boxing
comparison remains separate qualification; no new regression attribution.

The ordinary-provider/ordinary-client variant removes `define` from the inferred
alias; it also fails with the same expected AliasFamily vs actual Family proof.
Thus the observation is not limited to category introduction by `define`.
