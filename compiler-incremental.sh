#!/bin/bash
# compiler-incremental.sh: Opt-in compiler-only builder. Never invokes the
# full build or library builds.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

# Opt-in compiler-only builder. Never invokes the full build or library builds.
set -e
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
: "${ALDORROOT:?Set ALDORROOT to an existing verified build root}"
export ALDORROOT=$(cd -- "$ALDORROOT" && pwd -P)
if [ ! "$(cat "$ALDORROOT/.aldor-distro-source")" -ef "$here" ]; then
    echo "Build root does not belong to this source distribution" >&2
    exit 2
fi
source "$here/build-fns.sh"
aldor_require_build_profile build
source "$here/aldor/src/OkFiles.sh" >/dev/null
export ALDOR_INCREMENTAL_SOURCES="$TopCpp $PhaseCpp $ObjectsCpp $GeneralCpp $PortCpp $LayoutCpp $ObjectsSharedC $MadeC $GeneralC $PortC $TestC $TestCpp $NativeC"
export ALDOR_INCREMENTAL_NATIVE_C="$NativeC"
export ALDOR_INCREMENTAL_LDFLAGS="$GLOBAL_LDFLAGS"
export ALDOR_INCREMENTAL_CFLAGS="$GLOBAL_CFLAGS -g -DUNUSED_LABELS -DNDEBUG -DTEST_ALL"
# Match the full builder's shell word splitting, without pathname expansion.
set -f
flags=( "${GLOBAL_GMP_INCLUDE_ARGS[@]}" $GLOBAL_CXXFLAGS -g -DUNUSED_LABELS -DNDEBUG -DTEST_ALL )
exec python3 "$here/compiler-incremental.py" "$here" "${#flags[@]}" "${flags[@]}" "$@"
