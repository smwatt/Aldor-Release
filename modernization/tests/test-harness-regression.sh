#!/usr/bin/env bash
# Copyright (C) 2026 Stephen M. Watt.
# See legal/LICENSE in the Aldor distribution for licensing terms.
set -eo pipefail
unset ALDOR_TEST_OUTPUT_ROOT

script_ref=${BASH_SOURCE[0]}
here=$(cd -P -- "${script_ref%/*}" && pwd -P)
distro=$(cd -P -- "$here/../.." && pwd -P)
work=$(mktemp -d "${TMPDIR:-/tmp}/aldor-test-harness.XXXXXX")
export TMPDIR="$work"
finish_harness() {
    local status=$?
    if [ "$status" -eq 0 ] && [ "${ALDOR_KEEP_TEST_ARTIFACTS:-0}" != 1 ]; then
        rm -rf -- "$work" || exit 1
    else
        echo "Retained harness work: $work"
    fi
}
trap finish_harness EXIT

fail() { echo "FAIL: $*" >&2; exit 1; }

python3 "$distro/modernization/tests/compiler-selftest-invocation.py" "$distro"
python3 "$distro/modernization/tests/testaldor-output-freshness.py" "$distro"
python3 "$distro/modernization/tests/incremental-source-identity.py" "$distro"
python3 "$distro/modernization/tests/axllib-rebuild-isolation.py" "$distro"
python3 "$distro/modernization/tests/dirname-regression.py" "$distro"
python3 "$distro/modernization/tests/build-identity-regression.py" "$distro"
python3 "$distro/modernization/tests/split-script-invocation.py" "$distro"
python3 "$distro/modernization/tests/generated-output-control-selection.py" "$distro"
python3 "$distro/modernization/tests/generated-output-reporting.py" "$distro"
python3 "$distro/modernization/tests/gate-failure-reporting.py" "$distro"
python3 "$distro/modernization/tests/matrix-failure-reporting.py" "$distro"
python3 "$distro/modernization/tests/hosted-scalar-status-regression.py" "$distro"
python3 "$distro/modernization/tests/hosted-runtime-identity-regression.py" "$distro"
python3 "$distro/modernization/tests/foam-fluid-baseline-regression.py"

# Generate the synthetic driver's selection map from the same registration
# parser used by release-census validation.
python3 "$distro/modernization/test-census.py" selection-map \
  "$distro" "$work/map.tsv" >/dev/null
census=$(wc -l < "$work/map.tsv" | tr -d ' ')

# One source-derived census powers the report gate and reference integrity
# checks; 688 AxlLib file/category groups expand to directive-level test cases.
python3 "$distro/modernization/test-census.py" references "$distro"

# Every platform traverses the same ordered gate list. Only subordinate
# gate bodies may contain platform/configuration variants.
python3 - "$distro/modernization/validate.sh" <<'PYORDER'
import pathlib, re, sys
src = pathlib.Path(sys.argv[1]).read_text()
core = re.findall(r'^[ \t]*run_core_gate ([-\w]+)', src, re.M)
aux = re.findall(r'^aux_begin ([-\w]+)', src, re.M)
expected_core = [
    'where-scope', 'aldorhash32', 'bigint64-regression',
    'domain-specialization', 'semantic-domain-arguments', 'property-category-identity', 'defgcd-determinism', 'semantic-recovery',
    'calling-capability-acceptance', 'hosted-float-parser', 'generated-output-semantics',
    'foam-tail-regression', 'c-musttail-stage1', 'c-musttail-stage2b',
    'c-musttail-fluid-aware',
    'c-musttail-stage3a', 'c-musttail-stage3b',
    'c-musttail-result-arity', 'foam-interpreter-result-format',
    'calling-convention-abi-levels', 'calling-convention-data-layout',
    'calling-convention-canonical-environments', 'foam-fluid-cleanup-scopes', 'foam-protect-scopes',
    'c-musttail-array-representation',
    'c-musttail-zero-arg-tail', 'c-musttail-scalar-fixture-labels',
    'c-musttail-stage3c', 'c-musttail-spill-storage',
    'c-musttail-stage4b', 'c-musttail-stage4b1', 'c-musttail-stage4b2',
    'c-musttail-stage4b3', 'c-musttail-stage4c1', 'c-musttail-stage4c1b',
    'c-musttail-stage4c2', 'c-musttail-stage4c3',
    'c-musttail-scalar-calls', 'c-musttail-reference-gc',
    'thread-state-isolation',
    'foam-self-tail-regression', 'process-tree-timeout', 'primitive-regressions'
]
expected_aux = [
    'portability', 'varargs-abi', 'ccode-int-format-abi', 'message-varargs',
    'test-harness', 'build-entry', 'foreign-c-empty', 'foreign-prototype',
    'generated-c-smoke', 'generated-c-hygiene', 'generated-c-c99',
    'compiler-self-tests', 'primary-test-census', 'implementation-c99', 'unitools',
    'algebra-matrix', 'generated-c-compare'
]
if core != expected_core or aux != expected_aux:
    raise SystemExit(f'noncanonical gate order: core={core}, aux={aux}')
