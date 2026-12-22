#!/bin/bash
#
# algebra-matrix.sh: Aldor build and development support.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.
#
set -u

LABEL="${1:?label required}"
ROOT="${2:?ALDORROOT required}"
SRCROOT="${3:?source root required}"
OUTROOT="${4:?output root required}"
TIMEOUT_SECS="${5:-60}"

mkdir -p "$OUTROOT"
RESULTS="$OUTROOT/results.tsv"
FINGERPRINT="$OUTROOT/input.sha256"

sha256_file() {
        local output
        if command -v sha256sum >/dev/null 2>&1; then
                output=$(sha256sum "$1") || return 1
                printf '%s\n' "$output" | awk '{print $1}'
        elif command -v shasum >/dev/null 2>&1; then
                output=$(shasum -a 256 "$1") || return 1
                printf '%s\n' "$output" | awk '{print $1}'
        elif command -v openssl >/dev/null 2>&1; then
                output=$(openssl dgst -sha256 "$1") || return 1
                printf '%s\n' "$output" | awk '{print $NF}'
        else
                echo "no SHA-256 utility available" >&2
                return 1
        fi
}

sha256_stream() {
	 local output
	if command -v sha256sum >/dev/null 2>&1; then
		output=$(sha256sum) || return 1
		printf '%s\n' "$output" | awk '{print $1}'
	elif command -v shasum >/dev/null 2>&1; then
		output=$(shasum -a 256) || return 1
		printf '%s\n' "$output" | awk '{print $1}'
	elif command -v openssl >/dev/null 2>&1; then
		output=$(openssl dgst -sha256) || return 1
		printf '%s\n' "$output" | awk '{print $NF}'
	else
		echo "no SHA-256 utility available" >&2
		return 1
	fi
}

run_with_timeout() {
        local seconds="$1"
        shift
        local timer_pid cmd_pid rc

        if command -v timeout >/dev/null 2>&1; then
                timeout --signal=TERM --kill-after=5 "${seconds}s" "$@"
                return $?
        fi
        if command -v gtimeout >/dev/null 2>&1; then
                gtimeout --signal=TERM --kill-after=5 "${seconds}s" "$@"
                return $?
        fi

        "$@" &
        cmd_pid=$!
        (
                sleep "$seconds"
                kill -TERM "$cmd_pid" 2>/dev/null || exit 0
                sleep 5
                kill -KILL "$cmd_pid" 2>/dev/null || :
        ) &
        timer_pid=$!

        wait "$cmd_pid"
        rc=$?
        kill "$timer_pid" 2>/dev/null || :
        wait "$timer_pid" 2>/dev/null || :
        return "$rc"
}

INPUTS=(
        "$ROOT/bin/aldor"
        "$ROOT/lib/libaldor.al" "$ROOT/lib/libaldor.a"
        "$ROOT/lib/libalgebra.al" "$ROOT/lib/libalgebra.a"
        "$ROOT/lib/libalgebra-gmp.al" "$ROOT/lib/libalgebra-gmp.a"
        "$ROOT/lib/libfoam.a" "$ROOT/lib/libfoam-gmp.a"
)
for f in "${INPUTS[@]}"; do
        if [ ! -f "$f" ]; then
                echo "missing validation input: $f" >&2
                exit 1
        fi
done
export ALDORROOT="$ROOT"
export PATH="$ROOT/bin:$ROOT/toolbin:$PATH"
EXTRACT="$ROOT/bin/extract"
[ -x "$EXTRACT" ] || EXTRACT="$ROOT/toolbin/extract"
if [ ! -x "$EXTRACT" ]; then
        echo "missing installed extract tool" >&2
        exit 1
fi
TESTCMP=$(command -v testcmp || :)
if [ -z "$TESTCMP" ] || [ ! -f "$TESTCMP" ]; then
        echo "missing installed testcmp tool" >&2
        exit 1
