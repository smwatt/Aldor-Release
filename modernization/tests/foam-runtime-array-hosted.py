#!/usr/bin/env python3
# foam-runtime-array-hosted.py: Build 42: real runtime-array initialization
# under structural hosted records.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build 42: real runtime-array initialization under structural hosted records.

This is an initialization witness, not a full hosted-library bootstrap. Never
replace production runtime operations with diagnostic adapters in this gate.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
from native_test_toolchain import sbcl_path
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
    fixtures = ap.add_mutually_exclusive_group()
    fixtures.add_argument('--machine-source', action='store_true', help='Dependency-minimal Tiny witness; preserve the original SingleInteger witness separately')
    fixtures.add_argument('--machine-new-source', action='store_true', help='MachineNew Nat64 client with its real separately compiled dependency')
    fixtures.add_argument('--extension-source', action='store_true', help='Domain extension preparation and its callable second stage')
    ap.add_argument('--record-mode', choices=['structural', 'typed'], default='structural',
                    help='Hosted ordinary record representation; neutral runtime AO is unchanged')
    args = ap.parse_args()
    sys.dont_write_bytecode = True
    root, src = args.build_root.resolve(), args.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='runtime-array-hosted-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), PYTHONDONTWRITEBYTECODE='1')
    results, commands = {}, []
    spec = importlib.util.spec_from_file_location('aldor_hosted_link', src/'hosted-link.py')
    hosted = importlib.util.module_from_spec(spec); spec.loader.exec_module(hosted)
    linker = None
    aldor = root/'bin/aldor'
    call = '-Qno-musttail' if env.get('ALDOR_CALLING_CONVENTION') == 'legacy' else '-Qmusttail'

    def check(label, okay, reason=''):
        results[label] = dict(passed=int(okay), failed=int(not okay), skipped=0,
                              incomplete=0, reason=reason)

    def run(label, argv, work):
        argv = list(map(str, argv))
        p = subprocess.run(argv, cwd=work, env=env, capture_output=True,
                           text=True, timeout=180)
        (work/(label+'.out')).write_text(p.stdout)
        (work/(label+'.err')).write_text(p.stderr)
        commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
        return p

    p = subprocess.run(['ar', 'p', str(root/'lib/libfoam.al'), 'runtime.ao'],
                       capture_output=True)
    check('runtime-AO/extract', p.returncode == 0 and bool(p.stdout))
    if p.returncode or not p.stdout:
        runtime = b''
    else:
        runtime = p.stdout
    # Build 42 policy: ordinary hosted record names describe layout, not identity.
    # Cross-module access preserves the same host object and mutation aliases.
    for host, ext, rt, binary in [('SBCL', 'lsp', 'foam_l.lsp', 'sbcl'),
                                 ('Guile', 'scm', 'foam_s.scm', 'guile')]:
        if not shutil.which(binary):
            continue  # Availability is counted below with the required policy.
        work = out/('structural-'+host); work.mkdir()
        filename = sbcl_path if host == 'SBCL' else str
        script = '(load '+json.dumps(filename(root/'lib'/rt))+')\n'
        if host == 'SBCL':
            script += '(in-package "FOAM-USER")\n'
        script += '(|RecDDecl| Left (value |SInt|))\n(|RecDDecl| Right (value |SInt|))\n'
        if host == 'SBCL':
            script += '''(let* ((x (|RNew| Left)) (alias x))
  (|SetRElt| Left value 0 alias 42)
  (assert (= (|RElt| Left value 0 x) 42))
  (assert (= (|RElt| Right value 0 x) 42)))
(format t "STRUCTURAL PASS~%")
'''
            argv = [binary, '--noinform', '--no-userinit', '--no-sysinit',
                    '--script', 'driver.'+ext]
        else:
            script += '''(let* ((x (|RNew| Left)) (alias x))
  (|SetRElt| Left value 0 alias 42)
  (unless (= (|RElt| Left value 0 x) 42) (error "alias lost"))
  (unless (= (|RElt| Right value 0 x) 42) (error "structural alias lost")))
(display "STRUCTURAL PASS\\n")
'''
            argv = [binary, '--no-auto-compile', '-s', 'driver.'+ext]
        (work/('driver.'+ext)).write_text(script)
        p = run('contract', argv, work)
        check(host+'/structural-layout-and-alias', p.returncode == 0 and
              'STRUCTURAL PASS' in p.stdout, (p.stdout+p.stderr)[-1500:])
    routine = env.get('ALDOR_TEST_LEVEL','full') == 'routine'
    # Q0 SingleInteger is the original lazy-linking regression; Q3 typed
    # MachineNew exercises optimized source lowering. Full retains the entire
    # independent profile/Q/host/mode qualification matrix.
    profiles = ['modern'] if routine else ['historical','modern']
    levels = [3 if args.machine_new_source else 0] if routine else [0,3]
    for mode in profiles:
        opts = ['-Qscalar-emit', '-Qcfold-new', '-Qpeep-new'] if mode == 'modern' else [
            '-Qno-scalar-emit', '-Qno-cfold-new', '-Qno-peep-new']
        for q in levels:
            label = mode+'/Q'+str(q)
            work = out/mode/('Q'+str(q)); work.mkdir(parents=True)
            fixture = ('foam-extension-initialization.as' if args.extension_source else
                       'foam-runtime-array-hosted-machine-new.as' if args.machine_new_source else
                       'foam-runtime-array-hosted-machine.as' if args.machine_source else 'foam-runtime-array-hosted.as')
            shutil.copyfile(src/'modernization/tests'/fixture, work/'smoke.as')
            p = run('generate', [aldor, call, '-Q'+str(q), *opts, '-Fao', '-Ffm', 'smoke.as'], work)
            check(label+'/source', p.returncode == 0, (p.stdout+p.stderr)[-1500:])
            if p.returncode or not runtime:
                continue
            foam = (work/'smoke.fm').read_text()
            if args.extension_source and q == 0:
                spec = importlib.util.spec_from_file_location('foam_reader', src/'modernization/tests/foam-nonassoc-backend-regression.py')
                reader = importlib.util.module_from_spec(spec); spec.loader.exec_module(reader)
                bodies = reader.program_bodies(reader.read_foam(foam))
                first = bodies.get('extend0', [])
                finish = bodies.get('extend1', [])
                params = next((x for x in finish if isinstance(x, list) and x[:2] == ['DDecl', 'Params']), [])
                def returned_closure(node):
                    return isinstance(node, list) and ((len(node) == 2 and node[0] == 'Return' and
                        isinstance(node[1], list) and node[1][:1] == ['Clos']) or any(returned_closure(x) for x in node))
                check(label+'/DomainFun-result-contract', len(first) > 3 and first[3] == 'Clos' and returned_closure(first))
                check(label+'/DomainFun-second-stage', len(finish) > 3 and finish[3] == 'NOp' and
                      len(params) == 4 and finish[-1] == ['Seq', ['Return', ['Values']]])
            schema = r'\(Decl SInt "size"[^)]*\)\s+\(Decl SInt "nsize"[^)]*\)\s+\(Decl Word "values"[^)]*\)'
            check(label+'/compiler-array-ABI', bool(re.search(schema, foam)) and
                  'rtAddStrings)' in foam and '(Cast Word ' in foam)
            p = run('roundtrip', [aldor, '-Q0', '-Ffm=roundtrip.fm', 'smoke.ao'], work)
            check(label+'/AO-preserves-array-ABI', p.returncode == 0 and
                  bool(re.search(schema, (work/'roundtrip.fm').read_text())))
            p = run('C99-lower', [aldor, call, '-Q0', '-Fc', 'smoke.ao'], work)
            check(label+'/C99/lower', p.returncode == 0)
            if not p.returncode:
                (work/'driver.c').write_text('#include "smoke.c"\n#include <stdio.h>\n'
                    'int main(void){fiInitialiseFpu();if(probe()!=42)return 1;'
                    'puts("NATIVE PROBE PASS");return 0;}\n')
                cc = shlex.split(env.get('HOST_CC', '/usr/bin/clang'))
                rep = '2' if env.get('ALDOR_BOX_REP') == 'NanBox' else '1'
                p = run('C99-link', [*cc, '-std=c99', '-O3', '-DFOAM_BOX_REP='+rep,
                    '-I'+str(root/'include'), 'driver.c', root/'lib/libaxllib.a',
                    root/'lib/libfoam.a', '-lm', '-o', 'native'], work)
                check(label+'/C99/link', p.returncode == 0, p.stderr[-1500:])
                if not p.returncode:
                    p = run('C99-execute', [work/'native'], work)
                    check(label+'/C99/initialization-and-value', p.returncode == 0 and
                          p.stdout == 'NATIVE PROBE PASS\n', (p.stdout+p.stderr)[-1500:])
            # Source interpretation removes its transient basename.ao; keep
            # that lifecycle separate from the AO used by the hosted controls.
            interp = work/'interpreter'; interp.mkdir()
            shutil.copyfile(work/'smoke.as', interp/'smoke.as')
            p = run('interpreter', [aldor, call, '-Q'+str(q), *opts, '-Ginterp', 'smoke.as'], interp)
            check(label+'/interpreter/initialization', p.returncode == 0,
                  (p.stdout+p.stderr)[-1500:])
            (work/'runtime.ao').write_bytes(runtime)
            # Resolve the real AO declaration closure for all source witnesses.
            # Definition loading is separate from the existing generated entry.
            try:
                if linker is None:
                    linker = hosted.HostedLinker(root, src, cache=os.environ.get('ALDOR_HOSTED_LINK_CACHE', root/'testout/hosted-link-cache'))
                plan = linker.resolve(work/'smoke.ao')
                hosted.write_json(work/'dependency-plan.json', plan)
                check(label+'/archive-link', True)
                if not (args.machine_source or args.machine_new_source or args.extension_source) and q == 0:
                    providers = [m for m in plan['discovered'] if m['id'] in plan['selected'] and
                                 m['archive'] == str(root/'lib/libaxllib.al') and m['member'] == 'sinteger.ao']
                    check(label+'/SingleInteger/real-provider', len(providers) == 1 and
                          any(e['consumer'] == plan['client'] and e['provider'] == providers[0]['id'] and
                              e['identity'] == ['Init', 'sinteger'] for e in plan['edges']))
                    # The same unchanged client must fail declaration resolution
                    # when the real provider is absent, before any host launch.
                    members = [m['ao'] for m in plan['discovered'] if m['id'] in plan['selected'] and
                               m['archive'] == str(root/'lib/libaxllib.al') and m['member'] != 'sinteger.ao']
                    missing = work/'without-sinteger.al'
                    p = run('archive-without-sinteger', [root/'bin/uniar', 'r', missing, *members], work)
                    check(label+'/SingleInteger/negative-archive', p.returncode == 0)
                    try:
                        linker.resolve(work/'smoke.ao', [missing])
                    except hosted.LinkError as error:
                        check(label+'/SingleInteger/missing-provider-rejected',
                              'Missing provider' in str(error) and 'sinteger' in str(error), str(error))
                    else:
                        check(label+'/SingleInteger/missing-provider-rejected', False, 'unexpected acceptance')
            except (hosted.LinkError, OSError, subprocess.SubprocessError) as error:
                check(label+'/archive-link', False, str(error))
                continue
            for host, binary in [('SBCL', 'sbcl'), ('Guile', 'guile')]:
                key = label+'/'+host
                if not shutil.which(binary):
                    required = env.get('ALDOR_PRIMITIVE_REQUIRE_LISP' if host == 'SBCL'
                                       else 'ALDOR_PRIMITIVE_REQUIRE_SCHEME') == '1'
                    results[key+'/available'] = dict(passed=0, failed=int(required),
                        skipped=int(not required), incomplete=0, reason='host unavailable')
                    continue
                for execution in ['source', 'compiled']:
                    subkey = key if execution == 'source' else key+'/compiled'
                    destination = work/(host+'-'+execution)
                    try:
                        prepared = linker.prepare(plan, host, destination,
                                                  args.record_mode, execution)
                        check(subkey+'/dependency-lowering', True)
                        # Probe is the original real Foreign-C export; its hosted
                        # closure is generated from the same unchanged AO program.
                        postlude = ('(assert (= (|CCall| |G-probe|) 42))' if host == 'SBCL'
                                    else '(unless (= (|CCall| |G-probe|) 42) (error "probe result"))')
                        driver = linker.driver(prepared, destination, postlude)
                        output = linker.execute(prepared, driver).decode('utf-8')
                        check(subkey+'/initialization', 'HOSTED INIT PASS' in output)
                    except (hosted.LinkError, OSError, subprocess.SubprocessError, UnicodeError) as error:
                        check(subkey+'/initialization', False, str(error))
    if linker is not None:
        commands.extend(linker.commands)
    totals = {key: sum(r[key] for r in results.values()) for key in
              ['passed', 'failed', 'skipped', 'incomplete']}
    data = dict(results=results, counts=totals, commands=commands, artifact=str(out),
        runtime_ao_sha256=hashlib.sha256(runtime).hexdigest(),
        compiler_sha256=hashlib.sha256(aldor.read_bytes()).hexdigest(),
        fixture='extension' if args.extension_source else 'machine-new' if args.machine_new_source else 'machine' if args.machine_source else 'SingleInteger',
        record_mode=args.record_mode,
        tested_profiles=profiles, tested_q_levels=levels,
        deferred=['full/stress: other profile/Q combinations; the selected real source client executes both hosts and both loading modes'] if routine else [],
        scope='Source initialization witness with production runtime AO; not full hosted-library bootstrap')
    encoded = json.dumps(data, indent=2)+'\n'; (out/'results.json').write_text(encoded)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Runtime-array hosted:', totals, 'artifacts', out, flush=True)
    return int(bool(totals['failed'] or totals['incomplete']))


if __name__ == '__main__':
    raise SystemExit(main())
