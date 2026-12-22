#!/bin/bash
#
# rebuild.sh: Aldor build and development support.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.
#
set -uo pipefail
export ALDOR_TEST_LEVEL=${ALDOR_TEST_LEVEL:-routine}
case "$ALDOR_TEST_LEVEL" in
    routine|full|stress) ;;
    *) echo "ALDOR_TEST_LEVEL must be routine, full or stress." >&2; exit 2 ;;
esac
matrix_started=$SECONDS

script_ref=${BASH_SOURCE[0]}
case "$script_ref" in
    /*)
        script_parent=${script_ref%/*}
        [ -n "$script_parent" ] || script_parent=/
        ;;
    */*)
        if ! caller_dir=$(pwd -P 2>/dev/null); then
            echo "Cannot resolve a relative top-level driver from a stale current directory." >&2
            exit 2
        fi
        script_parent="$caller_dir/${script_ref%/*}"
        ;;
    *)
        if ! caller_dir=$(pwd -P 2>/dev/null); then
            echo "Cannot resolve the top-level driver from a stale current directory." >&2
            exit 2
        fi
        script_parent=$caller_dir
        ;;
esac
here=$(cd -P -- "$script_parent" 2>/dev/null && pwd -P) || exit 2
cd "$here" || exit 2

sanitize_component() {
    printf '%s' "$1" | tr '[:upper:]' '[:lower:]' | tr -c 'a-z0-9._-' '_'
}

usage() {
    cat <<'USAGE'
Usage: bash rebuild.sh [help|--help|-h] [build.sh arguments ...]

With no arguments, perform a complete clean build and test ("all").
ALDOR_TEST_LEVEL=routine (default), full or stress selects regression depth.
All levels retain the primary suites. Full adds comprehensive optimizer and
sanitized compiler checks; stress also repeats shared hosted sweeps and scaling.
Installed v1.5.1 timing runs once after the matrix. Override its installation
with ALDOR_BENCH_BASELINE_SUPPORT_ROOT; unavailable timing never builds a replacement.

By default rebuild.sh builds each available native compiler family for
LoBox first, then repeats those compiler families for NanBox.
The GCC entries require GCC 15 (with matching C/C++ drivers), even if an
older GCC is the generic gcc on PATH.  To test another GCC version, provide
ALDOR_TOOLCHAIN=gcc with explicit ALDOR_CC and ALDOR_CXX overrides:

  Unix/macOS/Linux   GCC/LoBox, Clang/LoBox, GCC/NanBox, Clang/NanBox
  Cygwin             the same matrix for available GCC/Clang families

When only one compiler family is available, two Box builds are made.

The names "gcc" and "clang" below mean compiler *families*, not executable
spellings.  rebuild.sh identifies the front end from compiler predefined
macros, verifies that each C/C++ pair belongs to the same family and compiler
release, and rejects pairs whose target triples disagree.  Automatic mode also
compiles a small host-interface probe.  A viable pair is preferred, but an
identified compiler family is never silently suppressed merely because that
probe fails: if no viable pair in the family is found, the first coherent pair
is still built so the failure is recorded in its normal Aldor build log.

Each compiler/Box combination gets its own clean build root:

  build/aldor-<version>-<os>-<arch>-<toolchain>-<lobox|nanbox>

Only the selected configuration's exact root is cleaned; other build
directories (including saved evidence) are never removed by a glob.
Set ALDOR_MATRIX_ROOT to place fresh configuration roots and delivery artifacts
under a private directory. In that mode an existing configuration is rejected,
so retained installations and previous acceptance evidence are preserved.

Each build root contains exactly one build log (build.log) and one test log
(test.log).  The logs contain their own host/date/toolchain headers and timing
footers.  Build and test write no log files outside build/.

After each successful complete "all" run, rebuild.sh also writes release
handoff artifacts under the workspace delivery/ directory:

  aldor-<version>-<os>-<arch>-<toolchain>-<lobox|nanbox>.tgz
  aldor-<version>-<os>-<arch>-<toolchain>-<lobox|nanbox>-build.log
  aldor-<version>-<os>-<arch>-<toolchain>-<lobox|nanbox>-test.log

The .tgz contains the complete per-toolchain build directory, including its
build.log and test.log.  Delivery packaging failure makes that toolchain fail.

Set ALDOR_TOOLCHAIN to select one native compiler family instead of automatic
selection (gcc, clang, or native). Both Box representations are still built.
Set ALDOR_BOX_REP=LoBox or ALDOR_BOX_REP=NanBox to select just one Box
representation. ALDOR_BOX_REP=both (the rebuild default) selects both.
Each child build receives a concrete LoBox or NanBox setting.

The source portability layer recognizes future Windows environments for
mingw-gcc, mingw-clang, and msvc, but rebuild.sh deliberately does not attempt
those targets yet.

For an explicit gcc or clang selection, ALDOR_CC and ALDOR_CXX may be used to
name an exact C/C++ pair.  If either is supplied, both must be supplied and
the pair is validated.

Any non-help arguments are passed to the top-level build.sh for every selected
toolchain.  Thus "bash rebuild.sh all" is equivalent to the no-argument form.
USAGE
}

case "${1:-}" in
    help|--help|-h)
        usage
        exit 0
        ;;
esac

version_header="$here/aldor/src/version.h"
release_version=
if [ -r "$version_header" ]; then
    release_version=$(
        sed -n \
            's/^#define[[:space:]][[:space:]]*ALDOR_VERSION_STRING[[:space:]][[:space:]]*"\([^"]*\)".*/\1/p' \
            "$version_header" | head -1
    )
fi
if [ -n "$release_version" ]; then
    aldor_version=$(sanitize_component "$release_version")
else
    aldor_version=unknown
fi
workspace=$(cd -P -- "$here/.." 2>/dev/null && pwd -P) || exit 2
matrix_root="$workspace/build"
if [ -n "${ALDOR_MATRIX_ROOT:-}" ]; then
    mkdir -p "$ALDOR_MATRIX_ROOT" || exit 2
    matrix_root=$(cd -P -- "$ALDOR_MATRIX_ROOT" && pwd -P) || exit 2