print('stable release-gate sequence verified')
PYORDER

mkdir -p "$work/root/toolbin" "$work/root/testout/lib/axllib"
cp "$distro/build-fns.sh" "$work/root/toolbin/build-fns.sh"
cat > "$work/root/toolbin/testaldor" <<'EOF2'
#!/usr/bin/env bash
set -e
kind=all
nodiff=no
files=()
while [ $# -gt 0 ]; do
  case "$1" in
    -only) kind=${2#test}; shift 2 ;;
    -nodiff) nodiff=yes; shift ;;
    -keep) shift ;;
    -outdir|-refdir) shift 2 ;;
    -debug) shift ;;
    -*) shift ;;
    *) files+=("$1"); shift ;;
  esac
done
printf '%s\n' "$kind $nodiff ${#files[@]}" >> "$SYN_CALLS"
for path in "${files[@]}"; do
  f=${path##*/}
  mode=$(awk -F '\t' -v k="$kind" -v f="$f" '$1==k && $2==f {print $3; exit}' "$SYN_MAP")
  case "$mode" in
    ok) status=OK ;;
    fix) status=DIFFERENT ;;
    diff)
      if [ ! -f "$SYN_MISSING_REF_SENTINEL" ]; then
        status='DIFFERENT < reference missing; new output follows >'
        : > "$SYN_MISSING_REF_SENTINEL"
      else
        status=DIFFERENT
      fi
      ;;
    err) status=ERROR ;;
    *) echo "unclassified synthetic request: $kind $f" >&2; exit 2 ;;
  esac
  echo ">> $f: (synthetic) $status"
done
exit "${SYN_EXIT_AFTER_PASS:-0}"
EOF2
chmod +x "$work/root/toolbin/testaldor"

export ALDORROOT="$work/root"
export ALDORTMP="$work/root/tmp"
export SYN_MAP="$work/map.tsv"
export SYN_CALLS="$work/calls.log"
export SYN_MISSING_REF_SENTINEL="$work/missing-ref-seen"
export PATH="$work/root/toolbin:$PATH"
mkdir -p "$ALDORTMP"

set +e
(
  cd "$distro/lib/axllib/test"
  bash build.sh test -nodiff
) >"$work/axllib.out" 2>"$work/axllib.err"
rc=$?
set -e
# All active historical classifications have been promoted to OK.  The
# synthetic run therefore has no expected-debt failures.
[ "$rc" -eq 0 ] || fail "all-OK synthetic AxlLib classification failed"
[ ! -s "$work/axllib.err" ] || { cat "$work/axllib.err" >&2; fail "AxlLib synthetic run wrote stderr"; }

