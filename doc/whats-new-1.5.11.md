# Aldor 1.5.11

*Cumulative changes since Aldor 1.5.1*

Aldor 1.5.11 is a major modernization of the Aldor language, compiler, runtime
and mathematical libraries. It extends the language's mathematical
expressiveness, introduces new standard and mathematical libraries,
substantially improves native arithmetic, modernizes the compiler's abstract
machine and execution facilities, and introduces compiler-generated
mathematical documentation.

**Upgrading from 1.5.1 requires a source rebuild.** The compiled library format
has changed. Programs using foreign code should also review how they retain
Aldor objects between calls.

Highlights include richer mathematical notation and language features; new
mathematical and general-purpose library foundations; arbitrary-precision
arithmetic implemented in Aldor; native instruction chaining and general
tail calls; and semantic documentation generation.

## Platform availability

Aldor 1.5.11 continues to support macOS on ARM64 and x86_64, Linux on ARM64,
x86_64 and RISC-V64, and Cygwin on x86_64. Native distributions are provided
for all six platforms. The binary distributions use the NaNBox representation.

## Language

### Unicode in source programs

Aldor source files use UTF-8. Identifiers may include letters from several
alphabets, including the mathematical alphabets used in typeset formulas.

| Alphabet | Examples of identifiers |
| --- | --- |
| Greek | `α`, `β`, `Δ`, `λόγος`, `α̇` |
| Extended Latin | `î`, `ź`, `ü`, `café`, `mały`, `rața` |
| Mathematical bold | `𝐀`, `𝐱`, `𝐇𝐚𝐮𝐬` |
| Mathematical double-struck | `ℝ`, `𝔽`, `ℍ𝕠𝕞` |

In an identifier, each Latin or Greek base character may carry **at most
one diacritical mark**. The limit applies separately to each letter, as in
`íj́`. Precomposed and decomposed spellings denote the same identifier.
For example, `ż` and `ż` are equivalent, as are `ά` and `ά`. Combinations
such as `q̇`, `j́` and `α̇` are valid even without a precomposed character.

The following letters are the base characters.

| Alphabet | Base characters |
| --- | --- |
| Extended Latin | `ABCDEFGHIJKLMNOPQRSTUVWXYZ` |
| | `abcdefghijklmnopqrstuvwxyz` |
| | `Æ Ð Ø Þ ẞ Đ Ħ Ł Ŋ Œ Ŧ Ǝ Ə Ʒ Ǥ` |
| | `æ ð ø þ ß đ ħ ł ŋ œ ŧ ǝ ə ʒ ǥ ı ĸ ȷ` |
| Greek | `ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ` |
| | `αβγδεζηθικλμνξοπρστυφχψω` |
| | `ς ϵ ϑ ϰ ϖ ϱ ϕ` |

Any of the following 15 diacritical marks may accompany any base character
listed above. The dotted circle shows the position of the base character.

| Diacritical mark | Diacritical mark | Diacritical mark |
| --- | --- | --- |
| `◌̀` Grave | `◌̆` Breve | `◌̌` Caron |
| `◌́` Acute | `◌̇` Dot above | `◌̣` Dot below |
| `◌̂` Circumflex | `◌̈` Diaeresis | `◌̦` Comma below |
| `◌̃` Tilde | `◌̊` Ring above | `◌̧` Cedilla |
| `◌̄` Macron | `◌̋` Double acute | `◌̨` Ogonek |

The compiler warns once when an identifier or string contains Greek
letters that resemble Latin letters and no other Greek letter. For example,
`ΑΟΚ` looks like Latin `AOK` and draws a warning. In `ΟΠΑ`, the `Π` makes
the Greek spelling apparent. The letters remain distinct.

| Greek | Latin |
| --- | --- |
| `Α Β Ε Ζ Η Ι Κ Μ Ν Ο Ρ Τ Υ Χ ο` | `A B E Z H I K M N O P T Y X o` |