fi
source "$here/source-revision.sh"
host_raw=$(hostname -s 2>/dev/null || hostname 2>/dev/null || printf unknown)
host=$(sanitize_component "$host_raw")
[ -n "$host" ] || host=unknown

system=$(uname -s 2>/dev/null || printf unknown)
arch_raw=$(uname -m 2>/dev/null || printf unknown)
arch_name=$(sanitize_component "$arch_raw")
[ -n "$arch_name" ] || arch_name=unknown
case "$system" in
    Darwin)  os_name=macos ;;
    CYGWIN*) os_name=cygwin ;;
    Linux)
        os_name=
        if [ -r /etc/os-release ]; then
            os_name=$(sed -n 's/^ID=//p' /etc/os-release | head -1 | tr -d '"')
        fi
        [ -n "$os_name" ] || os_name=linux
        ;;
    *) os_name=$system ;;
esac
os_name=$(sanitize_component "$os_name")
[ -n "$os_name" ] || os_name=unknown

# Shared Darwin SDK capability selection.  Automatic SDK fallback is
# GNU-GCC-only; Clang and non-Darwin behavior remain unchanged.
ALDOR_BUILD_FNS_PLATFORM_ONLY=1
source "$here/build-fns.sh"
unset ALDOR_BUILD_FNS_PLATFORM_ONLY

# Return a stable front-end fingerprint determined from compiler predefined
# macros, never from the executable's name or --version prose.
# Output: <family>|<major.minor.patch>
compiler_fingerprint() {
    local cmd=$1 lang=$2 defs family major minor patch

    command -v "$cmd" >/dev/null 2>&1 || return 1
    defs=$("$cmd" -dM -E -x "$lang" - </dev/null 2>/dev/null) || return 1

    if printf '%s\n' "$defs" | grep -q '^#define __clang__ '; then
        family=clang
        major=$(printf '%s\n' "$defs" | awk '$1=="#define" && $2=="__clang_major__" {print $3; exit}')
        minor=$(printf '%s\n' "$defs" | awk '$1=="#define" && $2=="__clang_minor__" {print $3; exit}')
        patch=$(printf '%s\n' "$defs" | awk '$1=="#define" && $2=="__clang_patchlevel__" {print $3; exit}')
    elif printf '%s\n' "$defs" | grep -q '^#define __GNUC__ '; then
        family=gcc
        major=$(printf '%s\n' "$defs" | awk '$1=="#define" && $2=="__GNUC__" {print $3; exit}')
        minor=$(printf '%s\n' "$defs" | awk '$1=="#define" && $2=="__GNUC_MINOR__" {print $3; exit}')
        patch=$(printf '%s\n' "$defs" | awk '$1=="#define" && $2=="__GNUC_PATCHLEVEL__" {print $3; exit}')
    else
        return 1
    fi

    [ -n "$major" ] || return 1
    [ -n "$minor" ] || minor=0
    [ -n "$patch" ] || patch=0
    printf '%s|%s.%s.%s\n' "$family" "$major" "$minor" "$patch"
}

compiler_target() {
    local cmd=$1 target
    target=$("$cmd" -dumpmachine 2>/dev/null | head -1) || target=
    printf '%s\n' "$target"
}

FOUND_CC=
FOUND_CXX=
FOUND_RELEASE=
FOUND_TARGET=
PAIR_ERROR=

# Validate a proposed native C/C++ pair.  This intentionally asks each driver
# to preprocess the appropriate language, so a missing C++ front end cannot be
# mistaken for an available pair.
try_pair() {
    local wanted=$1 cc=$2 cxx=$3 cfp cxxfp cfam cxxfam crel cxxrel ctgt cxxtgt

    FOUND_CC=
    FOUND_CXX=
    FOUND_RELEASE=
    FOUND_TARGET=
    PAIR_ERROR=

    [ -n "$cc" ] && [ -n "$cxx" ] || {
        PAIR_ERROR="both C and C++ compiler names are required"
        return 1
    }

    cfp=$(compiler_fingerprint "$cc" c) || {
        PAIR_ERROR="cannot identify C compiler '$cc' from predefined macros"
        return 1
    }
    cxxfp=$(compiler_fingerprint "$cxx" c++) || {
        PAIR_ERROR="cannot identify C++ compiler '$cxx' from predefined macros"
        return 1
    }

    cfam=${cfp%%|*}; crel=${cfp#*|}
    cxxfam=${cxxfp%%|*}; cxxrel=${cxxfp#*|}

    [ "$cfam" = "$wanted" ] || {
        PAIR_ERROR="C compiler '$cc' is $cfam, not $wanted"
        return 1
    }
    [ "$cxxfam" = "$wanted" ] || {
        PAIR_ERROR="C++ compiler '$cxx' is $cxxfam, not $wanted"
        return 1
    }
    [ "$crel" = "$cxxrel" ] || {
        PAIR_ERROR="C/C++ compiler releases differ ($crel versus $cxxrel)"
        return 1
    }

    ctgt=$(compiler_target "$cc")
    cxxtgt=$(compiler_target "$cxx")
    if [ -n "$ctgt" ] && [ -n "$cxxtgt" ] && [ "$ctgt" != "$cxxtgt" ]; then
        PAIR_ERROR="C/C++ target triples differ ($ctgt versus $cxxtgt)"
        return 1
    fi

    FOUND_CC=$cc
    FOUND_CXX=$cxx
    FOUND_RELEASE=$crel
    if [ -n "$ctgt" ]; then FOUND_TARGET=$ctgt; else FOUND_TARGET=$cxxtgt; fi
    return 0
}

# Use an explicitly supplied pair only for an explicitly requested family.
validate_explicit_pair() {
    local family=$1
    if [ -n "${ALDOR_CC:-}" ] || [ -n "${ALDOR_CXX:-}" ]; then
        if [ -z "${ALDOR_CC:-}" ] || [ -z "${ALDOR_CXX:-}" ]; then
            echo "ALDOR_CC and ALDOR_CXX must be supplied together." >&2
            return 2
        fi
        if ! try_pair "$family" "$ALDOR_CC" "$ALDOR_CXX"; then
            echo "Invalid explicit $family compiler pair: $PAIR_ERROR." >&2
            return 2
        fi
        return 0
    fi
    return 1
}

find_compiler_pair() {
    local family=$1 use_env=${2:-yes} v
    FOUND_CC=
    FOUND_CXX=
    FOUND_RELEASE=
    FOUND_TARGET=

    # Conventional CC/CXX are useful hints, but only if they really form the
    # requested family.  Automatic discovery continues if they do not.
    if [ "$use_env" = yes ] && [ -n "${CC:-}" ] && [ -n "${CXX:-}" ] && \
       try_pair "$family" "$CC" "$CXX"; then
        return 0
    fi

    case "$family" in
        gcc)
            # Use GCC 15 explicitly; do not let a generic gcc select GCC 14.
            try_pair gcc gcc-mp-15 g++-mp-15 && return 0
            try_pair gcc gcc-15 g++-15 && return 0
            try_pair gcc gcc15 g++15 && return 0
            try_pair gcc gcc g++ && return 0
            for ((v=30; v>=4; v--)); do
                try_pair gcc "gcc-$v" "g++-$v" && return 0
                try_pair gcc "gcc-mp-$v" "g++-mp-$v" && return 0
                try_pair gcc "gcc$v" "g++$v" && return 0
            done
            try_pair gcc cc c++ && return 0
            ;;
        clang)
            try_pair clang clang clang++ && return 0
            for ((v=30; v>=4; v--)); do
                try_pair clang "clang-$v" "clang++-$v" && return 0
            done
            try_pair clang cc c++ && return 0
            # Apple has historically installed gcc/g++ aliases for Clang.
            try_pair clang gcc g++ && return 0
            ;;
    esac
    return 1
}


