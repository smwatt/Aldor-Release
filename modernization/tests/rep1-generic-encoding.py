#!/usr/bin/env python3
# rep1-generic-encoding.py: Exercise Generic encoding facts from the
# installed compiler archive.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exercise Generic encoding facts from the installed compiler archive."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    ap.add_argument('--source-module', action='store_true',
                    help='explicit source-module probe, not installed-archive acceptance')
    args = ap.parse_args()
    root, src = args.build_root.resolve(), args.source_root.resolve()
    (root / 'testout').mkdir(exist_ok=True)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / 'testout')
    out = Path(tempfile.mkdtemp(prefix='rep1-generic-encoding-', dir=scratch))
    results, commands = {}, []

    def run(label, argv):
        try:
            p = subprocess.run(list(map(str, argv)), capture_output=True, text=True, timeout=120)
            stdout, stderr, status = p.stdout, p.stderr, p.returncode
        except (OSError, subprocess.TimeoutExpired) as error:
            stdout, stderr, status = '', str(error), None
        (out / (label + '.out')).write_text(stdout)
        (out / (label + '.err')).write_text(stderr)
        commands.append(dict(label=label, argv=list(map(str, argv)), exit=status))
        return status, stdout, stderr

    def check(label, ok, count=1):
        results[label] = dict(passed=count if ok else 0, failed=0 if ok else 1, skipped=0)

    for rep in ('LOBOX', 'NANBOX'):
        binary = out / rep.lower()
        # The normal build gate must exercise the actual compiler archive.
        # A source overlay is available only for an explicitly requested probe.
        argv = shlex.split(os.environ.get('HOST_CXX', 'c++')) + [
            '-std=c++20', '-O2', '-Wall', '-Wextra', '-Werror',
            '-DFOAM_BOX_REP=FOAM_BOX_' + rep,
            '-I' + str(src / 'aldor/src'), '-I' + str(root / 'include'),
            src / 'modernization/tests/rep1-generic-encoding.cpp',
            *([src / 'aldor/src/foamrepr.cpp'] if args.source_module else []),
            root / 'lib/libascomp.a',
            '-lm', '-lz', '-o', binary,
        ]
        status, stdout, stderr = run(rep + '-build', argv)
        check(rep + '/build', status == 0)
        if status != 0:
            continue
        status, stdout, stderr = run(rep + '-execute', [binary])
        match = re.fullmatch(r'REP1 Generic encoding PASS=(\d+) FAIL=0 SKIP=0\n', stdout)
        ok = status == 0 and match is not None and stderr == ''
        check(rep + '/execute', ok, int(match[1]) if ok else 1)
        status, stdout, stderr = run(rep + '-force-failure', [binary, '--force-failure'])
        check(rep + '/forced-failure', status == 1 and
              stdout == 'REP1 Generic encoding PASS=0 FAIL=1 SKIP=0\n' and
              stderr == 'CHECK failed: forced verification\n')
    paths = [src / 'aldor/src' / name for name in
             ('foamrepr.h', 'foamrepr.cpp', 'foam.h', 'foam.cpp', 'foam_box.h')]
    paths += [src / 'modernization/tests/rep1-generic-encoding.cpp', root / 'lib/libascomp.a']
    report = dict(results=results, errors=[], commands=commands, artifact_dir=str(out),
                  input_sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                  compiler_rebuilt_by_runner=False,
                  module_under_test='source-overlay' if args.source_module else 'installed-archive',
                  source_module_overlay='foamrepr.cpp' if args.source_module else None)
    encoded = json.dumps(report, indent=2) + '\n'
    (out / 'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals = {key: sum(r[key] for r in results.values()) for key in ('passed', 'failed', 'skipped')}
    print('REP1 Generic encoding: ' + ' '.join(f'{k.upper()}={v}' for k, v in totals.items()))
    print('Artifacts: ' + str(out))
    return int(totals['failed'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())
