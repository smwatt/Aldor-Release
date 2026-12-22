#!/bin/sh
#
# This script tests splitting generated C files.
set -eu
LC_ALL=C
export LC_ALL

SRC=`pwd`
cd "$TMPDIR"

ALDOR=aldor
case ${ALDOR_TEST_OPTIMIZER_PROFILE:-} in
    '') set -- ;;
    modern) set -- -Qscalar-emit -Qcfold-new -Qpeep-new ;;
    historical) set -- -Qno-scalar-emit -Qno-cfold-new -Qno-peep-new ;;
    *) echo 'Unknown generated-output optimizer profile' >&2; exit 2 ;;
esac

echo '== Generating split C files for mandel.'
$ALDOR "$@" -Csmax=50 -Fc "$SRC/mandel.as"

echo '-- The files are:'
ls mand*

echo '-- The header is:'
cat mandel.h

echo '-- The first file is:'
cat mandel.c

echo '-- The second file is:'
cat mand*01.c

echo '-- Clean up.'
rm mand*.[ch]
