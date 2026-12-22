#!/bin/bash
#
# validate.sh: Aldor build and development support.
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
set -euo pipefail
export ALDOR_TEST_LEVEL=${ALDOR_TEST_LEVEL:-routine}
case "$ALDOR_TEST_LEVEL" in routine|full|stress) ;; *) echo 'Invalid ALDOR_TEST_LEVEL' >&2; exit 2 ;; esac

ROOT="${1:?usage: validate.sh ALDORROOT [source-root]}"
SRCROOT="${2:-$(cd "$(dirname "$0")/.." && pwd)}"
OUT="${3:-$ROOT/modernization-validation}"
if command -v sha256sum >/dev/null 2>&1; then
        CURRENT_FP=$(sha256sum "$ROOT/bin/aldor" | awk '{print $1}')
elif command -v shasum >/dev/null 2>&1; then
        CURRENT_FP=$(shasum -a 256 "$ROOT/bin/aldor" | awk '{print $1}')
else
        echo "no SHA-256 utility available (need sha256sum or shasum)" >&2
        exit 1
fi

if [ -f "$OUT/compiler.sha256" ] && \
   [ "$(cat "$OUT/compiler.sha256")" != "$CURRENT_FP" ]; then
        rm -rf "$OUT"
fi
mkdir -p "$OUT"
: > "$OUT/validation.log"
printf '%s\n' "$CURRENT_FP" > "$OUT/compiler.sha256"
printf '%s\n' "$ALDOR_TEST_LEVEL" > "$OUT/test-level"
echo "Regression depth: $ALDOR_TEST_LEVEL; shared hosted execution: ${ALDOR_TEST_SHARED_HOST:-1}"

if [ ! -x "$ROOT/bin/aldor" ]; then
        echo "missing $ROOT/bin/aldor" >&2
        exit 1
fi

# Build log must be genuinely clean if a canonical build produced one.  Record
# this as a named gate as well: historically a warning here could terminate
# validate.sh before the named auxiliary phases, yielding an anonymous failure.
build_diag_status=0
if [ -f "$ROOT/build.log" ]; then
        nw=$(grep -c 'warning:' "$ROOT/build.log" || true)
        ne=$(grep -c 'error:' "$ROOT/build.log" || true)
        echo "build diagnostics: errors=$ne warnings=$nw"
        if [ "$nw" -ne 0 ] || [ "$ne" -ne 0 ]; then
                build_diag_status=1
        fi
fi
printf '%s\n' "$build_diag_status" > "$OUT/build-diagnostics.status"
if [ "$build_diag_status" -eq 0 ]; then
        echo "modernization release gate: build-diagnostics PASS" >> "$OUT/validation.log"
else
        echo "modernization release gate: build-diagnostics FAIL" >&2
        exit "$build_diag_status"
fi

VALIDATION_HOST_PATH=$PATH
export ALDORROOT="$ROOT"
export PATH="$ROOT/bin:$ROOT/toolbin:$PATH"

# Core named release gates are run first.  They are independent of the
# auxiliary host/C99 validation below.  Run all core gates before deciding whether
# the core gate set failed, so one failure cannot make the remaining gates
# misleadingly appear as `NOT RUN` in the final report.
core_gate_status=0
# One existing lane owns routine progress; no timers or extra workers.
core_progress=0
if [ "$ALDOR_TEST_LEVEL" != routine ] || { [ "${ALDOR_TEST_FIRST_COMPILER:-1}" = 1 ] && [ "${ALDOR_TEST_SHARED_HOST:-1}" != 1 ]; }; then
        core_progress=1
fi
echo 'Gate tests: started.'
printf 'gate\tseconds\tstatus\n' > "$OUT/gate-timings.tsv"

print_group_counts() {
        # Repeat only existing numeric summaries, never expected-error logs.
        # Some native probes expose a gate result rather than assertion counts.
        [ -f "$1" ] || return 0
        awk '/(PASS|FAIL|SKIP|INCOMPLETE)[=:][[:space:]]*[0-9]+|[0-9]+[[:space:]]+(PASS|FAIL|SKIP|INCOMPLETE)/ {if (n++ < 3) print "  " $0}' "$1"
}

