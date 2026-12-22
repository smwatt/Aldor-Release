#!/usr/bin/env python3
# calling-convention-data-layout.py: D094O: call transport must preserve
# independently compiled FOAM data layout.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""D094O: call transport must preserve independently compiled FOAM data layout.

This acceptance regression deliberately does not
accept the experimental profile-dependent FiEnvCell enlargement as canonical.
"""
import json
import os
import shlex
from pathlib import Path
from native_test_toolchain import cxx_command
from musttail_support import native_profiles
import re
import shutil
import subprocess
import sys
import tempfile


def sexpr(text):
    tokens = iter(re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^()\s]+', text))
    def form(token):
        if token != '(':
            return token
        result = []
        for item in tokens:
            if item == ')':
                return result
            result.append(form(item))
        raise ValueError('unterminated FOAM')
    return form(next(tokens))


def captured_format(path):
    formats = sexpr(path.read_text())[1][1:]
    wanted = ['"answer"', '"left"', '"y"', '"x"']
    matches = [(i, f) for i, f in enumerate(formats)
               if f[:1] == ['DDecl'] and [d[2] for d in f[2:]] == wanted]
    if len(matches) != 1:
        raise ValueError('expected one captured four-field format: ' + str(path))
    return matches[0]


def main():
    root, src = (Path(s).resolve() for s in sys.argv[1:3])
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='calling-data-layout-', dir=scratch))
    profiles,capability=native_profiles(out)
    skipped_cases=[]
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='',
               PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    records, commands, cases, measurements = {}, [], {}, {}

    def check(name, ok):
        records[name] = bool(ok)
        print(name + ': ' + ('PASS' if ok else 'FAIL'), flush=True)

    def run(work, label, argv):
        argv = list(map(str, argv))
        try:
            p = subprocess.run(argv, cwd=work, env=env, capture_output=True,
                               timeout=60)
            rc, stdout, stderr = p.returncode, p.stdout, p.stderr
        except (OSError, subprocess.TimeoutExpired) as exc:
            rc, stdout, stderr = 125, b'', str(exc).encode()
        (work/(label+'.out')).write_bytes(stdout)
        (work/(label+'.err')).write_bytes(stderr)
        commands.append(dict(cwd=str(work), argv=argv, exit=rc))
        return rc, stdout, stderr

    libraries = [root/'lib/libaxllib.a', root/'lib/libfoam.a', root/'lib/libfoamlib.a', '-lm']
    for q in (0, 3):
        for provider in ('legacy','n3v2'):
            for consumer in ('legacy','n3v2'):
                name = f'Q{q}/{provider}/{consumer}'
                work = out/name.replace('/', '-')
                work.mkdir()
                cases[q, provider, consumer] = work
                valid = True
                for stem, profile in (('provider', provider), ('consumer', consumer)):
                    basename = 'provider' if stem == 'provider' else 'client'
                    shutil.copyfile(src/f'modernization/tests/environment-layout-{stem}.as', work/(basename+'.as'))
                    flag = '-Qmusttail' if profile == 'n3v2' else '-Qno-musttail'
                    rc, _, _ = run(work, basename+'-generate', [root/'bin/aldor', flag,
                        f'-Q{q}', '-Qinline-all', '-Fao', '-Ffm', '-Fc', basename+'.as'])
                    valid = valid and rc == 0
                    if rc:
                        continue
                    code = (work/(basename+'.c')).read_text()
                    selected = 'CFU' in code and 'fiMustTailAbiN3V2' in code
                    check(name+'/'+basename+'-actual-ABI', selected == (profile == 'n3v2'))
                    if profile=='n3v2' and capability['status']=='SKIP':continue
                    rc, _, _ = run(work, basename+'-compile', shlex.split(os.environ.get('HOST_CC','cc'))+[ '-std=c99',
                        '-pedantic-errors', '-g', '-O0', '-I'+str(root/'include'), '-c',
                        basename+'.c', '-o', basename+'.o'])
                    valid = valid and rc == 0
                if capability['status']=='SKIP' and 'n3v2' in (provider,consumer):
                    skipped_cases.append(name+'/native');continue
                if valid:
                    pcode, ccode = ((work/(n+'.c')).read_text() for n in ('provider', 'client'))
                    symbols = {n: re.search(r'^extern FiClos (G_\w+_'+n+');', c, re.M)[1]
                               for n, c in (('provider', pcode), ('client', ccode))}
                    answer = re.search(r'^extern FiClos (G_\w+_clientAnswer_*);', ccode, re.M)[1]
                    # Both profiles retain this exact typed FiWord(FiEnv) entry.
                    # Calling .fun avoids assuming mixed-profile musttail ABI compatibility.
                    driver = '#include "foam_c.h"\n#include <stdio.h>\n'
                    for stem, symbol in symbols.items():
                        driver += f'extern FiClos {symbol};\nextern int INIT__0_{stem}(void);\n'
                    driver += f'extern FiClos {answer};\nint main(void) {{ fiInitialiseFpu();'
                    for stem, symbol in symbols.items():
                        driver += f'INIT__0_{stem}(); ((void(*)(FiEnv)){symbol}->prog->fun)({symbol}->env);'
                    driver += ('for(int i=0;i<4;++i){ if(i==2)fiStoForceGC();'
                        f'FiWord v=((FiWord(*)(FiEnv)){answer}->prog->fun)({answer}->env);'
                        'if(v!=42){printf("wrong=%lu\\n",(unsigned long)v);return 1;}}'
                        'puts("42 repeated/GC");return 0;}\n')
                    (work/'driver.c').write_text(driver)
                    rc, _, _ = run(work, 'driver-compile', shlex.split(os.environ.get('HOST_CC','cc'))+[ '-std=c99',
                        '-pedantic-errors', '-I'+str(root/'include'), '-c', 'driver.c', '-o', 'driver.o'])
                    valid = rc == 0
                    if valid:
                        rc, _, _ = run(work, 'link', cxx_command()+[ 'driver.o',
                            'client.o', 'provider.o', *libraries, '-o', 'program'])
                        valid = rc == 0
                check(name+'/strict-C99-build', valid)
                if valid:
                    rc, stdout, _ = run(work, 'execute', [work/'program'])
                    check(name+'/values-repeat-GC', rc == 0 and stdout == b'42 repeated/GC\n')

    for q in (0, 3):
        for stem in ('provider', 'client'):
            a = cases[q, 'legacy', 'legacy']/(stem+'.fm')
            b = cases[q, 'n3v2', 'n3v2']/(stem+'.fm')
            check(f'Q{q}/{stem}/FOAM-profile-identity', a.read_bytes() == b.read_bytes())

    for provider, _provider_flag in profiles:
        for consumer, _consumer_flag in profiles:
            work = cases[3, provider, consumer]
            pidx, pfmt = captured_format(work/'provider.fm')
            cidx, cfmt = captured_format(work/'client.fm')
            check(f'Q3/{provider}/{consumer}/import-format-fields', pfmt[2:] == cfmt[2:])
            if consumer != 'legacy':
                continue
            for stem, idx in (('provider', pidx), ('client', cidx)):
                code = (work/(stem+'.c')).read_text()
                fmt = ('EnvFmt' if re.search(r'fi0New\(struct EnvFmt'+str(idx)+r'\s', code) else 'Fmt')+str(idx)
                probe = ('#include <stddef.h>\n#include <stdio.h>\n#include "'+stem+'.c"\n'
                    'struct CanonicalCaptured {FiClos answer;FiClos left;FiWord y;FiWord x;};\n'
                    'int main(void){printf("%lu %lu %lu %lu %lu %lu %lu %lu %lu %lu\\n",'
                    f'(unsigned long)sizeof(struct {fmt}),'
                    f'(unsigned long)offsetof(struct {fmt},X2_y),'
                    f'(unsigned long)offsetof(struct {fmt},X3_x),'
                    '(unsigned long)sizeof(struct _FiEnv),(unsigned long)sizeof(struct _FiClos),'
                    '(unsigned long)sizeof(struct _FiProg),(unsigned long)sizeof(FiEnvCell),'
                    '(unsigned long)sizeof(struct CanonicalCaptured),'
                    '(unsigned long)offsetof(struct CanonicalCaptured,y),'
                    '(unsigned long)offsetof(struct CanonicalCaptured,x));return 0;}\n')
                (work/'layout.c').write_text(probe)
                rc, _, _ = run(work, stem+'-layout-compile', shlex.split(os.environ.get('HOST_CC','cc'))+[ '-std=c99',
                    '-pedantic-errors', '-I'+str(root/'include'), '-c', 'layout.c', '-o', 'layout.o'])
                if rc == 0:
                    extra = ['provider.o'] if stem == 'client' else []
                    rc, _, _ = run(work, stem+'-layout-link', cxx_command()+[ 'layout.o',
                        *extra, *libraries, '-o', 'layout'])
                if rc == 0:
                    rc, stdout, _ = run(work, stem+'-layout-measure', [work/'layout'])
                check(provider+'/'+stem+'/layout-probe', rc == 0)
                if rc == 0:
                    values = list(map(int, stdout.split()))
                    measurements[provider, stem] = dict(zip(
                        ('bytes','y-byte-offset','x-byte-offset','FiEnv','FiClos','FiProg','FiEnvCell',
                         'canonical-bytes','canonical-y-byte-offset','canonical-x-byte-offset'), values))
    for stem in ('provider','client'):
        value=measurements.get(('legacy',stem),{})
        check(stem+'/legacy-canonical-layout',bool(value) and all(value[key]==value['canonical-'+key] for key in ('bytes','y-byte-offset','x-byte-offset')))
    if len(measurements) == 2:
        check('legacy/producer-consumer-byte-offset-agreement',measurements['legacy','provider']['y-byte-offset']==measurements['legacy','client']['y-byte-offset'])
    if len(measurements) == 4:
        for stem in ('provider', 'client'):
            # Comparing profiles alone would accept enlarging BOTH profiles.
            # Also require the established typed layout of these FOAM fields.
            canonical = all(all(measurements[profile, stem][key] ==
                                measurements[profile, stem]['canonical-'+key]
                                for key in ('bytes', 'y-byte-offset', 'x-byte-offset'))
                            for profile in ('legacy', 'n3v2'))
            check(stem+'/canonical-layout-profile-equivalence',
                  canonical and measurements['legacy', stem] == measurements['n3v2', stem])
        for profile in ('legacy', 'n3v2'):
            check(profile+'/producer-consumer-byte-offset-agreement',
                  measurements[profile, 'provider']['y-byte-offset'] == measurements[profile, 'client']['y-byte-offset'])

    for profile, flag in profiles:
        work = out/('salli-'+profile)
        work.mkdir()
        (work/'probe.as').write_text('#include "aldor"\n#include "aldorio"\nimport from Integer, TextWriter, Character;\nstdout << 42 << newline;\n')
        rc, _, _ = run(work, 'build', [root/'bin/aldor', flag, '-Q3', '-Fx=program', '-laldor', 'probe.as'])
        check('salli/'+profile+'/build', rc == 0)
        if rc == 0:
            rc, stdout, _ = run(work, 'execute', [work/'program'])
            check('salli/'+profile+'/values', rc == 0 and stdout == b'42\n')

    data = dict(results=records, commands=commands,
                measurements={p+'/'+s: v for (p, s), v in measurements.items()},
                artifact_dir=str(out), scope='Acceptance expectations; no representation-changing fix applied.')
    (out/'results.json').write_text(json.dumps(data, indent=2)+'\n')
    passed, failed = sum(records.values()), sum(not v for v in records.values())
    print(f'Calling-convention data layout: {passed} PASS / {failed} FAIL / {len(skipped_cases)} SKIP')
    print('Artifacts: '+str(out))
    return int(failed != 0)


if __name__ == '__main__':
    raise SystemExit(main())