# Every selected file/category group is invoked once; one real input can expand
# to multiple testaldor directive results. -nodiff reaches the stub after parsing.
invoked=$(awk '{n += $3} END {print n+0}' "$SYN_CALLS")
[ "$invoked" -eq "$census" ] || fail "AxlLib invoked $invoked groups, expected $census"
if grep -vE '^(script|phase|gen|comp|int|run|errs) yes [0-9]+$' "$SYN_CALLS" >/dev/null; then
  fail "-only/-nodiff propagation to testaldor is incorrect"
fi

grep -q "$census OK" "$work/axllib.out" || fail "expected $census OK groups not reported"
grep -q '  0 diff' "$work/axllib.out" || fail "unexpected synthetic differences reported"
grep -q '  0 err' "$work/axllib.out" || fail "unexpected synthetic errors reported"

results="$ALDORROOT/testout/lib/axllib/results.tsv"
[ -f "$results" ] || fail "AxlLib results.tsv was not written"
rows=$(awk 'END {print NR-1}' "$results")
[ "$rows" -eq "$census" ] || fail "synthetic results.tsv has $rows rows, expected $census"
if ! awk -F '\t' 'NR==1 {next} NF != 5 || $1 != "axllib" || $2 !~ /^(ok|fix|diff|err)$/ || $5 !~ /^(OK|DIFFERENT|ERROR)$/ {bad=1} END {exit bad}' "$results"; then
  fail "AxlLib results.tsv contains an unrecognized row"
fi

# A focused CompOk gate must not replace the complete primary suite census.
cp "$results" "$work/primary-results.tsv"
cp "$ALDORROOT/testout/lib/axllib/tout-ok.log" "$work/primary-ok.log"
(
  cd "$distro/lib/axllib/test"
  ALDOR_AXLLIB_TESTOUT="$work/isolated-axllib" bash build.sh test -only comp -mode ok
) >"$work/isolated-axllib.out" 2>"$work/isolated-axllib.err"
[ ! -s "$work/isolated-axllib.err" ] || fail "isolated CompOk wrote stderr"
cmp "$results" "$work/primary-results.tsv" || fail "focused suite replaced primary census"
cmp "$ALDORROOT/testout/lib/axllib/tout-ok.log" "$work/primary-ok.log" || fail "focused suite replaced primary log"
compok=$(awk -F '\t' '$1=="comp" && $3=="ok" {n++} END {print n+0}' "$SYN_MAP")
[ "$(awk 'END {print NR-1}' "$work/isolated-axllib/results.tsv")" -eq "$compok" ] || \
  fail "isolated CompOk census is incomplete"

# A child may fail after printing only matching outcomes. tee must not make
# that invocation successful, even though its result rows are all OK.
if (cd "$distro/lib/axllib/test"; SYN_EXIT_AFTER_PASS=7 \
    ALDOR_AXLLIB_TESTOUT="$work/nonzero-after-pass" bash build.sh test -only comp -mode ok) \
    > "$work/nonzero-after-pass.out" 2> "$work/nonzero-after-pass.err"; then
    fail "AxlLib pipeline lost a nonzero child exit after passing output"
fi
echo 'AxlLib nonzero-after-pass pipeline: PASS'
echo "Focused CompOk output isolation: 4 PASS / 0 FAIL"

# analyzeLog must count both compact DIFFERENT and verbose
# "DIFFERENT < Old, > new" forms.
cat > "$work/count.log" <<'EOF2'
>> a: (synthetic) OK
>> b: (synthetic) DIFFERENT
>> c: (synthetic) DIFFERENT < Old, > new
>> d: (synthetic) ERROR
EOF2
set +u
source "$distro/build-fns.sh"
summary=$(analyzeLog "$work/count.log")
set -u
case "$summary" in
  *'1 OK +   2 diff +   1 err =   4 total'*) ;;
  *) fail "annotated DIFFERENT was not counted: $summary" ;;
esac