The option `-Mno-ALDOR_W_GreekLookalike` suppresses this warning.

Strings and comments can contain Unicode text. In a quoted literal, `"α"`
and `"_u03B1"` denote the same string. The escapes `_uXXXX` and `_UXXXXXX`
take four and six hexadecimal digits respectively. The compiler does not
normalize the resulting text.

### Mathematical operators and punctuation

Aldor supports an extended range of mathematical operators in source expressions.
These include:

- Arithmetic operators such as `+`, `-`, `*`, `/`, `\\`, `^`, `quo`, `rem` and `mod`.
- Mathematical operators `⊕`, `⊖`, `⊗`, `⊘` and `⊙`.
- Logical operators `/\` and `\/`.
- Turnstiles `⊢`, `⊣`, `⊨`, `⫤`, `⟚` and `⟛`.

As with other Aldor operators, the operations available for particular types
depend on their declarations.

Interpreted documentation comments support a wider range of mathematical
notation, including relations, set operations, logical connectives,
quantifiers, arrows, summation and integration symbols. Unicode mathematical
notation is preserved in generated Markdown and rendered in generated LaTeX.

The operations `/\` and `\/` are distinct from the short-circuit forms
`and` and `or`.

#### Paired punctuation

In matchfix notation, an underscore between the delimiters
names the operation. For example, `⌈_⌉` is one identifier. In `⌈x⌉` the
opening and closing delimiters surround the argument to that operation.
The last column shows the equivalent call using the preferred identifier.

| Punctuation | Form | ASCII form | Identifier | Alias | Application |
| --- | --- | --- | --- | --- | --- |
| Square brackets | `[x]` | `[x]` | `[_]` | `bracket` | `[_](x)` |
| Hoare brackets | `⦇x⦈` | `(\|x\|)` | `⦇_⦈` | `(\|_\|)` | `⦇_⦈(x)` |
| White square brackets | `⟦x⟧` | `[\|x\|]` | `⟦_⟧` | `[\|_\|]` | `⟦_⟧(x)` |
| White braces | `⦃x⦄` | `{\|x\|}` | `⦃_⦄` | `{\|_\|}` | `⦃_⦄(x)` |
| Ceiling | `⌈x⌉` | — | `⌈_⌉` | `ceil` | `⌈_⌉(x)` |
| Floor | `⌊x⌋` | — | `⌊_⌋` | `floor` | `⌊_⌋(x)` |

The aliases denote the same operations. For example, `⌈x⌉`, `⌈_⌉(x)`
and `ceil(x)` all select from the same set of overloads. The alias `bracket`
is deprecated.

### Infix operations with several arguments

For `a + b + c` the compiler first looks for an application of `+` to all
three operands. A domain can therefore provide an operation that computes
the sum with a single allocation or in an optimized order.

An applicable fixed-arity operation takes precedence over one that requires
packing the operands into a `Tuple`. Consider a domain with these two exports.

```aldor
+: (T, T, T) -> T;
+: Tuple T -> T;
```

For operands of type `T`, the compiler selects the first operation for
`a + b + c` and the second for `a + b + c + d`. The same rule applies
to ordinary calls. Given `f: (T, T) -> S` and `f: Tuple T -> S`, the call
`f(a, b)` selects the fixed-arity operation.

If no operation applies to the whole chain, the compiler uses the operator's
usual binary grouping. An ambiguous application to the whole chain is an
error. Parentheses preserve explicit grouping, so in `(a + b) + c` the inner
addition remains a separate operation. These rules apply to chains of a
single infix operator and make no assumption about associativity.

### The static type of an expression with `TypeOf(x)`

`TypeOf(x)` gives the static type of `x` without evaluating it. For example,
`TypeOf(f(a, b))` gives the result type of the selected overload without
calling `f`.

### Argument lists and multiple results

Parentheses group expressions. The calls `f(a,b)` and `f((a,b))`
supply the same arguments.

A function can return several results. If a single expression supplies
the entire argument list of a call, its results supply the corresponding
parameters. Consider the declarations

```aldor
f: A -> (C,D);
g: (C,D) -> E;
h: (X,C,D) -> Y;
```

Then `g(f(a))` passes both results of `f(a)` to `g`. In `h(x,f(a))`,
the expression `f(a)` occupies one position after `x`. The call therefore
has two arguments and cannot select the three-parameter operation `h`.

#### Splicing results into a list

The prefix operator `&` inserts the results of an expression into a longer
list. For example, `h(x,&f(a))` evaluates `f(a)` once and passes its
two results as the second and third arguments of `h`. Splicing acts on
one level. A result that is itself a product remains a single value.
The number of results is determined at compile time. A splice can
also occur in a result list, as in `(x,&f(a),y)`.

### Typed pairs

The colons in `:a,b,c:` associate each expression with its static type.
Each expression is evaluated once. A comma inside a call belongs to
that call, so `:g(x,y),z:` gives two pairs.

| Notation | Expansion |
| --- | --- |
| `:x:` | `(TypeOf(x),x)` |
| `:a,b,c:` | `(TypeOf(a),a), (TypeOf(b),b), (TypeOf(c),c)` |
| `(:x,y:)` | `((TypeOf(x),x), (TypeOf(y),y))` |
| `[:x,y:]` | `[(TypeOf(x),x), (TypeOf(y),y)]` |
| `f(:x,y:)` | `f((TypeOf(x),x), (TypeOf(y),y))` |
| `(a,b,&:c,d:)` | `(a,b, (TypeOf(c),c), (TypeOf(d),d))` |
| `(&:a,b:,d,e)` | `((TypeOf(a),a), (TypeOf(b),b), d,e)` |
| `f(a,&:x,y:,b)` | `f(a, (TypeOf(x),x), (TypeOf(y),y), b)` |

The last call passes four arguments to `f`. With the spelling
`f(a,:x,y:,b)` there are three arguments. The middle argument is a
product of two pairs.

Each pair can be formed directly, without declaring a `pair` operation.
For an overloaded expression, the same choice of overload determines
both components. Existing programs can still use an in-scope `pair`
operation to construct a value of another type, such as `Object(C)`.

### Products with one component

A value of type `T` can be used where a value of type `Cross(T)` is
expected, and conversely. These are called *courtesy conversions*.

The two types remain distinct for overload selection, but have the same
representation. Conversion in either direction preserves the value without
allocating a wrapper or loading a component, including when optimization is
disabled. Each conversion removes or adds just one singleton layer.
Among applicable fixed-arity operations, a direct match takes precedence
over one requiring a courtesy conversion.

This changes the compiled singleton layout. Rebuild affected libraries and
their clients together; do not mix old and new singleton objects. The AO
container version does not detect that mismatch automatically. An inherited
inliner limitation remains for scalar comparisons consuming separately
compiled generic `Int32` results. The compiler can reject these with an
`Int32_EQ` representation diagnostic. Separate-call transport is tested with
inlining explicitly disabled (`-Qno-inline`).

### Generic immediate values

Aldor has traditionally supported separate compilation of generic code by
giving every value the same size. An immediate value, such as a machine
integer or a floating-point number, occupied the same space as a reference
to a record or an array.

A type can now declare that it belongs to the category `DataType`. Separately
compiled generic code can then handle values whose sizes depend on the type
parameter. For example, a 128-bit complex number consisting of two 64-bit
floating-point components can be passed and stored directly, without
allocating dynamic storage for the number.

### Mappings and properties of operations

When one mapping is used in place of another, corresponding parameter types
must be equivalent after matching dependent parameters. The result type may
be more specific. This matters, for example, when a parameter changes from
`Type` to `DataType`.

A category can express a property of a particular named operation, even
when the operation is overloaded. The compiler uses the selected signature
to check the property. An operation-dependent `has` test requires a static
proof.

## Libraries

Two new libraries are under development using the new language features.
AldorStd provides general-purpose types and operations. AldorMath builds
on these to provide mathematical structures and algorithms.

### Primitive values with specific sizes

Two packages are provided for lower-level programming on values with
specific bit sizes. Their public interfaces are still under development.

The `FixedWidth` package groups primitive representations by their width
*N* in bits. For example, `Int32`, `Nat32` and `Bits32` interpret 32 bits
as a signed integer, an unsigned integer and a bit string, respectively.

| Family | Sizes in bits | Computation |
| --- | --- | --- |
| `Int`*N* and `Nat`*N* | 1, 2, 4, 8, 16, 32, 64, 128 | Comparisons at every size. Arithmetic at 16, 32, 64 and 128 bits. Widen smaller operands before arithmetic. |
| `Bits`*N* | 1, 2, 4, 8, 16, 32, 64, 128 | Logical operations, shifts and rotations at every size |
| `Flo`*N* | 16, 32, 64, 128 | Floating-point arithmetic at all four sizes |

The `Boxing` package specifies four types. Each value fits in a single
machine word together with its tag. The types are `BoxInt` for signed
integers, `BoxNat` for unsigned integers, `BoxBits` for bit strings and
`BoxFlo` for floating-point numbers. **Every value of these four types
can be boxed without allocation.**

`SFixBits()` gives the number of bits available for a fixed-point value.
`SFloBits()` gives the significand precision, including the implicit
leading bit. On 64-bit targets the choice of boxing scheme gives the
following sizes.

| Boxing scheme | Int/Nat bits | Flo significand bits |
| --- | ---: | ---: |
| LoBox | 61 | 50 |
| NaNBox | 48 | 53 |

### Arbitrary-precision arithmetic

With the improved efficiency of code generated by the Aldor compiler,
we are moving arbitrary-precision arithmetic from a C support library
into Aldor. The Aldor implementation is fully operational in `Integer`
and `Natural`. It will later replace the big-integer support in the
abstract machine.

Small integers fit directly in a tagged word, while larger integers use
arrays of digits. The transition between the two is invisible to the user.
The implementation selects algorithms according to the sizes of the operands.

| Operation | Algorithms |
| --- | --- |
| Addition and subtraction | Single-pass carry and borrow propagation, with special cases for a single-digit operand |
| Multiplication | Classical multiplication, Karatsuba multiplication and number-theoretic transforms with Chinese remainder reconstruction |
| Division | Single-digit division, classical long division and reciprocal-based division |
| Greatest common divisor | The Euclidean algorithm, with a single-word case |
| Conversion to and from strings | Direct and recursive radix conversion |

In a comparison using Clang and NaNBox, Aldor was faster than GMP in all
15 cases where the operands and result were immediate. With larger values,
some operations are on a par with GMP. Work continues on other cases,
particularly division and remainder.

### AldorStd

Use `#include "aldorstd"` to select the standard library. Existing programs
can continue to use AxlLib, the Aldor Library and Algebra.

