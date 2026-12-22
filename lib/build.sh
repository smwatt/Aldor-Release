#!/bin/bash

doBuild() {
    if [ "${1:-}" = aldormath ]; then
        shift
        (cd aldormath && bash build.sh build "$@")
        return $?
    fi
    if [ "${1:-}" = aldorstd ]; then
        shift
        (cd aldorstd; bash build.sh build "$@")
        return $?
    fi
    echo "= = = = = = = = = = = = Building the Base Aldor Library"
    ( cd aldor ;        bash build.sh build ) || return $?
    
    echo "= = = = = = = = = = = = Building the AxlLib Library"
    ( cd axllib ;       bash build.sh build ) || return $?

    echo "= = = = = = = = = = = = Building the AldorStd Library"
    ( cd aldorstd ;     bash build.sh build ) || return $?

    echo "= = = = = = = = = = = = Building the AldorMath Library"
    ( cd aldormath &&   bash build.sh build ) || return $?

    echo "= = = = = = = = = = = = Building the Ax0 Axiom Library"
    ( cd ax0 ;          bash build.sh build ) || return $?

    echo "= = = = = = = = = = = = Building the AxlDem Library"
    ( cd axldem ;       bash build.sh build ) || return $?
    
    echo "= = = = = = = = = = = = Building the Debug Library"
    ( cd debuglib ;     bash build.sh build ) || return $?

    echo "= = = = = = = = = = = = Building the Algebra Library"
    ( cd algebra ;      bash build.sh build ) || return $?
}

