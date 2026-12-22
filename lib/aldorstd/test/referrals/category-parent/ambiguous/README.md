# Duplicate imported category constructor control

Compile left.as and right.as separately with AxlLib, then client.as. The sealed
1.5.10 compiler rejects it with the ordinary two-meanings diagnostic. Private
f5e8fe10's eager parent-self closure instead recursively forces its own lazy
return category and traps. The export-time correction restores the diagnostic.
The normal category-parent runner includes the same pattern and a valid mixed
parameter overload at Q0/Q3; explicit factory qualification is tested separately.
Exact original commands/outputs and LLDB stack are retained under
lib1-evidence/category-parent-next/export-time. These are ordinary invalid-source
diagnostics, not a new overload-selection policy.