run_core_gate() {
        name=$1
        local gate_started=$SECONDS
        shift
        if [ "$ALDOR_TEST_LEVEL" = routine ]; then
                local scope=compiler enabled=${ALDOR_TEST_FIRST_COMPILER:-1}
                case "$name" in
                    primitive-regressions|c-musttail-stage4c2|c-musttail-reference-gc|thread-state-isolation)
                        scope=world; enabled=1 ;;
                    c-musttail-spill-storage|process-tree-timeout)
                        scope=session; enabled=${ALDOR_TEST_SHARED_HOST:-1} ;;
                esac
                if [ "$enabled" != 1 ]; then
                        printf 'DEFERRED\n' > "$OUT/$name.status"
                        printf '%s\t0\tDEFERRED\n' "$name" >> "$OUT/gate-timings.tsv"
                        printf 'Test group %s: DEFERRED (%s scope; full/stress retains all worlds)\n' "$name" "$scope" >> "$OUT/validation.log"
                        return 0
                fi
        fi
        case "$name" in
                c-musttail-*)
                        set -- python3 "$SRCROOT/modernization/tests/musttail_support.py" "$ROOT" "$name" -- "$@"
                        ;;
        esac
        local scratch=
        if [ "$name" != primitive-regressions ]; then
                scratch=$(mktemp -d "$OUT/$name.work.XXXXXXXX") || return 1
        fi
        if { if [ "$name" = primitive-regressions ]; then
                "$@" 2>"$OUT/$name.err" | tee "$OUT/$name.out"
             else
                ALDOR_GATE_SCRATCH="$scratch" "$@" >"$OUT/$name.out" 2>"$OUT/$name.err"
             fi; }; then
                rc=0
                [ ! -s "$OUT/$name.err" ] || rc=1
        else
                rc=$?
        fi
        if [ -n "$scratch" ]; then
                if [ "$rc" -eq 0 ] && [ "${ALDOR_KEEP_TEST_ARTIFACTS:-0}" != 1 ]; then
                        rm -rf -- "$scratch" || rc=1
                else
                        printf 'Retained %s work: %s\n' "$name" "$scratch" >> "$OUT/validation.log"
                fi
        fi
        case "$rc" in
                77) printf 'SKIP\n' > "$OUT/$name.status" ;;
                78) printf 'INCOMPLETE\n' > "$OUT/$name.status"; core_gate_status=1 ;;
                *)
                        printf '%s\n' "$rc" > "$OUT/$name.status"
                        [ "$rc" -eq 0 ] || core_gate_status=1
                        ;;
        esac
        printf '%s\t%s\t%s\n' "$name" "$((SECONDS-gate_started))" "$(cat "$OUT/$name.status")" >> "$OUT/gate-timings.tsv"
        printf 'Test group %s: %ss, status=%s; diagnostics %s/%s.{out,err}\n' "$name" "$((SECONDS-gate_started))" "$(cat "$OUT/$name.status")" "$OUT" "$name" >> "$OUT/validation.log"
        [ "$name" = primitive-regressions ] || print_group_counts "$OUT/$name.out" >> "$OUT/validation.log"
        if [ "$rc" -ne 0 ] && [ "$rc" -ne 77 ]; then
                echo "Test group $name: FAIL (status $rc)"
                for stream in out err; do
                        echo "Gate $name diagnostic evidence: $OUT/$name.$stream"
                        grep -n -E -B2 -A3 'FAIL|ERROR|INCOMPLETE|DIFFERENT|Traceback|Exception|[Ee]xpected|[Aa]ctual|[Mm]ismatch|[Ff]ailed' "$OUT/$name.$stream" || tail -24 "$OUT/$name.$stream"
                done
        elif [ "$core_progress" = 1 ] && [ "$rc" -eq 0 ]; then
                case "$name" in
                    generated-output-semantics) echo 'Gate tests: generated-output-semantics complete.' ;;
                    foam-tail-regression) echo 'Gate tests: foam-tail-regression complete.' ;;
                    calling-convention-data-layout) echo 'Gate tests: calling-convention-data-layout complete.' ;;
                    c-musttail-stage3c) echo 'Gate tests: c-musttail-stage3c complete.' ;;
                    c-musttail-stage4c2) echo 'Gate tests: c-musttail-stage4c2 complete.' ;;
                    c-musttail-stage4c3) echo 'Gate tests: c-musttail-stage4c3 complete.' ;;
                esac
        fi
}

primitive_pid=
if [ "$ALDOR_TEST_LEVEL" = routine ]; then
        # The aggregate has private per-suite directories. Its two bounded
        # lanes overlap the independent core gate lane; benchmarks run later.
        (run_core_gate primitive-regressions \
             python3 "$SRCROOT/modernization/primitive-regressions.py" run "$ROOT" "$SRCROOT";
         [ "$(cat "$OUT/primitive-regressions.status")" = 0 ]) &
        primitive_pid=$!
fi

run_core_gate where-scope \
        "$SRCROOT/modernization/tests/where-scope-regression.sh" \
        "$ROOT" "$SRCROOT"
run_core_gate aldorhash32 \
        "$SRCROOT/modernization/tests/aldorhash32-regression.sh" \
        "$ROOT" "$SRCROOT"
run_core_gate bigint64-regression \
        "$SRCROOT/modernization/tests/bigint64-regression.sh" \
        "$ROOT" "$SRCROOT"
run_core_gate domain-specialization \
        "$SRCROOT/modernization/tests/domain-specialization-regression.sh" \
        "$ROOT" "$SRCROOT"
run_core_gate semantic-domain-arguments \
        python3 "$SRCROOT/modernization/tests/semantic-domain-arguments.py" \
        "$ROOT" "$SRCROOT"
run_core_gate property-category-identity \
        python3 "$SRCROOT/modernization/tests/property-categories.py" \
        "$ROOT" "$SRCROOT" --stage static-identity