# An OR-tested build helper must preserve an AO archive failure, retaining the
# freshly generated AO and stopping before any native archive publication.
# Bash disables errexit throughout this conditional call chain.
(
    LIBPATH="$work/compile-archive"
    mkdir -p "$LIBPATH"
    SrcSuffix=as
    ALDOR_OBJEXT=o
    ALDOR_LIBEXT=a
    CompileCmd=(syntheticCompile)
    syntheticCompile() { : > probe.ao; : > probe.o; }
    arDataCmd() { return 37; }
    arReplaceCmd() { : > "$LIBPATH/native-published"; }
    rmCmd() { rm "$@"; }
    archive_rc=0
    compileIntoLib probe synthetic -Fao -Fo \
        > "$work/compile-archive.out" 2> "$work/compile-archive.err" || archive_rc=$?
    [ "$archive_rc" -eq 37 ] || fail "AO archive failure returned $archive_rc, expected 37"
    [ -f "$LIBPATH/probe.ao" ] || fail "failed archive publication discarded its AO"
    [ ! -e "$LIBPATH/native-published" ] || fail "native publication continued after AO failure"
) || fail "AO archive failure propagation control failed"
echo 'AO archive failure propagation: PASS'

grep -q 'export ALDOR_TEST_BRIEF_DIFFS=0' "$distro/build.sh" || \
  fail "clean all does not preserve full inline diff evidence"
grep -q '\* )       diffArg="" ;;' "$distro/lib/axllib/test/build.sh" || \
  fail "AxlLib default does not preserve inline diffs for all classifications"

# The inner AxlLib parallel lane must replay every successful result as well.
set +e
(cd "$distro/lib/axllib/test"; ALDOR_TEST_LEVEL=routine \
 ALDOR_AXLLIB_TESTOUT="$work/axllib-parallel" bash build.sh test -nodiff) \
 > "$work/axllib-parallel.out" 2> "$work/axllib-parallel.err"
lanerc=$?
set -e
[ "$lanerc" -eq 0 ] || fail "parallel AxlLib synthetic execution failed"
[ "$(grep -c '^>> .*: (synthetic) OK$' "$work/axllib-parallel.out")" -eq "$census" ] || fail "AxlLib lane stdout was suppressed"
[ ! -s "$work/axllib-parallel.err" ] || fail "unexpected AxlLib lane stderr"
echo 'Parallel AxlLib complete traditional transcript: PASS'

# Explicit subjects use the all-subject log. Their real rows must survive in
# the structured census, including when a child reports OK before failing.
for child_status in 0 11; do
  set +e
  (cd "$distro/lib/axllib/test"; SYN_EXIT_AFTER_PASS="$child_status" \
    ALDOR_AXLLIB_TESTOUT="$work/explicit-$child_status" \
    bash build.sh test -only comp 1test.as) \
    > "$work/explicit-$child_status.out" 2> "$work/explicit-$child_status.err"
  explicit_rc=$?
  set -e
  if [ "$child_status" -eq 0 ]; then
    [ "$explicit_rc" -eq 0 ] || fail "explicit subject failed"
  else
    [ "$explicit_rc" -ne 0 ] || fail "explicit child failure was lost"
  fi
  awk -F '\t' 'NR==1 {next} {n++; if (NF!=5 || $2!="all" || $3!="1test.as" || $5!="OK") bad=1} END {exit bad || n!=1}' \
    "$work/explicit-$child_status/results.tsv" || fail "explicit subject census lost its actual row"
done
echo 'Explicit AxlLib census and failure propagation: 2 PASS'

# Verify the library aggregate continues after an AxlLib failure and forwards
# caller options to all three primary library suites. AldorStd assertions run
# separately in the aggregate, without testaldor-only comparison options.
fake="$work/lib"
mkdir -p "$fake/axllib" "$fake/aldor/test" "$fake/algebra/test" \
         "$fake/aldorstd" "$fake/aldormath"
cp "$distro/lib/build.sh" "$fake/build.sh"
for d in axllib aldor/test algebra/test; do
  cat > "$fake/$d/build.sh" <<'EOF2'
#!/usr/bin/env bash
printf '%s %s\n' "$PWD" "$*" >> "$SYN_LIB_CALLS"
case "$PWD" in */axllib) exit 7;; *) exit 0;; esac
EOF2
  chmod +x "$fake/$d/build.sh"
