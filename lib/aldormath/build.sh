#!/bin/bash
# build.sh: AldorMath uses the distribution compiler and archive helpers
# after AldorStd.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

# AldorMath uses the distribution compiler and archive helpers after AldorStd.
here=$(cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)

doBuild() {
    local file
    cpCmd "$here/src/aldormath.as" "$ALDORROOT/include" || return $?
    cpCmd "$here/src/aldormath-internal.as" "$ALDORROOT/include" || return $?
    createEmptyArchive "$ALDORROOT/lib/libaldormath.al" || return $?
    createEmptyArchive "$ALDORROOT/lib/libaldormath.$ALDOR_LIBEXT" || return $?
    while IFS= read -r file; do
        [ -n "$file" ] || continue
        compileAldorIntoLib "$here/src/$file" libaldormath \
            -laxllib -laldorstd -laldormath -Q3 -Fao -Fo \
            ${ALDORMATH_CODE_FLAGS:-} || return $?
    done < "$here/src/modules.list"
    (cd "$ALDORROOT/lib"; ranlibCmd "libaldormath.$ALDOR_LIBEXT")
}

doTest() {
    python3 "$here/test/check.py" --root "$ALDORROOT" "$@"
}

doReset() {
    rm -f "$ALDORROOT/lib/libaldormath.al" \
        "$ALDORROOT/lib/libaldormath.$ALDOR_LIBEXT" \
        "$ALDORROOT/include/aldormath.as" \
        "$ALDORROOT/include/aldormath-internal.as"
}

source "$ALDORROOT/toolbin/build-fns.sh"; doMain "$@"
