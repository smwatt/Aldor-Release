#!/usr/bin/env python3
# foam-b41-1-regression.py: B41.1 semantic foundation and separately
# labelled legacy defect witnesses.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.1 semantic foundation and separately labelled legacy defect witnesses."""
import argparse
import csv
import importlib.util
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile

def save_text_evidence(work,name,stream,data):
    """Keep original bytes even when a diagnostic producer violates UTF-8."""
    path=work/(name+'.'+stream+'.bin');path.write_bytes(data)
    try:return data.decode('utf-8'),None
    except UnicodeDecodeError as error:
        context=data[max(0,error.start-8):error.end+8].hex()
        return data.decode('utf-8','backslashreplace'),f'{path}: invalid UTF-8 at byte {error.start}; context={context}'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build_root',type=Path);p.add_argument('source_root',type=Path)
    a=p.parse_args();root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='B41.1-',dir=scratch))
    commands=[];results={};observations={};evaluations={};env=dict(os.environ,ALDORROOT=str(root))
    def check(name,ok,count=1,reason=''):
        results[name]=dict(passed=count if ok else 0,failed=int(not ok),skipped=0,reason=reason)
        if not ok:print('FAIL '+name,flush=True)
    def run(name,args,work=out):
        args=list(map(str,args))
        decoding_errors=[]
        try:
            r=subprocess.run(args,cwd=work,env=env,capture_output=True,timeout=180)
            rc=r.returncode
            so,stdout_error=save_text_evidence(work,name,'stdout',r.stdout)
            se,stderr_error=save_text_evidence(work,name,'stderr',r.stderr)
            decoding_errors=[e for e in (stdout_error,stderr_error) if e]
            check(name+'/text-encoding',not decoding_errors,reason='; '.join(decoding_errors))
        except (OSError,subprocess.TimeoutExpired) as e:rc,so,se=125,'',repr(e)
        (work/(name+'.out')).write_text(so);(work/(name+'.err')).write_text(se)
        commands.append(dict(name=name,argv=args,cwd=str(work),returncode=rc))
        return (125 if decoding_errors else rc),so,se
    cxx=shlex.split(os.getenv('HOST_CXX','/usr/bin/clang++'))
    common=['-std=c++20','-O2','-I'+str(src/'aldor/src'),'-I'+str(root/'include')]
    for name,file in [('semantics','foam-b41-1.cpp'),('optimizer','foam-scalar-optimizer.cpp')]:
        rc,_,_=run(name+'-build',cxx+common+[src/'modernization/tests'/file,root/'lib/libascomp.a','-lm','-lz','-o',out/name])
        check(name+'/build',rc==0)
        if rc:continue
        if name=='semantics':
            rc,so,_=run(name,[out/name]);check('semantic-execution',rc==0)
            for line in so.splitlines():
                words=line.split()
                if len(words)==3 and words[0]=='EVAL':evaluations[int(words[1])]=words[2]
                if len(words)==3 and words[0]=='GROUP':check('semantics/'+words[1],True,int(words[2]))
        else:
            spec=importlib.util.spec_from_file_location('b41_1_witnesses',src/'modernization/tests/foam-b41-1-witnesses.py')
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            observations=module.witnesses(src,out,run,check,out/name)
    # Independent compiled registry consumer produces a complete coverage ledger.
    rc,_,_=run('coverage-build',cxx+common+[src/'modernization/tests/foam-b41-1-coverage.cpp',root/'lib/libascomp.a','-lm','-lz','-o',out/'coverage'])
    check('coverage/build',rc==0)
    coverage=[]
    if rc==0:
        rc,so,_=run('coverage',[out/'coverage']);check('coverage/execution',rc==0)
        for line in so.splitlines() if rc==0 else []:
            columns=line.split('\t')
            if len(columns)==7:
                identity,name,operation,evaluation,domain,arguments,returns=columns
                coverage.append(dict(identity=int(identity),name=name,operation_class=operation,
                    classified=operation!='Unknown',has_audited_evaluator=evaluation=='1',
                    result_domain=domain,arguments=arguments,results=returns,
                    executed_smoke=int(identity) in evaluations, evaluation_outcome=evaluations.get(int(identity),'not-executed'),
                    production_optimizer='unchanged',execution='see semantic unit groups; whitelist is not exhaustive execution'))
        check('coverage/nonempty-legacy-and-modern',bool(coverage) and any(c['identity']<2048 for c in coverage) and any(c['identity']>=2048 for c in coverage))
    # B41.2 adds conditional evaluators; preserve every original B41.1 success
    # expectation instead of relaxing the old whitelist to allow refusals.
    baseline=src.parent/'dev/notes/04-values-ownership-and-optimization/build41-b41.1-evidence/operation-coverage.tsv'
    original=[r for r in csv.DictReader(baseline.open(),delimiter='\t') if r['has_audited_evaluator']=='True']
    check('coverage/original-whitelist-454-preserved',len(original)==454 and all(evaluations.get(int(r['identity']))=='value' for r in original),len(original))
    (out/'coverage.json').write_text(json.dumps(coverage,indent=2)+'\n')
    # These are observation/audit assertions, never claims the legacy defects work.
    report=dict(step='B41.1',results=results,legacy_witnesses=observations,
                witness_policy='Reproduced incorrect outputs/missing optimizations are NOT correctness passes; witness-observation counts only check reproducibility.',
                commands=commands,artifact_dir=str(out))
    text=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(text)
    if os.getenv('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    total={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped')}
    print(json.dumps(total),flush=True);print('Artifacts: '+str(out),flush=True)
    return int(total['failed']!=0)

if __name__=='__main__':raise SystemExit(main())
