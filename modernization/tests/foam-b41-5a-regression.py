#!/usr/bin/env python3
# foam-b41-5a-regression.py: B41.5a — Record Packing and Scalar Consumer
# Completion; executed regressions.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.5a — Record Packing and Scalar Consumer Completion; executed regressions."""
import argparse, importlib.util, json, os, re, shlex, subprocess, tempfile
from pathlib import Path
from native_test_toolchain import source_calling_flag


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def walk(tree):
    if isinstance(tree, list):
        yield tree
        for child in tree:
            yield from walk(child)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    tests = src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='B41.5a-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), PYTHONDONTWRITEBYTECODE='1',
               PATH=str(root/'toolbin')+os.pathsep+str(root/'bin')+os.pathsep+os.environ['PATH'])
    results, commands = {}, []

    def check(name, ok):
        results[name] = dict(passed=int(ok), failed=int(not ok), skipped=0)
        if not ok:
            print('FAIL '+name, flush=True)

    def run(name, argv, work=out):
        argv = list(map(str, argv))
        try:
            p = subprocess.run(argv, cwd=work, env=env, capture_output=True, text=True, timeout=180)
            rc, so, se = p.returncode, p.stdout, p.stderr
        except (OSError, subprocess.TimeoutExpired) as e:
            rc, so, se = 125, '', repr(e)
        (work/(name+'.out')).write_text(so)
        (work/(name+'.err')).write_text(se)
        commands.append(dict(argv=argv, cwd=str(work), exit=rc))
        return rc, so, se

    expected = ['Record(())', 'Record((SingleInteger))', 'Record((SingleInteger, String))',
                'Record((SingleInteger, String))', 'Record((Tuple(SingleInteger)))',
                'Record((Record((SingleInteger))))', 'Cross((SingleInteger, String))',
                'Union((SingleInteger, String))', 'RawRecord((SingleInteger, String))',
                'Named((SingleInteger, String))', 'B41.5a RECORDS PASS']
    parse = load('b415a_reader', tests/'foam-nonassoc-backend-regression.py').read_foam
    for q in (0, 3):
        for scalar, optimizers in (('legacy', 'old'), ('legacy', 'new'), ('modern', 'old'), ('modern', 'new')):
            key = f'records-Q{q}-{scalar}-{optimizers}'
            work = out/key
            work.mkdir()
            (work/'smoke.as').write_text((tests/'foam-b41-5-records.as').read_text())
            flags = [f'-Q{q}', source_calling_flag(), '-Qscalar-emit' if scalar=='modern' else '-Qno-scalar-emit',
                     '-Qcfold-new' if optimizers=='new' else '-Qno-cfold-new',
                     '-Qpeep-new' if optimizers=='new' else '-Qno-peep-new']
            rc, _, _ = run('compile', [root/'bin/aldor', *flags, '-Fao', '-Ffm=generated.fm', '-Fx=native', '-laxllib', 'smoke.as'], work)
            check(key+'/compile', rc==0)
            if rc:
                continue
            for mode, cmd in [('native', [work/'native']), ('interpreter', [root/'bin/aldor', *flags, '-Ginterp', '-laxllib', 'smoke.ao'])]:
                rc, so, _ = run(mode, cmd, work)
                check(key+'/'+mode, rc==0 and so.splitlines()==expected)
            # GCC cannot provide this installation's Clang musttail contract.
            # Exercise the same C99 program through the supported typed entry.
            rc, _, _ = run('gcc-generate',[root/'bin/aldor',*flags,'-Qno-musttail','-Fc=generated.c','smoke.ao'],work)
            check(key+'/GCC-C99-generation',rc==0)
            if rc==0:
                code = (work/'generated.c').read_text()
                closure = re.search(r'extern FiClos (G_\w+_smoke);',code)
                init = re.search(r'\b(INIT__0_smoke)\(void\)',code)
                check(key+'/GCC-entry',bool(closure and init))
                if closure and init:
                    (work/'driver.c').write_text('#include "generated.c"\nint main(void){FiBool ok=0;FiWord exn=0;fiInitialiseFpu();'+
                        init[1]+'();fiVoidBlock(ok,exn,((void(*)(FiEnv))'+closure[1]+'->prog->fun)('+closure[1]+'->env));return ok?0:1;}\n')
                    cc = shlex.split(os.getenv('HOST_GCC','/opt/local/bin/gcc-mp-14'))
                    rc, _, _ = run('gcc-compile',cc+['-std=c99','-O2','-I'+str(root/'include'),'-c','driver.c','-o','gcc.o'],work)
                    check(key+'/GCC-compile',rc==0)
                    if rc==0:
                        cxx = shlex.split(os.getenv('HOST_CXX','/usr/bin/clang++'))
                        rc, _, _ = run('gcc-link',cxx+['gcc.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','gcc-native'],work)
                        check(key+'/GCC-link',rc==0)
                        if rc==0:
                            rc, so, _ = run('gcc-execute',[work/'gcc-native'],work)
                            check(key+'/GCC-execution',rc==0 and so.splitlines()==expected)
            if q==0:
                tree = parse((work/'generated.fm').read_text())
                definitions = [x for x in walk(tree) if x[:1]==['Def'] and x[1][:1]==['Const'] and x[1][-1]=='recordName']
                check(key+'/unique-record-producer', len(definitions)==1)
                if definitions:
                    body = definitions[0][2][13]
                    calls = [x for x in walk(body) if x[:2]==['CCall', 'Word'] and x[2][-1]=='Record']
                    check(key+'/tuple-passed-directly', len(calls)==1 and calls[0][3][:2]==['Par','0'])
                    check(key+'/no-extra-array', not any(x[:1]==['ANew'] for x in walk(body)))
                    if scalar=='modern':
                        check(key+'/modern-runtime-counts', '(Decl Bits64' in (work/'generated.fm').read_text())

    # Extending a special tuple type exercises the separate runtime hash-count
    # producer, not only the reverse loop used to construct a domain name.
    for q in (0,3):
        for scalar in ('legacy','modern'):
            key = f'tuple-hash-Q{q}-{scalar}'
            work = out/key
            work.mkdir()
            (work/'smoke.as').write_text((tests/'foam-b41-5-tuple-hash.as').read_text())
            flags = [f'-Q{q}',source_calling_flag(),'-Qscalar-emit' if scalar=='modern' else '-Qno-scalar-emit','-Qcfold-new','-Qpeep-new']
            rc, _, _ = run('compile',[root/'bin/aldor',*flags,'-Fao','-Ffm=generated.fm','-Fx=native','-laxllib','smoke.as'],work)
            check(key+'/compile',rc==0)
            if rc:
                continue
            for mode,argv in [('native',[work/'native']),('interpreter',[root/'bin/aldor',*flags,'-Ginterp','-laxllib','smoke.ao'])]:
                rc, so, _ = run(mode,argv,work)
                check(key+'/'+mode,rc==0 and so.strip()=='TUPLE HASH PASS')
            if q==0 and scalar=='modern':
                text = (work/'generated.fm').read_text()
                check(key+'/forward-count-loop','BCall Nat64_EQ' in text and 'BCall Nat64_Add' in text)
                check(key+'/reverse-count-loop','BCall Nat64_Sub' in text)

    # Dynamic raw formats have a separately tested interpreter normalization
    # boundary. Record support must not be confused with RRFmt support.
    for q in (0,3):
        for scalar in ('legacy','modern'):
            key = f'raw-records-Q{q}-{scalar}'
            work = out/key
            work.mkdir()
            (work/'smoke.as').write_text((tests/'foam-b41-5-raw-records.as').read_text())
            flags = [f'-Q{q}',source_calling_flag(),'-Qscalar-emit' if scalar=='modern' else '-Qno-scalar-emit','-Qcfold-new','-Qpeep-new']
            rc, _, _ = run('compile',[root/'bin/aldor',*flags,'-Fao','-Fx=native','-laxllib','smoke.as'],work)
            check(key+'/compile',rc==0)
            if rc:
                continue
            rc, so, _ = run('native',[work/'native'],work)
            check(key+'/native',rc==0 and so.strip()=='B41.5a RAW RECORDS PASS')
            rc, so, se = run('interpreter',[root/'bin/aldor',*flags,'-Ginterp','-laxllib','smoke.ao'],work)
            check(key+'/interpreter',rc==0 and so.strip()=='B41.5a RAW RECORDS PASS')

    # Harvested historical dynamic Record(T) compilation witness, unchanged input.
    for q in (1, 3):
        for scalar in ('legacy', 'modern'):
            key = f'historical-t1024-Q{q}-{scalar}'
            work = out/key
            work.mkdir()
            (work/'smoke.as').write_bytes((src/'lib/axllib/test/t1024.as').read_bytes())
            flags = [f'-Q{q}', '-Qscalar-emit' if scalar=='modern' else '-Qno-scalar-emit', '-Qcfold-new', '-Qpeep-new']
            rc, _, _ = run('compile', [root/'bin/aldor', *flags, '-Fc=generated.c', 'smoke.as'], work)
            check(key, rc==0)

    # Isolated CSE observes repeated legacy expressions containing fixed Bits
    # literals before folding/copy propagation could conceal operand support.
    cxx = shlex.split(os.getenv('HOST_CXX', '/usr/bin/clang++'))
    driver = out/'driver'
    rc, _, _ = run('build', cxx+['-std=c++20','-O2','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),
                                  tests/'foam-b41-5.cpp',root/'lib/libascomp.a','-lm','-lz','-o',driver])
    check('driver/build', rc==0)
    if rc==0:
        for word, sint, expected in [(0,0,'SInt'),(0,64,'SInt'),(64,0,'SInt'),
                                     (16,16,'SInt'),(32,32,'Bits32'),(64,64,'Bits64'),
                                     (32,64,'SInt'),(128,64,'Bits64')]:
            cfg = out/f'word{word}-sint{sint}.conf'
            cfg.write_text(f'[model]\nfoam-word-bits = {word}\nfoam-sint-bits = {sint}\n')
            rc, so, _ = run(cfg.stem,[driver,'count-model',cfg,expected])
            check('synthetic-count-model/'+cfg.stem,rc==0 and '2 PASS 0 FAIL' in so)
        f = load('b415a_cases', tests/'foam-b41-3-cases.py')
        for w in (1,2,4,8,16,32,64,128):
            for changed in (False, True):
                key = f'CSE-Bits{w}-'+('mutation' if changed else 'same')
                work = out/key
                work.mkdir()
                expression = f'(BCall SIntPlus (Cast SInt (Glo 2)) (Cast SInt {f.bits(w,1)}))'
                body = f'(Set (Loc 0) {expression}) '
                if changed:
                    body += f'(Set (Glo 2) {f.bits(w,1)}) '
                body += f'(Set (Loc 1) {expression}) (Set (Glo 1) (Cast SInt (Loc 1)))'
                text = f.unit(body, locals='(Decl SInt "a" -1 4) (Decl SInt "b" -1 4)',
                              globals=f'(GDecl Bits{w} "input" -1 4 0 Foam)', definitions=f'(Def (Glo 2) {f.bits(w,0)})')
                (work/'input.fm').write_text(text)
                rc, so, _ = run('cse', [driver,'cse','input.fm','output.fm','3','modern','new','new'], work)
                check(key+'/audit', rc==0 and 'AUDIT 1' in so)
                if rc==0:
                    output = parse((work/'output.fm').read_text())
                    count = sum(x[:2]==['BCall','SIntPlus'] for x in walk(output))
                    check(key+'/structure', count==(2 if changed else 1))
    report = dict(step='B41.5a', results=results, commands=commands, artifact_dir=str(out))
    encoded = json.dumps(report, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.getenv('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals = {k:sum(v.get(k,0) for v in results.values()) for k in ('passed','failed','skipped','incomplete')}
    print(json.dumps(totals))
    print('Artifacts: '+str(out))
    return int(bool(totals['failed']))


if __name__=='__main__':
    raise SystemExit(main())
