#!/usr/bin/env python3
# build42-3a-output-semantics.py: Focused category, packed transport and
# negative-shift golden contracts.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Focused category, packed transport and negative-shift golden contracts."""
import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    args = ap.parse_args()
    root, src = args.build_root.resolve(), args.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='output-semantics-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root))
    commands, results = [], {}
    rollback = ['-Qno-scalar-emit', '-Qno-cfold-new', '-Qno-peep-new']
    for subject, levels, expected in [('default9', (0, 3), b''),
                                      ('pack3', (0, 3), b'42\ntrue\n'),
                                      ('t1088', (2,), b''),
                                      ('bug1200', (0, 3), b'')]:
        for mode, flags in [('modern', []), ('historical', rollback)]:
            for q in levels:
                name = subject+'/'+mode+'/Q'+str(q)
                work = out/name.replace('/', '-')
                work.mkdir()
                shutil.copyfile(src/'lib/axllib/test'/(subject+'.as'), work/(subject+'.as'))
                prefix = 'build43-4-' if subject == 'bug1200' else 'build42-3a-'
                shutil.copyfile(src/'modernization/tests'/(prefix+subject+'.as'), work/'checks.as')
                argv = [str(root/'bin/aldor'), '-Q'+str(q), '-Qno-del-assert',
                        *flags, '-Fao', '-Ffm', '-Fc', '-Fx=program', '-laxllib', 'checks.as']
                p = subprocess.run(argv, cwd=work, env=env, capture_output=True, timeout=90)
                (work/'compile.out').write_bytes(p.stdout)
                (work/'compile.err').write_bytes(p.stderr)
                commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
                okay = p.returncode == 0 and b'(Error)' not in p.stdout and b'(Warning)' not in p.stdout
                results[name+'/compile'] = okay
                if okay:
                    argv = [str(work/'program')]
                    p = subprocess.run(argv, cwd=work, env=env, capture_output=True, timeout=30)
                    (work/'execute.out').write_bytes(p.stdout)
                    (work/'execute.err').write_bytes(p.stderr)
                    commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
                    results[name+'/execute'] = p.returncode == 0 and p.stdout == expected and not p.stderr
    passed, failed = sum(results.values()), sum(not x for x in results.values())
    data = dict(results=results, commands=commands, passed=passed, failed=failed,
                source_assertions={'default9': 5, 'pack3': 11, 't1088': 2, 'bug1200': 4},
                assertion_note='Source inventory; observed compile/execution outcomes are counted separately', artifact_dir=str(out))
    (out/'results.json').write_text(json.dumps(data, indent=2)+'\n')
    print(f'Build42.3a output semantics: {passed} PASS / {failed} FAIL')
    print('Artifacts: '+str(out))
    return int(failed != 0)


if __name__ == '__main__':
    raise SystemExit(main())