doTest() {
    local overall=0 status started
    local test_output="${ALDOR_TEST_OUTPUT_ROOT:-$ALDORROOT/testout}"

    if [ "${1:-}" = aldormath ]; then
        shift
        (cd aldormath && bash build.sh test "$@")
        return $?
    fi

    if [ "${1:-}" = aldorstd ]; then
        shift
        (cd aldorstd; bash build.sh test "$@")
        return $?
    fi

    if [ "${ALDOR_TEST_LEVEL:-full}" = routine ] && [ "${ALDOR_RUNTIME_BLOCKED:-0}" != 1 ]; then
        # Two independent output trees and private compiler temporaries. The
        # two mathematical libraries share their worker so there are at most
        # two active groups; no timing benchmarks run in either worker.
        local logs="${ALDOR_TEST_OUTPUT_ROOT:-$ALDORROOT/testout}/lib/primary-logs"
        mkdir -p "$logs"
        test_group() {
            local group=$1 directory=$2 begin=$SECONDS rc work= report
            shift 2
            case "$group" in
                aldorstd|aldormath)
                    # Isolate installed-library products from earlier attempts.
                    work=$(mktemp -d "$logs/$group.XXXXXXXX") || return 1
                    ;;
            esac
            mkdir -p "$logs/tmp-$group" || return $?
            (
                cd "$directory" || exit 1
                if [ -n "$work" ]; then
                    export ALDOR_TEST_OUTPUT_ROOT="$work"
                fi
                ALDORTMP="$logs/tmp-$group" bash build.sh test "$@"
            ) > "$logs/$group.out" 2> "$logs/$group.err"
            rc=$?
            [ ! -s "$logs/$group.err" ] || rc=1
            if [ -n "$work" ]; then
                mkdir -p "$test_output/lib/$group" || return 1
                for report in results.tsv results.json commands.json; do
                    if [ -f "$work/lib/$group/$report" ]; then
                        cp "$work/lib/$group/$report" "$test_output/lib/$group/" || rc=1
                    else
                        rm -f "$test_output/lib/$group/$report" || rc=1
                        if [ "$report" = results.tsv ]; then rc=1; fi
                    fi
                done
                if [ "$rc" -eq 0 ] && [ "${ALDOR_KEEP_TEST_ARTIFACTS:-0}" != 1 ]; then
                    rm -rf -- "$work" || rc=1
                else
                    printf 'Retained %s work: %s\n' "$group" "$work" >> "$logs/$group.out"
                fi
            fi
            printf '%s\t%s\t%s\n' "$group" "$((SECONDS-begin))" "$rc" >> "$logs/timings.tsv"
            return "$rc"
        }
        printf 'group\tseconds\texit\n' > "$logs/timings.tsv"
        echo "= = = = = = = = = = = = Aldor Compiler Tests Using Axllib"
        echo "= = = = = = = = = = = = Testing Aldor Salli and Sumit Algebra Libraries"
        echo "Primary library tests are running in parallel; complete worker transcripts follow."
        (test_group axllib axllib "$@") & local axllib_pid=$!
        (test_group libaldor aldor/test "$@"; a=$?; test_group algebra algebra/test "$@"; b=$?; [ "$a" -eq 0 ] || exit "$a"; exit "$b") & local library_pid=$!
        # Replay complete worker streams from the parent: no competing cats.
        # The mathematical-library worker normally finishes first, providing
        # useful output while the longer AxlLib worker continues independently.
        local library_status=0
        wait "$library_pid" || library_status=$?
        for group in libaldor algebra; do
            cat "$logs/$group.out" || overall=1
            cat "$logs/$group.err" >&2 || overall=1
        done
        wait "$axllib_pid" || overall=$?
        [ "$overall" -ne 0 ] || overall=$library_status
        cat "$logs/axllib.out" || overall=1
        cat "$logs/axllib.err" >&2 || overall=1
        test_group aldorstd aldorstd || { status=$?; [ "$overall" -ne 0 ] || overall=$status; }
        cat "$logs/aldorstd.out" || overall=1
        cat "$logs/aldorstd.err" >&2 || overall=1
        test_group aldormath aldormath || { status=$?; [ "$overall" -ne 0 ] || overall=$status; }
        cat "$logs/aldormath.out" || overall=1
        cat "$logs/aldormath.err" >&2 || overall=1
        cat "$logs/timings.tsv"
        for group in axllib libaldor algebra aldorstd aldormath; do
            local table="${ALDOR_TEST_OUTPUT_ROOT:-$ALDORROOT/testout}/lib/$group/results.tsv" column=4
            [ "$group" != libaldor ] || table="${ALDOR_TEST_OUTPUT_ROOT:-$ALDORROOT/testout}/lib/aldor/results.tsv"
            [ "$group" != axllib ] || column=5
            if [ -f "$table" ]; then
                awk -F '\t' -v group="$group" -v column="$column" 'NR>1 {if ($column=="OK") p++; else f++} END {printf "Primary %s: PASS=%d FAIL=%d RECORDED=%d\n",group,p,f,p+f}' "$table"
            else
                echo "Primary $group: INCOMPLETE (missing results)"
                overall=1
            fi
            printf 'Primary %s: diagnostics %s/%s.{out,err}\n' "$group" "$logs" "$group"
        done
        return "$overall"
    fi

    echo "= = = = = = = = = = = = Aldor Compiler Tests Using Axllib"
    started=$SECONDS
    ( cd axllib ;       bash build.sh test "$@" )
    status=$?
    printf 'Primary AxlLib: %ss exit=%s; evidence: %s/testout/lib/axllib\n' "$((SECONDS-started))" "$status" "$ALDORROOT"
    printf 'axllib\t%s\t%s\n' "$((SECONDS-started))" "$status" >> "$ALDORROOT/test-group-timings.tsv"
    if [ $status -ne 0 ]; then
        overall=$status
        echo "AxlLib test suite reported failures; continuing."
    fi

    if [ "${ALDOR_RUNTIME_BLOCKED:-0}" = 1 ]; then
        echo "= = = = = = = = = = = = Testing Aldor Salli Library"
        echo "BLOCKED: generated-runtime smoke failed"
        mkdir -p "$test_output/lib/aldor"
        : > "$test_output/lib/aldor/BLOCKED"

        echo "= = = = = = = = = = = = Testing Sumit Algebra Library"
        echo "BLOCKED: generated-runtime smoke failed"
        mkdir -p "$test_output/lib/algebra"
        : > "$test_output/lib/algebra/BLOCKED"

        echo "= = = = = = = = = = = = Testing AldorStd Library"
        echo "BLOCKED: generated-runtime smoke failed"
        mkdir -p "$test_output/lib/aldorstd"
        : > "$test_output/lib/aldorstd/BLOCKED"
        mkdir -p "$test_output/lib/aldormath"
        : > "$test_output/lib/aldormath/BLOCKED"
    else
        echo "= = = = = = = = = = = = Testing Aldor Salli Library"
        started=$SECONDS
        ( cd aldor/test ;   bash build.sh test "$@" )
        status=$?
        printf 'Primary libaldor: %ss exit=%s; evidence: %s/testout/lib/aldor\n' "$((SECONDS-started))" "$status" "$ALDORROOT"
        printf 'libaldor\t%s\t%s\n' "$((SECONDS-started))" "$status" >> "$ALDORROOT/test-group-timings.tsv"
        if [ $status -ne 0 ]; then
            [ $overall -ne 0 ] || overall=$status
            echo "Aldor library test suite reported failures; continuing."
        fi

        echo "= = = = = = = = = = = = Testing Sumit Algebra Library"
        started=$SECONDS
        ( cd algebra/test ; bash build.sh test "$@" )
        status=$?
        printf 'Primary Algebra: %ss exit=%s; evidence: %s/testout/lib/algebra\n' "$((SECONDS-started))" "$status" "$ALDORROOT"
        printf 'algebra\t%s\t%s\n' "$((SECONDS-started))" "$status" >> "$ALDORROOT/test-group-timings.tsv"
        if [ $status -ne 0 ]; then
            [ $overall -ne 0 ] || overall=$status
            echo "Algebra test suite reported failures; continuing."
        fi

        echo "= = = = = = = = = = = = Testing AldorStd Library"
        started=$SECONDS
        # AldorStd performs exact assertions, not testaldor reference diffs.
        # Keep testaldor-only options (such as -nodiff) on the primary suites.
        ( cd aldorstd ; bash build.sh test )
        status=$?
        printf 'AldorStd: %ss exit=%s; evidence: %s/lib/aldorstd\n' "$((SECONDS-started))" "$status" "$test_output"
        printf 'aldorstd\t%s\t%s\n' "$((SECONDS-started))" "$status" >> "$ALDORROOT/test-group-timings.tsv"
        if [ $status -ne 0 ]; then
            [ $overall -ne 0 ] || overall=$status
            echo "AldorStd test suite reported failures; continuing."
        fi

        echo "= = = = = = = = = = = = Testing AldorMath Library"
        started=$SECONDS
        ( cd aldormath && bash build.sh test )
        status=$?
        printf 'AldorMath: %ss exit=%s; evidence: %s/lib/aldormath\n' "$((SECONDS-started))" "$status" "$test_output"
        printf 'aldormath\t%s\t%s\n' "$((SECONDS-started))" "$status" >> "$ALDORROOT/test-group-timings.tsv"
        if [ $status -ne 0 ]; then
            [ $overall -ne 0 ] || overall=$status
            echo "AldorMath test suite reported failures; continuing."
        fi
    fi


    return $overall
}

source "$ALDORROOT"/toolbin/build-fns.sh ; doMain "$@"
