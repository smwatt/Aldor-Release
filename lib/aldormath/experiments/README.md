# Unqualified mathematical builder membership probes

integer-actions.as and builder-actions.as preserve the actual attempts to add
self Bimodule and ModuleBuilder membership through separate extension views.
They are not registered library modules. Current compilation rejects the Ring
parameter at that extension boundary. Std's associated immutable Integer builder
is implemented/qualified separately; no mathematical builder membership is
claimed by these probes. Continue with explicit provider-view investigation.

`linear-storage.as` and `storage-probe.as` are a private fixed-
extent builder experiment. They reuse Array/Partial and private publication/read
callbacks, transfer completed storage, copy old values and lazily allocate on
reuse. They are not Vector/Matrix, final additional builder categories, public
bounds semantics or a representation/tag mechanism. Initial Q0/Q3 native/interpreter32 observations pass after a record selector
shadowing correction; nonnumeric component, invalid/incomplete entry, GC and
bound mapping tests remain necessary.
The public constructor must hide the test's representation callbacks. Complete
Vector/Matrix conditional algebra still needs the separate memo10 constraint
boundary; no false membership or wrapper is registered here.