run_core_gate defgcd-determinism \
        "$SRCROOT/modernization/tests/defgcd-determinism-regression.sh" \
        "$ROOT" "$SRCROOT" 20
run_core_gate semantic-recovery \
        "$SRCROOT/modernization/tests/semantic-recovery-regression.sh" \
        "$ROOT" "$SRCROOT"

run_core_gate calling-capability-acceptance \
        python3 "$SRCROOT/modernization/tests/build42-3a-musttail-regression.py" "$ROOT" "$SRCROOT"


run_core_gate hosted-float-parser \
        python3 "$SRCROOT/modernization/tests/build42-3a-float-parser.py" "$ROOT" "$SRCROOT"
run_core_gate generated-output-semantics \
        python3 "$SRCROOT/modernization/tests/build42-3a-output-semantics.py" "$ROOT" "$SRCROOT"

run_core_gate foam-tail-regression \
        python3 "$SRCROOT/modernization/tests/foam-tail-regression.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-stage1 \
        python3 "$SRCROOT/modernization/tests/c-musttail-stage1.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-stage2b \
        python3 "$SRCROOT/modernization/tests/c-musttail-stage2b.py" "$ROOT" "$SRCROOT"
run_core_gate c-musttail-fluid-aware \
        python3 "$SRCROOT/modernization/tests/c-musttail-fluid-aware.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-stage3a \
        python3 "$SRCROOT/modernization/tests/c-musttail-stage3a.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-stage3b \
        python3 "$SRCROOT/modernization/tests/c-musttail-stage3b.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-result-arity \
        python3 "$SRCROOT/modernization/tests/c-musttail-result-arity.py" "$ROOT" "$SRCROOT"

run_core_gate foam-interpreter-result-format \
        python3 "$SRCROOT/modernization/tests/foam-interpreter-result-format.py" "$ROOT" "$SRCROOT"

run_core_gate calling-convention-abi-levels \
        python3 "$SRCROOT/modernization/tests/calling-convention-abi-levels.py" "$ROOT" "$SRCROOT"

run_core_gate calling-convention-data-layout \
        python3 "$SRCROOT/modernization/tests/calling-convention-data-layout.py" "$ROOT" "$SRCROOT"

run_core_gate calling-convention-canonical-environments \
        python3 "$SRCROOT/modernization/tests/calling-convention-canonical-environments.py" "$ROOT" "$SRCROOT"

run_core_gate foam-fluid-cleanup-scopes \
        python3 "$SRCROOT/modernization/tests/foam-fluid-cleanup-scopes.py" "$ROOT" "$SRCROOT"

run_core_gate foam-protect-scopes \
        python3 "$SRCROOT/modernization/tests/foam-protect-scopes.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-array-representation \
        python3 "$SRCROOT/modernization/tests/c-musttail-array-representation.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-zero-arg-tail \
        python3 "$SRCROOT/modernization/tests/c-musttail-zero-arg-tail.py" "$ROOT"

run_core_gate c-musttail-scalar-fixture-labels \
        python3 "$SRCROOT/modernization/tests/c-musttail-scalar-fixture-labels.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-stage3c \
        python3 "$SRCROOT/modernization/tests/c-musttail-stage3c.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-spill-storage \
        python3 "$SRCROOT/modernization/tests/c-musttail-spill-storage.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-stage4b \
        python3 "$SRCROOT/modernization/tests/c-musttail-stage4b.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-stage4b1 \
        python3 "$SRCROOT/modernization/tests/c-musttail-stage4b1.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-stage4b2 \
        python3 "$SRCROOT/modernization/tests/c-musttail-stage4b2.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-stage4b3 \
        python3 "$SRCROOT/modernization/tests/c-musttail-stage4b3.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-stage4c1 \
        python3 "$SRCROOT/modernization/tests/c-musttail-stage4c1.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-stage4c1b \
        python3 "$SRCROOT/modernization/tests/c-musttail-stage4c1b.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-stage4c2 \
        python3 "$SRCROOT/modernization/tests/c-musttail-stage4c2.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-stage4c3 \
        python3 "$SRCROOT/modernization/tests/c-musttail-stage4c3.py" "$ROOT" "$SRCROOT"

run_core_gate c-musttail-scalar-calls \
        python3 "$SRCROOT/modernization/tests/c-musttail-scalar-calls.py" "$ROOT" "$SRCROOT"
run_core_gate c-musttail-reference-gc \
        python3 "$SRCROOT/modernization/tests/c-musttail-reference-gc.py" "$ROOT" "$SRCROOT"

run_core_gate thread-state-isolation \
        python3 "$SRCROOT/modernization/tests/thread-state-isolation.py" "$ROOT" "$SRCROOT"

run_core_gate foam-self-tail-regression \
        python3 "$SRCROOT/modernization/tests/foam-self-tail-regression.py" "$ROOT" "$SRCROOT"

run_core_gate process-tree-timeout \
        python3 "$SRCROOT/modernization/tests/process-tree-timeout.py"

if [ -n "$primitive_pid" ]; then
        wait "$primitive_pid" || core_gate_status=1