| Purpose | Types and operations |
| --- | --- |
| Full native word | `Int` and `Nat` for signed and unsigned arithmetic |
| Fixed width and floating point | see above |
| Arbitrary precision | `Integer` and `Natural` |
| Collections | Arrays, persistent lists, pairs and closed ranges |
| Array access | `Span` and `SpanRW` for read-only and writable views of existing storage |
| Generic interfaces | `Generic(T)` adapts a `DataType` value to the ordinary `Type` convention. `Partial(T)` represents a result or failure |

### AldorMath

Use `#include "aldormath"` for the mathematical library. The categories cover
monoids, groups, rings, integral domains, Euclidean domains, fields, and left
and right modules. `Module(R)` denotes a left module over `R`.

`Monoid` provides exponentiation by a natural number, `^: (%, Natural) -> %`.
The default implementation uses repeated squaring. For every element `x`,
`x^0` is the multiplicative identity. This includes `0^0` in a monoid
with a zero element.

The domain constructors include `QuotientField`, `PrimeField`,
`UnivariatePolynomial`, `SparseUnivariatePolynomial` and
`SimpleAlgebraicExtension`. For example, the following declarations construct
the field of eight elements using the polynomial $α^3 + α + 1$ over
$\mathbb{F}_2$.

```aldor
#include "aldormath"
import from Natural;

F == PrimeField(2);
P == SparseUnivariatePolynomial(F, Natural);
import from F, P;

α == monom(1,1);
p == α^3 + α + 1;
K == SimpleAlgebraicExtension(F, P, p);
```

