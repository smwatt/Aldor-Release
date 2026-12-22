#!/usr/bin/env python3
# foam-b41-7a-provider-regression.py: B41.7a: separately selected portable,
# host-native and explicit GMP integers.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.7a: separately selected portable, host-native and explicit GMP integers."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
from native_test_toolchain import sbcl_path, source_calling_flag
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
    out = Path(tempfile.mkdtemp(prefix='B41.7a-provider-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), PYTHONDONTWRITEBYTECODE='1')
    cc = shlex.split(env.get('HOST_CC', '/usr/bin/clang'))
    aldor = root/'bin/aldor'
    call = source_calling_flag()
    tests = src/'modernization/tests'
    results, commands = {}, []

    def check(name, ok, count=1, reason=''):
        results[name] = dict(passed=count if ok else 0, failed=int(not ok), skipped=0, reason=reason)
        if not ok:
            print('FAIL '+name+': '+reason, flush=True)

    def skip(name, reason):
        results[name] = dict(passed=0, failed=0, skipped=1, reason=reason)

    def run(name, argv, work=out, input=None):
        argv = list(map(str, argv))
        p = subprocess.run(argv, cwd=work, env=env, text=True, input=input, capture_output=True, timeout=300)
        (work/(name+'.out')).write_text(p.stdout)
        (work/(name+'.err')).write_text(p.stderr)
        commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
        return p

    spec = importlib.util.spec_from_file_location('provider_oracle', tests/'foam-b41-7a-provider-oracle.py')
    oracle = importlib.util.module_from_spec(spec); spec.loader.exec_module(oracle)
    rows = oracle.cases(); data = oracle.c_input(rows)
    (out/'oracle.txt').write_text(data)
    (out/'oracle.json').write_text(json.dumps(rows, indent=2))
    # Explicit prefix means enabled provider, not a search for installed headers.
    gmp = Path(env['ALDOR_B41_GMP_PREFIX']) if env.get('ALDOR_B41_GMP_PREFIX') else None
    for q in [0, 3]:
        for provider in ['portable', 'gmp', 'native']:
            label = 'D/'+provider+'/Q'+str(q)
            if provider == 'gmp' and gmp is None:
                skip(label+'/explicit-provider', 'set ALDOR_B41_GMP_PREFIX to enable and link the focused provider')
                continue
            work = out/(provider+'-Q'+str(q)); work.mkdir()
            for f, name in [(provider+'-host-integer.as', 'integer-provider.as'),
                            (provider+'-host-integer.inc', 'integer-provider.inc'),
                            ('host-integer-client.as', 'client.as')]:
                shutil.copyfile(tests/'machine-new'/f, work/name)
            opts = [call, '-laxllib', '-Q'+str(q), '-Qscalar-emit', '-Qcfold-new', '-Qpeep-new']
            if q == 3:
                opts.append('-Qinline-all')
            modules = ['integer-provider', 'client']
            if provider == 'portable':
                shutil.copyfile(tests/'machine-new/mini-core.as', work/'mini-core.as')
                shutil.copyfile(tests/'machine-new/mini-bigint.as', work/'mini-bigint.as')
                shutil.copyfile(tests/'machine-new/mini-b41-7a-client.as', work/'inspect.as')
                modules = ['mini-core','mini-bigint', 'integer-provider', 'client', 'inspect']
            good = True
            for module in modules:
                p = run(module+'-generate', [aldor, *opts, '-Fao', '-Ffm',
                    *([] if provider == 'native' else ['-Fc']), module+'.as'], work)
                check(label+'/'+module+'/compile', not p.returncode, reason=(p.stdout+p.stderr)[-1800:])
                if p.returncode:
                    good = False; break
            if not good:
                continue
            if provider != 'native':
                if provider == 'portable' and q == 3:
                    code = (work/'client.c').read_text()
                    for operation in ['Add', 'Mul']:
                        body = re.search(r'\nCFU?\d+_b7IntegerRepeat'+operation+
                                         r'\([^;]*?\)\n\{.*?\n\}\n', code, re.S)
                        check(label+'/inline-immediate-'+operation.lower(), bool(body) and
                              all(name in body[0] for name in ['fiIsBoxIDataInline(', 'fiUnboxIDataInline(', 'fiTryBoxIDataInline(']),
                              reason='the real optimized repeat client must contain the full-range IData branch')
                    plain = work/'plain-Q3'; plain.mkdir()
                    for name in [m+'.as' for m in modules]+['integer-provider.inc']:
                        shutil.copyfile(work/name,plain/name)
                    plain_ok = True
                    for module in modules:
                        p = run('plain-'+module+'-generate', [aldor,
                            *[o for o in opts if o != '-Qinline-all'],
                            '-Fao','-Ffm','-Fc',module+'.as'], plain)
                        check(label+'/plain-Q3/'+module+'/compile', not p.returncode,
                              reason=(p.stdout+p.stderr)[-1800:])
                        plain_ok = plain_ok and not p.returncode
                    if plain_ok:
                        code = (plain/'client.c').read_text()
                        for operation in ['Add','Mul']:
                            body = re.search(r'\nCFU?\d+_b7IntegerRepeat'+operation+
                                             r'\([^;]*?\)\n\{.*?\n\}\n', code, re.S)
                            check(label+'/plain-Q3/inline-immediate-'+operation.lower(), bool(body) and
                                  all(name in body[0] for name in ['fiIsBoxIDataInline(', 'fiUnboxIDataInline(', 'fiTryBoxIDataInline(']),
                                  reason='ordinary Q3 must inline the full-range IData branch without inline-all')
                        p = run('plain-link',cc+['-std=c99','-O3','-I'+str(root/'include')]+
                            [m+'.c' for m in modules]+[tests/'foam-b41-7a-provider-driver.c',
                            root/'lib/libaxllib.a',root/'lib/libfoam.a','-lm','-o','provider'],plain)
                        check(label+'/plain-Q3/link',not p.returncode,reason=p.stderr[-1800:])
                        if not p.returncode:
                            p = run('plain-execute',[plain/'provider'],plain,data)
                            m = re.fullmatch(r'(\d+) provider checks passed\n',p.stdout)
                            check(label+'/plain-Q3/python-oracle-immutability-GC',not p.returncode and bool(m),
                                  int(m[1])if m else 1,(p.stdout+p.stderr)[-1800:])
                flags = ['-std=c99', '-O3', '-I'+str(root/'include')]
                extra = []
                if provider == 'gmp':
                    flags += ['-DGMP_PROVIDER', '-I'+str(gmp/'include')]
                    extra += [tests/'foam-b41-7a-gmp-provider.c', '-L'+str(gmp/'lib'), '-lgmp']
                p = run('link', cc+flags+[m+'.c' for m in modules]+[
                    tests/'foam-b41-7a-provider-driver.c', *extra,
                    root/'lib/libaxllib.a', root/'lib/libfoam.a', '-lm', '-o', 'provider'], work)
                check(label+'/link', not p.returncode, reason=p.stderr[-1800:])
                if not p.returncode:
                    p = run('execute', [work/'provider'], work, data)
                    m = re.fullmatch(r'(\d+) provider checks passed\n', p.stdout)
                    check(label+'/python-oracle-immutability-GC', not p.returncode and bool(m),
                        int(m[1]) if m else 1, (p.stdout+p.stderr)[-1800:])
                if provider == 'portable':
                    shutil.copyfile(tests/'machine-new/portable-host-integer-check.as', work/'check.as')
                    p = run('interpreter', [aldor, *opts, '-Ginterp', 'check.as'], work)
                    check(label+'/portable-interpreter', not p.returncode, reason=(p.stdout+p.stderr)[-1800:])
                continue

            p = run('reject-C-backend', [aldor, call, '-Fc=unsupported.c', 'integer-provider.ao'], work)
            check(label+'/reject-incompatible-C-backend', p.returncode != 0 and
                  'Foreign Lisp binding' in p.stdout and 'Compiler bug' not in p.stdout,
                  reason=(p.stdout+p.stderr)[-1800:])
            # Resolve the provider and the REAL axllib dependency closure. Q0
            # must exercise its generated domain initializer just as Q3 does.
            p = run('archive-provider', [root/'bin/uniar','r','libprovider.al','integer-provider.ao'], work)
            check(label+'/provider-archive', not p.returncode and not p.stderr)
            if p.returncode:continue
            spec = importlib.util.spec_from_file_location('hosted_link',src/'hosted-link.py')
            hl = importlib.util.module_from_spec(spec);spec.loader.exec_module(hl)
            linker = hl.HostedLinker(root,src,cache=os.environ.get('ALDOR_HOSTED_LINK_CACHE',out/'hosted-cache'))
            try:
                plan=linker.resolve(work/'client.ao',archives=[root/'lib/libaxllib.al',work/'libprovider.al'])
            except hl.LinkError as error:
                check(label+'/dependency-closure',False,reason=str(error));continue
            entries = ' '.join('(%d %d %d %d)' % (r['op'], r['a'], r['b'], r['value']) for r in rows)
            for host,binary in [('SBCL','sbcl'),('Guile','guile')]:
                if not shutil.which(binary):
                    required=env.get('ALDOR_PRIMITIVE_REQUIRE_LISP' if host=='SBCL' else 'ALDOR_PRIMITIVE_REQUIRE_SCHEME')=='1'
                    check(label+'/'+host+'/available',False,reason='required runtime absent') if required else skip(label+'/'+host+'/available','optional runtime absent')
                    continue
                for mode in ('source','compiled'):
                    directory=work/(host+'-'+mode)
                    try:
                        prepared=linker.prepare(plan,host,directory,execution=mode)
                        if q==3:
                            client=next(m for m in prepared['modules'] if m['id']==plan['client'])
                            code=Path(client['source']).read_text()
                            check(label+'/'+host+'/'+mode+'/native-arithmetic-source',
                                  '(+ ' in code and '(* ' in code and 'Chain64' not in code and 'IsBoxInt32' not in code)
                        if host=='SBCL':
                            verify='(assert (|CCall| |G-b7IntegerProviderReady|)) (let ((v (make-array '+str(len(rows))+'))) (loop for row in \''+'('+entries+') for i from 0 do (destructuring-bind (op a b expected) row (setf (aref v i) (case op (0 (|CCall| |G-b7IntegerMake| a)) (1 (|CCall| |G-b7IntegerAdd| (aref v a) (aref v b))) (2 (|CCall| |G-b7IntegerMul| (aref v a) (aref v b))))) (assert (= (aref v i) expected)))))'
                            provider=tests/'foam-b41-7a-native-provider.lsp'
                        else:
                            verify='(unless (|CCall| |G-b7IntegerProviderReady|) (error "native provider unavailable")) (let ((v (make-vector '+str(len(rows))+')) (i 0)) (for-each (lambda (row) (let* ((op (list-ref row 0)) (a (list-ref row 1)) (b (list-ref row 2)) (expected (list-ref row 3)) (value (case op ((0) (|CCall| |G-b7IntegerMake| a)) ((1) (|CCall| |G-b7IntegerAdd| (vector-ref v a) (vector-ref v b))) ((2) (|CCall| |G-b7IntegerMul| (vector-ref v a) (vector-ref v b)))))) (vector-set! v i value) (unless (= value expected) (error "native arithmetic mismatch" i)) (set! i (+ i 1)))) \''+'('+entries+')))'
                            provider=tests/'foam-b41-7a-native-provider.scm'
                        driver=linker.driver(prepared,directory,verify)
                        # These are the explicit Foreign Lisp definitions from
                        # the original provider contract, loaded after the real
                        # kernel/adapter and before generated modules. They do
                        # not replace domain/runtime functions or loader guards.
                        lines=driver.read_text().splitlines(True)
                        filename = sbcl_path if host == 'SBCL' else str
                        lines.insert(2,'(load '+json.dumps(filename(provider))+')\n')
                        driver.write_text(''.join(lines))
                        hl.write_json(directory/'foreign-provider.json',dict(path=str(provider),sha256=hl.digest(provider)))
                        output=linker.execute(prepared,driver)
                        check(label+'/'+host+'/'+mode+'/real-public-client',output==b'HOSTED INIT PASS\n',len(rows)+1,
                              'full dependency closure; see '+str(directory))
                    except (hl.LinkError,OSError,subprocess.SubprocessError) as error:
                        check(label+'/'+host+'/'+mode+'/real-public-client',False,reason=str(error))
            commands.extend(linker.commands)

    if gmp is not None:
        for q in [0, 3]:
            work = out/('provider-types-Q'+str(q)); work.mkdir()
            inputs = [(out/('portable-Q'+str(q))/'mini-core.ao', 'mini-core.ao'),
                      (out/('portable-Q'+str(q))/'mini-bigint.ao', 'mini-bigint.ao'),
                      (out/('gmp-Q'+str(q))/'integer-provider.ao', 'gmp-provider.ao')]
            if not all(p.is_file() for p, _ in inputs):
                check('D/provider-types/Q'+str(q)+'/prerequisites', False,
                      reason='provider compilation failed; no type-isolation evidence')
                continue
            for path, name in inputs:
                shutil.copyfile(path, work/name)
            (work/'reject.as').write_text('''#include "axllib"
#library Portable "mini-bigint.ao"
#library Gmp "gmp-provider.ao"
import from Portable, Gmp;
wrongProvider(x: MiniBigInt): GmpHostInteger == x;
''')
            p = run('reject-provider-substitution', [aldor, call, '-laxllib', '-Fao', 'reject.as'], work)
            check('D/provider-types/Q'+str(q)+'/reject-substitution-from-AO',
                  p.returncode != 0 and 'Compiler bug' not in p.stdout+p.stderr and
                  'GmpHostInteger' in p.stdout+p.stderr and 'MiniBigInt' in p.stdout+p.stderr,
                  reason=(p.stdout+p.stderr)[-1800:])

    payload = dict(step='B41.7a', scope='D native/portable/GMP provider execution, not fast-path inlining acceptance',
        artifact=str(out), results=results, commands=commands,
        counts={k: sum(r[k] for r in results.values()) for k in ('passed', 'failed', 'skipped')})
    (out/'results.json').write_text(json.dumps(payload, indent=2))
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps(payload, indent=2))
    print('B41.7a providers '+str(payload['counts'])+' artifacts '+str(out), flush=True)
    return bool(payload['counts']['failed'])


if __name__ == '__main__':
    raise SystemExit(main())
