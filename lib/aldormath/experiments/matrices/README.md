# Ring matrix implementation candidate

Owner instruction recorded in LIB1-update-13 supersedes the proposed LIB
Broadbery work. Matrix/MatrixType here require R:Ring and retain explicit
ClosedRange row/column bounds. This is library source only. It is not registered
in modules.list or exposed by the public include/archive.

Dense values own an Array(R) and expose no writable storage. The associated
builder lazily creates zero storage, copies an immutable input, transfers storage
at build!, then detaches it. Aliases of a reused builder cannot mutate a published
value. Exact Natural extent products precede checked Nat conversion. Empty
rectangles avoid conversion/iteration of a possibly full-native other axis.
Absolute indices are checked and converted through existing Integer operations.

Square multiplication and the generic product use one private dot-product body;
left and right scalar actions retain coefficient order. Square Ring membership
requires equal bounds, including origin. Transpose and generic product retain
the frozen dependent curried signatures. Their separate clients currently fail
return-binder substitution; the provider alone compiling is not qualification.
The later Vector continuation implements both ordered vector actions; see below.
A separately compiled SquareMatrix alias remains incomplete.
No replacement public signature, cast, compiler workaround or false contract is
accepted. MatrixBuilderType is a prototype pending the exact owner naming reply.

The source runner is test/matrix-source-oracles.py. Initial coherent ClangLo
Q0/Q3 native/interpreter348 observations pass: basic76, independent integer and
noncommutative products/scalar laws256, invalid-index diagnostics16. That is a
source prototype boundary, not the complete frozen matrix contract. An earlier
single interpreter failure is retained; 24 fresh original-verifier executions
subsequently pass, without claiming its cause is understood. Expanded managed
coefficient checks initially stopped on test-source range/conversion errors;
they are corrected but await execution after the reserved quiet interval.

The corrected expanded source gate now passes424/0 in all four compiler/boxing
configurations (Q0/Q3 native/interpreter plus native GC). It includes 50 managed
checks, with nine forced collections per optimization level (four during
partially filled construction and five after publication/reuse), checked extent
and capacity failures, forced-false diagnostics and Natural-as-Ring rejection.
The Math runner exposes this as the opt-in --case matrix-source gate. Full
curried/vector/alias boundaries and the historical failure above remain distinct.

## Vector continuation against accepted Partial(DataType)

Vector(bounds:ClosedRange,T:Type) supplies immutable values, absolute-index
lookup, traversal and conditional component algebra. Its builder is a prototype
reusing LinearStorageBuilder; the reduced associated captured-extent scheduling
failure remains REP-owned. Conventional Bimodule proof is still rejected. No
complete Vector or builder admission is claimed. The optional vector-source gate
checks values, nested managed values/GC and exact invalid-input diagnostics.

MatrixType now exports both frozen row/column Vector actions. One ordered dot
loop serves these and matrix multiplication. Rectangular noncommutative oracles,
separate generic clients, distinct origins and empty inner ranges pass. Provider
order is linear-storage, vector-values, matrix-type, matrix-values, then clients;
recompile those AO/native providers together. Both remain outside public archives.

Matched accepted8f/d180 ClangLo source results: Matrix468/0/0 and Vector198/0/0
(Q0/Q3 native/interpreter, native GC), public exact710/0/0 and backend20/0/0.
Earlier424/all4 and full-Math receipts retain their original source scope; no new
all-world/full-Math/hosted-Math/performance claim is inferred. See
dev/notes/lib1-vector-first.md and memo14 for evidence and remaining dependencies.

The subsequent bounds-derived Vector builder continuation passes310/0/0 on
that same matching ClangLo closure. Its private adapter derives the checked
extent from bounds rather than carrying a redundant local extent argument.
General builder clients, empty builds, copy/publication/alias/reuse, nested
managed-value GC and invalid-state diagnostics are now covered. The affected
Matrix source chain is recompiled and passes468/0/0. Earlier198/468 receipts
retain their earlier sources. Mathematical builder/module proof, complete
constructor admission and the independent bcapture compiler referral remain
open; this invariant cleanup is not a compiler scheduling fix.