In `K`, `root` is the residue of $α$. It satisfies `root^3 = root + 1`
and `root^7 = 1`. The operation `lift` gives the unique reduced
polynomial representative.

Construction assumes a prime modulus and a nonconstant irreducible
polynomial. The calls `check!()$F` and `check!()$K`
request explicit checks. The primality test is deterministic below $2^{64}$.
For larger moduli it uses additional randomized Miller–Rabin tests. The
irreducibility check is available over finite fields.

Dense univariate polynomials over a field provide Euclidean division, GCD
and extended GCD. Sparse polynomials can use other ordered exponent domains.
Both representations have builders for accumulating coefficients. Reusing
a builder leaves previously constructed polynomials unchanged.

## Documentation

Aldor generates reference documentation in much the same way as Javadoc.
The documentation generator is part of the compiler, so it already knows
the signatures, the conditions under which operations are available and
which overloads a program uses. Comments can concentrate on the meaning
of an operation without repeating its declaration. Both Markdown and LaTeX
output include links to documented declarations when the compiler can
identify the target.

```sh
aldor -Fmd -Ftex example.as
aldor -Fmd -Ftex example.ao
```

A newly compiled object retains the documentation needed for the second
command. It requires the usual library dependencies. Neither command executes
the program.

| Plain text | Interpreted text | What the comment describes |
| --- | --- | --- |
| `++++` | `++++:` | The source file or a sequence of following items in the same block |
| `+++` | `+++:` | The following declaration, definition or group |
| `++` | `++:` | The preceding declaration or definition |

