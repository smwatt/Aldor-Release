> Historical development record from `libdev/experiments/classical-multiplication/compiler-findings.md` at AS1 commit `b83f1ab978adec5a603c6f3c0aebeb5084fce520`. Original local paths and commands below describe that archived experiment, not active build instructions. Current builds/tests use `distro/lib/aldorstd`; see its AS1.1 preservation audit.

# Compiler and native lowering findings

These are experimental referrals. No compiler, runtime, installed header, skill
or production library is changed.

## Carry ranges survive short chains but are lost in longer ones

Comba's two AddStep operations lower to `adds; adcs; cinc`, keeping the three
accumulator digits in registers. This is already effective native instruction
selection. The unmasked four-product row explicitly regroups the arithmetic
into two four-digit carry chains, but linked ARM64 still takes 44 instructions
for four partial products in overwrite and 42 in accumulation. It retains
redundant additions, comparisons and carry materialization.

The installed foamc_core.h documents a more general AddStep: cin is a full
unsigned digit, and cout may be 0, 1 or 2. Its implementation adds a+b, computes
one carry, adds cin, then adds a second carry. In these particular Aldor
algorithms cin is always a bit, so the two carry events cannot both occur and
cout is a bit. The general implementation exposes that fact poorly across
several consecutive native C expansions.

[carry-chain-repro.as](../../../../modernization/tests/arithmetic-abstraction/carry-chain-repro.as) is a minimal Aldor four-digit
addition with the existing spans and AddStep primitive. Its optimized FOAM,
generated C and native assembly are in [lowering/](lowering/).
[carry-chain-control.c](../../../../modernization/tests/arithmetic-abstraction/carry-chain-control.c) is an independent C-only
diagnostic. No multiplication variant calls it. It evaluates the same four
additions with (1) installed adapters, (2) installed adapters with proved-bit
masks, and (3) Clang's add-carry builtin. Every method is checked against an
independent double-width calculation on 100,000 vectors, including all-maximum
inputs: 300,000 checked results, FAIL0/SKIP0.

Actual linked whole-function counts, including loads/stores and return:

|Control|Instructions|Carry chain|
|---|---:|---|
|Installed adapter, four additions|19|Extra arithmetic and carry tests|
|Same adapter, `cout & 1` after each proved-bit step|12|adds, adcs, adcs, adcs, cset|
|Clang add-carry builtin|12|Same ideal chain|

The matched controls use local output temporaries and commit their four result
digits at the end, so nullable output-pointer checks and different store
ordering do not explain this comparison. An earlier diagnostic writing directly
through adapter output pointers is retained in command logs and is superseded.

[four-masked-row.as](four-masked-row.as) applies this range exposure in ordinary
Aldor using the existing Bits64 And primitive. The masks are mathematically
redundant; their proof is in [proofs.md](proofs.md). Its main overwrite block
uses 35 instructions/four products (8.75/product), and the accumulating block
30/four (7.5/product), with no hot-loop stack accesses. The first unmasked
version remains retained and benchmarked. Neither version uses an Aldor
128-bit scalar, C computational helper, inline assembly or architecture-specific
algorithm source.

A future compiler improvement could track the rule
`cin in {0,1} => AddStep.cout in {0,1}`, preserve that range when generating C,
and select a bit-carry implementation for proved cases. The general full-carry
primitive must retain its current semantics; globally replacing it with a
bit-only operation would be incorrect. Targeted four-way row recognition and
carry regrouping would be a separate loop transformation. Ordinary unrolling
alone does not perform the regrouping. Full automatic discovery is substantially
more work than preserving the local carry-range fact demonstrated here.

The actual recursive context is also inspected, rather than assumed identical
to the standalone wrapper. Resolving duplicate static core names with the
linker map gives a 30-instruction/four-product masked leaf, a 23-instruction/
two-product row2 leaf, a 10-instruction Comba inner loop and a 19-instruction/
two-product Comba2 block. None has a hot-loop call or stack/frame access.
There are ordinary saved values and recursive-call setup outside these loops.
See [linked recursive cores](code-analysis/karatsuba-functions.md) and
[counted loops](code-analysis/karatsuba-loops.json). This explains why the
standalone 35-instruction masked wrapper count should not be substituted for
the 30-instruction leaf actually exercised by Karatsuba.

## Mutable span swapping defeats scalar replacement

[span-swap-repro.as](../../../../modernization/tests/arithmetic-abstraction/span-swap-repro.as) creates two local array views and
selects their order. Updating mutable span variables retains two descriptors:
2 objects/48 requested and runtime bytes at Q3. Expressing the selection by
branches returns the same value with zero objects/bytes. Source, optimized
FOAM, C, linked code and actual allocation output are in [profiles/](profiles/).

This was first caught in the private direct-product Karatsuba leaf, before
timing acceptance. The rejected source/AO/FOAM/C/executable and failing gate
are in [rejected-span-swap-KQ3/](rejected-span-swap-KQ3/). The unchanged Karatsuba
recursion already orders its inputs. Its private leaf module consequently
omits redundant span swapping and retains the same multiplication loops. All
final Q3 leaves and recursion pass zero-allocation gates. Improving scalar
replacement across descriptor-valued assignments could remove this source
constraint generally.

## Existing row reload and unrolled induction work

The unchanged classical row still loads its outer multiplier each iteration:
12 instructions, 3 loads, 1 store per partial product. The cached row control
has 11 instructions, 2 loads, 1 store. Both have no calls or stack accesses
inside the digit loop. Generated C places the source load inside the baseline
loop, where potential C aliasing with result writes inhibits native hoisting.
Preserving the already evaluated scalar argument earlier in optimization is a
specific opportunity; no assumption that arbitrary array loads are invariant
is justified.

Naive two-way row unrolling has a 29-instruction main block for two products,
with multiple induction copies and updates. Two-way Comba has 19 instructions
for two products and a 10-instruction scalar tail. Both are spill-free in the
main block, but their per-row/column setup and tails prevent a universal win.
See [actual linked functions](code-analysis/aldor-functions.md) and
[additional functions](code-analysis/additional-functions.md). These are
observations on this compiler/native toolchain, not claims about all Aldor
compilers or ARM64 processors.
