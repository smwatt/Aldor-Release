#!/bin/bash
# lang1-libraries.sh: Recompile only the affected providers in a private
# test overlay. The caller.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

# Recompile only the affected providers in a private test overlay. The caller
# owns ALDORROOT and its archive copies; compiler/runtime inputs are read-only.
# As with the parent fixture runner, inputs must be a preverified full root
# matching the selected source and native profile. Archive presence is not that
# provenance check, and this helper does not upgrade old proof-less products.
set -e
# Build helpers use LIBPATH as their write directory. ALDORROOT alone does not
# redirect an inherited library or include path into the private overlay.
export LIBPATH="$ALDORROOT/lib" INCPATH="$ALDORROOT/include"
export ALGEBRAROOT="$ALDORROOT" ALGEBRA="$ALDORROOT/lib/libalgebra.al"
export ALDORARGS= AXIOMXLARGS= ALDOR_EXTRA_ALDOR_ARGS=
source "$1/build-fns.sh"
modules="$1/lib/aldorstd/src/modules.list"
if ! grep -Fxq 'arithmetic/new-integer' "$modules"; then
    echo 'LANG1 library overlay: Integer is not registered' >&2
    exit 1
fi

# AggregateTypes precedes Integer in the registered dependency order. The
# verified input root supplies that unchanged prefix; only the suffix below
# changes. Reemitting AggregateTypes would also require its storage/arithmetic
# dependents. A missing member is an input failure, not permission to improvise
# a partial prefix rebuild. Check listing success independently of membership.
if grep -Fxq 'base/aggregate-types' "$modules"; then
    if ! members=$(uniar t "$ALDORROOT/lib/libaldorstd.al"); then
        echo 'LANG1 library overlay: cannot list input AldorStd archive' >&2
        exit 1
    fi
    if ! printf '%s\n' "$members" | grep -Fxq 'aggregate-types.ao'; then
        echo 'LANG1 library overlay: registered AggregateTypes missing from verified input' >&2
        exit 1
    fi
fi

printf 'LANG1 overlay: ALDORROOT=%s\nLIBPATH=%s\nINCPATH=%s\n' \
    "$ALDORROOT" "$LIBPATH" "$INCPATH"

# Registration and order come from the same list as the distribution build.
# Source files which exist but are unregistered are not library dependencies.
affected=no
while IFS= read -r module || [ -n "$module" ]; do
    [ -n "$module" ] || continue
    if [ "$module" = arithmetic/new-integer ]; then affected=yes; fi
    [ "$affected" = yes ] || continue
    compileAldorIntoLib "$1/lib/aldorstd/src/$module" libaldorstd \
        -laxllib -laldorstd -Q3 -Fao -Fo
done < "$modules"
compileAldorIntoLib "$1/lib/axllib/src/object" libaxllib -laxllib -Q3 -Fao -Fo
ranlibCmd "$ALDORROOT/lib/libaldorstd.$ALDOR_LIBEXT"
ranlibCmd "$ALDORROOT/lib/libaxllib.$ALDOR_LIBEXT"