# Verify whether an identified compiler pair can consume the host interfaces
# Aldor needs.  The result is a preference signal, not permission to suppress a
# compiler family.  If no viable pair for an identified family exists, rebuild
# still runs the first coherent pair so the real build failure is logged.
pair_viable() {
    local family=$1 cc=$2 cxx=$3 tmp rc=0

    if [ "$system" = Darwin ] && [ "$family" = gcc ]; then
        if aldor_macos_select_sdk gcc "$cc" "$cxx"; then
            FOUND_SDK=$ALDOR_SELECTED_MACOS_SDK
            FOUND_SDK_MODE=$ALDOR_MACOS_SDK_SELECTION
            FOUND_SDK_ATTEMPTS=$ALDOR_MACOS_SDK_ATTEMPTS
            FOUND_CXX_COMPAT_FLAG=$ALDOR_MACOS_CXX_COMPAT_FLAG
            FOUND_CXX_COMPAT_MODE=$ALDOR_MACOS_CXX_COMPAT_MODE
            return 0
        fi
        FOUND_SDK=$ALDOR_SELECTED_MACOS_SDK
        FOUND_SDK_MODE=$ALDOR_MACOS_SDK_SELECTION
        FOUND_SDK_ATTEMPTS=$ALDOR_MACOS_SDK_ATTEMPTS
        FOUND_CXX_COMPAT_FLAG=$ALDOR_MACOS_CXX_COMPAT_FLAG
        FOUND_CXX_COMPAT_MODE=$ALDOR_MACOS_CXX_COMPAT_MODE
        return 1
    fi

    tmp=$(mktemp -d "${TMPDIR:-/tmp}/aldor-toolchain-probe.XXXXXX") || return 1
    trap 'rm -rf "$tmp"' RETURN
    cat >"$tmp/probe.c" <<'EOF_PROBE_C'
#include <stdio.h>
#include <unistd.h>
int main(void) { return 0; }
EOF_PROBE_C
    "$cc" -std=c99 -c "$tmp/probe.c" -o "$tmp/probe-c.o" \
        >/dev/null 2>&1 || rc=1
    if [ "$rc" -eq 0 ]; then
        if [ "$system" = Darwin ]; then
            cat >"$tmp/probe.cpp" <<'EOF_PROBE'
#include <mach/mach.h>
int main() { return 0; }
EOF_PROBE
        else
            printf 'int main() { return 0; }\n' >"$tmp/probe.cpp"
        fi
        "$cxx" -std=c++20 -c "$tmp/probe.cpp" -o "$tmp/probe-cxx.o" \
            >/dev/null 2>&1 || rc=1
    fi
    rm -rf "$tmp"
    trap - RETURN
    return "$rc"
}

canonical_toolchain() {
    case "$1" in
        gcc|gnu|g++)      printf '%s\n' gcc ;;
        clang|clang++)    printf '%s\n' clang ;;
        mingw|mingw64|mingw-gcc) printf '%s\n' mingw-gcc ;;
        mingw-clang)              printf '%s\n' mingw-clang ;;
        msvc)                     printf '%s\n' msvc ;;
        native)           printf '%s\n' native ;;
        ''|auto)          printf '%s\n' auto ;;
        *)                return 1 ;;
    esac
}

# Parallel arrays: label, C compiler, C++ compiler, verified release, target.
toolchains=()
ccs=()
cxxs=()
releases=()
targets=()
preflights=()
sdks=()
sdk_modes=()
sdk_attempts=()
cxx_compat_flags=()
cxx_compat_modes=()

add_found_pair() {
    local family=$1
    toolchains+=("$family")
    ccs+=("$FOUND_CC")
    cxxs+=("$FOUND_CXX")
    releases+=("$FOUND_RELEASE")
    targets+=("$FOUND_TARGET")
    preflights+=("${FOUND_PREFLIGHT:-unknown}")
    sdks+=("${FOUND_SDK:-}")
    sdk_modes+=("${FOUND_SDK_MODE:-not-applicable}")
    sdk_attempts+=("${FOUND_SDK_ATTEMPTS:-}")
    cxx_compat_flags+=("${FOUND_CXX_COMPAT_FLAG:-}")
    cxx_compat_modes+=("${FOUND_CXX_COMPAT_MODE:-none}")
}

FALLBACK_CC=
FALLBACK_CXX=
FALLBACK_RELEASE=
FALLBACK_TARGET=
FALLBACK_SDK=
FALLBACK_SDK_MODE=
FALLBACK_SDK_ATTEMPTS=
FALLBACK_CXX_COMPAT_FLAG=
FALLBACK_CXX_COMPAT_MODE=none
FOUND_PREFLIGHT=unknown
FOUND_SDK=
FOUND_SDK_MODE=not-applicable
FOUND_SDK_ATTEMPTS=
FOUND_CXX_COMPAT_FLAG=
FOUND_CXX_COMPAT_MODE=none

