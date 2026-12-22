#!/bin/bash

doBuild() {
    compileAldorIntoLib sit_seqence  "$@"
    compileAldorIntoLib sit_sercat   "$@"
    compileAldorIntoLib alg_serpoly  "$@"
    # Preserve this inherited low-optimization workaround when the release
    # build supplies inline-all explicitly: levels now provide defaults only.
    compileAldorIntoLib sit_duts     "$@" -Q1 -Qno-inline-all -Qno-inline
}

source "$ALDORROOT"/toolbin/build-fns.sh ; doMain "$@"
