# General-Type Matrix restoration contract fixtures

Source-only LIB consumer handoff for OWNER-LANG-BROADBERY-20261214-01 / issue18.
No fixture in this directory has been compiled or run, and none is registered in
the Math gate/archive. Current Matrix/MatrixType still require Ring under memo13.
There is no new general-Type provider here or claim that a compiler fix alone
would admit these clients. LIB retains the actual library restoration obligation.

Settled target, incorporating the owner's explicit ClosedRange bounds:

    Matrix(rows:ClosedRange, columns:ClosedRange, T:Type)
    MatrixType(rows:ClosedRange, columns:ClosedRange, T:Type)

Base construction/lookup/transposition permit arbitrary ordinary Type. Frozen
Ring-conditional Bimodule/scalar/vector/product operations and square Ring
membership keep their exact coefficient/order obligations. Vector stays Type-
general. No implicit Generic bridge, new DataType/BoxType proof, hidden witness,
weakened Field or extra public category hierarchy is selected by these fixtures.

| Source / retained test | Intended future acceptance boundary | Current status |
|---|---|---|
| mrgeneric.as | Separately compiled generic MatrixType(T:Type) value client | Unexecuted; current Ring formal is incompatible with general T |
| mrstring.as | String construction/lookup; associated filling-element builder; immutable publication/reuse | Unexecuted; general-Type provider and filling initializer still required |
| mrnat.as | Natural value construction/lookup without asserting Ring | Unexecuted; current Matrix restricts coefficients to Ring |
| mrtrans.as | Nonnumeric transpose using the frozen dependent-curried Source signature | Unexecuted; general-Type restoration and separate curried-result boundary both required |
| mrnoring.as | Reject a String Matrix as a Ring after ordinary String values qualify | Unexecuted; current earlier constructor rejection is not an admissible pass |
| ../matrix-probe.as, ../matrix-client.as and test/matrix-source-oracles.py | Retain Integer module/square behavior and genuine noncommutative coefficient/vector-action/builder order | Current Ring source608 on matched ClangLo; must be requalified against any restored provider |

The filling-element builder comes from AS3 section5, not a new public category
name. The private Ring Matrix builder originally supplied only new() and
new(Matrix). A subsequent Ring-only filling-constructor tranche adds
new(coefficient); general-Type restoration and these String clients remain
unexecuted. No nullary
String initializer, empty-String-builder reset value or complete set of additional
builder categories is invented. MatrixBuilderType remains the existing prototype.

Preserve unrelated absolute origins, empty bounds, checked exact extents and no
writable alias to published values. These source clients contain unconditional
verification/exact markers; they are not evidence until actually compiled and
executed with matched provider/AO/native inputs and meaningful failure controls.
The candidate markers encode intended assertions, not reported test counts.

Future producer order: linear-storage -> vector-values -> restored matrix-type
-> restored matrix-values -> mrgeneric -> String/Natural clients. Transpose is a
separate acceptance boundary; mrnoring must check the specific Ring constraint
only after its preceding ordinary value controls pass. Requalify retained Integer/
noncommutative/default/negative/ownership clients rather than treating this small
handoff as full generalized Matrix support. No build, compiler rule, timing,
integration lock or implementation session is requested by this handoff.
