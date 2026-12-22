# FOAM representation parameters

The public AldorStd interface is explicit and pure:

```aldor
#include "aldorstd"
import from Int;
n: Int := SFixBits();
p: Int := SFloBits();
```

Int and Nat are independent full-native signed/unsigned domains. They provide
the established scalar arithmetic, conversion and scan/format interfaces with
the ordinary Word calling convention. Equal carriers confer neither nominal
identity with SInt/SNat nor a one-word tagged-box guarantee.

The implementation's primitive query interface is:

```aldor
import {
        SFixBits: () -> IntW$MachineNew;
        SFloBits: () -> IntW$MachineNew;
} from Builtin;
```

SFixBits counts fixed-point payload bits, including the signed domain's sign
bit. SFix is a representation family, not an additional Aldor domain. SFloBits
counts normal significand precision including the implicit leading bit; it is
independent of historical FOAM SFlo's binary32 computational carrier.

The selected target and Box profile determine these constants. The shared
native specification and encoders live in `aldor/src/foam_box.h`; libraries
must query it rather than duplicate LoBox/NanBox widths. Unsupported/unknown
targets cannot borrow the compiler host's parameters. Supported explicit target
queries fold to literals; direct generated C and hosted execution use the same
specification. Separate-AO and first-class operations retain the same meanings.

The final public boxing vocabulary is BoxType/BoxInt/BoxNat/BoxFlo/BoxBits/
BoxUnion in Boxing; FixedWidth owns the fixed-width families. Special remains
internal. Package support and the complete architecture remain in progress.
These queries alone do not narrow legacy SInt/SNat or establish
BoxType, Generic or BoxUnion support. See the REP1 implementation ledger under
`dev/notes/05-foam-runtime-and-representation/` in the development repository.

## Separate compilation

Target-dependent parameter constants retain their representation requirement in
AO29.7, including after folding and inlining. A mismatched target import is an
error. Ordinary units with no such requirement keep their earlier AO floor.
The compiler/runtime shared specification remains the source of parameter
values; the AO header records the required profile rather than a second width
table. Native C and interpreter execution require a supported matching profile.


## Internal typed transport

The existing FOAM Box carrier can be a private DataType representation. Typed
argument/result transport and explicit Generic adaptation preserve its complete
encoding; adaptation/extraction do not box it a second time. Matching dynamic
generic and Partial producers must be reemitted for this added capability. The
legacy layout-query contract and AO wire format are unchanged.

This compiler capability introduces no public untyped Box container and supplies
no BoxType class-set or payload-validity proof. Equal encodings or logical tags
do not establish nominal type identity. Native foreign code retaining managed
references uses the existing storage-manager root-region contract; generated
Aldor and supported hosted execution retain their established tracing rules.
Full source wrappers may still allocate even when the direct encoding adaptation
does not. The development [checkpoint05](../../dev/notes/coordination/REP1-checkpoint-05.md)
records exact native/hosted, allocation
and separate-compilation limits; public BoxType/BoxUnion/pointer/package work
continues independently.
