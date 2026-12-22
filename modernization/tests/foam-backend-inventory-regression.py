#!/usr/bin/env python3
# foam-backend-inventory-regression.py: Integrated live metadata audit;
# never counts a declaration as execution.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Integrated live metadata audit; never counts a declaration as execution."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root, source = (Path(a).resolve() for a in sys.argv[1:3])
# The exporter creates its own output directory atomically.
scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
parent = Path(tempfile.mkdtemp(prefix='backend-inventory-', dir=scratch))
argv = [sys.executable, str(source/'modernization/foam-backend-inventory.py'),
        str(root), str(source), '--out', str(parent/'audit')]
result_file = os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE')
if result_file:
    reports = [Path(result_file).parent/name for name in ('hosted-scalars.json','legacy-builtins.json')]
    if all(p.is_file() for p in reports):
        for path in reports:
            argv += ['--execution-report', str(path)]
        argv += ['--evidence-label', 'operation executions from this validation inventory']
    serialization = Path(result_file).parent/'builtin-unification.json'
    if serialization.is_file():
        argv += ['--serialization-report', str(serialization)]
    coverage = Path(result_file).parent/'four-backend-coverage.json'
    if coverage.is_file():
        argv += ['--coverage-report', str(coverage)]
    for name in ('hosted-control.json', 'sbcl-foam-s2.json', 'guile-foam-s5.json'):
        path = Path(result_file).parent/name
        if path.is_file():
            argv += ['--transport-report', str(path)]
raise SystemExit(subprocess.call(argv))
