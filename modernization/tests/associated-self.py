#!/usr/bin/env python3
# associated-self.py: Enclosing self survives dependent associated
# category-parent exports.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Enclosing self survives dependent associated category-parent exports."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build_root', type=Path)
    parser.add_argument('source_root', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--case', choices=('identity', 'self'))
    args = parser.parse_args()
    root, source = args.build_root.resolve(), args.source_root.resolve()
    fixtures = source/'lib/aldorstd/test/referrals/associated-self'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = args.output or Path(tempfile.mkdtemp(prefix='associated-self-', dir=scratch))
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='',
               PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    rows, commands = [], []

    def command(work, label, argv):
        argv = list(map(str, argv))
        try:
            result = subprocess.run(argv, cwd=work, env=env, text=True,
                                    capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            result = subprocess.CompletedProcess(argv, 124, '', 'Timed out\n')
        except OSError as error:
            result = subprocess.CompletedProcess(argv, 127, '', str(error)+'\n')
        (work/(label+'.out')).write_text(result.stdout)
        (work/(label+'.err')).write_text(result.stderr)
        commands.append(dict(cwd=str(work), argv=argv, exit=result.returncode))
        return result

    def check(label, ok, count=1):
        rows.append(dict(case=label, passed=count if ok else 0,
                         failed=0 if ok else 1, skipped=0))
        return ok

    def clean(result):
        return result.returncode == 0 and not result.stderr and not any(
            text in result.stdout for text in ('(Error)', '(Fatal Error)',
                                               'Compiler bug', 'Program fault'))

    for q in (0, 3):
        work = out/('Q'+str(q))
        work.mkdir(exist_ok=True)
        for path in fixtures.glob('*.as'):
            shutil.copyfile(path, work/path.name)
        flags = [root/'bin/aldor', '-laxllib', '-Q'+str(q)]
        selective = command(work, 'selective-client', [*flags, '-Fao', 'selective-client.as'])
        check(f'Q{q}/selective-bootstrap-imports', clean(selective))
        if args.case != 'self':
            identity = command(work, 'identity-provider',
                               [*flags, '-Fao', '-Fo', 'identity-provider.as'])
            if check(f'Q{q}/identity-provider', clean(identity)):
                identity_prefix = ('#include "axllib"\n'
                                   '#library I "identity-provider.ao"\nimport from I;\n')
                for family in ('MemberFamily', 'PlainFamily'):
                    prefix = identity_prefix+f'F=={family}(SingleInteger); G=={family}(String);\n'
                    for aliases in ('inferred', 'explicit', 'qualified'):
                        if aliases == 'qualified':
                            body = 'wrong(x:Member$F):(Member$G) == x;'
                        else:
                            annotation = ':Type' if aliases == 'explicit' else ''
                            body = f'A{annotation}==Member$F; B{annotation}==Member$G; wrong(x:A):B == x;'
                        name = family+'-'+aliases
                        (work/(name+'.as')).write_text(prefix+body+'\n')
                        result = command(work, name, [*flags, '-Fao', name+'.as'])
                        check(f'Q{q}/reject-{name}', result.returncode != 0 and
                              '(Error)' in result.stdout and not any(text in result.stdout+result.stderr
                              for text in ('Compiler bug', 'Program fault', '(Fatal Error)')))
        if args.case == 'identity':
            continue
        provider = command(work, 'provider', [*flags, '-Fao', '-Fo', 'self-provider.as'])
        if not check(f'Q{q}/provider', clean(provider)):
            continue
        for name in ('plain-client', 'self-client', 'simple-provider', 'simple-client'):
            result = command(work, name, [*flags, '-Fao', name+'.as'])
            check(f'Q{q}/{name}', clean(result))

        # Distinguish the enclosing self from the associated domain's own self.
        preamble = ('#include "axllib"\n#library S "self-provider.ao"\n'
                    'import from S,SingleInteger,String;\n'
                    'V==Value(SingleInteger,42@SingleInteger);\n'
                    'W==Value(SingleInteger,43@SingleInteger);\n'
                    'B==Builder$V; b:B:=sample$B;\n')
        negative = {
            'sample-as-value': 'bad:V := sample$B;',
            'result-as-builder': 'bad:B := get(b)$B;',
            'sibling-result': 'bad:W := get(b)$B;',
            'sibling-builder': 'Other==Builder$W; c:Other:=sample$Other; bad:B:=c;',
            'different-coefficient-builder': 'Other==Builder$Value(String,"seed"@String); c:Other:=sample$Other; bad:B:=c;',
            'result-as-integer': 'bad:SingleInteger := get(b)$B;',
            'value-as-receiver': 'v:V := make(42)$V; get(v)$B;',
        }
        for name, body in negative.items():
            (work/(name+'.as')).write_text(preamble+body+'\n')
            result = command(work, name, [*flags, '-Fao', name+'.as'])
            check(f'Q{q}/reject-{name}', result.returncode != 0 and
                  '(Error)' in result.stdout and not any(text in result.stdout+result.stderr
                  for text in ('Compiler bug', 'Program fault', '(Fatal Error)')))

        local_source = (fixtures/'self-provider.as').read_text()
        local_source += '\nimport from SingleInteger;\nV==Value(SingleInteger,42@SingleInteger);\n'
        local_source += 'B==Builder$V; b:B:=sample$B; x:V:=get(b)$B;\n'
        (work/'local-client.as').write_text(local_source)
        check(f'Q{q}/same-file', clean(command(work, 'local-client',
              [*flags, '-Fao', 'local-client.as'])))
        reader = command(work, 'reader', [*flags, '-Fao', '-Fo', 'reader.as'])
        if not check(f'Q{q}/reader', clean(reader)):
            continue
        client = command(work, 'execution-client', [*flags, '-Fao', '-Fc', '-Ffm',
                         '-Fx=execution-client', 'execution-client.as', 'self-provider.o', 'reader.o'])
        if not check(f'Q{q}/execution-compile', clean(client)):
            continue
        interp = work/'interpreter'
        interp.mkdir(exist_ok=True)
        for name in ('self-provider.ao', 'reader.ao', 'execution-client.ao'):
            shutil.copyfile(work/name, interp/name)
        for mode, cwd, argv in (
            ('native', work, [work/'execution-client']),
            ('interpreter', interp, [*flags, '-Ginterp', 'execution-client.ao']),
        ):
            result = command(cwd, mode, argv)
            match = re.fullmatch(r'Associated self values PASS=(\d+) FAIL=0 SKIP=0\n', result.stdout)
            check(f'Q{q}/{mode}', clean(result) and match is not None and int(match[1]) == 4,
                  int(match[1]) if match else 0)

    totals = {key: sum(row[key] for row in rows) for key in ('passed', 'failed', 'skipped')}
    payload = dict(totals=totals, rows=rows, commands=commands,
                   compilerSha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest(),
                   fixtureHashes={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                  for p in fixtures.glob('*.as')})
    payload['results'] = {r['case']: {k: r[k] for k in ('passed','failed','skipped')} for r in rows}
    encoded = json.dumps(payload, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print(f'Associated self: {totals}; artifacts: {out}')
    return int(totals['failed'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())
