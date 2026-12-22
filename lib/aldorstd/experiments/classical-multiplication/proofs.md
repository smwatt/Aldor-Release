> Historical development record from `libdev/experiments/classical-multiplication/proofs.md` at AS1 commit `b83f1ab978adec5a603c6f3c0aebeb5084fce520`. Original local paths and commands below describe that archived experiment, not active build instructions. Current builds/tests use `distro/lib/aldorstd`; see its AS1.1 preservation audit.

# Contracts and correctness arguments

Let B be the native digit radix, nx and ny the supplied input lengths, and N
the supplied destination length. Digits are unsigned, least significant first.
Lengths need not be normalized. Empty inputs represent zero. All indices and
nx+ny must be representable and lie in actual allocated arrays; N >= nx+ny.
The destination must be disjoint from both inputs. Inputs may overlap each
other, including equality. Workspace, when used by Karatsuba, is disjoint from
inputs and destination and has at least the queried extent. Destination and
workspace spans may start at any valid absolute index. Overwrite operations
initialize every destination digit, including excess extent. Accumulating
operations require every destination digit initialized and return the unique
overflow bit in old(r)+x*y = new(r)+carry*B^N. No result/workspace allocation is
permitted in prepared Q3 kernels. Span descriptors, domain initialization and
array allocation are prepared by the caller before allocation measurement.

The mathematical algorithms contain no constant digit width. The binding uses
the same Chain64 primitives as the snapshotted DigitArithmetic and deliberately
rejects non-native64 execution. This is the current interface's supported
target, not an assertion that Chain64 is portable to arbitrary native widths.
There is no Aldor 128-bit scalar domain in any algorithm.

## Direct partial products

For digits a,b <= B-1, a*b <= (B-1)^2 = (B-2)*B+1. Consequently its high digit
is <= B-2. The low-digit addition produces a bit c <= 1, so hi+c <= B-1 and
cannot overflow a digit. This justifies incrementing high without another
carry-out digit.

Each pair adds exactly a[i]*b[j]*B^(i+j): the first addition replaces the low
digit and moves its carry into high; the next addition moves its carry to the
following digit; subsequent increments are the usual radix-B carry operation.
All other digits are preserved. For overwrite, after each pair the destination
equals the sum of the processed nonnegative partial products. That sum is at
most the full product, and x*y < B^(nx+ny) <= B^N. Thus no carry can leave the
supplied extent. The next high digit is always present because
i+j+1 <= nx+ny-1 < N for a nonempty pair. Empty inputs have no pairs.

For accumulation, retain the same statement modulo B^N and count escaped
carries. Every intermediate sum is bounded by old(r)+x*y < 2*B^N. Therefore
there is at most one escaped carry in the entire operation; recording a single
bit is exact. The implementation checks the limit *before* each propagation
access. Upon completion it returns that bit. The overwrite caller clears the
entire destination, then invokes this same bounded accumulating kernel.

Propagation need not be rare or short. For native all-maximum balanced inputs,
the measured histogram includes lengths up to n-1. Statistics count the number
of subsequent digits visited after the addition into r[i+j+1]; they do not
count that high-digit addition itself. No probability assumption enters the
correctness argument.

## Three-digit column accumulation

At the start of column k, let C be the carry from all lower columns. Adding
each product into (acc0,acc1,acc2) maintains
S = C + sum(processed products in column k). In accumulating mode also add
the old destination digit at k. AddStep's incoming carry is always a bit;
the two consecutive steps and final increment preserve the full sum exactly
provided S < B^3. Emitting S mod B and shifting the other two digits gives
floor(S/B), so induction over columns reconstructs the product (or old(r)+the
product). Columns nx+ny-1 and any excess extent have no products but still
flush the carry and process initial destination digits. The remaining carry
after N columns is 0 for overwrite and 0 or 1 for accumulation.