try_viable_pair() {
    local family=$1 cc=$2 cxx=$3
    if try_pair "$family" "$cc" "$cxx"; then
        FOUND_SDK=
        FOUND_SDK_MODE=not-applicable
        FOUND_SDK_ATTEMPTS=
        FOUND_CXX_COMPAT_FLAG=
        FOUND_CXX_COMPAT_MODE=none
        if pair_viable "$family" "$FOUND_CC" "$FOUND_CXX"; then
            FOUND_PREFLIGHT=pass
            return 0
        fi
        printf 'Host-interface preflight failed for %s candidate %s/%s; continuing search.\n' \
            "$family" "$cc" "$cxx" >&2
        if [ -z "$FALLBACK_CC" ]; then
            FALLBACK_CC=$FOUND_CC
            FALLBACK_CXX=$FOUND_CXX
            FALLBACK_RELEASE=$FOUND_RELEASE
            FALLBACK_TARGET=$FOUND_TARGET
            FALLBACK_SDK=$FOUND_SDK
            FALLBACK_SDK_MODE=$FOUND_SDK_MODE
            FALLBACK_SDK_ATTEMPTS=$FOUND_SDK_ATTEMPTS
            FALLBACK_CXX_COMPAT_FLAG=$FOUND_CXX_COMPAT_FLAG
            FALLBACK_CXX_COMPAT_MODE=$FOUND_CXX_COMPAT_MODE
        fi
    fi
    return 1
}

find_viable_compiler_pair() {
    local family=$1 v
    FOUND_CC=
    FOUND_CXX=
    FOUND_RELEASE=
    FOUND_TARGET=
    FOUND_PREFLIGHT=unknown
    FALLBACK_CC=
    FALLBACK_CXX=
    FALLBACK_RELEASE=
    FALLBACK_TARGET=
    FALLBACK_SDK=
    FALLBACK_SDK_MODE=
    FALLBACK_SDK_ATTEMPTS=
    FALLBACK_CXX_COMPAT_FLAG=
    FALLBACK_CXX_COMPAT_MODE=none

    if [ -n "${CC:-}" ] && [ -n "${CXX:-}" ] && \
       try_viable_pair "$family" "$CC" "$CXX"; then
        return 0
    fi

    case "$family" in
        gcc)
            # Prefer explicitly named GCC 15 over generic gcc/g++.
            try_viable_pair gcc gcc-mp-15 g++-mp-15 && return 0
            try_viable_pair gcc gcc-15 g++-15 && return 0
            try_viable_pair gcc gcc15 g++15 && return 0
            try_viable_pair gcc gcc g++ && return 0
            for ((v=30; v>=4; v--)); do
                try_viable_pair gcc "gcc-$v" "g++-$v" && return 0
                try_viable_pair gcc "gcc-mp-$v" "g++-mp-$v" && return 0
                try_viable_pair gcc "gcc$v" "g++$v" && return 0
            done
            try_viable_pair gcc cc c++ && return 0
            ;;
        clang)
            try_viable_pair clang clang clang++ && return 0
            for ((v=30; v>=4; v--)); do
                try_viable_pair clang "clang-$v" "clang++-$v" && return 0
            done
            try_viable_pair clang cc c++ && return 0
            try_viable_pair clang gcc g++ && return 0
            ;;
    esac

    if [ -n "$FALLBACK_CC" ]; then
        FOUND_CC=$FALLBACK_CC
        FOUND_CXX=$FALLBACK_CXX
        FOUND_RELEASE=$FALLBACK_RELEASE
        FOUND_TARGET=$FALLBACK_TARGET
        FOUND_SDK=$FALLBACK_SDK
        FOUND_SDK_MODE=$FALLBACK_SDK_MODE
        FOUND_SDK_ATTEMPTS=$FALLBACK_SDK_ATTEMPTS
        FOUND_CXX_COMPAT_FLAG=$FALLBACK_CXX_COMPAT_FLAG
        FOUND_CXX_COMPAT_MODE=$FALLBACK_CXX_COMPAT_MODE
        FOUND_PREFLIGHT=fail
        printf 'No %s candidate passed the %s host-interface preflight; ' \
            "$family" "$os_name" >&2
        printf 'building %s/%s anyway so the result is logged.\n' \
            "$FOUND_CC" "$FOUND_CXX" >&2
        return 0
    fi
    return 1
}

add_detected_native() {
    local family=$1
    if find_viable_compiler_pair "$family"; then
        add_found_pair "$family"
    fi
}

requested=${ALDOR_TOOLCHAIN:-auto}
if ! requested=$(canonical_toolchain "$requested"); then
    echo "Unknown ALDOR_TOOLCHAIN='${ALDOR_TOOLCHAIN:-}'." >&2
    echo "Use gcc, clang, native, or auto/unset." >&2
    exit 2
fi