done
cat > "$fake/aldorstd/build.sh" <<'EOF2'
#!/usr/bin/env bash
printf 'standalone AldorStd %s\n' "$*"
exit 23
EOF2
export SYN_LIB_CALLS="$work/lib-calls.log"
cat > "$fake/aldormath/build.sh" <<'EOF2'
#!/usr/bin/env bash
printf 'standalone AldorMath %s\n' "$*"
base="${ALDOR_TEST_OUTPUT_ROOT:-$ALDORROOT/testout}/lib/aldormath"
mkdir -p "$base"
printf 'suite\tvariant\ttest\tstatus\treference\tactual\naldormath\tQ0\tinstalled-public\tOK\t-\t-\n' > "$base/results.tsv"
[ "${SYN_MATH_FAILURE:-0}" -eq 0 ] || exit "$SYN_MATH_FAILURE"
EOF2
set +e
(
  cd "$fake"
  ALDOR_TEST_LEVEL=full bash build.sh test -nodiff
) >"$work/lib.out" 2>"$work/lib.err"
librc=$?
set -e
[ "$librc" -eq 7 ] || fail "library aggregate did not preserve first failure ($librc)"
[ "$(wc -l < "$SYN_LIB_CALLS" | tr -d ' ')" -eq 3 ] || fail "later library suites were not attempted"
[ "$(grep -c 'test -nodiff' "$SYN_LIB_CALLS")" -eq 3 ] || fail "test options were not forwarded to all library suites"
grep -q '^standalone AldorStd test$' "$work/lib.out" || fail "default AldorStd test was omitted"
grep -q '^standalone AldorMath test$' "$work/lib.out" || fail "default AldorMath test was omitted"

# A missing component must fail at cd, rather than invoke this aggregate again
# from its parent directory. The former semicolon caused unbounded recursion.
mv "$fake/aldormath" "$fake/aldormath-saved"
set +e
(cd "$fake"; bash build.sh test aldormath) \
  > "$work/missing-math.out" 2> "$work/missing-math.err"
missingrc=$?
set -e
mv "$fake/aldormath-saved" "$fake/aldormath"
[ "$missingrc" -ne 0 ] || fail "missing Math directory did not fail"
[ "$(grep -c 'Entering' "$work/missing-math.out")" -le 1 ] || \
  fail "missing Math directory recursively entered the aggregate"
echo 'Missing library directory stops before body: PASS'

# Routine workers must actually overlap, continue after failure, forward the
# same options and reject unexpected stderr even when every row says OK.
for d in axllib aldor/test algebra/test; do
  cat > "$fake/$d/build.sh" <<'EOF2'
#!/usr/bin/env bash
printf '%s %s\n' "$PWD" "$*" >> "$SYN_LIB_CALLS"
printf 'TRADITIONAL %s successful fixture\n' "$PWD"
base="$ALDOR_TEST_OUTPUT_ROOT/lib"
case "$PWD" in
 */axllib) group=axllib; other=aldor ;;
 */aldor/test) group=aldor; other=axllib ;;
 */algebra/test) group=algebra; other= ;;
 *) exit 10 ;;
esac
mkdir -p "$base/$group"
if [ "$group" = axllib ]; then
 printf 'suite\tclass\ttest\tkind\tstatus\naxllib\tok\tprobe\texecution\tOK\n' > "$base/$group/results.tsv"
else
 printf 'suite\tvariant\ttest\tstatus\treference\tactual\n%s\tregular\tprobe\tOK\t-\t-\n' "$group" > "$base/$group/results.tsv"
fi
touch "$base/$group.started"
if [ -n "$other" ] && [ "${ALDOR_TEST_LEVEL:-}" = routine ]; then
 for attempt in {1..100}; do [ ! -f "$base/$other.started" ] || break; sleep 0.01; done
 [ -f "$base/$other.started" ] || exit 9
fi
if [ "$group" = axllib ]; then
 case "$SYN_PARALLEL_FAILURE" in 7) exit 7;; diagnostic) echo 'unexpected synthetic diagnostic' >&2;; esac
