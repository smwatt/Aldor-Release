#!/usr/bin/env python3
# summarize-three-paths.py: Summarize the three saved closure-dispatch
# timing runs using median/MAD.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Summarize the three saved closure-dispatch timing runs using median/MAD."""
import csv
import statistics
import sys
from pathlib import Path

files = [Path(x) for x in sys.argv[1:]] or [
    Path(__file__).parent / "evidence/closure-check" / f"run-{i}.csv"
    for i in range(1, 4)
]
samples = {(arity, path): [] for arity in range(5) for path in range(3)}
for file in files:
    with file.open(newline="") as stream:
        for row in csv.reader(stream):
            if len(row) != 5 or not row[0].isdigit():
                continue
            _, arity, path, elapsed_ns, checksum = map(int, row)
            samples[arity, path].append(elapsed_ns / 2_000_000)

print("arity,path,n,median_ns_per_call,MAD,min,max")
names = ("direct", "unchecked", "checked")
summaries = {}
for arity in range(5):
    for path in range(3):
        values = samples[arity, path]
        center = statistics.median(values)
        mad = statistics.median(abs(x - center) for x in values)
        summaries[arity, path] = center, mad
        print(f"{arity},{names[path]},{len(values)},{center:.6f},{mad:.6f},"
              f"{min(values):.6f},{max(values):.6f}")
    d = summaries[arity, 0][0]
    u = summaries[arity, 1][0]
    c = summaries[arity, 2][0]
    print(f"# arity={arity}: indirect-direct={u-d:.6f} ns; "
          f"checked-unchecked={c-u:.6f} ns ({(c/u-1)*100:.3f}%)")
