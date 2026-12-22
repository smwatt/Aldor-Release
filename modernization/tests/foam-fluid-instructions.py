#!/usr/bin/env python3
# foam-fluid-instructions.py: Active interpreter invocation audit against
# the complete pinned pre-fluid source.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Active interpreter invocation audit against the complete pinned pre-fluid source.

Both compiler artifacts are built with Clang -O2 from complete, independent
source/header/archive sets. This machine-code oracle is usable for every native
world on Apple arm64; the surrounding tail gate tests the selected native CC.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tempfile
from instruction_compilers import build_compiler, prepare_baseline, verify_compiler


def select_baseline(root, src, environ):
    match = re.search(r'^boxing=([12])$', (root/'.aldor-build-profile').read_text(), re.M)
    if not match:
        raise ValueError('candidate has no verified boxing profile')
    prior = Path(environ['ALDOR_INSTRUCTION_BASELINE_ROOT']).resolve()
    if prior == root or (prior/'bin/aldor').is_file() and \
       hashlib.sha256((prior/'bin/aldor').read_bytes()).digest() == \
       hashlib.sha256((root/'bin/aldor').read_bytes()).digest():
        raise ValueError('baseline must be an independent predecessor')
    record = verify_compiler(prior, match.group(1), historical=True,
                             require_c_optimization=True)
    return prior, record


def validate_trace(process, path):
    if process.returncode or 'Traceback' in process.stdout+process.stderr or not path.is_file():
        raise ValueError('debugger did not produce a successful trace')
    rows = json.loads(path.read_text())
    if not rows or any(not all(k in row for k in ('pc', 'function', 'op', 'args')) for row in rows):
        raise ValueError('empty or malformed instruction trace')
    if 'count='+str(len(rows)) not in process.stdout:
        raise ValueError('trace count differs from debugger result')
    return rows


def fixture(tail,closed):
    call=lambda i: f'(CCall SInt (Clos (Env 0) (Const {i})))' if closed else f'(OCall SInt (Const {i}) (Env 0))'
    prog=lambda typ,body,locals_: f'(Prog 0 1 {typ} 0 0 0 0 0 (DDecl Params) (DDecl Locals {locals_}) (DFluid) (DEnv 4) (Seq {body}))'
    return f'''(Unit (DFmt (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init))
(DDecl Consts (Decl Prog "smoke" -1 4) (Decl Prog "target" -1 4) (Decl Prog "leaf" -1 4))
(DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv))
(DDef (Def (Const 0) {prog('NOp',f'(Set (Loc 0) {call(1)}) (If (BCall SIntEQ (Loc 0) (SInt 42)) 0) (BCall Halt (SInt 104)) (Label 0) (Return (Values))','(Decl SInt "result" -1 4)')})
(Def (Const 1) {prog('SInt',f'(Return {call(2) if tail else "(SInt 42)"})','')})
(Def (Const 2) {prog('SInt','(Return (SInt 42))','')})
(Def (Glo 0) (Clos (Env 0) (Const 0)))))'''



