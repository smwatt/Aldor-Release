#!/usr/bin/env python3
# guile-runtime-load.py: Load the production Scheme runtime directly; no
# reader or semantic adapters.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Load the production Scheme runtime directly; no reader or semantic adapters."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def main():
    root = Path(sys.argv[1]).resolve()
    src = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else Path(__file__).resolve().parents[2]
    (root/'testout').mkdir(exist_ok=True)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='guile-runtime-', dir=scratch))
    guile = shutil.which('guile')
    results, commands = {}, []
    name = 'Guile/production-runtime-load'
    if not guile:
        required = os.environ.get('ALDOR_PRIMITIVE_REQUIRE_SCHEME') == '1'
        results[name] = dict(passed=0, failed=int(required), skipped=int(not required), reason='Guile unavailable')
    else:
        argv = [guile, '--no-auto-compile', '-l', str(root/'lib/foam_s.scm'), '-c', '(display "GUILE-RUNTIME PASS\\n")']
        try:
            p = subprocess.run(argv, capture_output=True, text=True, timeout=30)
            rc, stdout, stderr = p.returncode, p.stdout, p.stderr
        except (OSError, subprocess.TimeoutExpired) as exc:
            rc, stdout, stderr = 125, '', str(exc)
        (out/'load.out').write_text(stdout)
        (out/'load.err').write_text(stderr)
        commands.append(dict(argv=argv, returncode=rc))
        ok = rc == 0 and 'GUILE-RUNTIME PASS' in stdout
        results[name] = dict(passed=int(ok), failed=int(not ok), skipped=0, reason='')
    if guile:
        probes = [guile, '--no-auto-compile', '-l', str(root/'lib/foam_s.scm'),
                  '-s', str(src/'modernization/tests/guile-runtime-probes.scm')]
        p = subprocess.run(probes, capture_output=True, text=True, timeout=30)
        commands.append(dict(argv=probes, returncode=p.returncode))
        (out/'probes.out').write_text(p.stdout)
        (out/'probes.err').write_text(p.stderr)
        for line in p.stdout.splitlines():
            if line.startswith('GUILE-CHECK ') and line.endswith(' PASS'):
                name = 'Guile/runtime/'+line.split()[1]
                results[name] = dict(passed=1, failed=0, skipped=0, reason='')
        ok = p.returncode == 0 and 'GUILE-PROBES PASS' in p.stdout
        results['Guile/runtime-probes-execution'] = dict(passed=int(ok), failed=int(not ok), skipped=0, reason='')
        for name, expression, diagnostic in (
                ('Halt', '(|Halt| 104)', 'FOAM Halt'),):
            argv = [guile, '--no-auto-compile', '-l', str(root/'lib/foam_s.scm'), '-c', expression]
            p = subprocess.run(argv, capture_output=True, text=True, timeout=30)
            commands.append(dict(argv=argv, returncode=p.returncode))
            (out/(name+'.out')).write_text(p.stdout)
            (out/(name+'.err')).write_text(p.stderr)
            ok = p.returncode != 0 and diagnostic in p.stderr
            results['Guile/'+name+'/diagnostic'] = dict(passed=int(ok), failed=int(not ok), skipped=0, reason='')
    report = dict(results=results, commands=commands, artifact_dir=str(out))
    text = json.dumps(report, indent=2)+'\n'
    (out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Guile runtime: '+' '.join(f'{k}={sum(r[k] for r in results.values())}' for k in ('passed', 'failed', 'skipped')))
    print('Guile runtime diagnostics: '+str(out))
    return int(any(r['failed'] for r in results.values()))


if __name__ == '__main__':
    raise SystemExit(main())
