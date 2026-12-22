#!/usr/bin/env python3
# compare-old-new.py: Check matching old/uniform process outputs have
# identical checksums.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Check matching old/uniform process outputs have identical checksums."""
import sys
from pathlib import Path

root = Path(sys.argv[1])
records = 0
for run in range(1, 4):
    old = (root / "old" / f"process-{run}.out").read_text().splitlines()
    new = (root / "uniform" / f"process-{run}.out").read_text().splitlines()
    old_rows = {}
    new_rows = {}
    for lines, dest in ((old, old_rows), (new, new_rows)):
        for line in lines:
            kind, arity, batch, ticks, checksum = line.split()
            dest[kind, int(arity), int(batch)] = (int(ticks), checksum)
    if old_rows.keys() != new_rows.keys():
        raise SystemExit(f"run {run}: old/uniform output record mismatch")
    for key, (ticks, checksum) in old_rows.items():
        if new_rows[key][1] != checksum:
            raise SystemExit(f"run {run}: checksum mismatch at {key}")
        records += 1
print(f"matched checksums: {records} R/B records across three process runs")