else
        run_core_gate primitive-regressions \
                python3 "$SRCROOT/modernization/primitive-regressions.py" run "$ROOT" "$SRCROOT"
fi

if [ "$core_gate_status" -ne 0 ]; then
        echo "one or more core modernization release gates failed; continuing independent auxiliary gates" >&2
fi

# Auxiliary validations are independent release gates.  Run all of them even
# if one fails so a portability or harness problem cannot hide later evidence.
# ERR remains useful for recording the first failure in each phase, but errexit
# is disabled until the complete auxiliary set has been exercised.
aux_current=
{
aux_current_failed=0
aux_current_skipped=0
aux_gate_status=0
aux_started=$SECONDS
aux_finish_previous() {
        if [ -n "$aux_current" ]; then
                if [ "$aux_current_failed" -eq 0 ] && \
                   [ "$aux_current_skipped" -eq 0 ]; then
                        printf '0\n' > "$OUT/$aux_current.status"
                        echo "auxiliary modernization gate: $aux_current PASS"
                fi
                printf '%s\t%s\t%s\n' "$aux_current" "$((SECONDS-aux_started))" "$(cat "$OUT/$aux_current.status")" >> "$OUT/gate-timings.tsv"
                printf 'Test group %s: %ss, status=%s; diagnostics %s/%s.{out,err}\n' "$aux_current" "$((SECONDS-aux_started))" "$(cat "$OUT/$aux_current.status")" "$OUT" "$aux_current"
                print_group_counts "$OUT/$aux_current.out"
        fi
}
aux_begin() {
        aux_finish_previous
        aux_current=$1
        aux_started=$SECONDS
        aux_current_failed=0
        aux_current_skipped=0
        rm -f "$OUT/$aux_current.status"
        echo "auxiliary modernization gate: $aux_current"
}
aux_failed() {
        rc=$?
        if [ -n "$aux_current" ]; then
                if [ "$aux_current_failed" -eq 0 ]; then
                        printf '%s\n' "$rc" > "$OUT/$aux_current.status"
                        echo "auxiliary modernization gate: $aux_current FAIL (status $rc)" >&2
                        # Surface the saved diagnostic in the top-level test log.
                        for stream in err out; do
                                if [ -s "$OUT/$aux_current.$stream" ]; then
                                        echo "--- $aux_current.$stream (failure excerpts; complete evidence: $OUT/$aux_current.$stream) ---" >&2
                                        { grep -n -E -B2 -A3 'FAIL|ERROR|INCOMPLETE|DIFFERENT|Traceback|Exception|[Ee]xpected|[Aa]ctual|[Mm]ismatch|[Ff]ailed' "$OUT/$aux_current.$stream" || tail -24 "$OUT/$aux_current.$stream"; } >&2
                                fi
                        done
                fi
                aux_current_failed=1
                aux_gate_status=1
        else
                echo "auxiliary modernization gate failed before phase identification (status $rc)" >&2
                aux_gate_status=1
        fi
        return 0
}
aux_defer() {
        aux_finish_previous
        aux_current=
        printf 'DEFERRED\n' > "$OUT/$1.status"
        printf '%s\t0\tDEFERRED\n' "$1" >> "$OUT/gate-timings.tsv"
        echo "Test group $1: DEFERRED ($2)"
}
set +e
trap aux_failed ERR

if [ "$ALDOR_TEST_LEVEL" != routine ] || [ "${ALDOR_TEST_SHARED_HOST:-1}" = 1 ]; then
aux_begin portability
# Host portability invariants that do not require an Aldor program build.
"$SRCROOT/modernization/tests/portability-regression.sh" "$SRCROOT" \
        >"$OUT/portability.out" 2>"$OUT/portability.err"
[ ! -s "$OUT/portability.err" ]

aux_begin varargs-abi
# Raw C/C++ varargs contracts are ABI-sensitive.  Keep every extraction site
# inventoried and reject the historical pointer/integer mismatch patterns.
python3 "$SRCROOT/modernization/tests/varargs-abi-audit.py" \
        >"$OUT/varargs-abi.out" 2>"$OUT/varargs-abi.err"
[ ! -s "$OUT/varargs-abi.err" ]

aux_begin ccode-int-format-abi
# CCode integer literal formatting previously passed int through %ld varargs.
python3 "$SRCROOT/modernization/tests/ccode-int-format-abi.py" \
        >"$OUT/ccode-int-format-abi.out" 2>"$OUT/ccode-int-format-abi.err"
[ ! -s "$OUT/ccode-int-format-abi.err" ]

aux_begin message-varargs
# Message formats are selected indirectly by catalogue id, so compiler format
# attributes cannot validate them.  Resolve the catalogue and audit arity.
python3 "$SRCROOT/modernization/tests/message-varargs-audit.py" \
        >"$OUT/message-varargs.out" 2>"$OUT/message-varargs.err"
[ ! -s "$OUT/message-varargs.err" ]

aux_begin test-harness
# Build/test driver invariants: classification census, option propagation,
# concise DIFF handling, and continuation across failing library suites.
"$SRCROOT/modernization/tests/test-harness-regression.sh" \
        >"$OUT/test-harness.out" 2>"$OUT/test-harness.err"
[ ! -s "$OUT/test-harness.err" ]

aux_begin build-entry
# Top-level root selection and build-entry safety invariants. This synthetic
# gate switches/mock-selects toolchains; isolate its profile with the tools.
env \
        -u ALDORROOT -u ALDORTMP -u INCPATH -u LIBPATH \
        -u ALGEBRAROOT -u ALGEBRA \
        -u HOST_CC -u HOST_CXX -u HOST_AR -u HOST_RANLIB \
        -u ALDOR_TOOLCHAIN -u ALDOR_CC -u ALDOR_CXX \
        -u ALDOR_AR -u ALDOR_RANLIB -u ALDOR_LIBTOOL \
        -u ALDOR_CALLING_CONVENTION -u ALDOR_EXTRA_ALDOR_ARGS \
        -u CC -u CXX -u AR -u RANLIB \
        PATH="$VALIDATION_HOST_PATH" \
        "$SRCROOT/modernization/tests/build-entry-regression.sh" \
        >"$OUT/build-entry.out" 2>"$OUT/build-entry.err"
[ ! -s "$OUT/build-entry.err" ]

aux_begin foreign-c-empty
# `Foreign C ""' is invalid.  Headerless raw C is spelled `Foreign C'.
# This must be rejected by Aldor itself, before any subordinate C compile.
EMPTY_FOREIGN="$OUT/foreign-c-empty.as"
cat >"$EMPTY_FOREIGN" <<'EOF'
import { foreignEmptyProbe: () -> (); } from Foreign C "";
EOF
if "$ROOT/bin/aldor" -Fc "$EMPTY_FOREIGN" \
        >"$OUT/foreign-c-empty.out" 2>"$OUT/foreign-c-empty.err"; then
        echo 'Foreign C "" unexpectedly compiled successfully' >&2
        false
fi
# Aldor diagnostics are written on its ordinary diagnostic/output stream on
# some builds, not necessarily stderr.  Accept either stream, but require the
# specific front-end diagnostic and require that C generation never started.
cat "$OUT/foreign-c-empty.out" "$OUT/foreign-c-empty.err" \
        >"$OUT/foreign-c-empty.diag"
grep -q 'Empty header name' "$OUT/foreign-c-empty.diag"
[ ! -e "$OUT/foreign-c-empty.c" ]

aux_begin foreign-prototype
# RC4: generated declarations for headerless foreign functions must be real
# C prototypes.  This covers both historical plain `Foreign' and raw
# headerless `Foreign C'.  In particular, do not depend on the pre-C23
# interpretation of f() as an unspecified argument list.
FOREIGN_PROTO="$OUT/foreign-prototype.as"
cat >"$FOREIGN_PROTO" <<'EOF'
#pile
export
    Type: Type
    Tuple: Type -> Type
    ->: (Tuple Type, Tuple Type) -> Type
    W: Type
    P: Type

import
    rc4Two: (W, P) -> W
    rc4Zero: () -> W
from Foreign

import
    rc4CTwo: (W, P) -> W
    rc4CZero: () -> W
from Foreign C

w: W == rc4Zero()
p: P == rc4CZero() pretend P
rc4Two(w, p)
rc4CTwo(w, p)
EOF
mkdir -p "$OUT/foreign-prototype"
cd "$OUT/foreign-prototype"
"$ROOT/bin/aldor" -Fc "$FOREIGN_PROTO" \
        >"$OUT/foreign-prototype.out" 2>"$OUT/foreign-prototype.err"
[ ! -s "$OUT/foreign-prototype.err" ]
grep -Eq '^extern FiWord rc4Two\(FiWord [^,]+, FiWord [^)]+\);$' \
        foreign-prototype.c
grep -q '^extern FiWord rc4Zero(void);$' foreign-prototype.c
grep -Eq '^extern FiWord rc4CTwo\(FiWord [^,]+, FiWord [^)]+\);$' \
        foreign-prototype.c
grep -q '^extern FiWord rc4CZero(void);$' foreign-prototype.c
if grep -Eq '^extern .*rc4(C)?(Two|Zero)\(\);$' foreign-prototype.c; then
        echo 'generated foreign declaration still uses an empty parameter list' >&2
        false
fi
"${HOST_CC:-cc}" -I"$SRCROOT/aldor/src" -I"$ROOT/include" \
        -c foreign-prototype.c -o foreign-prototype.o \
        >"$OUT/foreign-prototype-cc.out" \
        2>"$OUT/foreign-prototype-cc.err"
[ ! -s "$OUT/foreign-prototype-cc.err" ]

aux_begin generated-c-smoke
# Dependency-free generated-C smoke test.
SMOKE_SRC="$SRCROOT/lib/axllib/test/none0.as"
SMOKE="$OUT/smoke"
rm -rf "$SMOKE"
mkdir -p "$SMOKE"
cd "$SMOKE"
"$ROOT/bin/aldor" -Fc "$SMOKE_SRC" >stdout 2>stderr
[ -s none0.c ]
[ ! -s stderr ]

aux_begin generated-c-hygiene
# Generated C must not contain an expression statement consisting only of an
# identifier.  Such a statement has no effect for Aldor-generated ordinary
# objects and triggers -Wunused-value on compilers which diagnose it.  Scan
# both a freshly optimized test and materialized/generated reference C.  The
# scanner recognizes wrapped goto/member expressions and cast operands as
# continuations rather than standalone statements.
HYGIENE="$OUT/generated-c-hygiene"
rm -rf "$HYGIENE"
mkdir -p "$HYGIENE"
cd "$HYGIENE"
LIBPATH="$ROOT/lib" "$ROOT/bin/aldor" \
        -Mno-ALDOR_W_CantUseArchive -O -laxllib -Fc \
        "$SRCROOT/lib/axllib/test/builtin0.as" \
        >"$OUT/generated-c-hygiene.out" \
        2>"$OUT/generated-c-hygiene.err"
[ ! -s "$OUT/generated-c-hygiene.err" ]
python3 - builtin0.c "$SRCROOT/lib/axllib/src" \
        "$SRCROOT/lib/axllib/testout" \
        "$SRCROOT/lib/axllib/testout32" <<'PYSCAN'
import pathlib, re, sys

identifier_stmt = re.compile(r'^\s*([A-Za-z_]\w*);\s*$')
continuation_end = re.compile(
    r'(?:->|\.|,|=|\+|-|\*|/|%|&|\||\^|!|~|\?|:|<|>|<=|>=|==|!=|&&|\|\||'
    r'\(|\[|\b(?:goto|return|sizeof))\s*$')
cast_end = re.compile(
    r'(?:^|[=,(\[+*/%&|^!~?:<>-]|\breturn)\s*'
    r'(?:\(\s*[A-Za-z_]\w*(?:\s+[A-Za-z_]\w*|\s*\*)*\s*\)\s*)+$')

def scan_text(text):
    lines = text.splitlines()
    bad = []
    for i, line in enumerate(lines):
        m = identifier_stmt.match(line)
        if not m:
            continue
        j = i - 1
        while j >= 0 and not lines[j].strip():
            j -= 1
        prev = lines[j].rstrip() if j >= 0 else ''
        if prev and (continuation_end.search(prev) or cast_end.search(prev)):
            continue
        bad.append((i + 1, m.group(1)))
    return bad

cases = [
    ('bare', 'value;\n', [(1, 'value')]),
    ('branch', 'if (ready)\n value;\n', [(2, 'value')]),
    ('grouped-branch', 'if ((ready))\n value;\n', [(2, 'value')]),
    ('after-call', 'work();\n value;\n', [(2, 'value')]),
    ('assignment-cast', 'a = (FiSInt)\n value;\n', []),
    ('return-cast', 'return (const char *)\n value;\n', []),
    ('multiple-casts', 'a = (FiWord) (FiSInt)\n value;\n', []),
    ('goto', 'goto\n L3;\n', []),
    ('member', 'ptr->\n field;\n', []),
]
failed = [name for name, text, expected in cases if scan_text(text) != expected]
print(f'Generated C hygiene self-tests: PASS={len(cases)-len(failed)} '
      f'FAIL={len(failed)} SKIP=0')
if failed:
    print('Failed scanner cases: ' + ', '.join(failed), file=sys.stderr)
    raise SystemExit(1)

bad = []
scanned = 0
for arg in sys.argv[1:]:
    root = pathlib.Path(arg)
    paths = [root] if root.is_file() else sorted(root.glob('*.c'))
    for path in paths:
        scanned += 1
        for lineno, ident in scan_text(path.read_text(errors='replace')):
            bad.append((path, lineno, ident))
print(f'Generated C hygiene: scanned={scanned} bad-statements={len(bad)}')
if bad:
    for path, lineno, ident in bad:
        print(f'{path}:{lineno}: useless generated identifier statement: {ident};',
              file=sys.stderr)
    raise SystemExit(1)
PYSCAN

aux_begin generated-c-c99
# The generated-program ABI is C99, not merely "some modern C".  Compile both
# a direct foam_c.h consumer and actual generated Aldor C in strict C99 mode.
cat >foam-c99-client.c <<'EOF'
#include "foam_c.h"
int main(void) { FiWord w = 0; return (int) w; }
EOF
"${HOST_CC:-cc}" -std=c99 -pedantic-errors \
        -D_POSIX_C_SOURCE=200809L -D_DEFAULT_SOURCE \
        -I"$SRCROOT/aldor/src" -I"$ROOT/include" \
        -c foam-c99-client.c -o foam-c99-client.o \
        >"$OUT/foam-c99-client.out" 2>"$OUT/foam-c99-client.err"
[ ! -s "$OUT/foam-c99-client.err" ]
"${HOST_CC:-cc}" -std=c99 -pedantic-errors \
        -D_POSIX_C_SOURCE=200809L -D_DEFAULT_SOURCE \
        -I"$SRCROOT/aldor/src" -I"$ROOT/include" \
        -c "$SMOKE/none0.c" -o none0-c99.o \
        >"$OUT/none0-c99.out" 2>"$OUT/none0-c99.err"
[ ! -s "$OUT/none0-c99.err" ]

else
    for gate in portability varargs-abi ccode-int-format-abi message-varargs test-harness build-entry foreign-c-empty foreign-prototype generated-c-smoke generated-c-hygiene generated-c-c99; do
        aux_defer "$gate" 'shared source/harness conformance in first world; native end-to-end controls remain here'
    done
fi

aux_begin compiler-self-tests
# Validate the actual compiler self-test phase rather than a smaller rerun.
# The primary phase has already populated these logs; any DIFFERENT/ERROR in
# the 29 shipped self-tests must make this auxiliary gate fail as well.
SELF_OK="${ALDOR_TEST_OUTPUT_ROOT:-$ROOT/testout}/aldor/tout-ok.log"
SELF_DIFF="${ALDOR_TEST_OUTPUT_ROOT:-$ROOT/testout}/aldor/tout-diff.log"
[ -f "$SELF_OK" ]
[ -f "$SELF_DIFF" ]
self_count=$(grep -Ec '^>> .*: \(script\) (OK|DIFFERENT|ERROR)$' \
        "$SELF_OK" || true)
diff_count=$(grep -Ec '^>> ' "$SELF_DIFF" || true)
[ "$self_count" -eq "$(python3 "$SRCROOT/modernization/test-census.py" count "$SRCROOT" compiler ok)" ]
[ "$diff_count" -eq "$(python3 "$SRCROOT/modernization/test-census.py" count "$SRCROOT" compiler diff)" ]
! grep -Eq '^>> .*(DIFFERENT|ERROR)$' "$SELF_OK"

aux_begin primary-test-census
# Compare every primary outcome with current source registrations. This catches
# missing, repeated, unknown, skipped and otherwise incomplete result rows.
python3 "$SRCROOT/modernization/test-census.py" check "$ROOT" "$SRCROOT" \
        >"$OUT/primary-test-census.out" 2>"$OUT/primary-test-census.err"
[ ! -s "$OUT/primary-test-census.err" ]

if [ "$ALDOR_TEST_LEVEL" != routine ] || [ "${ALDOR_TEST_SHARED_HOST:-1}" = 1 ]; then
aux_begin implementation-c99
# Every implementation still classified as GeneralC/PortC must genuinely
# remain valid C.  Compiler/unitool-only implementations are .cpp now.
(
        cd "$SRCROOT/aldor/src"
        source ./OkFiles.sh >/dev/null
        for f in $GeneralC $PortC; do
                "${HOST_CC:-cc}" -std=c99 -pedantic-errors \
                        -D_POSIX_C_SOURCE=200809L -D_DEFAULT_SOURCE \
                        -fsyntax-only -I"$SRCROOT/aldor/src" -I"$ROOT/include" \
                        "$SRCROOT/aldor/src/$f" \
                        >"$OUT/c99-$f.out" 2>"$OUT/c99-$f.err"
                [ ! -s "$OUT/c99-$f.err" ]
        done
)

aux_begin unitools
# Unitools are C++20 products in v0.08.
[ -x "$ROOT/bin/unicl" ]
[ -x "$ROOT/bin/platform" ]
"$ROOT/bin/platform" >"$OUT/platform.out" 2>"$OUT/platform.err"
[ ! -s "$OUT/platform.err" ]
printf 'int main(void) { return 0; }\n' >"$OUT/unicl-smoke.c"
(
        cd "$OUT"
        rm -f unicl-smoke.o
        "$ROOT/bin/unicl" -c unicl-smoke.c \
                >unicl-smoke.out 2>unicl-smoke.err
        [ -s unicl-smoke.o ]
        [ ! -s unicl-smoke.err ]

        # Native -W options must pass through unicl.  In particular, -Wno-*
        # must not match unicl's private -Wn no-execute option.
        rm -f unicl-smoke
        "$ROOT/bin/unicl" -Wno-unused-value unicl-smoke.o -o unicl-smoke \
                >unicl-link-smoke.out 2>unicl-link-smoke.err
        [ -x unicl-smoke ]
        ./unicl-smoke
        [ ! -s unicl-link-smoke.err ]

        # The build's explicit SDK reaches direct C compilers and testaldor's
        # unicl path alike.  No-execute checks exercise parsing on every host;
        # this deliberately nonexistent SDK is never passed to a compiler.
        for sdk_option in joined separate; do
                if [ "$sdk_option" = joined ]; then
                        set -- -isysroot/aldor-test-sdk
                else
                        set -- -isysroot /aldor-test-sdk
                fi
                "$ROOT/bin/unicl" -Wn -Wv "$@" -c unicl-smoke.c \
                        >"unicl-sdk-$sdk_option.out" 2>"unicl-sdk-$sdk_option.err"
                [ ! -s "unicl-sdk-$sdk_option.err" ]
                ! grep -q 'not supported' "unicl-sdk-$sdk_option.out"
                grep -q -- '-isysroot /aldor-test-sdk' "unicl-sdk-$sdk_option.out"
        done
        if "$ROOT/bin/unicl" -isysroot >unicl-sdk-missing.out 2>&1; then
                echo 'unicl accepted -isysroot without its path' >&2
                exit 1
        fi
        grep -q -- '-isysroot requires a path' unicl-sdk-missing.out
        printf 'unicl SDK forwarding: PASS=3 FAIL=0 SKIP=0\n'
)

if [ "$ALDOR_TEST_LEVEL" = routine ]; then
    aux_defer algebra-matrix 'full/stress detailed matrix; all 72 embedded Algebra executions remain routine in every world'
else
aux_begin algebra-matrix
# The runtime matrix is resumable.  Compilation outcomes must still match the
# historical baseline, and every current Algebra case must now compile, run,
# and match its single portable reference exactly (modulo CRLF canonicalization
# performed by testcmp).
"$SRCROOT/modernization/algebra-matrix.sh" v008 "$ROOT" "$SRCROOT" \
        "$OUT/algebra" 60
base="$SRCROOT/modernization/baselines/v0.04-algebra-std-gmp.tsv"
cur="$OUT/algebra/results.tsv"
python3 - "$base" "$cur" <<'PY'
import csv, sys
bfile, cfile = sys.argv[1:]
def read(path):
    with open(path, newline='') as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    return {(r['backend'], r['test']): r for r in rows}
b = read(bfile)
c = read(cfile)
if set(b) != set(c):
    print('Algebra test-set changed', sorted(set(b) ^ set(c)))
    raise SystemExit(1)
diffs = []
for key in sorted(b):
    if b[key]['compile_rc'] != c[key]['compile_rc']:
        diffs.append((key, b[key]['compile_rc'], c[key]['compile_rc']))
if diffs:
    for key, old, new in diffs:
        print('NEW ALGEBRA COMPILE DIFFERENCE', key, old, '->', new)
    raise SystemExit(1)
print('Algebra compile outcomes match v0.04 baseline exactly:', len(c), 'cases')

bad_runtime = []
for key in sorted(c):
    r = c[key]
    if r['compile_rc'] != '0' or r['run_rc'] != '0' or r['ref_match'] != 'YES':
        bad_runtime.append((key, r['compile_rc'], r['run_rc'], r['ref_match']))
if bad_runtime:
    for key, crc, rrc, ref in bad_runtime:
        print('ALGEBRA RUNTIME/REFERENCE FAILURE', key,
              'compile=' + crc, 'run=' + rrc, 'ref=' + ref)
    raise SystemExit(1)
print('Algebra runtime/reference outcomes all current-correct:', len(c), 'cases')
PY

fi

# Keep an identical gate call order on every host. Optional configuration
# changes the body of a gate, never whether the gate is invoked.
aux_begin generated-c-compare
if [ -n "${ALDOR_COMPARE_ROOT:-}" ]; then
        "$SRCROOT/modernization/generated-c-compare.sh" v007-v008 \
                "$ALDOR_COMPARE_ROOT" "$ROOT" "$SRCROOT" \
                "$OUT/generated-c-compare"
        python3 - "$OUT/generated-c-compare/results.tsv" <<'PY'
import csv, sys
with open(sys.argv[1], newline='') as f:
    rows = list(csv.DictReader(f, delimiter='\t'))
bad = [r for r in rows if r['identical'] != 'YES' or
       r['rc_a'] != '0' or r['rc_b'] != '0']
if bad or not rows:
    for r in bad:
        print('GENERATED-C DIFFERENCE', r['backend'], r['test'])
    raise SystemExit(1)
print('Generated-C compiler comparison identical:', len(rows), 'cases')
PY
else
        aux_current_skipped=1
        printf 'SKIP\n' > "$OUT/generated-c-compare.status"
        echo "auxiliary modernization gate: generated-c-compare SKIPPED (not configured)"
fi
else
    for gate in implementation-c99 unitools algebra-matrix generated-c-compare; do
        aux_defer "$gate" 'shared conformance or full/stress campaign; no execution pass claimed here'
    done
fi

aux_finish_previous
aux_current=
trap - ERR
set -e
} >> "$OUT/validation.log"
if [ "$aux_gate_status" -ne 0 ] || [ "$core_gate_status" -ne 0 ]; then
        failed_gates=
        for status_file in "$OUT"/*.status; do
                [ -f "$status_file" ] || continue
                case "$(cat "$status_file" 2>/dev/null)" in
                        0|SKIP|DEFERRED) continue ;;
                esac
                gate=${status_file##*/}
                gate=${gate%.status}
                failed_gates="$failed_gates $gate"
        done
        echo "one or more modernization release gates failed" >&2
        echo "failed release gates:${failed_gates:- unknown}" >&2
        exit 1
fi
echo "modernization release gate: PASS"