fi
EOF2
done
cat > "$fake/aldorstd/build.sh" <<'EOF2'
#!/usr/bin/env bash
printf 'standalone AldorStd %s\n' "$*"
[ "${2:-}" != installed ] || exit 23
base="${ALDOR_TEST_OUTPUT_ROOT:-$ALDORROOT/testout}/lib/aldorstd"
mkdir -p "$base"
printf 'suite\tvariant\ttest\tstatus\treference\tactual\naldorstd\tQ0\tinstalled-public\tOK\t-\t-\n' > "$base/results.tsv"
[ "${SYN_STD_FAILURE:-0}" -eq 0 ] || exit "$SYN_STD_FAILURE"
EOF2
for failure in 0 7 diagnostic; do
 set +e
 (cd "$fake"; ALDOR_TEST_LEVEL=routine SYN_PARALLEL_FAILURE="$failure" \
   ALDOR_TEST_OUTPUT_ROOT="$work/parallel-$failure/testout" bash build.sh test -nodiff) \
     > "$work/parallel-$failure.out" 2> "$work/parallel-$failure.err"
 rc=$?
 set -e
 case "$failure" in 0) expected=0;;7) expected=7;;*) expected=1;;esac
 [ "$rc" -eq "$expected" ] || fail "parallel library status $failure was $rc, expected $expected"
 [ "$(grep -c '^TRADITIONAL .*successful fixture$' "$work/parallel-$failure.out")" -eq 3 ] || fail "traditional worker stdout lost"
 if [ "$failure" = diagnostic ]; then
  grep -q 'unexpected synthetic diagnostic' "$work/parallel-$failure.err" || fail "worker stderr lost"
 fi
done
echo 'Parallel library overlap/failure/diagnostics: 3 PASS'
# Later assertion-suite failures must not replace the primary failure code.
set +e
(cd "$fake"; ALDOR_TEST_LEVEL=routine SYN_PARALLEL_FAILURE=7 SYN_STD_FAILURE=23 \
 ALDOR_TEST_OUTPUT_ROOT="$work/parallel-multiple/testout" bash build.sh test -nodiff) \
 > "$work/parallel-multiple.out" 2> "$work/parallel-multiple.err"
multiplerc=$?
set -e
[ "$multiplerc" -eq 7 ] || fail "later AldorStd failure replaced the first failure ($multiplerc)"
grep -q '^standalone AldorStd test$' "$work/parallel-multiple.out" || fail "later AldorStd failure was not exercised"
echo 'Parallel library multiple-failure priority: PASS'
# All depths include the installed assertions; explicit selection is retained.
set +e
(cd "$fake"; ALDOR_TEST_LEVEL=stress ALDOR_TEST_OUTPUT_ROOT="$work/stress/testout" bash build.sh test -nodiff) > "$work/stress.out" 2> "$work/stress.err"
stressrc=$?
(cd "$fake"; bash build.sh test aldorstd installed) > "$work/standalone.out" 2> "$work/standalone.err"
standalonerc=$?
set -e
[ "$stressrc" -eq 0 ] || { cat "$work/stress.out" "$work/stress.err" >&2; fail "stress compiler validation status $stressrc"; }
[ "$standalonerc" -eq 23 ] || fail "standalone AldorStd entry/status was lost"
grep -q 'standalone AldorStd test installed' "$work/standalone.out" || fail "standalone options were lost"
echo 'Default AldorStd routing/depths and explicit selection: 2 PASS'


smoke_root="$work/smoke-installation"
mkdir -p "$smoke_root/bin"
cat > "$smoke_root/bin/aldor" <<'EOF2'
#!/bin/sh
printf '42\n'
if [ "$SYN_SMOKE_WARNING" = 1 ]; then echo 'unexpected synthetic compiler warning' >&2; fi
EOF2
chmod +x "$smoke_root/bin/aldor"
for warning in 0 1; do
 set +e
 SYN_SMOKE_WARNING="$warning" bash "$distro/modernization/runtime-smoke.sh" \
     "$smoke_root" "$work/smoke-output-$warning" > "$work/smoke-$warning.out" 2> "$work/smoke-$warning.err"
 rc=$?
 set -e
 [ "$rc" -eq "$warning" ] || fail "runtime smoke accepted unexpected stderr or rejected quiet execution"
