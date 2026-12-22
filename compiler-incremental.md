# Incremental compiler builder (Build 36.0)

This opt-in compiler-only path leaves all existing build entry points unchanged.
It requires Python 3 and an existing, verified, source-matched full build root
(including installed tools and message catalog fixtures). Run from any directory:

```sh
export ALDORROOT="/absolute/path/to/verified build root"
export ALDOR_TOOLCHAIN=clang ALDOR_CC=/usr/bin/clang ALDOR_CXX=/usr/bin/clang++
bash distro/compiler-incremental.sh
bash distro/compiler-incremental.sh --rebuild
bash distro/compiler-incremental.sh --clean
```

Use the same toolchain environment as the full build. The current distribution's
build-fns.sh selects the effective platform flags. Compilation keeps the full
compiler's C++20 flags, defines, include order, and explicit `-x c++` for shared
C sources. Each `--extra-cxxflag=VALUE` adds one argv element; repeat for multiple
options. Paths and option values are passed as argv, without shell evaluation.
Generated Aldor C and runtime/library builds are outside this builder.

For the native Box representation, `ALDOR_BOX_REP=LoBox` (default) or
`ALDOR_BOX_REP=NanBox` selects matching C/C++ compile definitions in the
distribution build flags. Use the same value for the compiler and native
runtime. The builder checks the full build profile before updating the compiler.
NanBox requires a freshly built `nanbox-pointer=unsigned48` cohort. Rebuild all
native products, generated C and clients together if upgrading from signed-48
headers. The new `_NanBoxU48` helper suffix rejects stale native callers at
link time. An incremental build cannot upgrade the runtime.

Objects and compiler-generated depfiles persist in
`$ALDORROOT/.compiler-incremental`, outside the full builder's temporary area.
The driver parses depfile make escaping directly, including escaped spaces,
hashes and dollar signs; it does not interpolate paths into Makefile syntax.
`-MD` tracks system headers as well as project headers. Missing dependencies,
objects or depfiles force recompilation. Object/depfile hashes detect damaged
cache artifacts. Effective flags, compiler identity/content, environment,
source manifest, SDK selection/metadata, full-build log epoch, helper policy
and installed output identity invalidate the cache. Archive tool identity changes rebuild the archive.
A normal source/header edit rebuilds its dependency closure only.

The archive is created afresh from the complete ordered current object list,
using the existing archive/index wrappers in one batch. Main objects are cached
separately. Both executables relink after archive changes; a main-only change
relinks its executable. Links and Darwin signing finish in staging before any
installed build product is replaced. Compilation or linking failure preserves
the installed compiler and invalidates completion state for the next attempt.
Publication of three files uses individual atomic renames, not a filesystem
transaction; interruption during publication is repaired on the next invocation.

`--clean` removes only this cache, retaining installed binaries, libraries,
tools and historical build products. `--rebuild` forces all compiler objects
and outputs to be regenerated. Incremental builders serialize per root with an
OS lock outside the cache. Do not run a full build/reset concurrently in that
root: the unchanged full-build path does not participate in this lock.

Acceptance check (temporarily touches two source inputs and restores mtimes;
does not rebuild libraries):

```sh
ALDOR_TOOLCHAIN=clang ALDOR_CC=/usr/bin/clang ALDOR_CXX=/usr/bin/clang++ \
  python3 distro/modernization/tests/compiler-incremental-test.py "$ALDORROOT"
```

The check also injects failure in the second executable link and verifies that
the archive and both installed executables retain their original hashes.
The check requires an already populated incremental cache. Logs, timings and
counts are written under `$ALDORROOT/incremental-validation`. Run the existing
29 compiler self-tests separately, from `distro/aldor/test`, using that root.

Build 36 shared primitives are an explicit exception to historical C-as-C++
compilation: `NativeC` in `src/OkFiles.sh` compiles with HOST_CC and C99 flags.
The cache includes C compiler identity, C flags and source classification, as
well as dependency files. Public foamc headers install with compiler artifacts;
changing them invalidates dependent objects. Runtime libraries still require
an ordinary runtime/full rebuild.
`--extra-cflag=ARG` adds one C99 compiler argument (parallel to
`--extra-cxxflag=ARG`). Its cache policy is independent of shell quoting.
The incremental acceptance test covers the native C source, the shared inline
header closure, C99 flags, and failure/recovery using the observed source list.
