#!/usr/bin/env python3
# sbcl-runtime-load.py: S1 full production Common Lisp runtime load and
# bounded semantic probes.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""S1 full production Common Lisp runtime load and bounded semantic probes."""
import argparse
import json
import os
import re
from pathlib import Path
from native_test_toolchain import sbcl_path
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build_root', type=Path)
    parser.add_argument('source_root', type=Path, nargs='?', default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    root, src = args.build_root.resolve(), args.source_root.resolve()
    (root/'testout').mkdir(parents=True, exist_ok=True)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='sbcl-runtime-load-', dir=scratch))
    binary = shutil.which('sbcl')
    results, commands, style_warnings = {}, [], []
    if not binary:
        required = os.environ.get('ALDOR_PRIMITIVE_REQUIRE_LISP') == '1'
        results['SBCL/runtime-load'] = dict(passed=0, failed=int(required), skipped=int(not required), reason='SBCL not on PATH')
    else:
        direct = [binary, '--dynamic-space-size', '4096', '--noinform', '--no-userinit', '--no-sysinit', '--non-interactive',
                  '--load', sbcl_path(root/'lib/foam_l.lsp')]
        try:
            proc = subprocess.run(direct, cwd=out, capture_output=True, text=True, timeout=30)
            rc, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
        except (OSError, subprocess.TimeoutExpired) as exc:
            rc, stdout, stderr = 125, '', str(exc)
        commands.append(dict(argv=direct, cwd=str(out), returncode=rc))
        (out/'direct-load.out').write_text(stdout)
        (out/'direct-load.err').write_text(stderr)
        ok = rc == 0 and not re.search(r'caught (?:\d+ )?(?:ERROR|WARNING|STYLE-WARNING)', stderr)
        results['SBCL/direct-production-load'] = dict(passed=int(ok), failed=int(not ok), skipped=0,
            reason='' if ok else f'exit {rc}; see {out}/direct-load.err')
        style_warnings = re.findall(r'; caught STYLE-WARNING:\n;\s+([^\n]*)', stderr)
        argv = [binary, '--dynamic-space-size', '4096', '--noinform', '--script', sbcl_path(src/'modernization/tests/sbcl-runtime-load.lsp'),
                sbcl_path(root/'lib/foam_l.lsp')]
        try:
            proc = subprocess.run(argv, cwd=out, capture_output=True, text=True, timeout=30)
            rc, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
        except (OSError, subprocess.TimeoutExpired) as exc:
            rc, stdout, stderr = 125, '', str(exc)
        commands.append(dict(argv=argv, cwd=str(out), returncode=rc))
        (out/'runtime.out').write_text(stdout)
        (out/'runtime.err').write_text(stderr)
        for line in stdout.splitlines():
            if line.startswith('S1 PASS '):
                results['SBCL/'+line[len('S1 PASS '):]] = dict(passed=1, failed=0, skipped=0)
        if rc or 'SBCL/runtime-load' not in results or re.search(r'caught (?:\d+ )?ERROR', stderr):
            results['SBCL/execution'] = dict(passed=0, failed=1, skipped=0, reason=f'exit {rc}; see {out}/runtime.err')
    report = dict(results=results, commands=commands, style_warnings=style_warnings, artifact_dir=str(out))
    encoded = json.dumps(report, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals = {label: sum(r[key] for r in results.values()) for label, key in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped')]}
    print('SBCL runtime load: '+' '.join(f'{k}={v}' for k,v in totals.items()))
    print('SBCL runtime diagnostics: '+str(out))
    return int(bool(totals['FAIL']))


if __name__ == '__main__':
    raise SystemExit(main())
