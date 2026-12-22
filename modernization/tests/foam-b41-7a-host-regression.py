#!/usr/bin/env python3
# foam-b41-7a-host-regression.py: B41.7a: symbolic host queries, actual
# capabilities and typed providers.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.7a: symbolic host queries, actual capabilities and typed providers."""
import argparse
import json
import os
from pathlib import Path
from native_test_toolchain import sbcl_path, source_calling_flag
import re
import shlex
import shutil
import subprocess
import sys
import tempfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    args = ap.parse_args()
    root, src = args.build_root.resolve(), args.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='B41.7a-host-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), PYTHONDONTWRITEBYTECODE='1')
    cc = shlex.split(env.get('HOST_CC', '/usr/bin/clang'))
    cxx = shlex.split(env.get('HOST_CXX', '/usr/bin/clang++'))
    aldor = root/'bin/aldor'
    call = source_calling_flag()
    results, commands = {}, []

    def check(name, ok, count=1, reason=''):
        results[name] = dict(passed=count if ok else 0, failed=int(not ok), skipped=0, reason=reason)
        if not ok:
            print('FAIL '+name+': '+reason, flush=True)

    def run(name, argv, work=out):
        argv = list(map(str, argv))
        p = subprocess.run(argv, cwd=work, env=env, text=True, capture_output=True, timeout=300)
        (work/(name+'.out')).write_text(p.stdout)
        (work/(name+'.err')).write_text(p.stderr)
        commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
        return p

    # B41.7b: the optional CMM replacement header must implement the same
    # capability query without claiming that another collector is BDW.
    (out/'cmm-capability.cpp').write_text('#include "store.h"\nint main(){return stoUsesBdw()?1:0;}\n')
    p = run('cmm-capability-build',cxx+['-std=c++20',
        '-I'+str(src/'aldor/contrib/frisco/foam'),
        '-I'+str(src/'aldor/contrib/frisco/cmm'),'-I'+str(src/'aldor/src'),'-I'+str(root/'include'),
        'cmm-capability.cpp','-o','cmm-capability'])
    check('C/CMM/capability-build',not p.returncode,reason=p.stderr[-1800:])
    if not p.returncode:
        p = run('cmm-capability-execute',[out/'cmm-capability'])
        check('C/CMM/is-not-BDW',not p.returncode,reason=p.stdout+p.stderr)

    def test_fastpath(name, options):
        box = '2' if env.get('ALDOR_BOX_REP') == 'NanBox' else '1'
        p = run(name+'-build', cc+['-std=c99', *options, '-DFOAM_BOX_REP='+box,
            '-I'+str(src/'aldor/src'), '-I'+str(root/'include'),
            src/'modernization/tests/foam-b41-7a-fastpath.c',
            root/'lib/libfoam.a', '-lm', '-o', name])
        check('C/'+name+'/build', not p.returncode, reason=p.stderr[-1800:])
        if not p.returncode:
            p = run(name+'-execute', [out/name])
            m = re.fullmatch(r'(\d+) fast-path checks passed\n', p.stdout)
            check('C/'+name+'/Box-and-checked-kernel-equivalence', not p.returncode and bool(m),
                  int(m[1]) if m else 1, p.stdout+p.stderr)
            for invalid in ['tag', 'upper', 'lower', 'sdata', 'rptr', 'mleaf', 'mnode', 'reserved', 'zero']:
                traps = [run(name+'-'+mode+'-'+invalid, [out/name, mode+'-'+invalid])
                         for mode in ['old', 'new']]
                check('C/'+name+'/'+invalid+'/preserve-error',
                    all(p.returncode != 0 and p.returncode != 99 and
                        '(Aldor error) Halt' in p.stdout+p.stderr for p in traps) and
                    (traps[0].returncode,traps[0].stdout,traps[0].stderr) ==
                    (traps[1].returncode,traps[1].stdout,traps[1].stderr),
                    reason='\n'.join(p.stdout+p.stderr for p in traps))


    for optimization in ['-O0', '-O3']:
        name = 'environment'+optimization
        p = run(name+'-build', cc+['-std=c99', optimization, '-I'+str(src/'aldor/src'),
            '-I'+str(root/'include'), src/'modernization/tests/foam-b41-7a-environment.c',
            root/'lib/libfoam.a', '-lm', '-o', name])
        check('C/'+name+'/build', not p.returncode, reason=p.stderr[-1800:])
        if not p.returncode:
            p = run(name+'-execute', [out/name])
            m = re.fullmatch(r'(\d+) environment checks passed\n', p.stdout)
            check('C/'+name+'/legacy-uniform-effects-and-repeat-forcing', not p.returncode and bool(m),
                  int(m[1]) if m else 1, p.stdout+p.stderr)
            traps = []
            for mode in ['old', 'new']:
                p = run(name+'-trap-'+mode, [out/name, mode])
                # Without an installed Aldor exception handler, fiHalt routes
                # through fiRaiseException, which terminates before exit(29).
                traps.append((p.returncode, p.stdout, p.stderr))
                check('C/'+name+'/trap-'+mode, p.returncode != 0 and p.returncode != 99 and
                      'environment initializer trap' in p.stdout and '(Aldor error) Halt' in p.stdout+p.stderr,
                      reason=p.stdout+p.stderr)
            check('C/'+name+'/identical-trap-behavior', traps[0] == traps[1])

        test_fastpath('fastpath'+optimization,[optimization])

    # A module containing only the visible predicate must retain the original
    # representation-suffixed link dependency, even after downstream inlining.
    guard = out/'box-guard'; guard.mkdir()
    (guard/'probe.as').write_text('''#include "axllib"
import from MachineNew;
import MachineNewReferenceOperations from Builtin;
export { b7BoxPredicate: Box -> Bool; } to Foreign C;
b7BoxPredicate(x: Box): Bool == IsBoxInt32 x;
''')
    p = run('box-guard-generate', [aldor, call, '-laxllib', '-Q3', '-Fc', 'probe.as'], guard)
    check('C/Box-guard/generate', not p.returncode, reason=p.stdout+p.stderr)
    if not p.returncode:
        code = (guard/'probe.c').read_text()
        box = 'NanBox' if env.get('ALDOR_BOX_REP') == 'NanBox' else 'LoBox'
        symbol = 'fiBoxInt32_NanBoxU48' if box == 'NanBox' else 'fiBoxInt32_LoBox'
        check('C/Box-guard/visible-predicate-and-existing-anchor',
              'fiIsBoxInt32Inline(' in code and symbol+'(0L)' in code)
        base = cc+['-std=c99', '-O3', '-I'+str(root/'include')]
        for spelling, extra in [('default', []), ('symbolic', ['-DFOAM_BOX_REP=FOAM_BOX_'+box.upper()])]:
            p = run('box-guard-'+spelling, base+extra+['-c','probe.c','-o',spelling+'.o'], guard)
            check('C/Box-guard/'+spelling+'/compile', not p.returncode, reason=p.stderr[-1800:])
            if not p.returncode:
                p = run('box-guard-'+spelling+'-symbols', ['nm','-u',spelling+'.o'], guard)
                # Darwin nm -u can print just the name. GNU nm prefixes U.
                names = [line.split()[-1] for line in p.stdout.splitlines() if line.strip()]
                check('C/Box-guard/'+spelling+'/retained-link-reference',
                      not p.returncode and (symbol in names or '_'+symbol in names),
                      reason=p.stdout+p.stderr)
        wrong = '1' if box == 'NanBox' else '2'
        p = run('box-guard-mismatch', base+['-DFOAM_BOX_REP='+wrong,'-c','probe.c','-o','wrong.o'], guard)
        check('C/Box-guard/reject-opposite-header-encoding', p.returncode != 0 and
              'Generated Box encoding does not match' in p.stderr, reason=p.stderr[-1800:])
        (guard/'driver.c').write_text('''#include "probe.c"
int main(void) {
    const uint32_t bits[]={0,1,UINT32_MAX,UINT32_C(0x80000000),UINT32_C(0x7fffffff)};
    INIT__0_probe();
    for(unsigned i=0;i<sizeof(bits)/sizeof(*bits);++i) {
        FoamBoxWord box;
        if(foamBoxOfInt32Bits(bits[i],&box)!=FOAM_BOX_OK || !b7BoxPredicate(box))return 1;
    }
    FoamBoxWord other;
    if(foamBoxOfUData(0,&other)!=FOAM_BOX_OK || b7BoxPredicate(other))return 2;
    if(foamBoxOfIData(INT64_C(2147483648),&other)!=FOAM_BOX_OK || b7BoxPredicate(other))return 3;
    if(foamBoxOfIData(-INT64_C(2147483649),&other)!=FOAM_BOX_OK || b7BoxPredicate(other))return 4;
    return 0;
}
''')
        # Qualify the downstream LTO prerequisite independently; an actual
        # generated-program failure after this succeeds is a regression.
        (guard/'lto-prerequisite.c').write_text('int main(void){return 0;}\n')
        p = run('box-guard-lto-prerequisite', cc+['-std=c99','-O3','-flto',
                'lto-prerequisite.c','-o','lto-prerequisite'], guard)
        profiles = [('ordinary',['-O0'],[]), ('optimized',['-O3','-ffunction-sections','-fdata-sections'],
                    ['-Wl,-dead_strip' if sys.platform == 'darwin' else '-Wl,--gc-sections'])]
        if not p.returncode:
            profiles.append(('lto',['-O3','-flto'],['-flto']))
            test_fastpath('fastpath-LTO',['-O3','-flto'])
        else:
            results['C/Box-guard/LTO-prerequisite'] = dict(passed=0,failed=0,skipped=1,
                                                         reason=p.stderr[-1800:])
        opposite = Path(env['ALDOR_OPPOSITE_BOX_ROOT']) if env.get('ALDOR_OPPOSITE_BOX_ROOT') else None
        if opposite is None:
            if env.get('ALDOR_TEST_PAIRED_BOX_PENDING')!='1':
                results['C/Box-guard/opposite-runtime'] = dict(passed=0,failed=0,skipped=1,
                    reason='set ALDOR_OPPOSITE_BOX_ROOT for matched opposite-encoding link rejection')
            # During the matrix the matching opposite world may not exist yet.
            # rebuild.sh requires the real paired link checks after all builds.
        for name, options, link_options in profiles:
            p = run('box-guard-'+name+'-object', cc+['-std=c99',*options,'-I'+str(root/'include'),
                    '-c','driver.c','-o',name+'.o'], guard)
            check('C/Box-guard/'+name+'/object', not p.returncode, reason=p.stderr[-1800:])
            if p.returncode:
                continue
            p = run('box-guard-'+name+'-link', cc+[name+'.o',root/'lib/libaxllib.a',
                    root/'lib/libfoam.a','-lm',*link_options,'-o',name], guard)
            check('C/Box-guard/'+name+'/link', not p.returncode, reason=p.stderr[-1800:])
            if not p.returncode:
                p = run('box-guard-'+name+'-execute', [guard/name], guard)
                check('C/Box-guard/'+name+'/execute', not p.returncode, reason=p.stdout+p.stderr)
            if opposite is not None:
                p = run('box-guard-'+name+'-opposite', cc+[name+'.o',root/'lib/libaxllib.a',
                        opposite/'lib/libfoam.a','-lm',*link_options,'-o',name+'-opposite'], guard)
                check('C/Box-guard/'+name+'/reject-opposite-runtime', p.returncode != 0 and
                      symbol in p.stderr, reason=p.stderr[-1800:])

    p = run('metadata-build', cxx+['-std=c++20', '-O2', '-I'+str(src/'aldor/src'),
        src/'modernization/tests/foam-b41-7a-host.cpp', root/'lib/libascomp.a', '-lm', '-lz', '-o', 'metadata'])
    check('C/metadata/build', p.returncode == 0, reason=p.stderr[-1500:])
    if not p.returncode:
        p = run('metadata', [out/'metadata'])
        m = re.fullmatch(r'(\d+) symbolic host checks passed\n', p.stdout)
        check('C/symbolic-enum-signatures-unknown-target-buffer', not p.returncode and bool(m),
              int(m[1]) if m else 1, p.stdout+p.stderr)

    shutil.copyfile(src/'modernization/tests/foam-b41-7a-host.fm', out/'smoke.fm')
    p = run('neutral-ao', [aldor, '-Q3', '-Qcfold-new', '-Qpeep-new', '-Fao', '-Ffm=roundtrip.fm', 'smoke.fm'])
    check('C/neutral-AO/build', not p.returncode, reason=p.stdout+p.stderr)
    if not p.returncode:
        names = ['Host_Environment', 'Host_HasNativeIntegers', 'Host_HasGmpProvider', 'Host_UsesBdwGc']
        check('C/neutral-AO/queries-remain-symbolic', all(n in (out/'roundtrip.fm').read_text() for n in names))
        # An independent interpreter assertion checks its exact enum code.
        interp = out/'interpreter'; interp.mkdir()
        # These native64 acceptance roots use the BTree collector and do not
        # link the explicit GMP adapter into the interpreter executable.
        condition = ('(BCall BoolAnd (BCall SIntEQ (SInt 1) (Glo 1)) '
                     '(BCall BoolAnd (BCall BoolNot (Glo 2)) '
                     '(BCall BoolAnd (BCall BoolNot (Glo 3)) (BCall BoolNot (Glo 4)))))')
        text = (out/'smoke.fm').read_text().replace('(BCall SIntLT (SInt 0) (Glo 1))', condition)
        (interp/'smoke.fm').write_text(text)
        p = run('exact-environment', [aldor, '-Ginterp', 'smoke.fm'], interp)
        check('C/interpreter/exact-environment', not p.returncode, reason=p.stdout+p.stderr)
        p = run('C-generate', [aldor, call, '-Fc=generated.c', 'smoke.ao'])
        check('C/native/generate', not p.returncode, reason=p.stdout+p.stderr)
        if not p.returncode:
            code = (out/'generated.c').read_text()
            clos = re.search(r'extern FiClos (G_\w+_smoke);', code)[1]
            glos = {n: re.search(r'extern Fi\w+ (G_\w+_'+n+');', code)[1]
                    for n in ['environment', 'nativeIntegers', 'gmp', 'bdw']}
            (out/'driver.c').write_text('#include "generated.c"\nint main(void){'
                'INIT__0_smoke();((void(*)(FiEnv))'+clos+'->prog->fun)('+clos+'->env);return !('
                +glos['environment']+'==2 && !'+glos['nativeIntegers']+' && !'+glos['gmp']
                +' && '+glos['bdw']+'==fiHostUsesBdwGc());}\n')
            p = run('C-link', cc+['-std=c99', '-O3', '-I'+str(root/'include'), 'driver.c',
                root/'lib/libaxllib.a', root/'lib/libfoam.a', '-lm', '-o', 'native'])
            check('C/native/link', not p.returncode, reason=p.stderr[-1500:])
            if not p.returncode:
                p = run('C-execute', [out/'native'])
                check('C/native/environment-and-actual-capabilities', not p.returncode, reason=p.stdout+p.stderr)

        for label, target, ext, runtime, binary in [
            ('SBCL', 'common', 'lsp', 'foam_l.lsp', 'sbcl'),
            ('Guile', 'scheme', 'scm', 'foam_s.scm', 'guile')]:
            if not shutil.which(binary):
                required = env.get('ALDOR_PRIMITIVE_REQUIRE_LISP' if label == 'SBCL' else 'ALDOR_PRIMITIVE_REQUIRE_SCHEME') == '1'
                results['C/'+label+'/available'] = dict(passed=0, failed=int(required), skipped=int(not required), reason='optional runtime unavailable')
                continue
            p = run(label+'-generate', [aldor, '-S'+target, '-Flsp=generated.'+ext, 'smoke.ao'])
            check('C/'+label+'/generate', not p.returncode, reason=p.stdout+p.stderr)
            if p.returncode:
                continue
            filename = sbcl_path if label == 'SBCL' else str
            script = '(load '+json.dumps(filename(root/'lib'/runtime))+')\n(load '+json.dumps(filename(out/('generated.'+ext)))+')\n'
            if label == 'SBCL':
                script += '(in-package "FOAM-USER")\n(|CCall| |G-smoke|)\n(assert (and (= |G-environment| 3) |G-nativeIntegers| (not |G-gmp|) (not |G-bdw|)))\n'
                execute = [binary, '--noinform', '--script', 'driver.'+ext]
            else:
                script += '(|CCall| |G-smoke|)\n(unless (and (= |G-environment| 4) |G-nativeIntegers| (not |G-gmp|) |G-bdw|) (error "host query mismatch"))\n'
                # Unknown Scheme profiles must fail explicitly, never become false.
                script += '(set! effective-version (lambda () "unknown-profile"))\n(unless (catch #t (lambda () (|Host_HasNativeIntegers|) #f) (lambda args #t)) (error "unknown profile accepted"))\n'
                execute = [binary, '--no-auto-compile', '-s', 'driver.'+ext]
            (out/('driver.'+ext)).write_text(script)
            p = run(label+'-execute', execute)
            check('C/'+label+'/exact-environment-capabilities', not p.returncode, reason=(p.stdout+p.stderr)[-2000:])

    for q in [0, 3]:
        work = out/('Q'+str(q)); work.mkdir()
        shutil.copyfile(src/'modernization/tests/machine-new/host-environment.as', work/'host.as')
        p = run('aldor-generate', [aldor, call, '-laxllib', '-Q'+str(q), '-Qcfold-new', '-Qpeep-new',
            '-Qscalar-emit', '-Fc', '-Fao', '-Ffm', 'host.as'], work)
        check('C/Q'+str(q)+'/public-interface/compile', not p.returncode, reason=p.stdout+p.stderr)
        if p.returncode:
            continue
        (work/'driver.c').write_text('#include "foam_c.h"\nextern FiBits8 b7HostCode(void);'
            'extern FiBool b7Native(void),b7Gmp(void),b7Bdw(void),b7HostEnum(void);'
            'int main(void){fiInitialiseFpu();return !(b7HostCode()==2&&!b7Native()&&!b7Gmp()'
            '&&b7Bdw()==fiHostUsesBdwGc()&&b7HostEnum());}\n')
        p = run('aldor-link', cc+['-std=c99', '-O3', '-I'+str(root/'include'), 'host.c', 'driver.c',
            root/'lib/libaxllib.a', root/'lib/libfoam.a', '-lm', '-o', 'test'], work)
        check('C/Q'+str(q)+'/public-interface/link', not p.returncode, reason=p.stderr[-1500:])
        if not p.returncode:
            p = run('aldor-execute', [work/'test'], work)
            check('C/Q'+str(q)+'/public-interface/execution', not p.returncode, reason=p.stdout+p.stderr)

    negatives = {
        'wrong-result': 'import {Host__Environment:()->Bits16;} from Builtin; bad():Bits16==Host__Environment();',
        'wrong-argument': 'import {Host__Environment:Bits8->Bits8;} from Builtin; bad(x:Bits8):Bits8==Host__Environment(x);',
        'distinct-enum': 'bad(x:HostEnvironment):Bits8==x;',
    }
    for name, text in negatives.items():
        work = out/name; work.mkdir()
        (work/'bad.as').write_text('#include "axllib"\nimport from MachineNew;\n'+text+'\n')
        p = run('reject', [aldor, call, '-laxllib', '-Fao', 'bad.as'], work)
        check('C/reject/'+name, p.returncode != 0 and 'Error' in p.stdout, reason=p.stdout+p.stderr)

    payload = dict(step='B41.7a', scope='C host environment and capabilities', artifact=str(out),
        results=results, commands=commands,
        counts={k: sum(r[k] for r in results.values()) for k in ('passed', 'failed', 'skipped')})
    if env.get('ALDOR_TEST_PAIRED_BOX_PENDING')=='1' and not env.get('ALDOR_OPPOSITE_BOX_ROOT'):
        payload['deferred'] = ['opposite-runtime link rejection: required after the matrix has built both encodings']
    (out/'results.json').write_text(json.dumps(payload, indent=2))
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps(payload, indent=2))
    print('B41.7a host '+str(payload['counts'])+' artifacts '+str(out), flush=True)
    return bool(payload['counts']['failed'])


if __name__ == '__main__':
    raise SystemExit(main())
