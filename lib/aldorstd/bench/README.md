# AldorStd benchmark controls

These optional drivers use an explicitly selected coherent compiler/runtime and
installed AldorStd archive. They are separate from routine build validation.
Each driver documents its arguments through `--help`; preserve source/product
identity and record the actual environment when comparing installations.

Use the same mathematical inputs and correctness oracles for every compared
provider. Report unavailable cases and failed controls explicitly. Keep fresh,
reused and prepared lifetimes separate, and distinguish actual representation
and allocation observations from mathematical values. A successful preflight
is not timing or whole-range performance acceptance.

Historical measurements, private design notes and raw evidence remain in
Aldor-Dev. They are not copied into the public source export. The release note
contains only its separately qualified public arithmetic statements.