if [ "$requested" = auto ]; then
    if [ -n "${ALDOR_CC:-}" ] || [ -n "${ALDOR_CXX:-}" ]; then
        echo "ALDOR_CC/ALDOR_CXX require an explicit ALDOR_TOOLCHAIN." >&2
        echo "For example: ALDOR_TOOLCHAIN=gcc ALDOR_CC=gcc-14 ALDOR_CXX=g++-14 bash rebuild.sh" >&2
        exit 2
    fi
    add_detected_native gcc
    add_detected_native clang
    if [ ${#toolchains[@]} -eq 0 ]; then
        echo "No supported native C/C++ compiler pair was found on PATH." >&2
        echo "Set ALDOR_TOOLCHAIN and, if necessary, ALDOR_CC/ALDOR_CXX." >&2
        exit 2
    fi
else
    case "$requested" in
        gcc|clang)
            validate_explicit_pair "$requested"
            explicit_status=$?
            if [ "$explicit_status" -eq 0 ]; then
                FOUND_PREFLIGHT=forced
                FOUND_SDK=
                FOUND_SDK_MODE=not-applicable
                FOUND_SDK_ATTEMPTS=
                if [ "$system" = Darwin ] && [ "$requested" = gcc ]; then
                    if aldor_macos_select_sdk gcc "$FOUND_CC" "$FOUND_CXX"; then
                        FOUND_PREFLIGHT=pass
                    else
                        FOUND_PREFLIGHT=fail
                    fi
                    FOUND_SDK=$ALDOR_SELECTED_MACOS_SDK
                    FOUND_SDK_MODE=$ALDOR_MACOS_SDK_SELECTION
                    FOUND_SDK_ATTEMPTS=$ALDOR_MACOS_SDK_ATTEMPTS
                    FOUND_CXX_COMPAT_FLAG=$ALDOR_MACOS_CXX_COMPAT_FLAG
                    FOUND_CXX_COMPAT_MODE=$ALDOR_MACOS_CXX_COMPAT_MODE
                fi
                add_found_pair "$requested"
            elif [ "$explicit_status" -eq 2 ]; then
                exit 2
            elif find_compiler_pair "$requested" yes; then
                FOUND_PREFLIGHT=forced
                FOUND_SDK=
                FOUND_SDK_MODE=not-applicable
                FOUND_SDK_ATTEMPTS=
                if [ "$system" = Darwin ] && [ "$requested" = gcc ]; then
                    if aldor_macos_select_sdk gcc "$FOUND_CC" "$FOUND_CXX"; then
                        FOUND_PREFLIGHT=pass
                    else
                        FOUND_PREFLIGHT=fail
                    fi
                    FOUND_SDK=$ALDOR_SELECTED_MACOS_SDK
                    FOUND_SDK_MODE=$ALDOR_MACOS_SDK_SELECTION
                    FOUND_SDK_ATTEMPTS=$ALDOR_MACOS_SDK_ATTEMPTS
                    FOUND_CXX_COMPAT_FLAG=$ALDOR_MACOS_CXX_COMPAT_FLAG
                    FOUND_CXX_COMPAT_MODE=$ALDOR_MACOS_CXX_COMPAT_MODE
                fi
                add_found_pair "$requested"
            else
                echo "Requested $requested C/C++ compiler family was not found on PATH." >&2
                echo "Set both ALDOR_CC and ALDOR_CXX to the desired pair if needed." >&2
                exit 2
            fi
            ;;
        mingw-gcc|mingw-clang|msvc)
            echo "ALDOR_TOOLCHAIN=$requested is recognized but not enabled for builds yet." >&2
            echo "Current tested targets are native gcc/clang on Linux, macOS, and Cygwin." >&2
            exit 2
            ;;
        native)
            cc=${ALDOR_CC:-${HOST_CC:-${CC:-cc}}}
            cxx=${ALDOR_CXX:-${HOST_CXX:-${CXX:-c++}}}
            toolchains+=(native)
            ccs+=("$cc")
            cxxs+=("$cxx")
            releases+=(unknown)
            targets+=(unknown)
            preflights+=(unknown)
            sdks+=("")
            sdk_modes+=(not-applicable)
            sdk_attempts+=("")
            cxx_compat_flags+=("")
            cxx_compat_modes+=(none)
            ;;
    esac
fi

# Require GCC 15 for the default rebuild matrix.  Explicit C/C++ compiler
# overrides remain available for intentionally testing other GCC releases.
# A GCC 14 fallback would silently misrepresent musttail acceptance.
if [ "$requested" != native ]; then
    for i in "${!toolchains[@]}"; do
        if [ "${toolchains[$i]}" = gcc ]; then
            case "${releases[$i]}" in
                15.*) ;;
                *)
                    if [ "$requested" = gcc ] && [ -n "${ALDOR_CC:-}" ] && [ -n "${ALDOR_CXX:-}" ]; then
                        printf 'Explicit GCC override: %s %s (%s)\n' \
                            "${ccs[$i]}" "${cxxs[$i]}" "${releases[$i]}"
                    else
                        echo "rebuild.sh requires GCC 15 for the GCC matrix entries." >&2
                        echo "Detected: ${ccs[$i]}/${cxxs[$i]} (GCC ${releases[$i]})." >&2
                        echo "Install GCC 15 (for MacPorts, gcc15) or explicitly override both ALDOR_CC and ALDOR_CXX." >&2
                        exit 2
                    fi
                    ;;
            esac
        fi
    done
fi

# Expand the matrix here; build-fns.sh itself accepts only a concrete Box.
case "${ALDOR_BOX_REP:-both}" in
    both|Both|BOTH) box_reps=(LoBox NanBox) ;;
    LoBox|1)        box_reps=(LoBox) ;;
    NanBox|2)       box_reps=(NanBox) ;;
    *)
        echo "ALDOR_BOX_REP must be LoBox, NanBox, or both for rebuild.sh." >&2
        exit 2
        ;;
esac

if [ "$#" -eq 0 ]; then
    set -- all
fi

# Rebuild the current working tree; release qualification belongs to release tools.

case "${1:-}" in
    build|all) detailed_context=1 ;;
    *)         detailed_context=0 ;;
esac

if [ $detailed_context -eq 1 ]; then
    printf 'Aldor rebuild: %s on %s\n' "$aldor_version" "$os_name"
    printf 'Selected toolchains:'
    for tc in "${toolchains[@]}"; do
        printf ' %s' "$tc"
    done
    printf '\n'
    printf 'Selected Box representations:'
    printf ' %s' "${box_reps[@]}"
    printf '\n'
fi