A sufficient, target-independent column-length limit is L <= B+1, where
L=min(nx,ny). Maintain C <= L*(B-1). A column contributes at most
L*(B-1)^2 and, in accumulating mode, at most B-1 from old(r[k]). Therefore
S <= L*B*(B-1)+(B-1) <= B^3-1 for L<=B+1. Also
floor(S/B) <= L*(B-1), preserving the bound. Every intermediate partial sum is
nonnegative and at most S, so acc2 never wraps. This common bound is sharp for
arbitrary accumulating inputs: at length L=B+2, take both inputs and the initial
destination entirely B-1. At the peak column S=L*B*(B-1)>=B^3 for B>=2. Thus
three digits no longer suffice in general. For overwrite and native B>=3,
all-maximum inputs at L=B+2 give peak S=L*B*(B-1)-B>=B^3 too. Special larger
columns can still fit; the maximum universal common bound is B+1. The source
comments use the simpler sufficient L<=B condition, which already exceeds any
addressable native array. Artificial-radix cases outside B+1 are counted
separately as unbounded column-model controls, not passing three-digit kernels.
Existing addressable native-digit arrays have length far below B, satisfying
the contract automatically; storage size/header/signed-count checks restrict
them before an actual array exists. The mathematical proof does not assume
that the third digit is a carry bit: acc2 can be as large as L-1.

For column k the exact contributing range is
max(0,k-ny+1) <= i < min(nx,k+1), j=k-i. These bounds are computed once per
column. Each inner iteration increments the first absolute Index and decrements
the second; it performs no multiplication/division to calculate an index.
The second index may wrap after its final access when its absolute start is
zero; the wrapped value is never read or used in another access. One may
instead view it as an unused machine induction update. Every accessed index
is in its input span. k+1 and all absolute address computations fit because
the spans belong to addressable allocated arrays.

## Rows, two-way loops, and Karatsuba

The original row kernel is unchanged. Its invariant after j iterations is the
usual multiplication prefix plus a single full-digit carry. The cached-row
control applies the identical MulAdd primitive, and two-way row unrolling
performs two consecutive instances followed by an optional single tail. Comba
unrolling applies the identical two AddStep operations twice, preserving the
same accumulator invariant. No separate partial sums, approximation, SIMD,
specialized fixed-size arithmetic or architectural source is introduced.

The four-digit row first assembles d*X+c, where X is the four-digit input
block and 0<=c<B. Four wide products and a shifted high/low addition chain
produce four low digits and high digit h. A second carry chain adds the four
old result digits R. The complete value is d*X+c+R <=
(B-1)*(B^4-1)+(B-1)+(B^4-1) = B^5-1. Thus the final h+carry cannot overflow
a digit. The intermediate product high digit also fits. The tail is the
original scalar MulAdd rule. Every AddStep in either chain starts with incoming
carry 0 or a carry proved to be 0 or 1, hence its outgoing carry is also a bit.
The masked variant's eight `&1` operations therefore preserve the mathematical
answer exactly. They expose a range fact that the general full-carry adapter
does not preserve well through native optimization. Exhaustive four-digit
models at radices 2 and 4 check all blocks, multipliers, incoming full-digit
carries and initial four-digit result contents; Q0/Q3 native oracles cover
complete multiplications and tail lengths. No new primitive is introduced.

Karatsuba recursion, differences, recombination, bounds, checks and workspace
planning are the snapshotted implementation. Only domain/library names selecting
the classical leaf change; runtime cutoff is the existing constructor parameter.
The leaf needs no workspace, so for a fixed cutoff its exact workspace bound is
unchanged. The private ordered kernel module omits redundant span swapping:
the unchanged recur! already establishes nx<=ny before every classical leaf.
Its multiplication loops are the same primary Aldor loops. See source-diffs.json
and the retained rejected span-swap evidence for this preparation detail.

## Validation scope

Exact native values and destination/operand guards are checked against Python
integers and independently against GMP. Exhaustive artificial-radix models
enumerate input digit arrays (including leading zeros) and multiple initial
destinations; for radix 2 and short inputs every initial destination is
enumerated. These are independent algorithm models, not execution on another
native digit width. Native Q0 controls establish value correctness, while Q3
allocation counters establish the optimized prepared-storage property.
