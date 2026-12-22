#!/bin/bash

doBuild() {
    export PATH="$ALDORROOT/bin:$PATH"

    #
    # Set up directory variables
    #
    local AldorSrc=`( cd ../../src ; pwd )`
    local RuntimeSrc="$PWD"
    
    #
    # Install include files
    #
    # FIXME: Should clean so no .h needed other than foam_c.h
    cpCmd "$AldorSrc/foam_c.h"   "$ALDORROOT/include"
    cpCmd "$AldorSrc/foam_c0.h"  "$ALDORROOT/include"
    cpCmd "$AldorSrc/optcfg.h"   "$ALDORROOT/include"
    cpCmd "$AldorSrc/foamopt.h"  "$ALDORROOT/include"
    cpCmd "$AldorSrc/cconfig.h"  "$ALDORROOT/include"
    cpCmd "$AldorSrc/platform.h" "$ALDORROOT/include"

    # Public dependency closure; compiler-only dispatch/bridge headers stay private.
    local header
    for header in machineops.h foamc_types.h foamc_core.h foamc_int.h foamc_bits.h foamc_float.h foamc_boxflo.h foamc_float16.h foamc_float128.h foamc_float128_arith.h foamc_char.h foamc_conv.h foamc_adapter.h foam_box.h; do
        cpCmd "$AldorSrc/$header" "$ALDORROOT/include"
    done


    #
    # Install run time for lisp
    #
    cpCmd foam_l.lsp "$ALDORROOT/lib"
    cpCmd foam_s.scm "$ALDORROOT/lib"
    cpCmd foam_s_primitives.scm "$ALDORROOT/lib"
    cpCmd foam_s_legacy.scm "$ALDORROOT/lib"
    cpCmd foam_l_primitives.lsp "$ALDORROOT/lib"
    cpCmd foam_l_records.lsp "$ALDORROOT/lib"
    cpCmd foam_s_records.scm "$ALDORROOT/lib"
    cpCmd foam_l_loader.lsp "$ALDORROOT/lib"
    cpCmd foam_l_legacy_compiler.lsp "$ALDORROOT/lib"
    cpCmd foam_s_loader.scm "$ALDORROOT/lib"
    cpCmd foam_l_fma_exact_finite.lsp "$ALDORROOT/lib"

    
    #
    # Build library
    #

    ( cd "$LIBPATH" ; rmCmd libfoam.$ALDOR_LIBEXT )

    # Compile the remaining C substrate and the C++20 runtime units.

    # Keep pathname-bearing options out of scalar CFLAGS: the generic build
    # helper intentionally word-splits CFLAGS, which breaks source paths that
    # contain spaces (for example, "Aldor Spin" on macOS).  Pass the include
    # directory as a separately quoted argument below.
    export CFLAGS="-DFOAM_RTS -O -DNDEBUG"
    if [ "${FOAM_BOX_GC_DIAGNOSTICS:-0}" = 1 ]; then
        export CFLAGS="$CFLAGS -DFOAM_BOX_GC_DIAGNOSTICS"
    fi

    local CSrcFiles="foamc_core.c"
    local CppSrcFiles="
        cport.cpp opsys.cpp store.cpp sto_debug.cpp memclim.cpp
        foam_c.cpp foam_cfp.cpp foam_i.cpp
        dword.cpp util.cpp xfloat.cpp output.cpp foamopt.cpp compopt.cpp
        timer.cpp format.cpp table.cpp btree.cpp bigint.cpp
    "

    local f
    for f in $CSrcFiles ; do
        compileCIntoLib "$AldorSrc"/${f%.c} libfoam
    done
    for f in $CppSrcFiles ; do
        compileCppIntoLib "$AldorSrc"/${f%.cpp} libfoam "-I$AldorSrc"
    done


    # Optional allocator-debug runtime.  Production libfoam.$ALDOR_LIBEXT has no
    # per-allocation debug wrappers or tracking machinery.
    ( cd "$LIBPATH" ; rmCmd libfoam-debug.$ALDOR_LIBEXT )
    local saveCFLAGS="$CFLAGS"
    export CFLAGS="$CFLAGS -DSTO_DEBUG_ALLOCATOR"
    for f in $CSrcFiles ; do
        compileCIntoLib "$AldorSrc"/${f%.c} libfoam-debug
    done
    for f in $CppSrcFiles ; do
        compileCppIntoLib "$AldorSrc"/${f%.cpp} libfoam-debug "-I$AldorSrc"
    done
    export CFLAGS="$saveCFLAGS"
    ( cd "$LIBPATH" ; ranlibCmd libfoam-debug.$ALDOR_LIBEXT )

    # Prepend with UNICL=-Wv=1 to see exact compile command executed.
    # Prepend with UNICL=-Wv=3 to also unicl command line.
    # B41.6c: optimize the C implementation as well as FOAM. -Qno-cc remains
    # available for diagnostic compilation; it is not the runtime build policy.
    compileAldorIntoLib runtime libfoam -Fao -Fo -Flsp -Fc -Ffm \
        -Q3 -Qinline-all -Qcc -Csmax=0 -Cargs=-g \
        -W runtime -W check -M no-ALDOR_W_OverRideLibraryFile || return $?

    # A debug-runtime program needs the same generated bootstrap as release.
    # Reuse its C99 object; allocator instrumentation lives in the debug substrate.
    (
        cd "$LIBPATH"
        doar x "libfoam.$ALDOR_LIBEXT" "runtime.$ALDOR_OBJEXT"
        arReplaceCmd "libfoam-debug.$ALDOR_LIBEXT" "runtime.$ALDOR_OBJEXT"
        rmCmd "runtime.$ALDOR_OBJEXT"
        ranlibCmd "libfoam-debug.$ALDOR_LIBEXT"
    ) || return $?

    # B41.6a: bootstrap lookup dependencies are a build failure, not a grep
    # diagnostic. Check both IR imports and backend-generated initializers.
    python3 "$RuntimeSrc/runtime-no-gets.py" "$LIBPATH/runtime.fm" \
        "$LIBPATH/runtime.c" || return $?
    rmCmd "$LIBPATH/runtime.c" "$LIBPATH/runtime.fm"
    
    ( cd "$LIBPATH" ; ranlibCmd libfoam.$ALDOR_LIBEXT )
}
    
source "$ALDORROOT"/toolbin/build-fns.sh ; doMain "$@"
