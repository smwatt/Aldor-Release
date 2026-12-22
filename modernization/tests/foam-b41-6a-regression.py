#!/usr/bin/env python3
# foam-b41-6a-regression.py: B41.6a — Runtime Initialization and Category
# Lookup Timing.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.6a — Runtime Initialization and Category Lookup Timing.

Separate provider/client translation units are essential: same-unit category
queries do not exercise the lazy global-category wrapper. All output assertions
execute; structural checks distinguish declarations from real default demands.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
from native_test_toolchain import source_calling_flag
import re
import shlex
import shutil
import subprocess
import tempfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='B41.6a-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), PYTHONDONTWRITEBYTECODE='1',
               PATH=str(root/'toolbin')+os.pathsep+str(root/'bin')+os.pathsep+os.environ['PATH'])
    # Category semantics are the same under each supported native call profile.
    # GCC's typed fallback must not be tested by requesting Clang musttail.
    calling = source_calling_flag()
    results, commands = {}, []
    tests = src/'modernization/tests'
    spec = importlib.util.spec_from_file_location('runtime_no_gets', src/'aldor/lib/libfoam/runtime-no-gets.py')
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)

    def check(name, ok):
        results[name] = dict(passed=int(ok), failed=int(not ok), skipped=0)
        if not ok:
            print('FAIL '+name, flush=True)

    def run(name, argv, work):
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

    def walk(node):
        if isinstance(node, list):
            yield node
            for child in node:
                yield from walk(child)

    def bodies(text):
        unit = audit.read_foam(text)
        ds = next(x for x in unit[1][1:] if isinstance(x, list) and x[:2]==['DDecl','Consts'])
        names = {str(i): json.loads(x[2]) for i,x in enumerate(ds[2:])}
        return {names[d[1][1]]: d[2] for d in unit[2][1:]
                if d[0]=='Def' and d[1][0]=='Const' and d[2][0]=='Prog'}

    # The checker allows lookup implementation exports; rejects dependencies,
    # dynamic file loading, and malformed IR. No runtime semantic adapters.
    good = '(Unit (DFmt (DDecl LocalEnv (GDecl Clos "domainGetExport!" 0 4 0 Foam))) (DDef))'
    c = 'void INIT__0_runtime(void); void INIT__0_rtexns(void); fiFileInitializer("rtexns");'
    check('no-gets/implementation-allowed', not audit.audit(good, c))
    for name, foam, code in [
        ('imported-binding', good.replace('4 0 Foam','4 1 Foam'), c),
        ('initializer-binding', good.replace('4 0 Foam','4 1 Init'), c),
        ('file-load', good, c+'fiFileInitializer("axllib");'),
        ('dynamic-file-load', good, c+'fiFileInitializer(module);'),
        ('native-load', good, c+'INIT__0_axllib();')]:
        check('no-gets/reject-'+name, bool(audit.audit(foam, code)))
    try:
        audit.audit('(Unit', c)
        malformed = False
    except ValueError:
        malformed = True
    check('no-gets/reject-malformed', malformed)

    for q in (0, 3):
        w = out/f'lifecycle-Q{q}'
        w.mkdir()
        shutil.copyfile(tests/'foam-b41-6a-lifecycle.fm',w/'smoke.fm')
        flags = [f'-Q{q}', calling, '-Qcfold-new', '-Qpeep-new']
        rc, _, _ = run('compile',[root/'bin/aldor',*flags,'-Fx=native',
                              '-Fao','-Ffm=optimized.fm','-lfoamlib','-laxllib','smoke.fm'],w)
        check(f'lifecycle-Q{q}/compile',rc==0)
        if rc==0:
            rc, so, se = run('native',[w/'native'],w)
            check(f'lifecycle-Q{q}/23-runtime-assertions',rc==0 and not so and not se)
            iw=w/'interpreter'
            iw.mkdir()
            shutil.copyfile(w/'smoke.ao',iw/'smoke.ao')
            rc, so, se = run('interpreter',[root/'bin/aldor',*flags,'-Ginterp',
                                            '-lfoamlib','-laxllib','smoke.ao'],iw)
            check(f'lifecycle-Q{q}/23-interpreter-assertions',rc==0 and not so and not se)
    for q in (0, 3):
        w = out/f'tail-result-Q{q}'
        w.mkdir()
        shutil.copyfile(tests/'foam-b41-6a-tail-result.fm',w/'smoke.fm')
        rc, so, se = run('interpreter',[root/'bin/aldor',f'-Q{q}',calling,
                            '-Ginterp','smoke.fm'],w)
        check(f'tail-result-Q{q}/exactly-once',rc==0 and not so.strip() and not se.strip())

    for case in ('tree1', 'default5'):
      for q in (0, 3):
        w = out/f'{case}-Q{q}'
        w.mkdir()
        shutil.copyfile(src/'lib/axllib/test'/(case+'.as'),w/'smoke.as')
        expected = (src/'lib/axllib/testout'/(case+'.out')).read_text()
        if case=='tree1':
            # Its historical combined transcript starts with compiler warnings.
            # Here compare runtime output; the full AxlLib gate retains diagnostics.
            expected = expected[expected.index('#<d1:>'):]
        flags = [f'-Q{q}',calling,'-Qscalar-emit','-Qcfold-new','-Qpeep-new']
        rc, _, _ = run('compile',[root/'bin/aldor',*flags,'-Fao','-Fx=native',
                                  '-laxllib','smoke.as'],w)
        check(f'{case}-Q{q}/compile',rc==0)
        if rc==0:
            rc, so, _ = run('native',[w/'native'],w)
            check(f'{case}-Q{q}/native',rc==0 and so==expected)
            rc, so, _ = run('interpreter',[root/'bin/aldor',*flags,'-Ginterp',
                                          '-laxllib','smoke.ao'],w)
            check(f'{case}-Q{q}/interpreter',rc==0 and so==expected)

    # A local template must also work; imported wrappers must not conceal a
    # missing correction in the direct category path.
    for q in (0, 3):
        w = out/f'same-unit-Q{q}'
        w.mkdir()
        provider = (tests/'foam-b41-6a-provider.as').read_text()
        client = (tests/'foam-b41-6a-client.as').read_text()
        (w/'smoke.as').write_text(provider+'\nimport from Boolean, SingleInteger;\n'+
                                 client[client.index('probe(T:'):])
        flags = [f'-Q{q}',calling,'-Qscalar-emit','-Qcfold-new','-Qpeep-new']
        rc, _, _ = run('compile',[root/'bin/aldor',*flags,'-Fao','-Fx=native',
                                  '-laxllib','smoke.as'],w)
        check(f'same-unit-Q{q}/compile',rc==0)
        if rc==0:
            rc, so, _ = run('native',[w/'native'],w)
            check(f'same-unit-Q{q}/native',rc==0 and so=='false\n'*4+'7\n9\n7\n11\n13\n')
            rc, so, _ = run('interpreter',[root/'bin/aldor',*flags,'-Ginterp',
                                          '-laxllib','smoke.ao'],w)
            check(f'same-unit-Q{q}/interpreter',rc==0 and so=='false\n'*4+'7\n9\n7\n11\n13\n')

    for q in (0, 3):
      for scalar in ('historical', 'modern'):
       for new in (False, True):
        key = f'Q{q}-{scalar}-'+('new' if new else 'old')
        w = out/key
        w.mkdir()
        for unit, fixture in [('provider','provider'),('smoke','client')]:
            shutil.copyfile(tests/f'foam-b41-6a-{fixture}.as', w/(unit+'.as'))
        flags = [f'-Q{q}', calling, '-Qscalar-emit' if scalar=='modern' else '-Qno-scalar-emit',
                 '-Qcfold-new' if new else '-Qno-cfold-new', '-Qpeep-new' if new else '-Qno-peep-new']
        ready = True
        for unit in ('provider','smoke'):
            rc, _, _ = run(unit+'-generate', [root/'bin/aldor', *flags, '-Fao', '-Fc='+unit+'.c',
                               '-Ffm='+unit+'.fm', '-laxllib', unit+'.as'], w)
            check(key+'/'+unit+'-generate', rc==0)
            if rc:
                ready = False
                break
        if not ready:
            continue
        bs = bodies((w/'provider.fm').read_text())
        # Q0 proves generation itself no longer introduces the invalid demand.
        token = bs['Token']
        calls = [n for n in walk(token) if n[0]=='CCall' and isinstance(n[2],list) and n[2][0]=='Glo']
        check(key+'/declaration-no-lookup', not any(n[2][-1] in ('domainHash!','domainTestExport!',
                                'lazyForceImport','lazyGetExport!') for n in calls))
        default = bs['Defaulted']
        check(key+'/default-hash-retained', any(n[0]=='CCall' and isinstance(n[2],list)
                    and n[2][-1]=='domainHash!' for n in walk(default)))
        check(key+'/default-value-read-retained', any(n[0]=='Lex' and n[-1]=='seed' for n in walk(default))
                or any(n[0]=='Lex' and n[-1]=='seed' for b in bs.values() for n in walk(b)))
        code = (w/'smoke.c').read_text()
        g = re.search(r'extern FiClos (G_\w+_smoke);', code)
        check(key+'/entry', bool(g))
        if not g:
            continue
        driver = '#include "{code}"\nint main(void){{FiBool ok=0;FiWord exn=0;fiInitialiseFpu();INIT__0_smoke();fiVoidBlock(ok,exn,((void(*)(FiEnv)){g}->prog->fun)({g}->env));return ok?0:1;}}\n'
        expected = 'false\nfalse\nfalse\nfalse\n7\n9\n7\n11\n13\n'
        (w/'driver.c').write_text(driver.format(code='smoke.c',g=g[1]))
        cc = shlex.split(os.getenv('HOST_CC','/usr/bin/clang'))
        rep = '2' if os.getenv('ALDOR_BOX_REP')=='NanBox' else '1'
        for unit in ('provider','driver'):
            rc, _, _ = run(unit+'-compile', cc+['-std=c99','-O2','-DFOAM_BOX_REP='+rep,
                    '-I'+str(root/'include'),'-c',unit+'.c','-o',unit+'.o'], w)
            check(key+'/'+unit+'-compile', rc==0)
            ready = ready and rc==0
        if ready:
            rc, _, _ = run('link',[os.getenv('HOST_CXX','/usr/bin/clang++'),'provider.o','driver.o',
                    root/'lib/libaxllib.a',root/'lib/libfoam.a','-lm','-o','native'],w)
            check(key+'/link',rc==0)
            if rc==0:
                rc, so, _ = run('execute',[w/'native'],w)
                check(key+'/execute',rc==0 and so==expected)
        # Separate working directory avoids stale-output warnings. Loading a
        # single client executes it; a multi-file -Ginterp command does not.
        iw=w/'interpreter'
        iw.mkdir()
        for unit in ('provider','smoke'):
            shutil.copyfile(w/(unit+'.ao'),iw/(unit+'.ao'))
        rc, so, _ = run('interpreter',[root/'bin/aldor',*flags,'-Ginterp','-laxllib','smoke.ao'],iw)
        check(key+'/interpreter',rc==0 and so==expected)
        gcc = shlex.split(os.getenv('HOST_GCC','/opt/local/bin/gcc-mp-14'))
        if not shutil.which(gcc[0]):
            results[key+'/GCC'] = dict(passed=0,failed=0,skipped=1,
                                      reason='optional GCC C99 toolchain unavailable')
            continue
        ready = True
        for unit in ('provider','smoke'):
            rc, _, _ = run('gcc-'+unit+'-generate',[root/'bin/aldor',*flags,
                '-Qno-musttail','-Fc=gcc-'+unit+'.c',unit+'.ao'],w)
            check(key+'/GCC-'+unit+'-generate',rc==0)
            ready = ready and rc==0
        if not ready:
            continue
        (w/'gcc-driver.c').write_text(driver.format(code='gcc-smoke.c',g=g[1]))
        for unit in ('provider','driver'):
            rc, _, _ = run('gcc-'+unit+'-compile',gcc+['-std=c99','-O2',
                '-DFOAM_BOX_REP='+rep,'-I'+str(root/'include'),'-c','gcc-'+unit+'.c',
                '-o','gcc-'+unit+'.o'],w)
            check(key+'/GCC-'+unit+'-compile',rc==0)
            ready = ready and rc==0
        if ready:
            rc, _, _ = run('gcc-link',[os.getenv('HOST_CXX','/usr/bin/clang++'),
                'gcc-provider.o','gcc-driver.o',root/'lib/libaxllib.a',
                root/'lib/libfoam.a','-lm','-o','gcc-native'],w)
            check(key+'/GCC-link',rc==0)
            if rc==0:
                rc, so, _ = run('gcc-execute',[w/'gcc-native'],w)
                check(key+'/GCC-execute',rc==0 and so==expected)
    (out/'results.json').write_text(json.dumps(dict(results=results,commands=commands),indent=2)+'\n')
    target=os.getenv('ALDOR_PRIMITIVE_RESULT_FILE')
    if target:
        Path(target).write_text(json.dumps(dict(results=results),indent=2)+'\n')
    totals={k:sum(r[k]for r in results.values())for k in ('passed','failed','skipped')}
    print(json.dumps(totals),flush=True)
    print('Artifacts:',out,flush=True)
    return int(bool(totals['failed']))


if __name__=='__main__':
    raise SystemExit(main())