deliver_build() {
    local stem delivery build_name tmp_prefix

    stem="aldor-${aldor_version}-${os_name}-${arch_name}-${tc}-${box_suffix}"
    delivery="$workspace/delivery"
    if [ -n "${ALDOR_MATRIX_ROOT:-}" ]; then delivery="$matrix_root/delivery"; fi
    build_name=${build_root##*/}

    if [ ! -f "$build_root/build.log" ] || [ ! -f "$build_root/test.log" ]; then
        echo "Delivery packaging requires build.log and test.log in $build_root." >&2
        return 1
    fi

    # Keep successful build/test logs and compare source revisions when known.
    # A plain distro tarball may legitimately have no Git source identity.
    local logfile revision other
    revision=
    for logfile in "$build_root/build.log" "$build_root/test.log"; do
        if [ "$(tail -n 1 "$logfile")" != 'Exit status:     0' ]; then
            echo "Refusing delivery: failed/incomplete $logfile" >&2
            return 1
        fi
        other=$(sed -n 's/^Git HEAD:       //p' "$logfile" | head -1)
        case "$other" in
            *[!0-9a-fA-F]*|'') other= ;;
            *)
                case "${#other}" in
                    40|64) ;;
                    *) other= ;;
                esac
                ;;
        esac
        if [ -n "$revision" ] && [ "$revision" != "$other" ]; then
            echo "Refusing delivery: build/test source revisions differ." >&2
            return 1
        fi
        revision=$other
    done

    mkdir -p "$delivery" || return 1
    tmp_prefix="$delivery/.${stem}.tmp.$$"
    rm -f "${tmp_prefix}.tgz" \
          "${tmp_prefix}-build.log" \
          "${tmp_prefix}-test.log"

    if ! tar -czf "${tmp_prefix}.tgz" \
            -C "${build_root%/*}" "$build_name"; then
        rm -f "${tmp_prefix}.tgz" \
              "${tmp_prefix}-build.log" \
              "${tmp_prefix}-test.log"
        echo "Failed to create delivery archive for $tc." >&2
        return 1
    fi

    if ! cp "$build_root/build.log" "${tmp_prefix}-build.log" ||
       ! cp "$build_root/test.log" "${tmp_prefix}-test.log"; then
        rm -f "${tmp_prefix}.tgz" \
              "${tmp_prefix}-build.log" \
              "${tmp_prefix}-test.log"
        echo "Failed to copy delivery logs for $tc." >&2
        return 1
    fi

    rm -f "$delivery/${stem}.tgz" \
          "$delivery/${stem}-build.log" \
          "$delivery/${stem}-test.log"

    mv "${tmp_prefix}.tgz" "$delivery/${stem}.tgz" &&
    mv "${tmp_prefix}-build.log" "$delivery/${stem}-build.log" &&
    mv "${tmp_prefix}-test.log" "$delivery/${stem}-test.log" || {
        rm -f "${tmp_prefix}.tgz" \
              "${tmp_prefix}-build.log" \
              "${tmp_prefix}-test.log"
        echo "Failed to finalize delivery artifacts for $tc." >&2
        return 1
    }

    printf 'Delivery archive:   %s\n' "$delivery/${stem}.tgz"
    printf 'Delivery build log: %s\n' "$delivery/${stem}-build.log"
    printf 'Delivery test log:  %s\n' "$delivery/${stem}-test.log"
    return 0
}

# Clean only the specific selected configuration. Never remove other
# build roots: they may contain prior validation evidence.
build_parent="$workspace/build"
mkdir -p "$build_parent"

overall=0
passed=()
failed=()
completed_roots=()
shared_host=1
# Box-major traversal: finish both compiler families for LoBox before
# proceeding to NanBox. Compiler discovery still determines GCC/Clang order.
for box_rep in "${box_reps[@]}"; do
    case "$box_rep" in
        LoBox) box_suffix=lobox ;;
        NanBox) box_suffix=nanbox ;;
        *) echo "Internal error: bad Box representation." >&2; exit 2 ;;
    esac

    for i in "${!toolchains[@]}"; do
        tc=${toolchains[$i]}
        cc=${ccs[$i]}
        cxx=${cxxs[$i]}
        release=${releases[$i]}
        target=${targets[$i]}
        preflight=${preflights[$i]}
        sdk=${sdks[$i]}
        sdk_mode=${sdk_modes[$i]}
        sdk_try=${sdk_attempts[$i]}
        cxx_compat=${cxx_compat_flags[$i]}
        cxx_compat_mode=${cxx_compat_modes[$i]}
        profile="$tc/$box_rep"
        build_root="$matrix_root/aldor-${aldor_version}-${os_name}-${arch_name}-${tc}-${box_suffix}"

        if [ $detailed_context -eq 1 ]; then
            printf '\n============================================================\n'
            printf 'Rebuild configuration: %s\n' "$profile"
            printf 'C compiler:           %s\n' "$cc"
            printf 'C++ compiler:         %s\n' "$cxx"
            if [ "$release" != unknown ] && [ -n "$release" ]; then
                printf 'Verified release:     %s %s\n' "$tc" "$release"
            fi
            if [ "$target" != unknown ] && [ -n "$target" ]; then
                printf 'Verified target:      %s\n' "$target"
            fi
            printf 'Host preflight:       %s\n' "$preflight"
            if [ "$system" = Darwin ] && [ "$tc" = gcc ]; then
                if [ -n "$sdk" ]; then
                    printf 'Selected SDK for Aldor: %s\n' "$sdk"
                else
                    printf 'Selected SDK for Aldor: compiler default\n'
                fi
                printf 'SDK selection:        %s\n' "$sdk_mode"
                printf 'C++ compatibility:    %s\n' "$cxx_compat_mode"
                [ -z "$sdk_try" ] || printf 'SDK probe results:    %s\n' "$sdk_try"
                [ -z "${MACOSX_DEPLOYMENT_TARGET:-}" ] || \
                    printf 'Deployment target:    %s\n' "$MACOSX_DEPLOYMENT_TARGET"
            fi
            printf 'Architecture:         %s\n' "$arch_raw"
            printf 'Build root:           %s\n' "$build_root"
            printf 'Build log:            %s/build.log\n' "$build_root"
            printf 'Test log:             %s/test.log\n' "$build_root"
            printf '============================================================\n'
        fi

        # Only this exact configuration root is destructive.
        case "${1:-}" in
          all|build)
            if [ -n "${ALDOR_MATRIX_ROOT:-}" ] && [ -e "$build_root" ]; then
                echo "Refusing to overwrite private matrix configuration: $build_root" >&2
                exit 2
            fi
            rm -rf -- "$build_root" || exit $?
            ;;
          *) : ;; # Testing an installation must never delete it first.
        esac
        (
            export ALDOR_TOOLCHAIN="$tc"
            export ALDOR_BOX_REP="$box_rep"
            export ALDOR_CC="$cc"
            export ALDOR_CXX="$cxx"
            export CC="$cc"
            export CXX="$cxx"
            export ALDOR_BUILD_ROOT="$build_root"
            if [ "$system" = Darwin ] && [ "$tc" = gcc ]; then
                if [ -n "$sdk" ]; then
                    export ALDOR_MACOS_SDK="$sdk"
                    export SDKROOT="$sdk"
                elif [ "$sdk_mode" = compiler-default ]; then
                    unset ALDOR_MACOS_SDK SDKROOT
                fi
                export ALDOR_MACOS_SDK_SELECTION="$sdk_mode"
                export ALDOR_MACOS_SDK_ATTEMPTS="$sdk_try"
                export ALDOR_MACOS_CXX_COMPAT_FLAG="$cxx_compat"
                export ALDOR_MACOS_CXX_COMPAT_MODE="$cxx_compat_mode"
            fi
            export ALDORROOT="$build_root"
            export ALDORTMP="$build_root/tmp"
            export ALDOR_TEST_SHARED_HOST="$shared_host"
            export ALDOR_TEST_FIRST_COMPILER=0 ALDOR_TEST_FIRST_BOX=0
            [ "$box_rep" != "${box_reps[0]}" ] || export ALDOR_TEST_FIRST_COMPILER=1
            [ "$i" -ne 0 ] || export ALDOR_TEST_FIRST_BOX=1
            export ALDOR_TEST_PAIRED_BOX_PENDING=0
            [ "${#box_reps[@]}" -ne 2 ] || export ALDOR_TEST_PAIRED_BOX_PENDING=1
            bash "$here/build.sh" "$@"
        )
        status=$?
        completed_roots+=("$build_root")
        shared_host=0

        if [ "$status" -eq 0 ] && [ "${1:-}" = all ]; then
            deliver_build
            status=$?
        fi

        if [ "$status" -eq 0 ]; then
            passed+=("$profile")
        else
            failed+=("$profile:$status")
            [ $overall -ne 0 ] || overall=$status
        fi
    done
