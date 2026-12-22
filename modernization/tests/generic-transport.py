#!/usr/bin/env python3
# generic-transport.py: Explicit typed Generic adaptation: separate AO,
# allocation and live GC.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Explicit typed Generic adaptation: separate AO, allocation and live GC."""
# Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
from string import Template
import subprocess
import sys
import tempfile
import time
from native_test_toolchain import cc_command, cxx_command, source_calling_flag
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from process_runner import run_bounded


def driver(fixtures, codes):
    names = {}
    for stem, exports in [('generic', []), ('wide', []), ('access', []),
                          ('acclient', ['accessWide', 'accessInt', 'resultWide']),
                          ('gpartial', ['partialInt', 'partialWide', 'wrapInt',
                                        'getInt', 'wrapWide', 'getWide', 'wrapRawInt',
                                        'getRawInt', 'wrapRawWide', 'getRawWide']),
                          ('rclient', ['adaptRecord', 'extractRecord']),
                          ('ainline', ['inlineInt', 'inlineWide', 'inlineMiddle']),
                          ('values', ['r'+n for n in ['Bool','Char','Byte','HInt','SInt','SFlo','DFlo','Bits1','Bits2','Bits4','Bits8','Bits16','Bits32','Bits64','Bits128']]),
                          ('client', ['wideAdapt', 'wideGet', 'wideRound',
                                      'wideNested', 'wideStored', 'integerAdapt',
                                      'integerGet', 'integerRound', 'adaptWide', 'extractWide',
                                      'adaptInteger', 'extractInteger']),
                          ('once', ['wideOnce', 'visitCount', 'integerSample'])]:
        code = codes[stem]
        for name in exports + [stem]:
            tail = r'(?:__\w*)?' if len(name) <= 12 else r'\w*'
            suffix = '_'+stem+'__'+re.escape(name[:12])+tail if name != stem else '_'+stem
            matches = re.findall(r'^extern FiClos (G_\w*'+suffix+r');', code, re.M)
            if len(matches) != 1:
                raise ValueError('expected one generated global for '+stem+'/'+name)
            names[name if name != stem else stem+'_init'] = matches[0]
    names['declarations'] = ','.join(names.values())
    record = re.findall(r'^extern FiWord (G_\w*_rclient__recordValue(?:__\w*)?);', codes['rclient'], re.M)
    if len(record) != 1:
        raise ValueError('expected one generated global for rclient/recordValue')
    names['recordValue'] = record[0]
    values = [0, 1, 2**64-1, 2**64, 2**127-1, 2**127, 2**128-1,
              2**100+17, (-2**100+9) % 2**128]
    rng = random.Random(0x52455031)
    values += [rng.getrandbits(128) for _ in range(64)]
    names['corpus'] = ',\n'.join('    {UINT64_C(%d),UINT64_C(%d)}' %
                                (v % 2**64, v >> 64) for v in values)
    scalar_checks = []
    integer_cases = {
        'Bool': ('FiBool', [0,1]), 'Char': ('FiChar', [0,1,127,128,255]),
        'Byte': ('FiByte', [0,1,127,128,255]),
        'HInt': ('FiHInt', [-32768,-1,0,1,32767]),
        'SInt': ('FiSInt', ['LONG_MIN',-1,0,1,'LONG_MAX']),
    }
    for n in [1,2,4,8,16,32,64]:
        integer_cases['Bits'+str(n)] = ('FiBits'+str(n), [0,1,2**(n-1),2**n-1])
    for name,(ctype,values) in integer_cases.items():
        symbol = names['r'+name]
        signature = r'static '+ctype+r' CF\d+_r'+name+r'\(FiEnv \w+, '+ctype+r' \w+\);'
        if not re.search(signature,codes['values']):
            raise ValueError('wrong native scalar signature '+name)
        literals = [str(v) if isinstance(v,str) or v<0 else 'UINT64_C(%d)' % v for v in values]
        scalar_checks.append('    { const '+ctype+' values[] = {'+','.join(literals)+'}; '
            'for(unsigned i=0;i<sizeof values/sizeof values[0];++i) '
            'CHECK((('+ctype+'(*)(FiEnv,'+ctype+'))'+symbol+'->prog->fun)('
            +symbol+'->env,values[i])==values[i]); }')
    for name,ctype,raw,encode,decode,values in [
        ('SFlo','FiSFlo','FiBits32','fiSFloFromBits32','fiBits32FromSFlo',
         [0,2**31,1,0x7fffff,0x800000,0x3f800001,0x7f7fffff,0x7f800000,0xff800000,0x7fc01234,0x7f801234,0xffc01234]),
        ('DFlo','FiDFlo','FiBits64','fiDFloFromBits64','fiBits64FromDFlo',
         [0,2**63,1,0xfffffffffffff,0x10000000000000,0x3ff0000000000001,0x7fefffffffffffff,0x7ff0000000000000,0xfff0000000000000,0x7ff8000000001234,0x7ff0000000001234,0xfff8000000001234])]:
        symbol=names['r'+name]
        if not re.search(r'static '+ctype+r' CF\d+_r'+name+r'\(FiEnv \w+, '+ctype+r' \w+\);', codes['values']):
            raise ValueError('wrong native floating signature '+name)
        scalar_checks.append('    { const '+raw+' values[] = {'+','.join('UINT64_C(%d)'%v for v in values)+'}; '
            'for(unsigned i=0;i<sizeof values/sizeof values[0];++i) '
            'CHECK('+decode+'((('+ctype+'(*)(FiEnv,'+ctype+'))'+symbol+'->prog->fun)('
            +symbol+'->env,'+encode+'(values[i])))==values[i]); }')
    names['scalar_checks']='\n'.join(scalar_checks)
    return Template((fixtures/'driver.c.in').read_text()).substitute(names)


