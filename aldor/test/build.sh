#!/bin/bash

if [ -z "$ALDORTMP" ] ; then export ALDORTMP=/tmp ; fi

export TestOut="${ALDOR_TEST_OUTPUT_ROOT:-$ALDORROOT/testout}/aldor"

mkdir -p "$TestOut"

doCleanup() {
    # if [ -d "$TestTmp" ] ; then 
    #     rm -rf "$TestTmp"
    # fi
    :
}

doTest() { (
    export PATH="$ALDORROOT/toolbin:$ALDORROOT/bin:$PATH"
    export TestDir="`pwd`"

    local TMP_OK="$TestOut/tout-ok.log"
    local TMP_DIFF="$TestOut/tout-diff.log"
    local pipeline_status=() overall=0 code

    echo "" > "$TMP_OK"
    echo "" > "$TMP_DIFF"

    echo "============ OK Self-Tests  ============"
    2>&1 doTestAldor "${OK_FILES[@]}" | tee -a "$TMP_OK"
    pipeline_status=("${PIPESTATUS[@]}")
    for code in "${pipeline_status[@]}"; do
        if [ "$code" -ne 0 ]; then overall=1; fi
    done
    echo "============ DIFF Self-Tests  ============"
    2>&1 doTestAldor -nodiff "${DIFF_FILES[@]}" | tee -a "$TMP_DIFF"
    pipeline_status=("${PIPESTATUS[@]}")
    for code in "${pipeline_status[@]}"; do
        if [ "$code" -ne 0 ]; then overall=1; fi
    done

    echo "============ Logs ============"
    echo -n "ok   results:" ; analyzeLog "$TMP_OK"
    echo -n "diff results:" ; analyzeLog "$TMP_DIFF"

    local badOk badDiff recordedOk
    badOk=$(grep -Ec '^>> .*(DIFFERENT|ERROR)$' "$TMP_OK" || true)
    badDiff=$(grep -Ec '^>> ' "$TMP_DIFF" || true)
    recordedOk=$(grep -Ec '^>> .+: \(script\) (OK|DIFFERENT|ERROR)' "$TMP_OK" || true)
    # A matching total can still conceal one duplicate and one missing test.
    # Check each registered script identity as well as the aggregate count.
    local expected occurrences
    for expected in "${OK_FILES[@]}"; do
        occurrences=$(awk -v expected="$expected" '
            /^>> / && /: \(script\) OK$/ {
                name=$0
                sub(/^>> /, "", name)
                sub(/: \(script\) OK$/, "", name)
                sub(/^.*\//, "", name)
                if (name == expected) ++n
            }
            END { print n+0 }
        ' "$TMP_OK")
        if [ "$occurrences" -ne 1 ]; then overall=1; fi
    done
    doCleanup
    # Compiler-only documentary acceptance also runs in the normal build.sh /
    # rebuild.sh test sequence. The runner retains commands and actual counts;
    # missing optional TeX is an explicit SKIP, installed broken TeX is a FAIL.
    python3 "$TestDir/../../modernization/tests/documentation.py" \
        "$ALDORROOT" "$TestDir/../.." || overall=1
    # Conversion-tool regressions use synthetic legacy pages and a private Git
    # fixture; future library edits are not compared with the DOC3 baseline.
    python3 "$TestDir/../../modernization/tests/documentation-conversion.py" \
        --compiler "$ALDORROOT/bin/aldor" || overall=1
    # Documentary levels, interpretation and physical-block attachment use the
    # real minimal Lang AO; failures propagate without a full library world.
    python3 "$TestDir/../../modernization/tests/documentation-language.py" \
        "$ALDORROOT" "$TestDir/../.." || overall=1
    python3 "$TestDir/../../modernization/tests/documentation-format.py" \
        "$ALDORROOT" "$TestDir/../.." || overall=1
    python3 "$TestDir/../../modernization/tests/documentation-object.py" \
        "$ALDORROOT" "$TestDir/../.." || overall=1
    [ "$overall" -eq 0 ] && [ "$badOk" -eq 0 ] && [ "$badDiff" -eq 0 ] &&
        [ "$recordedOk" -eq "${#OK_FILES[@]}" ]
) }


# Lists of tests,

OK_FILES=(
    show-t.sh buffer-t.sh cport-t.sh dnf-t.sh priq-t.sh string-t.sh
    table-t.sh util-t.sh xfloat-t.sh fluid-t.sh
    bigint-t.sh bitv-t.sh btree-t.sh file-t.sh float-t.sh fname-t.sh
    format-t.sh link-t.sh list-t.sh opsys-t.sh stor1a-t.sh stor1b-t.sh
    stor1c-t.sh stor1d-t.sh store2-t.sh store3-t.sh symbol-t.sh
    ccode-t.sh msg-t.sh
)
DIFF_FILES=(
)

# This line must come last.
source "$ALDORROOT"/toolbin/build-fns.sh ; doMain "$@"
