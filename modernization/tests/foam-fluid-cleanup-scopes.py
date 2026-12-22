#!/usr/bin/env python3
# foam-fluid-cleanup-scopes.py: Dynamic scope owns cleanup, independently
# of physical calling convention.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Dynamic scope owns cleanup, independently of physical calling convention."""
import json
import os
from pathlib import Path
from musttail_support import native_profiles
from native_test_toolchain import cc_command, cxx_command
import re
import subprocess
import sys
import tempfile

EXPECTED=['42,10','8,10','9,10','15,10','8,9,10','8,10,12','10,10,34',
          '8,10,5','8,10,6','17,10,20,78','42,10,9','42,10,123']
CASES=['ordinary-lookup','ancestor-tail-chain','same-fluid-shadow','recursive-bindings',
       'multiple-return','inside-handler-finally','outside-handler-finally',
       'finally-inside-binding','binding-inside-protected-body','nested-distinct-bindings',
       'binding-inside-finally','exception-during-cleanup']


def main():
    root,src=(Path(v).resolve() for v in sys.argv[1:3])
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='fluid-cleanup-scopes-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    commands=[];results={}
    profiles,capability=native_profiles(out)
    skipped=[]
    def run(work,name,argv):
        argv=list(map(str,argv));p=subprocess.run(argv,cwd=work,env=env,text=True,capture_output=True,timeout=120)
        (work/(name+'.out')).write_text(p.stdout);(work/(name+'.err')).write_text(p.stderr)
        commands.append(dict(argv=argv,cwd=str(work),exit=p.returncode));return p
    def check(name,ok):results[name]=bool(ok);print(name+': '+('PASS' if ok else 'FAIL'),flush=True)
    for profile,flag in [('legacy','-Qno-musttail'),('n3v2','-Qmusttail')]:
        work=out/profile;work.mkdir();(work/'probe.as').write_text((src/'modernization/tests/foam-fluid-cleanup-scopes.as').read_text())
        options=[flag,'-Q3','-Qno-self-tail','-Qno-inline']
        for mode in ['interpreter','native']:
            if mode=='native' and profile=='n3v2' and capability['status']=='SKIP':
                skipped.append(profile+'/'+mode);continue
            if mode=='native':
                p=run(work,'build',[root/'bin/aldor',*options,'-Cargs=-O2','-Fx=probe','-laxllib','probe.as'])
                check(profile+'/native-build',p.returncode==0 and not p.stderr and '(Error)' not in p.stdout)
                if p.returncode or not (work/'probe').exists():continue
                p=run(work,mode,[work/'probe'])
            else:p=run(work,mode,[root/'bin/aldor',*options,'-ginterp','probe.as'])
            lines=p.stdout.splitlines()
            check(profile+'/'+mode+'/complete',p.returncode==0 and not p.stderr and len(lines)==len(EXPECTED))
            for i,(case,expected) in enumerate(zip(CASES,EXPECTED)):
                check(profile+'/'+mode+'/'+case,i<len(lines) and lines[i]==expected)
        p=run(work,'c',[root/'bin/aldor',*options,'-Fc','probe.as'])
        check(profile+'/C-emission',p.returncode==0 and (work/'probe.c').exists())
        if not (work/'probe.c').exists():continue
        c=(work/'probe.c').read_text()
        check(profile+'/scope-enter-leave','fiDynamicScopeEnter(FI_DYN_FLUID)' in c and 'fiDynamicScopeLeave(fiDynamicScope)' in c)
        if profile=='n3v2':
            def body(name):
                m=re.search(r'(?ms)^CFU\d+_'+name+r'\(.*?^}',c)
                return m.group() if m else ''
            own=body('owned');plain=body('plain');chain=body('chain')
            check('n3v2/owner-retains-cleanup',bool(own) and 'fiDynamicScopeLeave' in own and '__attribute__((musttail))' not in own)
            check('n3v2/descendant-tail',bool(chain) and '__attribute__((musttail))' in chain and 'fiDynamicScopeEnter' not in chain)
            check('n3v2/ordinary-no-bookkeeping',bool(plain) and all(v not in plain for v in ['fiDynamicScope','FluidStack','fiSaveState','fiGetFluid']))
            check('n3v2/no-callee-fluid-tests',all(v not in c for v in ['fiProgUsesFluids','fiProgHasFluidBindings']))
    (out/'results.json').write_text(json.dumps(dict(results=results,skipped=skipped,commands=commands),indent=2))
    print(f'Fluid cleanup scopes: {sum(results.values())} PASS / {sum(not v for v in results.values())} FAIL / {len(skipped)} SKIP\nArtifacts: {out}')
    return int(not all(results.values()))

if __name__=='__main__':raise SystemExit(main())
