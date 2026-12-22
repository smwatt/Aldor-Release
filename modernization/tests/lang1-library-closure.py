#!/usr/bin/env python3
# lang1-library-closure.py: Exercise registration/order and archive
# failures without a compiler build.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exercise registration/order and archive failures without a compiler build."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_root', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source = args.source_root.resolve()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    helper = source/'modernization/tests/lang1-libraries.sh'
    before = hashlib.sha256(helper.read_bytes()).hexdigest()
    registered = ['base/aggregate-types', 'arithmetic/new-integer',
                  'arithmetic/integer-memberships', 'future/registered']
    cases = [('registered-order', registered, 'aggregate-types.ao\n', 0, None),
             ('unregistered-aggregate', registered[1:], 'aggregate-types.ao\n', 23, None),
             ('listing-fails-with-member-output', registered, 'aggregate-types.ao\n', 23, 'cannot list'),
             ('registered-member-missing', registered, 'other.ao\n', 0, 'AggregateTypes missing'),
             ('integer-unregistered', [registered[0], registered[-1]], 'aggregate-types.ao\n', 0, 'Integer is not registered'),
             ('registered-source-missing', registered, 'aggregate-types.ao\n', 0, 'Missing registered source'),
             ('inherited-paths-options', registered, 'aggregate-types.ao\n', 0, None)]
    rows = []
    for name, modules, members, status, error in cases:
        work = out/name
        work.mkdir(exist_ok=True)
        fake = work/'source with spaces'
        prefix = fake/'lib/aldorstd/src'
        prefix.mkdir(parents=True, exist_ok=True)
        # Existing but unregistered source must not select a provider. Populate
        # old optional names as well, so a parallel inventory cannot pass.
        physical = (source/'lib/aldorstd/src/modules.list').read_text().splitlines()
        for module in [*physical, *registered]:
            if not module:
                continue
            path = prefix/(module+'.as')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('-- control source\n')
        if name == 'registered-source-missing':
            (prefix/'future/registered.as').unlink()
        (prefix/'modules.list').write_text('\n'.join(modules)+'\n')
        obj = fake/'lib/axllib/src/object.as'
        obj.parent.mkdir(parents=True, exist_ok=True)
        obj.write_text('-- Object control\n')
        (fake/'build-fns.sh').write_text('''ALDOR_LIBEXT=a
[ "$LIBPATH" = "$ALDORROOT/lib" ] || exit 31
[ "$INCPATH" = "$ALDORROOT/include" ] || exit 32
[ "$ALGEBRAROOT" = "$ALDORROOT" ] || exit 33
[ "$ALGEBRA" = "$ALDORROOT/lib/libalgebra.al" ] || exit 34
[ -z "$ALDORARGS$AXIOMXLARGS$ALDOR_EXTRA_ALDOR_ARGS" ] || exit 35
compileAldorIntoLib() {
    printf '%s\\n' "$1" >> "$LANG1_CONTROL_LOG"
    if [ ! -f "$1.as" ]; then echo 'Missing registered source' >&2; return 17; fi
}
uniar() { printf '%s' "$LANG1_CONTROL_MEMBERS"; return "$LANG1_CONTROL_LIST_STATUS"; }
ranlibCmd() { :; }
''')
        log = work/'compiled.txt'
        log.write_text('')
        env = dict(os.environ, ALDORROOT=str(work/'owned-overlay'),
                   LANG1_CONTROL_LOG=str(log), LANG1_CONTROL_MEMBERS=members,
                   LANG1_CONTROL_LIST_STATUS=str(status))
        if name == 'inherited-paths-options':
            env.update(LIBPATH=str(work/'foreign lib'),
                       INCPATH=str(work/'foreign include'),
                       ALGEBRAROOT=str(work/'foreign root'),
                       ALGEBRA=str(work/'foreign.al'),
                       ALDORARGS='-Yforeign', AXIOMXLARGS='-Iforeign',
                       ALDOR_EXTRA_ALDOR_ARGS='-Yforeign')
        run = subprocess.run(['bash', str(helper), str(fake)], env=env,
                             text=True, capture_output=True, timeout=20)
        (work/'stdout').write_text(run.stdout)
        (work/'stderr').write_text(run.stderr)
        actual = log.read_text().splitlines()
        suffix = modules[modules.index('arithmetic/new-integer'):] if 'arithmetic/new-integer' in modules else []
        expected = [str(prefix/module) for module in suffix]+[str(obj.with_suffix(''))]
        if error is None:
            paths = ('LANG1 overlay: ALDORROOT=' + env['ALDORROOT'] + '\n' +
                     'LIBPATH=' + env['ALDORROOT'] + '/lib\n' +
                     'INCPATH=' + env['ALDORROOT'] + '/include\n')
            okay = (run.returncode == 0 and run.stdout == paths and
                    not run.stderr and actual == expected)
        elif name == 'registered-source-missing':
            okay = run.returncode == 17 and error in run.stderr and actual == expected[:-1]
        else:
            okay = run.returncode != 0 and error in run.stderr and not actual
        rows.append(dict(case=name, exit=run.returncode, compiled=actual,
                         passed=int(okay), failed=int(not okay)))
    unchanged = before == hashlib.sha256(helper.read_bytes()).hexdigest()
    result = dict(passed=sum(row['passed'] for row in rows),
                  failed=sum(row['failed'] for row in rows)+int(not unchanged),
                  skipped=0, rows=rows, helperSHA256=before,
                  scope='Isolated shell-helper behavior controls, not library/profile admission or compiler execution')
    (out/'results.json').write_text(json.dumps(result, indent=2)+'\n')
    print('LANG1 library closure:', result['passed'], 'PASS,', result['failed'], 'FAIL, 0 SKIP')
    return int(bool(result['failed']))


if __name__ == '__main__':
    raise SystemExit(main())