done
echo 'Runtime smoke quiet/diagnostic controls: 2 PASS'

# The final report must count actual test outcomes rather than confusing
# compiler build diagnostics with test ERRORs.  Exercise this on a tiny
# synthetic result set, including the verbose missing-reference DIFFERENT form.
reportroot="$work/report-root"
mkdir -p "$reportroot/testout/aldor" "$reportroot/testout/lib/axllib" \
         "$reportroot/testout/lib/aldor" "$reportroot/testout/lib/algebra"
cat > "$reportroot/testout/aldor/tout-ok.log" <<'EOF2'
>> s-ok: (script) OK
>> s-diff: (script) DIFFERENT < reference missing; new output follows >
>> s-err: (script) ERROR
EOF2
: > "$reportroot/testout/aldor/tout-diff.log"
cat > "$reportroot/testout/lib/axllib/results.tsv" <<'EOF2'
suite	class	test	kind	status
axllib	ok	a	generation .c	OK
axllib	ok	b	generation .c	DIFFERENT
axllib	ok	c	execution	ERROR
EOF2
cat > "$reportroot/testout/lib/aldor/results.tsv" <<'EOF2'
suite	variant	test	status	reference	actual
libaldor	regular	a	OK	-	-
EOF2
cat > "$reportroot/testout/lib/algebra/results.tsv" <<'EOF2'
suite	variant	test	status	reference	actual
algebra	std	a	DIFFERENT	-	-
EOF2
cat > "$reportroot/test-classification.tsv" <<'EOF2'
suite	class	test	kind	status	classification
algebra	blocked	all	runtime	NOT-RUN	BLOCKED
EOF2
: > "$reportroot/build.log"
mkdir -p "$reportroot/modernization-validation"
for gate in hosted-float-parser generated-output-semantics calling-capability-acceptance c-musttail-fluid-aware c-musttail-spill-storage thread-state-isolation; do
    printf '7\n' > "$reportroot/modernization-validation/$gate.status"
    printf 'expected42; actual17 (synthetic diagnostic)\n' > "$reportroot/modernization-validation/$gate.err"
done
if bash "$distro/modernization/make-test-report.sh" "$reportroot" "$distro" \
  > "$work/report.out"; then
  fail "partial failing census produced a successful report status"
fi
grep -q 'expected42; actual17 (synthetic diagnostic)' "$work/report.out" || fail "inline failure diagnostic lost"
grep -q '^Primary test exceptions:$' "$work/report.out" || fail "primary exception enumeration lost"
grep -q 'DIFFERENT  axllib/ok/b  generation .c' "$work/report.out" || fail "primary exception identity lost"
grep -q '^Modernization exceptions:$' "$work/report.out" || fail "modernization exception enumeration lost"
grep -q '^Recorded-result completeness: FAIL$' "$work/report.out" || \
  fail "final report did not expose an incomplete registered census"
for gate in hosted-float-parser generated-output-semantics calling-capability-acceptance c-musttail-fluid-aware c-musttail-spill-storage thread-state-isolation; do
    grep -E "^$gate[[:space:]]+FAIL \(status 7\)" "$work/report.out" >/dev/null ||
        fail "final report omitted failed gate: $gate"
done
grep -A8 '^FINAL PRIMARY TEST RESULT TOTALS' "$work/report.out" > "$work/report.final"
grep -q '^OK:        3$' "$work/report.final" || fail "final report OK total is wrong"
grep -q '^DIFFERENT: 3$' "$work/report.final" || fail "final report DIFFERENT total is wrong"
grep -q '^ERROR:     2$' "$work/report.final" || fail "final report ERROR total is wrong"
grep -q '^UNPARSED:  0$' "$work/report.final" || fail "final report has unparsed rows"
grep -q '^RECORDED:  8$' "$work/report.final" || fail "final report recorded total is wrong"
grep -q '^UNTESTED GROUPS: 1$' "$work/report.final" || fail "final report untested count is wrong"

