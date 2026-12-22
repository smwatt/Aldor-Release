#!/bin/bash

doBuild() {
    compileAldorIntoLib sit_indvar  "$@"
    compileAldorIntoLib sit_product "$@"
    compileAldorIntoLib sit_pring   "$@"
    compileAldorIntoLib sit_complex "$@"
    compileAldorIntoLib sit_mkpring "$@"
    # These inherited compiler-bug workarounds deliberately cancel the release
    # build's explicit inline-all as well as lowering the optimization level.
    compileAldorIntoLib sit_interp  "$@" -Q2 -Qno-inline-all
    compileAldorIntoLib sit_shell   "$@" -Q2 -Qno-inline-all
    compileAldorIntoLib sit_permut  "$@"
}

source "$ALDORROOT"/toolbin/build-fns.sh ; doMain "$@"
