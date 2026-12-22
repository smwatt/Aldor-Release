#!/usr/bin/env python3
# foam-b41-7a-regression.py: B41.7a — byte-fill and real Aldor in-place
# multiplication regressions.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.7a — byte-fill and real Aldor in-place multiplication regressions."""
import importlib.util
import shutil
import argparse
import json
import os
from pathlib import Path
from native_test_toolchain import source_calling_flag
import re
import shlex
import subprocess
import tempfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='B41.7a-', dir=scratch))
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    cc = shlex.split(env.get('HOST_CC', '/usr/bin/clang'))
    cxx = shlex.split(env.get('HOST_CXX', '/usr/bin/clang++'))
    results, commands = {}, []

    def check(name, ok, count=1, reason=''):
        results[name] = dict(passed=count if ok else 0, failed=int(not ok), skipped=0, reason=reason)
        if not ok:
            print('FAIL '+name+': '+reason, flush=True)

    def run(name, argv, work=out, input=None):
        argv = list(map(str, argv))
        p = subprocess.run(argv, cwd=work, env=env, text=True, input=input, capture_output=True, timeout=300)
        (work/(name+'.out')).write_text(p.stdout)
        (work/(name+'.err')).write_text(p.stderr)
        commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
        return p

    p = run('memory-compile', cc+['-std=c99', '-O2', '-I'+str(src/'aldor/src'),
        '-c', src/'modernization/tests/foam-b41-7a-memory.c', '-o', 'memory.o'])
    check('A/memory/C99', p.returncode==0, reason=p.stderr[-1500:])
    if p.returncode==0:
        p = run('memory-link', cxx+['memory.o', root/'lib/libfoam.a', '-lm', '-o', 'memory'])
        check('A/memory/C-ABI-link', p.returncode==0, reason=p.stderr[-1500:])
        if p.returncode==0:
            p = run('memory-execute', [out/'memory'])
            m = re.fullmatch(r'(\d+) byte-fill cases passed\n', p.stdout)
            check('A/memory/values-boundaries-guards', p.returncode==0 and bool(m),
                  int(m[1]) if m else 1, reason=p.stdout+p.stderr)
    flags=['-std=c99','-O3','-I'+str(src/'aldor/src'),'-I'+str(root/'include')]
    for variant,extra in [('native',[]),('half-products',['-U__SIZEOF_INT128__'])]:
        p=run('product-'+variant,cc+flags+extra+[src/'modernization/tests/foam-b41-7a-product.c',root/'lib/libfoam.a','-lm','-o','product-'+variant])
        check('B/product/'+variant+'/build',p.returncode==0,reason=p.stderr[-1500:])
        if p.returncode==0:
            p=run('product-'+variant+'-execute',[out/('product-'+variant)])
            m=re.fullmatch(r'(\d+) product checks passed\n',p.stdout)
            check('B/product/'+variant+'/full-range',p.returncode==0 and bool(m),int(m[1])if m else 1,reason=p.stdout+p.stderr)
    spec=importlib.util.spec_from_file_location('multiply_oracle',src/'modernization/tests/foam-b41-7a-multiply-oracle.py')
    oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle);expected=oracle.write_cases(out)
    call = source_calling_flag()
    for q in [0,3]:
        work=out/('Q'+str(q));work.mkdir()
        for f,name in [('machine-new/mini-core.as','mini-core.as'),('machine-new/mini-bigint.as','mini-bigint.as'),('machine-new/mini-b41-7a-client.as','client.as'),('foam-b41-7a-multiply-driver.c','driver.c')]:
            shutil.copyfile(src/'modernization/tests'/f,work/name)
        good=True
        for stem in ['mini-core','mini-bigint','client']:
            opts=[call,'-laxllib','-Q'+str(q),'-Qscalar-emit','-Qcfold-new','-Qpeep-new']+(['-Qinline-all']if q==3 else[])
            p=run(stem+'-generate',[root/'bin/aldor',*opts,'-WTr+gf','-Fao','-Fc','-Ffm',stem+'.as'],work)
            check('B/Q'+str(q)+'/'+stem+'/compile',p.returncode==0,reason=p.stdout[-1200:]+p.stderr[-1200:]);good=good and p.returncode==0
            marker='*** Result of genfoam:\n'
            if marker in p.stdout:(work/(stem+'.before.fm')).write_text(p.stdout.split(marker,1)[1])
        if not good:continue
        if q==3:
            code=(work/'mini-core.c').read_text()
            small=re.search(r'\nCFU?\d+_multiplySmall\(.*?\n\}\n',code,re.S)
            check('B/Q3/mixed-product/one-result-no-span-records',bool(small) and
                  small[0].count('fiNARYNew(')==1 and 'fi0RecNew('not in small[0],
                  reason='mixed immediate/heap products must not allocate escaping span views')
        p=run('link',cc+flags+['mini-core.c','mini-bigint.c','client.c','driver.c',root/'lib/libaxllib.a',root/'lib/libfoam.a','-lm','-o','multiply'],work)
        check('B/Q'+str(q)+'/link',p.returncode==0,reason=p.stderr[-1500:])
        if p.returncode:continue
        p=run('execute',[work/'multiply'],work,input=(out/'cases.txt').read_text())
        m=re.fullmatch(r'(\d+) multiplication checks passed\n',p.stdout)
        check('B/Q'+str(q)+'/public-row-overwrite-accumulate-immutability-GC',p.returncode==0 and bool(m),int(m[1])if m else 1,reason=p.stdout+p.stderr)
        for case,message in [('capacity','mulLoop!: insufficient result capacity'),('overflow','DigitSpan: capacity overflow'),('subspan','MutableDigitSpan: subspan length'),('row','setAddSMul!: unequal spans')]:
            p=run(case,[work/'multiply',case],work)
            check('B/Q'+str(q)+'/refuse-'+case,p.returncode==2 and message in p.stdout,reason=p.stdout+p.stderr)
        p=run('assembly',cc+flags+['-S','mini-core.c','-o','mini-core.s'],work)
        check('B/Q'+str(q)+'/assembly',p.returncode==0,reason=p.stderr[-1500:])
        if q==3:
            # Execute the timing references on the same independent valid
            # corpus. Only row/set/aug are substituted; public BigInt products
            # remain Aldor controls. The references require validated spans.
            p=run('reference-driver',cc+flags+['-Db7Row=b7RefRow','-Db7Set=b7RefSet',
                '-Db7Aug=b7RefAug','-c','driver.c','-o','reference-driver.o'],work)
            check('B/references/driver-build',not p.returncode,reason=p.stderr[-1500:])
            if not p.returncode:
                for module in ['mini-core','mini-bigint','client']:
                    p=run('reference-'+module,cc+flags+['-c',module+'.c',
                        '-o','reference-'+module+'.o'],work)
                    if p.returncode:break
                check('B/references/generated-C99-build',not p.returncode,reason=p.stderr[-1500:])
                if p.returncode:continue
                for language,compiler,standard in [('c',cc,'-std=c99'),('cpp',cxx,'-std=c++20')]:
                    stem='b417a_'+language
                    (work/'reference-shim.c').write_text('''#include "foam_c.h"
#include <stdint.h>
#include <stdlib.h>
extern uint64_t @P@_row(uintptr_t,uint64_t,uintptr_t);
extern uintptr_t @P@_set_uniform(FiEnv,uintptr_t,uintptr_t,uintptr_t);
extern uintptr_t @P@_aug_uniform(FiEnv,uintptr_t,uintptr_t,uintptr_t);
uint64_t b7RefRow(FiWord r,uint64_t x,FiWord y){return @P@_row(r,x,y);}
void b7RefSet(FiWord r,FiWord x,FiWord y){if(@P@_set_uniform(NULL,r,x,y))abort();}
uint64_t b7RefAug(FiWord r,FiWord x,FiWord y){return @P@_aug_uniform(NULL,r,x,y);}
'''.replace('@P@',stem))
                    p=run('reference-'+language+'-build',compiler+[standard,*flags[1:],'-c',
                        src/('modernization/tests/foam-b41-7a-reference.'+language),
                        '-o','reference.o'],work)
                    check('B/reference/'+language+'/build',not p.returncode,reason=p.stderr[-1500:])
                    if p.returncode:continue
                    p=run('reference-'+language+'-shim',cc+flags+['-c','reference-shim.c',
                        '-o','reference-shim.o'],work)
                    if not p.returncode:
                        p=run('reference-'+language+'-link',cxx+['reference-driver.o',
                            'reference-shim.o','reference.o','reference-mini-core.o','reference-mini-bigint.o',
                            'reference-client.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',
                            '-lm','-o','reference-'+language],work)
                    check('B/reference/'+language+'/link',not p.returncode,reason=p.stderr[-1500:])
                    if p.returncode:continue
                    p=run('reference-'+language+'-execute',[work/('reference-'+language)],
                          work,input=(out/'cases.txt').read_text())
                    m=re.fullmatch(r'(\d+) multiplication checks passed\n',p.stdout)
                    check('B/reference/'+language+'/valid-corpus',not p.returncode and bool(m),
                          int(m[1])if m else 1,reason=p.stdout+p.stderr)
    # Read-only views deliberately export no mutation operation.
    work=out/'negative';work.mkdir()
    for stem in ['mini-core','mini-bigint']:shutil.copyfile(out/('Q3/'+stem+'.ao'),work/(stem+'.ao'))
    (work/'readonly.as').write_text('#include "axllib"\n#library MiniCore "mini-core.ao"\nimport from MiniCore,MachineNew,DigitSpan,Digit,Index;\nno(s:DigitSpan,i:Index,d:Digit):()==putDigit!(s,i,d);\n')
    p=run('readonly',[root/'bin/aldor',call,'-laxllib','-Fao','readonly.as'],work)
    check('B/read-only-view-rejects-mutation',p.returncode!=0 and 'putDigit!'in p.stdout and not re.search(r'No meaning for identifier .(?:Digit|Index|DigitSpan|MutableDigitSpan)',p.stdout),reason=p.stdout+p.stderr)
    payload = dict(step='B41.7a', scope='A byte-fill semantics; B full-width product and real Aldor multiplication',
        artifact=str(out), results=results, commands=commands,
        counts={k:sum(r[k] for r in results.values()) for k in ('passed','failed','skipped')})
    (out/'results.json').write_text(json.dumps(payload, indent=2))
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps(payload, indent=2))
    print('B41.7a '+str(payload['counts'])+' artifacts '+str(out), flush=True)
    return bool(payload['counts']['failed'])


if __name__=='__main__':
    raise SystemExit(main())