# Diagnostic cleanliness is a named validation gate.  A warning in build.log
# must leave a status artifact and an explicit failure line even though the
# later compiler-dependent gates cannot run in this synthetic root.
diagroot="$work/diag-root"
mkdir -p "$diagroot/bin"
printf '#!/bin/sh\nexit 0\n' > "$diagroot/bin/aldor"
chmod +x "$diagroot/bin/aldor"
printf 'synthetic.c:1: warning: deliberate regression probe\n' > "$diagroot/build.log"
set +e
bash "$distro/modernization/validate.sh" "$diagroot" "$distro" \
  > "$work/diag-validate.out" 2>&1
diagrc=$?
set -e
[ "$diagrc" -ne 0 ] || fail "warning-bearing build.log passed validation"
[ "$(cat "$diagroot/modernization-validation/build-diagnostics.status")" = 1 ] || \
  fail "build-diagnostics failure status was not recorded"
grep -q 'modernization release gate: build-diagnostics FAIL' \
  "$work/diag-validate.out" || fail "build-diagnostics failure was anonymous"

# Exercise the real orchestration around stub commands: an installed external
# backend failure must not suppress independent C99/portability validations.
python3 - "$distro/modernization/validate.sh" "$work" <<'PYCONTINUE'
import os, pathlib, subprocess, sys
source = pathlib.Path(sys.argv[1]).read_text()
work = pathlib.Path(sys.argv[2])
prefix = source[:source.index('run_core_gate where-scope')]
start = source.index('if [ "$core_gate_status" -ne 0 ]; then')
decision = source[start:source.index('# Auxiliary validations', start)]
setup = source[source.index('aux_current='):source.index('if [ \"$ALDOR_TEST_LEVEL\" != routine ] || [ \"${ALDOR_TEST_SHARED_HOST:-1}\" = 1 ]; then\naux_begin portability')]
ending = source[source.index('aux_finish_previous\naux_current=\ntrap - ERR'):]
probe = work/'continue-validation.sh'
probe.write_text(prefix + "run_core_gate synthetic-core bash -c 'exit \"$1\"' _ \"$4\"\n"
                 + decision + setup + "aux_begin synthetic-aux\nbash -c 'exit \"$1\"' _ \"$5\"\n"
                 + ending)
for core, aux in ((0,0), (1,0), (0,1)):
    root = work/f'continue-{core}-{aux}'
    (root/'bin').mkdir(parents=True)
    (root/'bin/aldor').write_text('#!/bin/sh\nexit 0\n')
    (root/'bin/aldor').chmod(0o755)
    proc = subprocess.run(['bash',str(probe),str(root),str(work),str(root/'modernization-validation'),str(core),str(aux)],
                          env=dict(os.environ,ALDOR_TEST_LEVEL='full'),capture_output=True,text=True)
    (root/'stdout').write_text(proc.stdout)
    (root/'stderr').write_text(proc.stderr)
    assert proc.returncode == int(bool(core or aux)), proc.stderr
    out = root/'modernization-validation'
    assert (out/'synthetic-core.status').read_text().strip() == str(core)
    assert (out/'synthetic-aux.status').read_text().strip() == str(aux)
print('independent auxiliary continuation: 3 PASS')
PYCONTINUE

python3 "$distro/modernization/tests/algebra-cache-regression.py" "$distro"
python3 "$distro/modernization/test-census.py" self-test "$distro"
python3 "$distro/modernization/tests/process-tree-timeout.py"
python3 "$distro/modernization/tests/testaldor-log-boundaries.py" "$distro"
python3 "$distro/modernization/tests/generated-c-compare-regression.py" "$distro"

echo "PASS: test harness regression checks"
