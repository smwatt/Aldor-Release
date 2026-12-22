#!/bin/bash
# build.sh: AldorStd uses the distribution toolchain, archive and
# installation helpers.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

# AldorStd uses the distribution toolchain, archive and installation helpers.

here=$(cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)

doBuild() {
    local headers="$ALDORROOT/include/aldorstd-internal" file
    mkdir -p "$headers" || return $?
    while IFS= read -r file; do
        cpCmd "$here/src/$file" "$headers" || return $?
    done < "$here/src/headers.list"
    cpCmd "$here/src/aldorstd.as" "$ALDORROOT/include" || return $?
    createEmptyArchive "$ALDORROOT/lib/libaldorstd.al" || return $?
    createEmptyArchive "$ALDORROOT/lib/libaldorstd.$ALDOR_LIBEXT" || return $?
    while IFS= read -r file; do
        [ -n "$file" ] || continue
        compileAldorIntoLib "$here/src/$file" libaldorstd \
            -laxllib -laldorstd -Q3 -Fao -Fo ${ALDORSTD_CODE_FLAGS:-} || return $?
    done < "$here/src/modules.list"
    (cd "$ALDORROOT/lib"; ranlibCmd "libaldorstd.$ALDOR_LIBEXT")
}

doTest() {
    python3 "$here/test/check.py" --root "$ALDORROOT" "$@"
}

doReset() {
    # Only this library's installed products; never reset the selected compiler.
    rm -f "$ALDORROOT/lib/libaldorstd.al" "$ALDORROOT/lib/libaldorstd.$ALDOR_LIBEXT"
    rm -f "$ALDORROOT/include/aldorstd.as"
    if [ -d "$ALDORROOT/include/aldorstd-internal" ]; then
        while IFS= read -r file; do
            rm -f "$ALDORROOT/include/aldorstd-internal/${file##*/}"
        done < "$here/src/headers.list"
        rmdir "$ALDORROOT/include/aldorstd-internal"
    fi
}

source "$ALDORROOT/toolbin/build-fns.sh"; doMain "$@"