done

if [ "${1:-}" = all ]; then
    paired_started=$SECONDS
    # LoBox is built before its NaNBox mate exists. Close that deliberately
    # deferred check in both directions using only this session's installations.
    if [ "${#box_reps[@]}" -eq 2 ]; then
        for build_root in "${completed_roots[@]}"; do
            case "$build_root" in
              *-lobox) opposite_root=${build_root%-lobox}-nanbox ;;
              *-nanbox) opposite_root=${build_root%-nanbox}-lobox ;;
            esac
            if [ ! -r "$build_root/.aldor-build-profile" ] || [ ! -r "$opposite_root/.aldor-build-profile" ]; then
                echo "Paired Box validation unavailable: $build_root / $opposite_root" >&2
                failed+=("${build_root##*/}/paired-box:missing-profile")
                [ "$overall" -ne 0 ] || overall=1
                continue
            fi
            cc=$(sed -n 's/^cc=//p' "$build_root/.aldor-build-profile")
            cxx=$(sed -n 's/^cxx=//p' "$build_root/.aldor-build-profile")
            box_rep=$(sed -n 's/^boxing=//p' "$build_root/.aldor-build-profile")
            case "$box_rep" in
              1) box_rep=LoBox ;;
              2) box_rep=NanBox ;;
              *) echo "Invalid Box profile: $build_root" >&2
                 failed+=("${build_root##*/}/paired-box:invalid-profile")
                 overall=1; continue ;;
            esac
            ALDORROOT="$build_root" ALDOR_OPPOSITE_BOX_ROOT="$opposite_root" \
              HOST_CC="$cc" HOST_CXX="$cxx" ALDOR_BOX_REP="$box_rep" \
              python3 "$here/modernization/primitive-regressions.py" run "$build_root" "$here" \
              --suite b41-7a-host-environment --level "$ALDOR_TEST_LEVEL"
            paired_status=$?
            if ! mkdir -p "$build_root/modernization-validation" ||
               ! printf '%s\n' "$paired_status" > "$build_root/modernization-validation/paired-box.status"; then
                paired_status=1
            fi
            if [ "$paired_status" -ne 0 ]; then
                failed+=("${build_root##*/}/paired-box:$paired_status")
                [ "$overall" -ne 0 ] || overall=$paired_status
            fi
        done
    fi
    paired_seconds=$((SECONDS-paired_started))
    timing_out=$(mktemp -d "$matrix_root/relative-timing.XXXXXX") || exit 2
    baseline_root=${ALDOR_BENCH_BASELINE_SUPPORT_ROOT:-/Users/smwatt/bin/aldor/arm64/v1.5.1}
    timing_started=$SECONDS
    bash "$here/modernization/benchmark/run-generated-code-benchmark.sh" \
        "$baseline_root" "$timing_out" "${completed_roots[@]}"
    timing_status=$?
    [ "$timing_status" -eq 0 ] || { failed+=("installed-timing:$timing_status"); [ "$overall" -ne 0 ] || overall=$timing_status; }
    python3 - "$timing_out" "$((SECONDS-matrix_started))" "$((SECONDS-timing_started))" "$paired_seconds" "$workspace" "$aldor_version" "$os_name" "$arch_name" "${completed_roots[@]}" <<'PY'
import datetime,hashlib,importlib.util,json,pathlib,re,shutil,sys,tempfile
out=pathlib.Path(sys.argv[1]);elapsed=int(sys.argv[2]);timing=int(sys.argv[3]);paired=int(sys.argv[4])
record=json.loads((out/'results.json').read_text()) if (out/'results.json').exists() else {}
bench={r['root']:r for r in record.get('rows',[])}
lines=['Selected native matrix acceptance/timing summary',
 'Configuration | Build s | Test s | Primary P/D/E/I/recorded | Wrapper gates P/F/S/I/D | Primitive assertions P/F/S/I | Failed primitive suites | Compiler ratio | Program ratio']
census_module=None
helper=pathlib.Path('modernization/test-census.py')
if helper.is_file():
 spec=importlib.util.spec_from_file_location('matrix_census',helper)
 census_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(census_module)
