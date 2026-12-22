#!/usr/bin/env python3
# rep1-profile.py: Target representation provenance through folding, AO and
# inlining.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Target representation provenance through folding, AO and inlining."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def main():
    root, source = (Path(p).resolve() for p in sys.argv[1:3])
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / 'testout')
    out = Path(tempfile.mkdtemp(prefix='rep1-profile-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='')
    compiler = root / 'bin/aldor'
    native_profile = 1 if 'boxing=1' in (root / '.aldor-build-profile').read_text() else 2
    config = out / 'profiles.conf'
    text = (root / 'include/aldor.conf').read_text()
    for name in ('LoBox', 'NanBox'):
        text += '\n[rep1-' + name + ''']
foam-word-bits=64
foam-sint-bits=64
foam-pointer-bits=64
foam-box-bits=64
foam-float-bits=64
foam-char-ascii=true
foam-box-representation=''' + name + '\n'
    config.write_text(text)
    commands, results = [], {}

    def run(work, label, args):
        argv = [str(compiler), *map(str, args)]
        p = subprocess.run(argv, cwd=work, env=env, capture_output=True,
                           text=True, timeout=90)
        (work / (label + '.out')).write_text(p.stdout)
        (work / (label + '.err')).write_text(p.stderr)
        commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
        return p

    def check(name, ok):
        results[name] = dict(passed=int(ok), failed=int(not ok), skipped=0)
        if not ok:
            print('FAIL ' + name, flush=True)

    def flags(name):
        return ['-Nfile=' + str(config), '-Nsys=rep1-' + name]

    def rejected(p):
        return p.returncode != 0 and re.search(
            r'Box representation profile|incompatible.*ao|invalid.*ao',
            p.stdout + p.stderr, re.I) is not None

    provider = (source / 'modernization/tests/rep1-query-provider.as').read_text()
    for q in (0, 3):
        for name, number in (('LoBox', 1), ('NanBox', 2)):
            key = 'Q%d/%s' % (q, name)
            work = out / ('Q%d-%s' % (q, name)); work.mkdir()
            (work / 'provider.as').write_text(provider)
            p = run(work, 'provider', [*flags(name), '-Q' + str(q), '-Fao', '-Ffm', 'provider.as'])
            check(key + '/provider', p.returncode == 0)
            if p.returncode:
                continue
            data = (work / 'provider.ao').read_bytes()
            check(key + '/version-and-profile', int.from_bytes(data[12:14], 'little') == 7
                  and int.from_bytes(data[20:24], 'little') == number)
            p = run(work, 'same-target', [*flags(name), '-Ffm=same.fm', 'provider.ao'])
            check(key + '/same-target', p.returncode == 0)
            opposite = 'NanBox' if name == 'LoBox' else 'LoBox'
            p = run(work, 'opposite-target', [*flags(opposite), '-Ffm=opposite.fm', 'provider.ao'])
            check(key + '/reject-opposite-target', rejected(p))
            p = run(work, 'native-C', [*flags(name), '-Q3', '-Fc', 'provider.ao'])
            if number == native_profile:
                check(key + '/native-private-copy', p.returncode == 0 and
                      ('#if FOAM_BOX_REP != %d' % number) in (work / 'provider.c').read_text())
            else:
                check(key + '/reject-unsupported-native-profile', rejected(p))
            if q == 3:
                check(key + '/folded', not re.search(r'\(BCall\s+(SFixBits|SFloBits)\b',
                                                    (work / 'provider.fm').read_text()))
            (work / 'wrapper.as').write_text('''#include "axllib"
#library Parameters "provider.ao"
import from Parameters, SingleInteger;
throughAlias(): SingleInteger == fixBits() + 7;
''')
            p = run(work, 'wrapper', [*flags(name), '-Q' + str(q), '-Fao', '-Ffm', 'wrapper.as'])
            check(key + '/wrapper', p.returncode == 0)
            if p.returncode == 0:
                isolated = work / 'isolated'; isolated.mkdir()
                shutil.copyfile(work / 'wrapper.ao', isolated / 'wrapper.ao')
                wrapper = (isolated / 'wrapper.ao').read_bytes()
                check(key + '/transitive-header', int.from_bytes(wrapper[12:14], 'little') == 7
                      and int.from_bytes(wrapper[20:24], 'little') == number)
                p = run(isolated, 'same', [*flags(name), '-Ffm=same.fm', 'wrapper.ao'])
                check(key + '/isolated-same-target', p.returncode == 0)
                p = run(isolated, 'opposite', [*flags(opposite), '-Ffm=opposite.fm', 'wrapper.ao'])
                check(key + '/isolated-reject-opposite', rejected(p))
            archive = subprocess.run([str(root / 'bin/uniar'), 'r', 'provider.al', 'provider.ao'],
                                     cwd=work, env=env, capture_output=True, text=True, timeout=90)
            check(key + '/archive', archive.returncode == 0)
            if archive.returncode == 0:
                (work / 'archive-client.as').write_text((work / 'wrapper.as').read_text().replace('provider.ao', 'provider.al'))
                p = run(work, 'archive-client', [*flags(name), '-Q' + str(q), '-Fao', 'archive-client.as'])
                check(key + '/archive-client', p.returncode == 0)
                if p.returncode == 0:
                    archived = (work / 'archive-client.ao').read_bytes()
                    check(key + '/archive-transitive-profile', int.from_bytes(archived[20:24], 'little') == number)
                    p = run(work, 'archive-opposite', [*flags(opposite), '-Ffm=archive-opposite.fm', 'archive-client.ao'])
                    check(key + '/archive-reject-opposite', rejected(p))
            for label, minor, profile in (('unknown-profile', 7, 3), ('old-minor', 6, number)):
                bad = bytearray(data)
                bad[12:14] = minor.to_bytes(2, 'little')
                bad[20:24] = profile.to_bytes(4, 'little')
                (work / (label + '.ao')).write_bytes(bad)
                p = run(work, label, [*flags(name), '-Ffm=bad.fm', label + '.ao'])
                check(key + '/reject-' + label, rejected(p))
            stripped = bytearray(data)
            stripped[20:24] = bytes(4)
            (work / 'stripped.ao').write_bytes(stripped)
            p = run(work, 'stripped', [*flags(opposite), '-Ffm=stripped.fm', 'stripped.ao'])
            check(key + '/reject-stripped-header', rejected(p))
            baseline = env.get('ALDOR_REP1_BASELINE')
            if baseline:
                old_env = dict(env, ALDORROOT=baseline)
                p = subprocess.run([str(Path(baseline) / 'bin/aldor'), '-Ffm=old.fm', 'provider.ao'],
                                   cwd=work, env=old_env, capture_output=True, text=True, timeout=90)
                (work / 'old-reader.out').write_text(p.stdout + p.stderr)
                check(key + '/old-reader-rejects', p.returncode != 0)
    ordinary = out / 'ordinary'; ordinary.mkdir()
    (ordinary / 'plain.as').write_text('#include "axllib"\nordinary(x: SingleInteger): SingleInteger == x;\n')
    copies = []
    for name in ('LoBox', 'NanBox'):
        p = run(ordinary, name, [*flags(name), '-Q0', '-Fao', 'plain.as'])
        check('ordinary/' + name, p.returncode == 0)
        if p.returncode == 0:
            copies.append((ordinary / 'plain.ao').read_bytes())
    check('ordinary/target-independent-bytes', len(copies) == 2 and copies[0] == copies[1])
    if copies:
        check('ordinary/old-floor', int.from_bytes(copies[0][12:14], 'little') == 0
              and int.from_bytes(copies[0][20:24], 'little') == 0)
    report = dict(results=results, commands=commands, artifact_dir=str(out))
    encoded = json.dumps(report, indent=2) + '\n'
    (out / 'results.json').write_text(encoded)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals = {k: sum(r[k] for r in results.values()) for k in ('passed', 'failed', 'skipped')}
    print('REP1 profile:', totals, 'artifacts=' + str(out), flush=True)
    return int(totals['failed'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())