A `++++:` comment at the beginning of a file can introduce the whole file.
Within a sequence of declarations, it introduces the items that follow
until the next `++++:` in the same block or the end of that block. The rule
applies recursively. A nested block can have its own sections. On leaving
it, the enclosing section resumes.

Interpreted comments support Markdown, mathematics in TeX notation and
references to Aldor identifiers.

```aldor
++++: Coordinates in the plane.
#include "aldorstd"

define Coordinates(T: Type): Category == with {
    ++++: Construction
    point: (T, T) -> %;
    ++: Returns the point with the given coordinates.

    ++++: Access to the coordinates
    x: % -> T;
    y: % -> T;
}
```

The first comment introduces the file. Inside `Coordinates`, the comment
about construction introduces `point`. The next section covers both `x`
and `y`, with a single introduction.

## Compiler and runtime

### Revised Abstract Machine

FOAM, the intermediate code used by the Aldor compiler, has a modernized
set of primitive types and operations. It distinguishes the width of a bit
string from its interpretation and provides operations on the fixed-size
values described above, including binary128 floating-point arithmetic.

The C, Common Lisp and Scheme back ends and the FOAM interpreter support
the revised abstract machine. The available operations vary by target. The
Common Lisp and Scheme back ends can load compiled library dependencies
for use with SBCL and GNU Guile, respectively. The interpreter uses a
segmented stack.

The FOAM reader accepts the traditional S-expression notation and a new
notation with declarations and statement blocks.

### Tail calling

When the last action of a function is to return the result of another call,
the callee can return directly to the original caller. A sequence of such
tail calls can run in constant stack space, even when the functions are
mutually recursive.