build_total=test_total=0
primitive_failures=[]
for path in sys.argv[9:]:
 root=pathlib.Path(path)
 def seconds(name):
  p=root/name
  if not p.exists():return None
  matches=re.search(r'Elapsed seconds:\s*(\d+)\s*\nExit status:\s*\d+\s*\Z',p.read_text())
  return int(matches[1]) if matches else None
 b,t=seconds('build.log'),seconds('test.log');build_total+=b or 0;test_total+=t or 0
 census=root/'modernization-validation/primary-test-census.out'
 match=re.search(r'primary registered=(\d+) recorded=(\d+)',census.read_text()) if census.exists() else None
 primary=(match[2]+'/'+match[1]) if match else 'NOT RUN'
 if census_module:
  try:
   actual=census_module.read_actual(root)
   good=sum(r[4]=='OK' for r in actual)
   different=sum(r[4]=='DIFFERENT' for r in actual)
   errors=sum(r[4] in ('ERROR','ERROR_COMPILE','ERROR_RUN') for r in actual)
   incomplete=len(actual)-good-different-errors
   primary=f'{good}/{different}/{errors}/{incomplete}/{len(actual)}'
  except (OSError,ValueError):primary='INCOMPLETE'
 counts=dict(P=0,F=0,S=0,I=0,D=0)
 for f in (root/'modernization-validation').glob('*.status'):
  value=f.read_text().strip();counts['P' if value=='0' else 'S' if value=='SKIP' else 'I' if value=='INCOMPLETE' else 'D' if value=='DEFERRED' else 'F']+=1
 level_file=root/'modernization-validation/test-level'
 level=level_file.read_text().strip() if level_file.is_file() else 'full'
 primitive_file=root/'modernization-validation/primitive-regressions'/('routine-results.json' if level=='routine' else 'results.json')
 primitive='INCOMPLETE'
 failed_suites='INCOMPLETE'
 try:
  data=json.loads(primitive_file.read_text())
  totals=data['totals']
  primitive='/'.join(str(totals[k]) for k in ('PASS','FAIL','SKIP','INCOMPLETE'))
  failures={}
  for item in data['rows']:
   if item['failed'] or item.get('incomplete',0):
    count=failures.setdefault(item['suite'],dict(rows=0,failed=0,incomplete=0))
    count['rows']+=1
    count['failed']+=item['failed']
    count['incomplete']+=item.get('incomplete',0)
  failed_suites=str(len(failures))
  for suite,count in sorted(failures.items()):
   primitive_failures.append(f"  {root.name}/{suite}: failed assertions={count['failed']}, incomplete={count['incomplete']}, exceptional rows={count['rows']}")
 except (OSError,ValueError,KeyError,TypeError) as error:
  primitive_failures.append(f'  {root.name}: INCOMPLETE primitive results: {error}')
 ratios=bench.get(str(root.resolve()),{}).get('ratios',{})
 fmt=lambda key:('%.3f'%ratios[key]) if key in ratios else 'N/A'
 lines.append(f"{root.name} | {b if b is not None else 'INCOMPLETE'} | {t if t is not None else 'INCOMPLETE'} | {primary} | "+'/'.join(str(counts[k]) for k in 'PFSID')+' | '+primitive+' | '+failed_suites+' | '+fmt('compiler')+' | '+fmt('execution'))
lines += [f'Total compilation: {build_total}s; testing: {test_total+paired}s (including {paired}s paired-Box checks); timing phase: {timing}s; total elapsed: {elapsed}s',
 'Historical baseline: installed v1.5.1 at '+record.get('baseline_root','unavailable'),
 'Timing availability: '+record.get('baseline_availability','unavailable')+'; ratios=current/historical, lower is faster.',
 'Primary columns separate PASS, DIFFERENT, ERROR and INCOMPLETE; registration completeness is a separate mandatory census gate.',
 'Wrapper statuses and primitive assertion totals are separate views; do not add them together. Shared gates run only in their selected world.',
 'Detailed counts, skips, failures and timing commands: '+str(out)]
lines += ['Primitive failure categories:']+(primitive_failures or ['  none'])
text='\n'.join(lines)+'\n';(out/'four-world-summary.txt').write_text(text);print(text,end='')
# Scratch products are disposable; the concise numerical/provenance record is not.
workspace=pathlib.Path(sys.argv[5]);version,os_name,arch=sys.argv[6:9]
stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
pending=workspace/'benchmark-results/pending';pending.mkdir(parents=True,exist_ok=True)
prefix=f'aldor-{version}-vs-1.5.1-{os_name}-{arch}-sm-dmp0-{stamp}-'
saved=pathlib.Path(tempfile.mkdtemp(prefix=prefix,dir=pending))
for name in ('results.json','timings.tsv','four-world-summary.txt'):
 if (out/name).is_file():shutil.copyfile(out/name,saved/name)
source=workspace/'distro/modernization/benchmark/sm_dmp0-benchmark.as'
if source.is_file():shutil.copyfile(source,saved/'benchmark.as')
identities=[]
for path in sys.argv[9:]:
 root=pathlib.Path(path);seal=root/'.aldor-build-identity.json'
 identity=json.loads(seal.read_text()) if seal.is_file() else {}
 profile=root/'.aldor-build-profile'
 identities.append(dict(root=str(root),source_revision=identity.get('source_revision'),
  build_identity_sha256=hashlib.sha256(seal.read_bytes()).hexdigest() if seal.is_file() else None,
  profile=profile.read_text() if profile.is_file() else None))
metadata=dict(recorded_utc=stamp,source_builds=identities,scratch_directory=str(out),
 files={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in saved.iterdir()},
 disposition='Unreviewed numerical record. Review and move outside pending before committing; no binaries copied.')
(saved/'provenance.json').write_text(json.dumps(metadata,indent=2)+'\n')
print('Persistent timing record (review before committing): '+str(saved))

PY
    summary_status=$?
    [ "$summary_status" -eq 0 ] || { [ "$overall" -ne 0 ] || overall=$summary_status; }
fi

if [ $detailed_context -eq 1 ]; then
    printf '\nAldor rebuild summary\n'
    printf '  passed:'
    if [ ${#passed[@]} -eq 0 ]; then
        printf ' none'
    else
        printf ' %s' "${passed[@]}"
    fi
    printf '\n'
    printf '  failed:'
    if [ ${#failed[@]} -eq 0 ]; then
        printf ' none'
    else
        printf ' %s' "${failed[@]}"
    fi
    printf '\n'
fi

exit "$overall"
