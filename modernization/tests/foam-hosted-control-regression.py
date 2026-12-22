#!/usr/bin/env python3
# foam-hosted-control-regression.py: Execute existing dynamic-scope/Protect
# oracles using installed hosted runtimes.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Execute existing dynamic-scope/Protect oracles using installed hosted runtimes.

The native/interpreter oracle remains foam-protect-scopes.py. This runner uses
its unchanged FOAM fixtures, including sentinel tuples and cleanup traces.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
from native_test_toolchain import sbcl_path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from process_runner import run_bounded

CASES = ('normal', 'nested-normal', 'nested-throw', 'cleanup-throw',
         'zero-results', 'one-result', 'two-zero-results', 'two-results', 'mixed-results',
         'void-catch-normal', 'void-catch-throw')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    ap.add_argument('--case', choices=CASES, action='append')
    ap.add_argument('--q-level', type=int, choices=(0,3), action='append')
    args = ap.parse_args()
    root, src = args.build_root.resolve(), args.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='hosted-control-', dir=scratch))
    specification = importlib.util.spec_from_file_location('protect_oracle', src/'modernization/tests/foam-protect-scopes.py')
    oracle = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(oracle)
    env = dict(os.environ, ALDORROOT=str(root), GUILE_AUTO_COMPILE='0', PYTHONDONTWRITEBYTECODE='1',
               PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    results, commands, matrix = {}, [], []

    def record(name, ok, executed=False):
        results[name] = dict(passed=int(ok), failed=int(not ok), skipped=0)
        print(name + ': ' + ('PASS' if ok else 'FAIL'), flush=True)
        return ok

    def run(work, label, argv):
        argv = list(map(str, argv))
        try:
            p = run_bounded(argv, cwd=work, env=env, text=True, timeout=60)
        except subprocess.TimeoutExpired as error:
            p = subprocess.CompletedProcess(argv,124,error.output or '',error.stderr or '')
        (work/(label+'.out')).write_text(p.stdout)
        (work/(label+'.err')).write_text(p.stderr)
        commands.append(dict(argv=argv,cwd=str(work),exit=p.returncode))
        return p

    runtimes = {'SBCL':shutil.which('sbcl'), 'Guile':shutil.which('guile')}
    for backend in runtimes:
        record(backend+'/available', bool(runtimes[backend]))
    for case in args.case or CASES:
      for q in args.q_level or (0,3):
        unit = out/(case+'-Q'+str(q));unit.mkdir()
        underlying={'void-catch-normal':'normal','void-catch-throw':'nested-throw'}.get(case,case)
        (unit/'smoke.fm').write_text(oracle.fixture(underlying,not case.startswith('void-catch-')))
        p = run(unit,'AO29-write',[root/'bin/aldor',f'-Q{q}','-Fao','-Ffm=roundtrip.fm','smoke.fm'])
        written = record(case+f'/Q{q}/text-and-binary-write',p.returncode==0 and (unit/'smoke.ao').is_file() and (unit/'roundtrip.fm').is_file())
        if written:
            p = run(unit,'text-read',[root/'bin/aldor','-Q0','-Fao=roundtrip.ao','roundtrip.fm'])
            record(case+f'/Q{q}/text-read',p.returncode==0 and (unit/'roundtrip.ao').is_file())
        for backend,option,ext in [('SBCL','-Scommon','lsp'),('Guile','-Sscheme','scm')]:
            work=unit/backend;work.mkdir()
            source=unit/'smoke.ao' if written else unit/'smoke.fm'
            generated=run(work,'generate',[root/'bin/aldor',option,'-Flsp=generated.'+ext,source])
            ready=record(case+f'/Q{q}/'+backend+'/generation',generated.returncode==0 and (work/('generated.'+ext)).is_file())
            for mode in ('source','compiled'):
                label=case+f'/Q{q}/'+backend+'/'+mode
                if not ready or not runtimes[backend]:
                    record(label,False);continue
                if backend=='SBCL':
                    text='(declaim (optimize (safety 3)))\n(load '+json.dumps(sbcl_path(root/'lib/foam_l.lsp'))+')\n'
                    if mode=='compiled':
                        text+='(multiple-value-bind (file warnings failure) (compile-file "generated.lsp" :output-file "generated.fasl") (declare (ignore warnings)) (when failure (error "FOAM compilation failed")) (load file))\n'
                    else:text+='(load "generated.lsp")\n'
                    text+='(in-package "FOAM-USER")\n(|CCall| |G-smoke|)\n(format t "HOSTED-CONTROL PASS~%")\n'
                    driver=work/(mode+'.lsp');driver.write_text(text)
                    argv=[runtimes[backend],'--noinform','--no-userinit','--no-sysinit','--script',sbcl_path(driver)]
                else:
                    text='(use-modules (system base compile))\n(load '+json.dumps(str(root/'lib/foam_s.scm'))+')\n'
                    if mode=='compiled':text+='(compile-file "generated.scm" #:output-file "generated.go" #:env (current-module))\n(load-compiled "generated.go")\n'
                    else:text+='(load "generated.scm")\n'
                    text+='(|CCall| |G-smoke|)\n(display "HOSTED-CONTROL PASS\\n")\n'
                    driver=work/(mode+'.scm');driver.write_text(text)
                    argv=[runtimes[backend],'--no-auto-compile','-s',driver]
                p=run(work,mode,argv);ok=p.returncode==0 and 'HOSTED-CONTROL PASS' in p.stdout
                record(label,ok,executed=True)
                instructions=['Fluid','Catch','Protect','CCall','Set','Glo','Return','Values','MFmt']
                if case in ('nested-throw','cleanup-throw','void-catch-throw'):
                    instructions.append('Throw')
                matrix.append(dict(case=case,optimization=q,backend=backend,mode=mode,executed=True,
                                   instructions_exercised=instructions,
                                   carriers_exercised=['Word','Bool','SInt']+(['DFlo']if case=='mixed-results'else []),
                                   status='PASS' if ok else 'FAIL',exit=p.returncode,artifact=str(work)))
    # An unresolved input tag must fail during generation, never turn into
    # executable text containing the historical unhandled! placeholder.
    for backend,option,ext in [('SBCL','-Scommon','lsp'),('Guile','-Sscheme','scm')]:
        work=out/('unsupported-'+backend);work.mkdir()
        source=oracle.fixture('normal').replace('(Set (Glo 1) (Word 0))',
                    '(Unimp "hosted diagnostic witness") (Set (Glo 1) (Word 0))',1)
        (work/'smoke.fm').write_text(source)
        p=run(work,'reject',[root/'bin/aldor','-Q0',option,'-Flsp=rejected.'+ext,'smoke.fm'])
        record(backend+'/unresolved-instruction-diagnostic',p.returncode!=0 and
               'unsupported hosted FOAM instruction Unimp' in p.stdout+p.stderr and
               'Program fault' not in p.stdout+p.stderr)
    for backend, options, diagnostic in [
        ('C99', ['-Fc=rejected.c'], 'unsupported C99 FOAM instruction Unimp'),
        ('interpreter', ['-Ginterp'], 'unsupported interpreter FOAM instruction Unimp')]:
        work=out/('unsupported-'+backend);work.mkdir()
        source=oracle.fixture('normal').replace('(Set (Glo 1) (Word 0))',
                    '(Unimp "native diagnostic witness") (Set (Glo 1) (Word 0))',1)
        (work/'smoke.fm').write_text(source)
        p=run(work,'reject',[root/'bin/aldor','-Q0',*options,'smoke.fm'])
        record(backend+'/unresolved-instruction-diagnostic',p.returncode!=0 and
               diagnostic in p.stdout+p.stderr and 'Program fault' not in p.stdout+p.stderr)
    report=dict(results=results,commands=commands,matrix=matrix,artifact_dir=str(out),
                compiler_sha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest(),
                runtime_scope='Installed runtime/support files only; unchanged independent native/interpreter fixture oracle')
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps(report,indent=2)+'\n')
    totals={k:sum(r[k]for r in results.values())for k in ('passed','failed','skipped')}
    print(f'Hosted control: {totals["passed"]} PASS / {totals["failed"]} FAIL / {totals["skipped"]} SKIP')
    print('Artifacts: '+str(out))
    return int(bool(totals['failed']))


if __name__=='__main__':raise SystemExit(main())