def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    args=ap.parse_args();root=args.build_root.resolve();src=args.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='fluid-instructions-',dir=scratch))
    results,commands,counts={},{},{}
    report=dict(results=results,counts=counts,commands=commands,artifact_dir=str(out),skipped=0,
                scope='active interpreter invocation with independent complete Clang -O2 compilers; selected native compiler remains covered by parent gate')
    env=dict(os.environ)
    env.pop('ALDOR_FINT_TAIL_STATS',None)
    def run(name,argv,work,installation,stats=False):
        argv=list(map(str,argv));e=dict(env,ALDORROOT=str(installation))
        if stats:e['ALDOR_FINT_TAIL_STATS']='1'
        p=subprocess.run(argv,cwd=work,env=e,capture_output=True,text=True,timeout=180)
        (work/(name+'.out')).write_text(p.stdout);(work/(name+'.err')).write_text(p.stderr)
        commands[str(work.relative_to(out))+'/'+name]=dict(argv=argv,cwd=str(work),exit=p.returncode,
            environment_overrides={'ALDORROOT':str(installation),**({'ALDOR_FINT_TAIL_STATS':'1'} if stats else {})})
        return p
    def record(name,ok):
        results[name]=bool(ok)
        if not ok:print(name+': FAIL',flush=True)
    def finish():
        encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
        if os.environ.get('ALDOR_INSTRUCTION_RESULT_FILE'):
            Path(os.environ['ALDOR_INSTRUCTION_RESULT_FILE']).write_text(encoded)
        print('Invocation instructions: PASS='+str(sum(results.values()))+' FAIL='+str(sum(not x for x in results.values()))+' SKIP='+str(report['skipped']))
        print('Instruction artifacts: '+str(out))
        return int(not all(results.values()))
    if platform.system()!='Darwin' or platform.machine()!='arm64':
        report.update(skipped=1,reason='Apple arm64 machine-code oracle inapplicable on this host')
        return finish()
    try:
        profile=(root/'.aldor-build-profile').read_text()
        match=re.search(r'^boxing=([12])$',profile,re.M)
        if not match:raise ValueError('candidate boxing profile missing')
        boxing=match.group(1)
        if env.get('ALDOR_INSTRUCTION_BASELINE_ROOT'):
            prior,prior_record=select_baseline(root,src,env)
        else:
            prior,prior_record=prepare_baseline(src,out/'pre-fluid',boxing)
        record('complete-pinned-pre-fluid-compiler',True)
        current,current_record=build_compiler(src,out/'candidate',boxing)
        verify_compiler(current,boxing,require_c_optimization=True)
        record('complete-source-matched-optimized-candidate',True)
        report.update(baseline_root=str(prior),current_root=str(current),
                      baseline_provenance=prior_record,candidate_provenance=current_record)
        binaries={'baseline':prior/'bin/aldor','current':current/'bin/aldor'}
        installations={'baseline':prior,'current':current}
        report['compiler_sha256']={k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in binaries.items()}
        record('independent-compiler-artifacts',len(set(report['compiler_sha256'].values()))==2)
        if not all(results.values()):return finish()
        for closed in (False,True):
            flavor='CCall' if closed else 'OCall'
            for version in ('baseline','current'):
                options=[] if version=='baseline' else ['-Qmusttail','-Qno-self-tail']
                for tail in (0,1):
                    name=flavor+'/'+version+'/'+str(tail)
                    work=out/(flavor+'-'+version+'-'+str(tail));work.mkdir()
                    (work/'smoke.fm').write_text(fixture(tail,closed))
                    shutil.copyfile(src/'modernization/tests/foam_fluid_instruction_trace.py',work/'foam_fluid_instruction_trace.py')
                    p=run('control',[binaries[version],*options,'-Ginterp','smoke.fm'],work,installations[version],True)
                    m=re.fullmatch(r'FINT tail transfers=(\d+) max-frames=(\d+) native-span=(\d+)\n',p.stderr)
                    ok=p.returncode==0 and not p.stdout and m and int(m[1])==tail and int(m[2])==2
                    record(name+'/actual-transfer-and-result',ok)
                    if not ok:return finish()
                    report.setdefault('execution_stats',{})[name]=list(map(int,m.groups()))
                    path=work/'trace.json'
                    if path.exists():raise ValueError('refusing a stale trace product')
                    p=run('trace',['lldb','--batch','-o','command script import foam_fluid_instruction_trace.py','-o','audit trace.json','-o','quit 0','--',binaries[version],*options,'-Ginterp','smoke.fm'],work,installations[version])
                    rows=validate_trace(p,path)
                    counts[name]=len(rows);record(name+'/trace',True)
            ordinary=counts[flavor+'/current/0']-counts[flavor+'/baseline/0']
            delta=counts[flavor+'/current/1']-counts[flavor+'/baseline/1']-ordinary
            report.setdefault('deltas',{})[flavor]=dict(ordinary=ordinary,tail_only=delta)
            record(flavor+'/ordinary-zero-additional',ordinary<=0)
            record(flavor+'/tail-at-most-two',delta<=2)
        objects=[]
        for version in ('baseline','current'):
            installation=installations[version]
            work=out/('C-'+version);work.mkdir();(work/'smoke.fm').write_text(fixture(1,True))
            # Old code predates the option. The current control explicitly uses
            # its historical C calling convention, with each compiler's OWN ABI.
            options=[] if version=='baseline' else ['-Qno-musttail']
            p=run('generate',[binaries[version],*options,'-Fc','smoke.fm'],work,installation)
            record('C99/'+version+'/generation',p.returncode==0 and not p.stdout+p.stderr)
            if not all(results.values()):return finish()
            p=run('object',['/usr/bin/clang','-std=c99','-pedantic-errors','-O2','-DFOAM_BOX_REP='+boxing,'-I'+str(installation/'include'),'-c','smoke.c','-o','smoke.o'],work,installation)
            record('C99/'+version+'/object',p.returncode==0 and not p.stderr)
            if p.returncode:return finish()
            run('disassemble',['/usr/bin/otool','-tvV','smoke.o'],work,installation)
            objects.append((work/'smoke.o').read_bytes())
        report['generated_C_object_sha256']=[hashlib.sha256(data).hexdigest() for data in objects]
        record('C99/identical-optimized-invocation-code',objects[0]==objects[1])
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as exc:
        report['reason']=str(exc);record('instruction-audit-completed',False)
    return finish()


if __name__=='__main__':raise SystemExit(main())