def main():
    root, src = (Path(x).resolve() for x in sys.argv[1:3])
    fixtures = src/'modernization/tests/generic-transport'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='generic-transport-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='',
               PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    results, commands = {}, []
    started = time.monotonic()

    def check(name, ok, count=1):
        results[name] = dict(passed=count if ok else 0, failed=0 if ok else 1,
                             skipped=0, incomplete=0)
        if not ok:
            print('FAIL: '+name, flush=True)
        return ok

    def run(work, name, argv):
        argv = list(map(str, argv))
        begin = time.monotonic()
        try:
            p = run_bounded(argv, cwd=work, env=env, timeout=60)
            rc, so, se = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired as error:
            rc, so, se = 124, error.output or b'', error.stderr or b'timeout'
        except OSError as error:
            rc, so, se = 125, b'', str(error).encode()
        (work/(name+'.out')).write_bytes(so)
        (work/(name+'.err')).write_bytes(se)
        commands.append(dict(argv=argv, cwd=str(work), exit=rc,
                             seconds=time.monotonic()-begin))
        return rc, so.decode(errors='replace'), se.decode(errors='replace')

    def finish():
        totals = {key: sum(row[field] for row in results.values())
                  for key, field in [('PASS', 'passed'), ('FAIL', 'failed'),
                                     ('SKIP', 'skipped'), ('INCOMPLETE', 'incomplete')]}
        report = dict(results=results, totals=totals, commands=commands,
                      seconds=time.monotonic()-started, artifact_dir=str(out),
                      compiler_sha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest(),
                      runtime_sha256=hashlib.sha256((root/'lib/libfoam.a').read_bytes()).hexdigest())
        data = json.dumps(report, indent=2)+'\n'
        (out/'results.json').write_text(data)
        if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):
            Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(data)
        print('Generic transport: '+' '.join('%s=%d' % i for i in totals.items()))
        print('Artifacts: '+str(out))
        return int(totals['FAIL'] != 0 or totals['INCOMPLETE'] != 0)

    rc, symbols, _ = run(out, 'runtime-symbols', ['nm', '-g', root/'lib/libfoam.a'])
    profiles = set(re.findall(r'(?m)^[0-9a-fA-F]+ T _?fiBoxBits32_(LoBox|NanBoxU48)$', symbols))
    if not check('runtime/Box-profile', rc == 0 and len(profiles) == 1):
        return finish()
    box = '-DFOAM_BOX_REP='+('1' if profiles == {'LoBox'} else '2')
    for q in (0, 3):
        work = out/('Q'+str(q)); work.mkdir()
        consumer = work/'consumer'; consumer.mkdir()
        for stem, source in [('wide', src/'modernization/tests/datatype-int128.as'),
                             ('access', fixtures/'access.as'),
                             ('acclient', fixtures/'access-client.as'),
                             ('generic', src/'lib/aldorstd/src/base/generic-values.as'),
                             ('values', fixtures/'values.as'),
                             ('gpartial', fixtures/'partial-client.as'),
                             ('rclient', fixtures/'record-client.as'),
                             ('ainline', fixtures/'access-inline.as'),
                             ('client', fixtures/'client.as'), ('once', fixtures/'once.as')]:
            directory = consumer if stem not in ('generic', 'wide', 'access') else work
            shutil.copyfile(source, directory/(stem+'.as'))
            rc, so, se = run(directory, stem+'-generate', [root/'bin/aldor', '-Q'+str(q),'-Qno-del-assert',
                source_calling_flag(), *([] if stem=='ainline' else ['-Qno-inline']), '-Wcheck', '-Fao', '-Ffm', '-Fc', stem+'.as'])
            if not check('Q%d/%s/generation' % (q, stem), rc == 0 and not so and not se):
                return finish()
            if stem in ('generic', 'wide', 'access'):
                shutil.copyfile(work/(stem+'.ao'), consumer/(stem+'.ao'))
            else:
                shutil.copyfile(consumer/(stem+'.c'), work/(stem+'.c'))
        codes = {stem: (work/(stem+'.c')).read_text()
                 for stem in ('generic', 'wide', 'access', 'acclient', 'values', 'gpartial', 'rclient', 'ainline', 'client', 'once')}
        try:
            (work/'driver.c').write_text(driver(fixtures, codes))
        except (ValueError, KeyError) as error:
            (work/'driver-generation.err').write_text(str(error)+'\n')
            check('Q%d/driver-generation' % q, False)
            return finish()
        for stem in ('generic', 'wide', 'access', 'acclient', 'values', 'gpartial', 'rclient', 'ainline', 'client', 'once', 'driver'):
            rc, so, se = run(work, stem+'-C99', cc_command()+['-std=c99', '-pedantic-errors', '-g',
                '-O'+str(0 if q == 0 else 2), box, '-I'+str(root/'include'),
                '-c', stem+'.c', '-o', stem+'.o'])
            if not check('Q%d/%s/C99' % (q, stem), rc == 0 and not so and not se):
                return finish()
        rc, so, se = run(work, 'link', cxx_command()+['generic.o', 'wide.o', 'access.o', 'acclient.o', 'values.o', 'gpartial.o', 'rclient.o', 'ainline.o', 'client.o',
            'once.o', 'driver.o', root/'lib/libaldorstd.a', root/'lib/libaxllib.a',
            root/'lib/libfoam.a', root/'lib/libfoamlib.a', '-lm', '-o', 'program'])
        if not check('Q%d/link' % q, rc == 0 and not so and not se):
            return finish()
        rc, so, se = run(work, 'native', [work/'program'])
        match = re.fullmatch(r'GENERIC-REFERENCE PASS\nGENERIC PASS checks=(\d+) ordinary_bytes=0 wide_adapt_bytes=([1-9]\d*) extract_bytes=0 gc_cycles=5 source_adapt_bytes=(\d+) source_extract_bytes=(\d+) gc_source_extract_bytes=(\d+) partial_int_bytes=([1-9]\d*) partial_wide_bytes=([1-9]\d*) partial_raw_int_bytes=([1-9]\d*) partial_raw_wide_bytes=([1-9]\d*)\n', so)
        if not check('Q%d/native' % q, rc == 0 and match is not None and not se):
            return finish()
        check('Q%d/native-assertions' % q, True, int(match[1]))
        results['Q%d/native' % q].update(wide_adapt_bytes=int(match[2]),
            source_adapt_bytes=int(match[3]), source_extract_bytes=int(match[4]),
            gc_source_extract_bytes=int(match[5]), partial_int_bytes=int(match[6]),
            partial_wide_bytes=int(match[7]), partial_raw_int_bytes=int(match[8]),
            partial_raw_wide_bytes=int(match[9]))
        for stem, diagnostic in [('bad-adapt', 'argument count'),
                                 ('bad-extract', 'MachineNew Word'),
                                 ('bad-nominal', 'requires an expression of type'),
                                 ('bad-partial', 'requires an expression of type')]:
            shutil.copyfile(fixtures/(stem+'.as'), consumer/(stem+'.as'))
            rc, so, se = run(consumer, stem, [root/'bin/aldor', '-Q'+str(q),'-Qno-del-assert',
                                            '-Fao', '-Fc', stem+'.as'])
            check('Q%d/reject/%s' % (q, stem), rc > 0 and rc < 124 and
                  diagnostic in so+se and 'Program fault' not in so+se)
        shutil.copyfile(fixtures/'execution.as', consumer/'execution.as')
        rc, so, se = run(consumer, 'interpreter', [root/'bin/aldor', '-Q'+str(q),'-Qno-del-assert',
                                                '-Ginterp', 'execution.as'])
        check('Q%d/interpreter' % q, rc == 0 and so == 'GENERIC-REFERENCE PASS\nGENERIC-CONTROL PASS\n' and not se)
    return finish()


if __name__ == '__main__':
    raise SystemExit(main())
