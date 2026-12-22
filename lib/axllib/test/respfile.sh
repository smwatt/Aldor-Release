#!/bin/sh
#
# This script tests using response files.

set -e
# This fixture controls the response options under test. Native tool/SDK
# selection remains inherited independently through the production driver.
ALDORARGS=
export ALDORARGS

if [ "$TMPDIR" = "" ] ; then
        TMPDIR=/tmp
fi

if [ -x /usr/5bin/echo ] ; then
        echocont=/usr/5bin/echo
else
        echocont=echo
fi

cp triv1.as "$TMPDIR"
cd "$TMPDIR"

# Create awk script to clean up -v output to just option list


cat > verbclean.awk <<EOF
/^Exec: aldor/    {
    td = "$TMPDIR"
    pos = index(\$0, td)
    if (pos > 0)
        printf "%s\$TMPDIR%s\n", substr(\$0,1,pos-1), substr(\$0,pos+length(td))
    else
        print
    next
    }

            {next}
EOF

# Retain the exact producer command, both streams and exit before selecting
# the option-trace lines. A successful awk must not hide a failed compiler.
trace_number=0
trace_aldor() {
    trace_number=$((trace_number + 1))
    receipt="$TMPDIR/response-trace-$trace_number"
    printf '%s\n' aldor "$@" > "$receipt.argv"
    # Keep prior generation evidence outside this invocation's output set.
    # A second source compilation must not consume or diagnose an earlier AO.
    for generated in *.ao; do
        [ -f "$generated" ] || continue
        mkdir -p "$receipt.previous"
        mv "$generated" "$receipt.previous/"
    done
    if aldor "$@" > "$receipt.out" 2> "$receipt.err"; then
        result=0
    else
        result=$?
    fi
    printf '%s\n' "$result" > "$receipt.exit"
    if [ "$result" -ne 0 ]; then
        cat "$receipt.out"
        cat "$receipt.err" >&2
        exit "$result"
    fi
    if [ -s "$receipt.err" ] || grep -Ei 'warning:|error:|\(Warning\)|\(Fatal Error\)' "$receipt.out" > "$receipt.diagnostics"; then
        cat "$receipt.out"
        cat "$receipt.err" >&2
        echo 'Unexpected diagnostic in positive response-file invocation' >&2
        exit 1
    fi
    awk -f verbclean.awk "$receipt.out"
}

expect_aldor_failure() {
    trace_number=$((trace_number + 1))
    receipt="$TMPDIR/response-negative-$trace_number"
    printf '%s\n' aldor "$@" > "$receipt.argv"
    if aldor "$@" > "$receipt.out" 2>&1; then
        result=0
    else
        result=$?
    fi
    printf '%s\n' "$result" > "$receipt.exit"
    cat "$receipt.out"
    if [ "$result" -eq 0 ]; then
        echo 'Expected response-option failure returned success' >&2
        exit 1
    fi
    [ "$result" -eq 1 ] || exit "$result"
}

echo '== Missing response files'
expect_aldor_failure -a
expect_aldor_failure -va

echo '== Empty response files'
cat > empty.as <<EOF
EOF
aldor -laxllib -a empty.as
aldor -laxllib -Oa empty.as
trace_aldor -laxllib -K9 -vOa empty.as empty.as
rm -f empty.as *.ao

echo '== Non-empty response files'
cat > nonempty.arf <<EOF
-v triv1.as
EOF
trace_aldor -laxllib -a nonempty.arf
# libm is a C provider, not an Aldor AO archive.
trace_aldor -Clib=m -laxllib -Grun -a nonempty.arf
# gc is dropping into an infinite loop with trailing shell args
#aldor -anonempty.arf -O | awk -f verbclean.awk
rm -f nonempty.arf *.ao

echo '== Multiple response files'
cat > respA.arf <<EOF
-v
-Clib=m
-G run
EOF
cat > respB.arf <<EOF
-D HiSteve
-U HowdySam
triv1.as
EOF
trace_aldor -laxllib -a respA.arf -arespB.arf
rm -f respA.arf respB.arf

echo '== Nested response files'
cat > respA.arf <<EOF
-v
-Clib=m
-Grun
-a respB.arf
EOF
cat > respB.arf <<EOF
-D HiSteve
-U HowdySam
triv1.as
EOF
trace_aldor -laxllib -a respA.arf
rm -f respA.arf respB.arf *.ao

echo '== "a" inside a bad argument does not imply a response file'
expect_aldor_failure -laxllib -Targets foo.as

echo '== ALDORARGS environment variable'
echo >zippo.as

ALDORARGS='-v -Fc -laxllib'
export ALDORARGS

trace_aldor zippo.as
ls zippo.*
rm -f zippo.c

cat > zippo.arf <<EOF
-Fc
EOF

ALDORARGS='-laxllib -vazippo.arf'
export ALDORARGS

trace_aldor -Flsp zippo.as
ls zippo.*
rm -f zippo.as zippo.arf zippo.lsp zippo.c
