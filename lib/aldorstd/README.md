# AldorStd

AldorStd supplies general-purpose foundations, scalar and storage facilities,
and arbitrary-precision arithmetic. It is explicitly selected by clients and
coexists with AxlLib, AldorLib and Algebra through the normal library build/test
cycle. It does not change the default client library.
FOAM still uses its existing BInt implementation.

```aldor
#include "aldorstd"
import from Integer;
x: Integer := 123456789012345678901234567890;
print << x*x << newline;
```

```sh
aldor -laldorstd -laxllib -Q3 -Fx=example example.as
./example
```

AldorStd retains AxlLib bootstrap facilities. Both link options are
required: the include selects AldorStd's Integer, Natural and Array, while
`-laxllib` supplies the historical foundational runtime exports. No libdev
objects, loose provider AO files or previously installed AldorStd are needed.

## Organization

| Directory | Contents |
|---|---|
| `src/base` | Foundational scalar support over existing primitive identities |
| `src/scalar` | Native and fixed-width scalar domains |
| `src/storage` | Index, arrays, read-only/writable spans; transitional Digit identity |
| `src/arithmetic` | Digit arithmetic, Integer/Natural, composed algorithms, conversion |
| `src/text` | Shared number scanner |
| `src/compat` | Experimental historical FOAM BInt compatibility, separately identifiable |
| `test` | Short installed-archive gate and comprehensive mathematical qualification |
| `bench` | Compact performance-preservation driver |

Public `Integer`, `Natural` and `Array` are currently include aliases for the
validated nominal domains `NewInteger`, `NewNatural` and `NewArray`. They select
the same implementations and representations; no conversion wrappers are
introduced. The underlying experimental names and internal algorithm facilities
remain visible to the compiler. Visibility is not a promise that every export
will be a permanent standard-library interface.

## Build and validation

Use the selected, coherent compiler installation and its toolchain environment.
Use the focused library entry point below against an owned installation area.
Normal distribution/rebuild validation includes the installed AldorStd gate.
Compiler, runtime and library development share Aldor-Staging; this library-only
entry point uses private products without rebuilding the distribution:

```sh
export ALDORROOT=/absolute/path/to/isolated/installation
export PATH="$ALDORROOT/bin:$ALDORROOT/toolbin:$PATH"
(cd distro/lib; bash build.sh build aldorstd)
(cd distro/lib; bash build.sh test aldorstd)
```

Select `ALDOR_TOOLCHAIN`, `ALDOR_CC`, `ALDOR_CXX`, `ALDOR_BOX_REP` and existing
GMP paths consistently with that installation's build profile. Do not use this
command to alter an installation owned by another development session.
Installed products are `include/aldorstd.as`, private source headers under
`include/aldorstd-internal`, `lib/libaldorstd.al` and the platform native archive.
The distribution's existing compiler, archive and installation helpers are used.

Routine testing compiles independent Q0 and Q3 consumers against the installed
archives, checking scalars, storage, arithmetic, text, exact errors and forced
GC retention. Exhaustive tests are separate:

```sh
python3 distro/lib/aldorstd/test/comprehensive.py --root "$ALDORROOT"
python3 distro/lib/aldorstd/test/installed-algorithms.py \
    --root "$ALDORROOT" --output "$ALDORROOT/testout/aldorstd-algorithms"
```

The comprehensive adapter regenerates a flat source layout from **current
AldorStd sources** for the frozen qualification drivers. It does not consume
libdev build products. Those recompilation tests complement, rather than stand
in for, the installed-archive tests. Python 3, a native C compiler and existing
GMP headers/library are required for the exact floating-point/provider oracle.
No external dependency is installed by these scripts.

## Scope and compatibility

AldorStd uses the public include aliases Integer, Natural and Array over their
existing nominal implementations. The scalar support and representation limits
are described in the distribution release note. Generic Int32 inlining across
separately compiled code retains the documented inherited limitation.

Use a compiler/runtime/library closure from one coherent package. Source header
comments and release documentation can have a later source revision than the
compiled payload; the package manifest records both identities. Rebuild older
compiled libraries as directed by the 1.5.11 upgrade notice.

Historical design studies and raw qualification/benchmark evidence are retained
in Aldor-Dev and are not part of the public standalone export. Optional source
experiments are not public API or an additional qualification claim. Timing
campaigns remain separate from routine library validation.