fi
TESTDIR="$SRCROOT/lib/algebra/test"
SRCDIR="$SRCROOT/lib/algebra/src"
files=()
while IFS= read -r f; do
        if grep -q ALDORTEST "$f"; then
                files[${#files[@]}]="$f"
        fi
done < <(find "$SRCDIR" -name '*.as' -print | LC_ALL=C sort)

# Resolve GMP inputs using the build's explicit-prefix / pkg-config / Homebrew
# precedence. Paths are used for the compiler invocation, but the cache key
# records file content and stable relative names rather than machine-specific
# directory names.
gmp_prefix=${ALDOR_GMP_PREFIX:-}
gmp_lib_dir=${ALDOR_GMP_LIB_DIR:-}
if [ -z "$gmp_lib_dir" ] && [ -n "$gmp_prefix" ]; then
	 gmp_lib_dir="$gmp_prefix/lib"
fi
if [ -z "$gmp_lib_dir" ] && command -v pkg-config >/dev/null 2>&1 && \
   pkg-config --exists gmp >/dev/null 2>&1; then
	 gmp_lib_dir=$(pkg-config --variable=libdir gmp 2>/dev/null || :)
fi
if [ -z "$gmp_lib_dir" ] && [ "$(uname -s)" = Darwin ] && \
   command -v brew >/dev/null 2>&1; then
	 gmp_prefix=$(brew --prefix gmp 2>/dev/null || :)
	 [ -z "$gmp_prefix" ] || gmp_lib_dir="$gmp_prefix/lib"
fi
if [ -n "$gmp_lib_dir" ] && [ ! -d "$gmp_lib_dir" ]; then
	 echo "GMP library directory does not exist: $gmp_lib_dir" >&2
	 exit 1
fi
gmp_link_args=()
if [ -n "$gmp_lib_dir" ]; then
	 gmp_link_args=("-Cargs=-L$gmp_lib_dir")
	 echo "GMP library directory: $gmp_lib_dir"
fi

gmp_include_dir=${ALDOR_GMP_INCLUDE_DIR:-}
if [ -z "$gmp_include_dir" ] && [ -n "$gmp_prefix" ]; then
	 gmp_include_dir="$gmp_prefix/include"
fi
if [ -z "$gmp_include_dir" ] && command -v pkg-config >/dev/null 2>&1 && \
   pkg-config --exists gmp >/dev/null 2>&1; then
	 gmp_cflags=$(pkg-config --cflags-only-I gmp 2>/dev/null || :)
	 for arg in $gmp_cflags; do
		 case "$arg" in -I*) gmp_include_dir=${arg#-I}; break ;; esac
	 done
fi
if [ -z "$gmp_include_dir" ] && [ "$(uname -s)" = Darwin ] && \
   command -v brew >/dev/null 2>&1; then
	 [ -n "$gmp_prefix" ] || gmp_prefix=$(brew --prefix gmp 2>/dev/null || :)
	 [ -z "$gmp_prefix" ] || gmp_include_dir="$gmp_prefix/include"
fi
if [ -n "$gmp_include_dir" ] && [ ! -d "$gmp_include_dir" ]; then
	 echo "GMP include directory does not exist: $gmp_include_dir" >&2
	 exit 1
fi

# The test inventory is exactly the sorted ALDORTEST source set consumed
# below. Extract once before cache lookup, fingerprint those effective inputs,
# then compile the same extracted bytes if any result must be recomputed.
fingerprint_workspace=$(mktemp -d "${TMPDIR:-/tmp}/aldor-algebra-inputs.XXXXXX") || exit 1
trap 'rm -rf "$fingerprint_workspace"' EXIT
extracted_by_index=()
test_names=()
test_index=0
for f in "${files[@]}"; do
	 t=$(basename "$f" .as)
	 previous_index=0
	 while [ "$previous_index" -lt "$test_index" ]; do
		 if [ "${test_names[$previous_index]}" = "$t" ]; then
			 echo "duplicate Algebra test basename: $t" >&2
			 exit 1
		 fi
		 previous_index=$((previous_index + 1))
	 done
	 test_names[$test_index]="$t"
	 w="$fingerprint_workspace/$t"
	 mkdir -p "$w"
	 if ! (cd "$w" && "$EXTRACT" -mALDORTEST -o "$t.test.as" "$f") \
		 >"$w/extract.log" 2>&1; then
		 cat "$w/extract.log" >&2
		 echo "failed to extract Algebra test input: $f" >&2
		 exit 1
	 fi
	 if [ ! -f "$w/$t.test.as" ]; then
		 echo "extract did not produce $t.test.as" >&2
		 exit 1
	 fi
	 extracted_by_index[$test_index]="$w/$t.test.as"
	 test_index=$((test_index + 1))
done

fingerprint_manifest="$fingerprint_workspace/inputs.tsv"
: > "$fingerprint_manifest"
record_value() {
	 local name=$1 value=$2 value_hash
	 value_hash=$(printf '%s' "$value" | sha256_stream) || return 1
	 printf '%s\t%s\n' "$name" "$value_hash" >> "$fingerprint_manifest"
}
record_file() {
	 local name=$1 file=$2
	 if [ -f "$file" ]; then
		 record_value "$name" "$(sha256_file "$file")"
	 else
		 record_value "$name" MISSING
	 fi
}
record_tree() {
	 local name=$1 dir=$2 pattern=$3 file relative found=0 LC_ALL=C
	 if [ -z "$dir" ] || [ ! -d "$dir" ]; then
		 record_value "$name/status" MISSING
		 return
	 fi
	 for file in "$dir"/$pattern; do
		 [ -f "$file" ] || [ -L "$file" ] || continue
		 found=1
		 relative=${file#"$dir"/}
		 record_file "$name/$relative" "$file"
	 done
	 [ "$found" -eq 1 ] || record_value "$name/status" EMPTY
}
record_compiler() {
	 local name=$1 command_name=$2 resolved version
	 resolved=$(command -v "$command_name" 2>/dev/null || :)
	 record_value "compiler/$name/command" "$(basename "$command_name")"
	 if [ -n "$resolved" ] && [ -f "$resolved" ]; then
		 record_file "compiler/$name/binary" "$resolved"
		 version=$("$command_name" --version 2>&1 | sed -n '1p' || :)
		 record_value "compiler/$name/version" "$version"
	 else
		 record_value "compiler/$name/binary" MISSING
	 fi
}
normalize_config() {
	 local value=$2 path placeholder='<PATH>'
	 for path in "$ROOT" "$SRCROOT" "$OUTROOT" "${TMPDIR:-}" \
		 "${ALDORTMP:-}" "$gmp_lib_dir" "$gmp_include_dir" "$gmp_prefix"; do
		 [ -n "$path" ] || continue
		 value=${value//"$path"/$placeholder}
	 done
	 record_value "config/$1" "$value"
}

for f in "${INPUTS[@]}"; do
	 record_file "installed/$(basename "$f")" "$f"
done
record_file "implementation/extract" "$EXTRACT"
record_file "implementation/testcmp" "$TESTCMP"
record_file "implementation/matrix" "$SRCROOT/modernization/algebra-matrix.sh"
record_file "implementation/algebra-test-driver" "$SRCROOT/lib/algebra/test/build.sh"
record_file "acceptance/algebra-baseline" \
	 "$SRCROOT/modernization/baselines/v0.04-algebra-std-gmp.tsv"
record_value "run/label" "$LABEL"
record_value "run/timeout-seconds" "$TIMEOUT_SECS"
record_value "config/host-platform" "$(uname -s)-$(uname -m)"
for name in ALDOR_TOOLCHAIN ALDORARGS GLOBAL_CFLAGS GLOBAL_CXXFLAGS GLOBAL_LDFLAGS \
	 CFLAGS CXXFLAGS ALDOR_MACOS_SDK_SELECTION \
	 ALDOR_MACOS_CXX_COMPAT_MODE MACOSX_DEPLOYMENT_TARGET ALDOR_BOX_REP; do
	 value=
	 value=${!name-}
	 normalize_config "$name" "$value"
done
host_cc=${ALDOR_CC:-${HOST_CC:-${CC:-cc}}}
host_cxx=${ALDOR_CXX:-${HOST_CXX:-${CXX:-c++}}}
record_compiler C "$host_cc"
record_compiler CXX "$host_cxx"

GMP_LINK_CONFIG="$OUTROOT/gmp-library-directory.txt"
: > "$GMP_LINK_CONFIG"
if [ -n "$gmp_lib_dir" ]; then
	 printf 'selected-library-directory=yes\n' >> "$GMP_LINK_CONFIG"
	 record_tree gmp-library "$gmp_lib_dir" 'libgmp*'
else
	 printf 'selected-library-directory=no\n' >> "$GMP_LINK_CONFIG"
	 record_value gmp/pkg-config-version \
		 "$(pkg-config --modversion gmp 2>/dev/null || printf unknown)"
	 found_system_gmp=0
	 for libname in libgmp.so libgmp.dylib libgmp.a libgmp.dll.a; do
		 candidate=$("$host_cc" "-print-file-name=$libname" 2>/dev/null || :)
		 if [ -f "$candidate" ]; then
			 record_file "gmp-system-library/$libname" "$candidate"
			 found_system_gmp=1
		 fi
	 done
	 [ "$found_system_gmp" -eq 1 ] || record_value gmp/system-library UNRESOLVED
fi
if [ -n "$gmp_include_dir" ]; then
	 printf 'selected-include-directory=yes\n' >> "$GMP_LINK_CONFIG"
	 record_tree gmp-include "$gmp_include_dir" 'gmp*.h'
else
	 printf 'selected-include-directory=no\n' >> "$GMP_LINK_CONFIG"
	 pkg_config_gmp_cflags=$(pkg-config --cflags-only-I gmp 2>/dev/null || :)
	 [ -n "$pkg_config_gmp_cflags" ] || pkg_config_gmp_cflags=unknown
	 normalize_config gmp/pkg-config-cflags "$pkg_config_gmp_cflags"
	 gmp_cflags_args=()
	 if [ "$pkg_config_gmp_cflags" != unknown ]; then
		 for arg in $pkg_config_gmp_cflags; do
			 gmp_cflags_args[${#gmp_cflags_args[@]}]="$arg"
		 done
	 fi
	 if [ "${#gmp_cflags_args[@]}" -gt 0 ]; then
		 deps=$(printf '#include <gmp.h>\n' | \
			 "$host_cc" "${gmp_cflags_args[@]}" -MM -x c - 2>/dev/null || :)
	 else
		 deps=$(printf '#include <gmp.h>\n' | \
			 "$host_cc" -MM -x c - 2>/dev/null || :)
	 fi
	 dep_files=$(printf '%s\n' "$deps" | tr '\\\n' '  ' | \
		 tr ' ' '\n' | grep -E '(^|/)gmp[^/]*\.h$' | LC_ALL=C sort -u || :)
	 if [ -n "$dep_files" ]; then
		 while IFS= read -r file; do
			 [ -f "$file" ] && record_file "gmp-system-header/${file##*/}" "$file"
		 done <<< "$dep_files"
	 else
		 record_value gmp/system-header UNRESOLVED
	 fi
fi
record_file "acceptance/gmp-link-config" "$GMP_LINK_CONFIG"

for i in "${!files[@]}"; do
	 f=${files[$i]}
	 t=$(basename "$f" .as)
	 relative=${f#"$SRCDIR"/}
	 record_file "test-source/$relative" "$f"
	 record_file "test-extracted/$relative" "${extracted_by_index[$i]}"
	 reference="$TESTDIR/testout/$t.out"
	 record_file "test-reference/$relative" "$reference"
done
CURRENT_FP=$(sha256_file "$fingerprint_manifest") || exit 1

# The fingerprint format changed from a path-based digest. Drop old rows once;
# subsequent runs resume only when the effective test, compiler and reference
# inputs above have identical content.
if [ -f "$RESULTS" ] && [ ! -f "$FINGERPRINT" ]; then
	 rm -f "$RESULTS"
	 rm -rf "$OUTROOT"/work-*
elif [ -f "$FINGERPRINT" ] && \
	 [ "$(cat "$FINGERPRINT")" != "$CURRENT_FP" ]; then
	 rm -f "$RESULTS"
	 rm -rf "$OUTROOT"/work-*
fi
printf '%s\n' "$CURRENT_FP" > "$FINGERPRINT"

if [ ! -f "$RESULTS" ]; then
	 header='label\tbackend\ttest\tcompile_rc\trun_rc'
	 header="$header\tref_match\toutput_sha256"
	 printf '%b\n' "$header" > "$RESULTS"
fi

already_done() {
        awk -F '\t' -v b="$1" -v t="$2" \
                'NR > 1 && $2 == b && $3 == t { found=1 } END { exit !found }' \
                "$RESULTS"
}

for backend in std gmp; do
        for i in "${!files[@]}"; do
                f=${files[$i]}
                t=$(basename "$f" .as)
                if already_done "$backend" "$t"; then
                        printf '%s %-3s %-18s resumed\n' \
                                "$LABEL" "$backend" "$t"
                        continue
                fi

                w="$OUTROOT/work-$backend-$t"
                rm -rf "$w"
                mkdir -p "$w"
                cd "$w"
                cp "${extracted_by_index[$i]}" "$t.test.as"

                if [ "$backend" = std ]; then
                        "$ROOT/bin/aldor" -fx -y"$ROOT/lib" -lalgebra -laldor \
                                -q1 -qinline-all "$t.test.as" \
                                >compile.out 2>&1
                else
                        "$ROOT/bin/aldor" -fx -y"$ROOT/lib" -lalgebra-gmp \
                                -laldor -q1 -qinline-all \
                                "${gmp_link_args[@]}" \
                                -cruntime=foam-gmp,gmp -dGMP "$t.test.as" \
                                >compile.out 2>&1
                fi
                crc=$?
                rrc=NA
                ref=NA
                hash=NA
                if [ "$crc" -eq 0 ] && [ -x "$t.test" ]; then
                        run_with_timeout "$TIMEOUT_SECS" ./$t.test \
                                >run.out 2>&1
                        rrc=$?
                        if testcmp "$TESTDIR/testout/$t.out" run.out; then
                                ref=YES
                        else
                                ref=NO
                        fi
                        hash=$(sha256_file run.out) || exit 1
                fi

                printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
                        "$LABEL" "$backend" "$t" "$crc" "$rrc" "$ref" \
                        "$hash" >> "$RESULTS"
                case "$ref" in
                        YES) ref_text=match ;;
                        NO)  ref_text=mismatch ;;
                        *)   ref_text=not-run ;;
                esac
                printf '%s %-3s %-18s compiler rc=%s run rc=%s reference=%s\n' \
                        "$LABEL" "$backend" "$t" "$crc" "$rrc" \
                        "$ref_text"
                rm -f "$t.test" "$t.test.as"
        done
done
