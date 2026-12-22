#!/usr/bin/env python3
# build42-3a-float-parser.py: Check production Common Lisp decimal parser
# precision and evaluation once.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Check production Common Lisp decimal parser precision and evaluation once."""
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
    out = Path(tempfile.mkdtemp(prefix='float-parser-', dir=scratch))
    sbcl = shutil.which('sbcl')
    if not sbcl:
        print('Common Lisp float parser: SKIP (SBCL unavailable)')
        return 77
    runtime = root/'lib/foam_l.lsp'
    fixture = src/'modernization/tests/build42-3a-float-parser.lsp'
    commands, results = [], {}
    for mode in ('source', 'compiled'):
        work = out/mode
        work.mkdir()
        shutil.copyfile(fixture, work/'checks.lsp')
        load = '(load '+json.dumps(str(runtime))+')\n'
        if mode == 'source':
            load += '(load "checks.lsp")\n'
        else:
            load += ('(multiple-value-bind (path warnings failure) (compile-file "checks.lsp")\n'
                     '  (declare (ignore warnings))\n'
                     '  (when failure (error "float parser compilation failed"))\n'
                     '  (load path))\n')
        (work/'driver.lsp').write_text(load)
        argv = [sbcl, '--noinform', '--no-userinit', '--no-sysinit', '--script', 'driver.lsp']
        p = subprocess.run(argv, cwd=work, capture_output=True, timeout=60)
        (work/'stdout').write_bytes(p.stdout)
        (work/'stderr').write_bytes(p.stderr)
        commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
        results[mode] = p.returncode == 0 and b'FLOAT PARSER 22 PASS' in p.stdout
    (out/'results.json').write_text(json.dumps(dict(results=results, commands=commands,
        assertions_per_execution=22, artifact_dir=str(out)), indent=2)+'\n')
    print('Common Lisp float parser: '+str(sum(results.values()))+' PASS / '+
          str(sum(not x for x in results.values()))+' FAIL (22 assertions per execution)')
    print('Artifacts: '+str(out))
    return int(not all(results.values()))


if __name__ == '__main__':
    raise SystemExit(main())
