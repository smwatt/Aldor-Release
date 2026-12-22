#!/usr/bin/env bash
# build-option-profile.sh: Focused tests for build-wide Aldor
# option/profile propagation.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

# Focused tests for build-wide Aldor option/profile propagation.
set -euo pipefail

distro=${1:-$(cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)}
source_root=$(cd -P -- "$distro/.." && pwd -P)
pass=0
fail=0
skip=0

check() {
    local label=$1 expected=$2 actual=$3
    if [ "$actual" = "$expected" ]; then
        pass=$((pass + 1))
        printf 'PASS %s\n' "$label"
    else
        fail=$((fail + 1))
        printf 'FAIL %s: expected <%s>, got <%s>\n' "$label" "$expected" "$actual" >&2
    fi
}

expect_error() {
    local label=$1 profile=$2 toolchain=$3 extra=$4
    local output status=0
    output=$(ALDOR_CALLING_CONVENTION="$profile" ALDOR_TOOLCHAIN="$toolchain" \
        ALDOR_EXTRA_ALDOR_ARGS="$extra" ALDORARGS= \
        ALDOR_BUILD_FNS_PLATFORM_ONLY=1 ALDOR_CC=/usr/bin/false \
        bash -c 'source "$1/build-fns.sh"; aldor_apply_build_compiler_profile' \
        _ "$distro" 2>&1) || status=$?
    if [ "$status" -ne 0 ]; then
        pass=$((pass + 1))
        printf 'PASS %s (exit %s)\n' "$label" "$status"
    else
        fail=$((fail + 1))
        printf 'FAIL %s: configuration unexpectedly succeeded\n' "$label" >&2
    fi
}

ALDOR_BUILD_FNS_PLATFORM_ONLY=1
source "$distro/build-fns.sh"

# No profile preserves platform-supplied Aldor response options verbatim.
unset ALDOR_CALLING_CONVENTION ALDOR_EXTRA_ALDOR_ARGS
ALDOR_TOOLCHAIN=clang
ALDORARGS='-Cargs=-Wno-unused-value'
aldor_apply_build_compiler_profile
check 'default options preserved' '-Cargs=-Wno-unused-value' "$ALDORARGS"

# Extra options remain one response-option string, retaining quotes for the
# compiler's own response parser; they are never eval'd or sent to CFLAGS.
ALDOR_CALLING_CONVENTION=default
ALDOR_EXTRA_ALDOR_ARGS='-Q3 -Dlabel="two words"'
ALDORARGS='-Cargs=-Wno-unused-value'
GLOBAL_CFLAGS='-std=c99'
aldor_apply_build_compiler_profile
check 'quoted extra options appended intact' \
    '-Cargs=-Wno-unused-value -Q3 -Dlabel="two words"' "$ALDORARGS"
check 'Aldor options stay out of C flags' '-std=c99' "$GLOBAL_CFLAGS"

# Every library build sources build-fns afresh; resetting to platform options
# and applying the profile again must not accumulate duplicate profile flags.
ALDOR_CALLING_CONVENTION=legacy
unset ALDOR_EXTRA_ALDOR_ARGS
ALDOR_TOOLCHAIN=gcc
ALDOR_CC=/usr/bin/false
for stage in compiler-bootstrap library-a library-b test; do
    ALDORARGS='-Cargs=-Werror'
    source "$distro/build-fns.sh"
    aldor_apply_build_compiler_profile
    check "repeat profile propagation: $stage" \
        '-Cargs=-Werror -Qno-musttail' "$ALDORARGS"
    child_args=$(bash -c 'printf %s "$ALDORARGS"')
    check "child compiler environment: $stage" "$ALDORARGS" "$child_args"
done

ALDOR_CALLING_CONVENTION=n3v2
ALDOR_TOOLCHAIN=clang
ALDOR_CC=${ALDOR_TEST_CLANG:-/usr/bin/clang}
ALDORARGS='-Cargs=-Wno-unused-value'
if "$ALDOR_CC" --version 2>/dev/null | head -1 | \
        grep -Eq '(Apple )?clang version 21([.[:space:]]|$)' && \
   printf 'int f(int); int g(int x) { __attribute__((musttail)) return f(x); }\n' | \
        "$ALDOR_CC" -std=c99 -Werror -x c -c -o /dev/null - >/dev/null 2>&1; then
    aldor_apply_build_compiler_profile
    check 'N3V2 profile selects ABI and supported tail lowering' \
        '-Cargs=-Wno-unused-value -Qmusttail' "$ALDORARGS"
else
    skip=$((skip + 1))
    printf 'SKIP N3V2 profile compiler probe (requires validated Clang 21)\n'
fi

expect_error 'N3V2 rejected for GCC profile' n3v2 gcc ''
expect_error 'unknown profile rejected' future-profile clang ''
expect_error 'profile override in extra args rejected' default clang '-Qno-musttail'
expect_error 'multi-line extra args rejected' default clang $'\n-Q3'

