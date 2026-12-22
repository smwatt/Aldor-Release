#!/bin/bash
# docs.sh: Separate source-documentation target; reuse compiler
# Markdown/LaTeX emission.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

# Separate source-documentation target; reuse compiler Markdown/LaTeX emission.
set -euo pipefail
here=$(cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
: "${ALDORROOT:?Select a built AldorMath root}"
out=${ALDOR_DOC_OUTPUT_ROOT:-"$ALDORROOT/doc/aldormath"}
mkdir -p "$out"
while IFS= read -r module; do
    [ -n "$module" ] || continue
    name=${module##*/}
    "$ALDORROOT/bin/aldor" -Mno-mactext -M2 \
        -laxllib -laldorstd -laldormath \
        "-Fmd=$out/$name.md" "-Ftex=$out/$name.tex" \
        "$here/src/$module.as"
done < "$here/src/modules.list"
cp "$here/doc/README.md" "$out/README.md"
printf 'AldorMath documentation: %s\n' "$out"
