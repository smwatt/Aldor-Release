#!/usr/bin/env python3
# generated-output-reference-regression.py: Regenerate the exact Build43.4
# ledger; unresolved references remain incomplete.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Regenerate the exact Build43.4 ledger; unresolved references remain incomplete."""
import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from generated_output_diagnostics import generation_diagnostics_match


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    tests = src/'lib/axllib/test'
    contract = json.loads((src/'modernization/tests/build43-4-output-contract.json').read_text())
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='generated-output-references-', dir=scratch))
    results, commands, comparisons = {}, [], []
    for mode in ['modern', 'historical']:
        flags = ['-Qscalar-emit', '-Qcfold-new', '-Qpeep-new'] if mode == 'modern' else [
            '-Qno-scalar-emit', '-Qno-cfold-new', '-Qno-peep-new']
        env = dict(os.environ, ALDORROOT=str(root), ALDORARGS=' '.join(flags),
                   PATH=str(root/'bin')+os.pathsep+os.environ['PATH'], PYTHONDONTWRITEBYTECODE='1')
        for case in contract['cases']:
            label = mode+'/'+case['output']
            work = out/mode/case['output']
            work.mkdir(parents=True)
            if case['kind'] == 'script':
                argv = ['bash', str(tests/case['source'])]
            else:
                argv = [str(root/'bin/aldor'), '-F', case['kind'], '-R', str(work),
                        *case['options'], *flags, case['source']]
            p = subprocess.run(argv, cwd=tests, env=env, capture_output=True, timeout=120)
            (work/'stdout').write_bytes(p.stdout)
            (work/'stderr').write_bytes(p.stderr)
            commands.append(dict(argv=argv, cwd=str(tests), exit=p.returncode))
            actual = work/case['output']
            if case['kind'] == 'script':
                actual.write_bytes(p.stdout)
            diagnostics_ok = (not p.stderr if case['kind'] == 'script' else
                generation_diagnostics_match(case['source'], p.stdout, p.stderr))
            okay = p.returncode == 0 and actual.is_file() and diagnostics_ok
            results[label+'/generation'] = dict(passed=int(okay), failed=int(not okay), skipped=0, incomplete=0)
            reference = tests.parent/'testout'/case['output']
            historical = reference.parent/'profiles/historical'/case['output']
            if mode == 'historical' and historical.is_file():
                reference = historical
            equal = okay and actual.read_bytes() == reference.read_bytes()
            comparisons.append(dict(output=case['output'], mode=mode, accepted=case['accepted'],
                reference=str(reference), reference_sha256=hashlib.sha256(reference.read_bytes()).hexdigest(),
                actual=str(actual), actual_sha256=hashlib.sha256(actual.read_bytes()).hexdigest() if actual.exists() else None,
                exact_bytes_equal=equal))
            reason = ''
            if okay and not equal:
                difference = work/'expected-versus-actual.diff'
                lines = list(difflib.unified_diff(
                    reference.read_text(errors='replace').splitlines(True),
                    actual.read_text(errors='replace').splitlines(True),
                    fromfile=str(reference), tofile=str(actual)))
                difference.write_text(''.join(lines))
                reason = ('Exact generated-output mismatch; expected SHA-256 '+
                    comparisons[-1]['reference_sha256']+'; actual '+comparisons[-1]['actual_sha256']+
                    '\n'+''.join(lines[:24])+'Full difference: '+str(difference))
                comparisons[-1]['difference'] = str(difference)
            elif not okay:
                reason = ('Generation failure, exit='+str(p.returncode)+
                    '; stdout: '+p.stdout.decode(errors='replace')[-2000:]+
                    '; stderr: '+p.stderr.decode(errors='replace')[-2000:]+
                    '; evidence: '+str(work))
            if case['accepted']:
                results[label+'/exact-reference'] = dict(passed=int(equal), failed=int(not equal), skipped=0, incomplete=0, reason=reason)
            else:
                results[label+'/unresolved-reference'] = dict(passed=0, failed=0, skipped=0, incomplete=1,
                    reason=case['unresolved_reason']+'; exact byte match='+str(equal))
    counts = {k: sum(v[k] for v in results.values()) for k in ('passed', 'failed', 'skipped', 'incomplete')}
    data = dict(results=results, counts=counts, commands=commands, comparisons=comparisons, artifact_dir=str(out),
                policy='Literal byte comparison; no whitespace, token, hash, symbol, format or path normalization')
    encoded = json.dumps(data, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Generated output references: '+str(counts)+' artifacts '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__ == '__main__':
    raise SystemExit(main())