# A completed/partial root cannot be resumed with another operation profile,
# boxing representation, calling convention, or native toolchain. No eval or
# operation-selector registry is involved: preserve the actual response options.
profile_work=$(mktemp -d "${TMPDIR:-/tmp}/aldor-build-profile.XXXXXX")
trap 'rm -rf "$profile_work"' EXIT
ALDORROOT="$profile_work/default"
mkdir -p "$ALDORROOT"
ALDORARGS=
ALDOR_CALLING_CONVENTION=default
ALDOR_BOX_REP_ID=1
ALDOR_CC=/usr/bin/clang
ALDOR_CXX=/usr/bin/clang++
aldor_require_build_profile build
check 'fresh default profile stamped' 0 "$?"
original_stamp=$(cat "$ALDORROOT/.aldor-build-profile")
aldor_require_build_profile test
check 'matching profile accepted' 0 "$?"
guard_error() {
    local label=$1 status=0
    aldor_require_build_profile build >"$profile_work/error" 2>&1 || status=$?
    check "$label" 2 "$status"
    check "$label preserves stamp" "$original_stamp" "$(cat "$ALDORROOT/.aldor-build-profile")"
}
ALDORARGS='-Qno-scalar-emit -Qno-cfold-new -Qno-peep-new'
guard_error 'historical cannot reuse default root'
ALDORARGS=
ALDOR_BOX_REP_ID=2
guard_error 'boxing mismatch rejected'
ALDOR_BOX_REP_ID=1
ALDOR_CALLING_CONVENTION=legacy
guard_error 'calling convention mismatch rejected'
ALDOR_CALLING_CONVENTION=default
ALDOR_CC=/other/compiler
guard_error 'native compiler mismatch rejected'
aldor_require_build_profile reset
check 'explicit reset remains possible' 0 "$?"
ALDORROOT="$profile_work/unstamped"
mkdir -p "$ALDORROOT/bin"
: > "$ALDORROOT/bin/aldor"
status=0
aldor_require_build_profile build >"$profile_work/error" 2>&1 || status=$?
check 'unstamped existing installation rejected' 2 "$status"

ALDORROOT="$profile_work/nanbox"
mkdir -p "$ALDORROOT"
ALDOR_BOX_REP_ID=2
aldor_require_build_profile build
check 'unsigned NanBox stamped' 'nanbox-pointer=unsigned48' "$(tail -1 "$ALDORROOT/.aldor-build-profile")"
original_stamp=$(sed '/^nanbox-pointer=/d' "$ALDORROOT/.aldor-build-profile")
printf '%s\n' "$original_stamp" > "$ALDORROOT/.aldor-build-profile"
guard_error 'signed NanBox cannot reuse unsigned root'
ALDOR_BOX_REP_ID=1

# Exercise the actual AxlLib build policy with a recording compiler helper.
# Library-specific options must not turn the new optimizers back on in rollback.
policy_root="$profile_work/library-policy"
mkdir -p "$policy_root/toolbin" "$policy_root/lib"
cat > "$policy_root/toolbin/build-fns.sh" <<'POLICY'
cpCmd() { :; }
createEmptyArchive() { printf 'archive %s\n' "${1##*/}" >> "$ALDOR_POLICY_TRACE"; }
ranlibCmd() { :; }
compileAldorIntoLib() { printf '%s\t%s\t%s\n' "$1" "$ALDORARGS" "$*" >> "$ALDOR_POLICY_TRACE"; }
doMain() { doBuild; }
POLICY
ALDOR_LIBEXT=a \
ALDOR_POLICY_TRACE="$profile_work/library-policy.tsv" \
ALDORROOT="$policy_root" \
ALDORARGS='-Qno-scalar-emit -Qno-cfold-new -Qno-peep-new' \
bash "$distro/lib/axllib/src/build.sh" build
check 'AxlLib starts from empty interface and object archives' \
    "$(printf 'archive libaxllib.al\narchive libaxllib.a')" \
    "$(head -n 2 "$profile_work/library-policy.tsv")"
policy_line=$(grep '^machine-new' "$profile_work/library-policy.tsv")
check 'MachineNew participates in library profile probe' 1 "$(printf '%s\n' "$policy_line" | grep -c '^machine-new')"
status=0
printf '%s\n' "$policy_line" | grep -Eq '(^|[[:space:]])-Q(cfold-new|peep-new|scalar-emit)($|[[:space:]])' || status=$?
check 'MachineNew preserves historical optimizer selection' 1 "$status"

# Tie the profile's selected option to the implementation contract: N is 3,
# the N3V2 guard is emitted only in the experimental path, and the option is
# default-off while gating both generic lowering and interpreter bridges.
if grep -Fq '#define FI_GENERIC_ABI_N 3' "$distro/aldor/src/foam_c0.h" && \
grep -Fq '#define FI_GENERIC_ABI_VERSION 2' "$distro/aldor/src/foam_c0.h" && \
grep -Fq '"musttail"' "$distro/aldor/src/optfoam.cpp" && \
grep -Eq 'static int[[:space:]]+optMustTail = 0;' "$distro/aldor/src/optfoam.cpp" && \
grep -Fq 'if (strEqual(opt, "musttail")) {' "$distro/aldor/src/optfoam.cpp" && \
grep -Fq 'if (optIsMustTailWanted())' "$distro/aldor/src/genc.cpp" && \
grep -Fq 'FI_GENERIC_ABI_GUARD_STRING' "$distro/aldor/src/genc.cpp" && \
tr -s '[:space:]' ' ' < "$distro/aldor/src/foam_c.cpp" | \
    grep -F 'void FI_GENERIC_ABI_GUARD_NAME(void) { fiThreadRoots(); }' >/dev/null && \
grep -Fq 'stoRootRegion(&fiThreadState, &fiThreadState + 1);' "$distro/aldor/src/foam_c.cpp" && \
grep -Fq "printf 'Calling convention: %s\\n'" "$distro/build.sh" && \
grep -Fq "printf 'ALDORARGS:      %s\\n'" "$distro/build.sh" && \
grep -Fq 'optIsMustTailWanted() || fintBridgeEnabled' "$distro/aldor/src/fint.cpp"
then
    pass=$((pass + 1))
    printf 'PASS option-to-N3V2 compiler/runtime source contract\n'
else
    fail=$((fail + 1))
    printf 'FAIL option-to-N3V2 compiler/runtime source contract\n' >&2
fi

printf 'Build option profile: %d PASS / %d FAIL / %d SKIP\n' "$pass" "$fail" "$skip"
[ "$fail" -eq 0 ]