Most back ends support tail calling. The cases they can handle depend on
the back end. At `-Q1` and above, the compiler also turns eligible tail
calls to the same function into loops.

### Code generation and execution

The compiler can eliminate temporary data structures and redundant boxing
operations when it can preserve sharing, effects and object lifetimes.
At `-Q3` and above it also enables loop unrolling and memory scheduling.

### Optimization of chaining operations

When two integers are added a digit at a time, each addition produces a
carry for the next. If only the next addition uses the carry, the compiler
can keep it in the processor's carry flag. This avoids copying the carry
to a general-purpose register and restoring it at each step.

At `-Q3` and above, the compiler recognizes such chains both in straight-line
code and in loops. It can also chain borrows in subtraction, word-sized
carries in multiply-add operations and successive remainders in division
by the same divisor. The machine instructions used depend on the target.

### Compiled libraries

The compiler reads individual sections of a compiled library on demand.
Each section has a checksum and can be compressed independently. A compiled
unit that depends on the target's representation parameters records that
requirement. The compiler can therefore diagnose an incompatible import
even when it has already replaced a query by a constant.

### Storage management

The default collector distinguishes pointer-free data from objects that
require scanning. On macOS it identifies the main executable independently
of the order in which dynamic libraries were loaded. The application runtime
starts with at least 100 MiB of free backing storage. Live data may occupy
only a small fraction of this space.

macOS and Linux use a shared POSIX virtual-memory arena. Virtual address
reservation is independent of other uses of process memory. Storage is made
available as required, and unused portions can be returned to the OS.
Cygwin continues to use native Windows virtual-memory facilities.

## Upgrading from 1.5.1

**Square brackets.** The operation used by
`[x]` is named `[_]`. The old spelling `bracket` remains available
as a deprecated name for the same operation. Library authors should change
declarations, definitions and explicit references from `bracket` to `[_]`.
Export the operation only once. Calls written `[x]` or `[x, y]` need no change.

1. **Rebuild libraries and clients from source.** The compiled library format
   has advanced from version 28 to version 29. Recreate `.ao` objects,
   `.al` archives and native libraries in a fresh build directory. The
   compiler and compiler-linked tools require zlib to rebuild.
2. **Check persistent references in foreign code.** With the default
   collector, a foreign global or a foreign heap object that holds an
   Aldor pointer between calls no longer keeps the Aldor object alive
   by itself. Register the object's application base with
   `stoExportReference` and release each successful registration once
   with `stoReleaseReference`. For a stable range of reference slots use
   `stoRootRegion` and `stoRemoveRootRegion`. A retained interior pointer
   requires retention of its owning object. Borrowed arguments used only
   during a call need no persistent registration. These routines are
   declared in `foam_c.h`.
3. **Make argument sequence merging explicit.** Use the
   [splicing operator `&`](#splicing-results-into-a-list) when a function
   call relies on merging several results with other arguments.
   For example, if `f(a)` returns two results, write `h(x,&f(a))` to pass
   three arguments to `h`. Leave `g(f(a))` unchanged when `f(a)` supplies
   the entire argument list.

## Looking ahead

The developments in Aldor 1.5.11 provide a foundation for further work. The
following directions are all currently under development.

- **Lower-cost abstraction.** More effective specialization and optimization
  of deeply composed mathematical domains, allowing highly generic programs
  to approach the efficiency of hand-specialized implementations.
- **Mathematical expressiveness.** Extending the language's treatment of
  mathematical notation, subtyping and algebraic properties of operations,
  such as associativity and commutativity.
- **Library foundations.** Continuing the development of AldorLang, AldorStd
  and AldorMath, with particular attention to the organization of categories,
  composable representations and uniform input and output facilities.
- **Documentation tools.** Extending compiler-generated documentation to HTML,
  alongside Markdown and LaTeX, and developing a new generation of language
  and library manuals.
- **Implementation consolidation.** Completing the retirement of superseded
  abstract-machine primitives and consolidating platform-specific runtime
  facilities.
