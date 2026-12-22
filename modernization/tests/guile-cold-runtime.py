#!/usr/bin/env python3
# guile-cold-runtime.py: Compile the entire installed Guile runtime cold;
# execute the real .go file.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Compile the entire installed Guile runtime cold; execute the real .go file."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    args = ap.parse_args()
    root = args.build_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='guile-cold-runtime-', dir=scratch))
    results, commands = {}, []
    runtime = root/'lib/foam_s.scm'
    def check(name, ok):
        results[name] = dict(passed=int(ok), failed=int(not ok), skipped=0, incomplete=0)
    def run(name, code):
        driver = out/(name+'.scm')
        driver.write_text(code)
        argv = [shutil.which('guile') or 'guile', '--no-auto-compile', '-s', str(driver)]
        p = subprocess.run(argv, capture_output=True, text=True, timeout=120)
        (out/(name+'.out')).write_text(p.stdout)
        (out/(name+'.err')).write_text(p.stderr)
        commands.append(dict(argv=argv, returncode=p.returncode))
        return p
    compiled = out/'foam_s.go'
    p = run('compile', '(use-modules (system base compile))\n'
            f'(compile-file {json.dumps(str(runtime))} #:env (current-module) '
            f'#:output-file {json.dumps(str(compiled))})\n')
    check('cold/compile', p.returncode == 0 and compiled.is_file())
    check('cold/no-diagnostics', not p.stderr)
    probes = '''
(define (check label value)
  (unless value (error "cold runtime assertion" label))
  (display label) (newline))
(check "empty" (= (|strLength| "") 0))
(check "unterminated" (= (|strLength| "abc") 3))
(check "nul-first" (= (|strLength| (string #\\nul #\\a)) 0))
(check "nul-middle" (= (|strLength| (string #\\a #\\nul #\\b)) 1))
(check "nul-last" (= (|strLength| (string #\\a #\\b #\\nul)) 2))
(check "print-nul" (let* ((p (open-output-string))
  (n (|printString| p (string #\\a #\\nul #\\b))))
  (and (= n 1) (equal? (get-output-string p) "a"))))
(check "print-unterminated" (let* ((p (open-output-string))
  (n (|printString| p "abc")))
  (and (null? n) (equal? (get-output-string p) "abc"))))
(check "record-predicate" (not (foam-typed-record? 42)))
(check "array-operations" (let ((a (|FoamArrNew| '|SInt| 2)))
  (|FoamArrSet| a 1 42) (= (|FoamArrRef| a 1) 42)))
'''
    for mode, prefix in [('source', f'(load {json.dumps(str(runtime))})\n'),
                         ('compiled', f'(load-compiled {json.dumps(str(compiled))})\n')]:
        p = run(mode, prefix+probes)
        check(mode+'/execute', p.returncode == 0 and not p.stderr and len(p.stdout.splitlines()) == 9)
    data = dict(results=results, commands=commands, artifact_dir=str(out),
                runtime_sha256=hashlib.sha256(runtime.read_bytes()).hexdigest())
    encoded = json.dumps(data, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print(f'Guile whole-runtime cold: {sum(x["passed"] for x in results.values())} PASS / '
          f'{sum(x["failed"] for x in results.values())} FAIL; artifacts: {out}')
    return int(any(x['failed'] for x in results.values()))


if __name__ == '__main__':
    raise SystemExit(main())
