# Arithmetic abstraction controls

These are the general carry-chain, span swap, record alias/escape, Box transport
and native-shift reproducers retained from L1.13 and the independent classical
experiment. Sources are mechanically relocated (private storage include prefix
only), not compiler optimizations or arithmetic replacements. Historical proof,
patches and lowering outcomes are under
`dev/notes/04-values-ownership-and-optimization/arithmetic-abstractions`.

`check.py --root ROOT --output OUTPUT` executes the established C carry oracle
and Q0/Q3 record/alias/escape/Box/span correctness controls. It retains AO, FOAM,
C and linked assembly. AldorStd's comprehensive entry point invokes it and
propagates failure. Expensive performance or whole-compiler validation is not
added to routine testing. Expected optimizer elimination is not asserted:
remaining allocation and instruction costs are diagnostic findings.

`l1.13-shift-control.c` is a separate diagnostic for the historical private
shift-adapter proposal. It is not silently patched into the installed runtime
or required to pass the unchanged stable implementation. The original private
regression patch, exact baseline and results remain alongside the referral.
Full floating/String/object bootstrap and hosted-backend qualifications remain
separate; merely compiling an unused control is not counted as runtime coverage.
