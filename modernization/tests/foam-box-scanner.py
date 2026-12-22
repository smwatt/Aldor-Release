#!/usr/bin/env python3
# foam-box-scanner.py: Deterministic Box/ordinary-reference collector
# checks using explicit roots.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Deterministic Box/ordinary-reference collector checks using explicit roots."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from native_test_toolchain import cxx_command
import re
import shlex
import subprocess
import tempfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    args = ap.parse_args()
    root, src = args.build_root.resolve(), args.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / 'testout')
    out = Path(tempfile.mkdtemp(prefix='box-scanner-', dir=scratch))
    cxx = cxx_command()
    results, commands = {}, []

    def run(name, argv):
        argv = list(map(str, argv))
        try:
            p = subprocess.run(argv, cwd=out, capture_output=True, text=True, timeout=180)
            rc, stdout, stderr = p.returncode, p.stdout, p.stderr
        except (OSError, subprocess.TimeoutExpired) as e:
            rc, stdout, stderr = 125, '', str(e)
        (out / (name + '.out')).write_text(stdout)
        (out / (name + '.err')).write_text(stderr)
        commands.append(dict(argv=argv, exit=rc))
        return rc, stdout

    for rep, representation in ((1, 'LoBox'), (2, 'NanBox')):
        # This white-box fixture calls Store directly, not representation-specific
        # Box runtime helpers or generated library code. Each executable selects
        # exactly one scanner/encoding implementation at compile time.
        for mode, optimization in (('O2', ['-O2']), ('production', ['-O', '-DNDEBUG'])):
            label = representation + '-' + mode
            rc, _ = run(label + '-compile', cxx + [
                '-std=c++20', '-DFOAM_RTS', '-D_POSIX_C_SOURCE=200809L',
                *optimization, '-DFOAM_BOX_REP=' + str(rep), '-I' + str(src / 'aldor/src'),
                src / 'modernization/tests/foam-box-scanner.cpp',
                root / 'lib/libfoam.a', '-lm', '-o', label])
            results[label + '/compile'] = dict(passed=int(rc == 0), failed=int(rc != 0), skipped=0)
            if rc:
                continue
            rc, stdout = run(label + '-execute', [out / label])
            match = re.search(r'BOX SCANNER PASS (\d+) FAIL (\d+)', stdout)
            passed, failed = map(int, match.groups()) if match else (0, 1)
            results[label + '/explicit-root-marking'] = dict(
                passed=passed, failed=failed + int(rc != 0 and failed == 0), skipped=0,
                exit=rc)
    data = dict(results=results, commands=commands, artifact_dir=str(out),
                source_hashes={name: hashlib.sha256((src / name).read_bytes()).hexdigest()
                               for name in ('aldor/src/sto_btree.c0', 'aldor/src/foam_box.h',
                                            'modernization/tests/foam-box-scanner.cpp')})
    encoded = json.dumps(data, indent=2) + '\n'
    (out / 'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals = {key: sum(x[key] for x in results.values()) for key in ('passed', 'failed', 'skipped')}
    print('Box scanner:', totals)
    print('Artifacts:', out)
    return int(bool(totals['failed']))


if __name__ == '__main__':
    raise SystemExit(main())
