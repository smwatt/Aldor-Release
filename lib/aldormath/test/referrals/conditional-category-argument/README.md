# Conditional category argument boundary

Both sealed1.5.10 and current d819 compiler reject a Small-constrained domain as
an argument to a Rich-constrained function inside `if R has Rich`. This holds
for function bodies and add constants (two ordinary diagnostics), and a category
with conditional NeedsRich(R) (one diagnostic), at Q0/Q3. The exact mathematical
instance `if T has Ring then Bimodule(T,T)` with T:Type is rejected too. These are
matched inherited constraints, not new failures or acceptance of a new language
refinement rule. No compiler correction is included.

This is a concrete dependency for the frozen general Vector/Matrix conditional
module contracts. Plain owning storage/bounds/builders and current strongly
constrained field constructors can continue independently. Do not claim a full
Matrix Ring/Module contract while it is absent, introduce a parallel hierarchy,
cast the domain to a stronger category, or add a hidden runtime witness.

The private polynomial Euclidean kernel instead takes the required inverse
operation explicitly. Its public callers still require Field or the established
Field condition. No new coefficient domain/category or weakened public algebraic
contract is introduced. That routine operational parameter is independently
qualified by the full mathematical oracle, not counted as a fix for this boundary.

Evidence: dev/notes/lib1-evidence/conditional-category-argument, memo10. Future
compiler work must state the exact intended existing conditional semantics and
qualify independent positive/negative constraints; do not register today's red
behavior as an immutable language policy. No CPP function ownership is selected.
