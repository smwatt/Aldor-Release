#!/usr/bin/env python3
# foam-reduction-branch.py: General single-value and coupled scalar
# correction selection and execution.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""General single-value and coupled scalar correction selection and execution."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('source',type=Path)
    args=parser.parse_args();root=args.root.resolve();source=args.source.resolve()
    spec=importlib.util.spec_from_file_location('loop_fixtures',source/'modernization/tests/foam-loop-arithmetic.py')
    fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='reduction-branch-',dir=scratch))
    profile=dict(line.split('=',1) for line in (root/'.aldor-build-profile').read_text().splitlines() if '=' in line)
    env=dict(os.environ,ALDORROOT=str(root));cc=shlex.split(os.environ.get('HOST_CC',profile['cc']))
    commands=[];results={}

    def check(name,ok,count=1):
        results[name]=dict(passed=count if ok else 0,failed=0 if ok else 1,skipped=0)

    def run(work,label,argv):
        argv=list(map(str,argv));process=subprocess.run(argv,cwd=work,env=env,capture_output=True,text=True,timeout=60)
        commands.append(dict(argv=argv,cwd=str(work),exit=process.returncode))
        (work/(label+'.out')).write_text(process.stdout);(work/(label+'.err')).write_text(process.stderr)
        if process.returncode:raise RuntimeError(label+': '+process.stdout+process.stderr)
        return process

    try:
        for width in (32,64):
            bits=lambda n:fixture.bits(width,n&((1<<width)-1))
            maximum=(1<<width)-1
            vectors=[(x,d,q) for d in (0,1,3,maximum//2+1,maximum)
                     for x,q in ((0,0),(1,maximum),(maximum,1),(d,maximum),(max(0,d-1),7))]
            for coupled in (False,True):
                name=('coupled-' if coupled else 'single-')+str(width);work=out/name;work.mkdir()
                initial=[];label=0
                for x,d,q in vectors:
                    initial.append(f'(OCall NOp (Const 1) (Env 0) {bits(x)} {bits(d)} {bits(q)})')
                    for index,value in ((1,x-d if x>=d else x),(2,q+int(coupled and x>=d))):
                        initial.append(fixture.check(f'(BCall Bits{width}_EQ (Glo {index}) {bits(value)})',label));label+=1
                body=f'''(Set (Loc 0) (Par 0)) (Set (Loc 1) (Par 2))
 (If (BCall Nat{width}_GE (Loc 0) (Par 1)) 1)
 (Label 0) (Set (Glo 1) (Loc 0)) (Set (Glo 2) (Loc 1)) (Goto 2)
 (Label 1) (Set (Loc 0) (BCall Nat{width}_Sub (Loc 0) (Par 1)))
 {'(Set (Loc 1) (BCall Nat'+str(width)+'_Add (Loc 1) '+bits(1)+'))' if coupled else ''}
 (Goto 0) (Label 2)'''
                text=fixture.unit(f'(GDecl Bits{width} "value" -1 4 0 Foam) (GDecl Bits{width} "count" -1 4 0 Foam)',
                    f'(Decl Bits{width} "value" -1 4) (Decl Bits{width} "count" -1 4)',
                    ' '.join(f'(Decl Bits{width} "p{i}" -1 4)' for i in range(3)),
                    body,' '.join(initial),labels=3,initlabels=label)
                (work/'smoke.fm').write_text(text)
                run(work,'C',[root/'bin/aldor','-Q0','-Qnative-chain','-Fc','smoke.fm'])
                generated=(work/'smoke.c').read_text()
                check(name+'/selection',('__asm__ goto(FOAMC_REDUCTION_BRANCH' in generated)==coupled)
                init=re.search(r'\b(INIT__0_\w+)\(void\)',generated)[1]
                closure=re.search(r'extern FiClos (G_\w+_smoke);',generated)[1]
                (work/'driver.c').write_text(f'#include "smoke.c"\nint main(void){{{init}();((void(*)(FiEnv)){closure}->prog->fun)({closure}->env);return 0;}}\n')
                for mode,flags in [('native',[]),('portable',['-DFOAMC_PORTABLE_CHAIN=1'])]:
                    run(work,mode+'-build',cc+['-std=c99','-O2','-DFOAM_BOX_REP='+profile['boxing'],*flags,
                        '-I'+str(root/'include'),'driver.c',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o',mode])
                    run(work,mode,[work/mode]);check(name+'/'+mode,True,label)
                run(work,'interpreter',[root/'bin/aldor','-Q0','-Ginterp','-laxllib','smoke.fm'])
                check(name+'/interpreter',True,label)
    except Exception as error:
        check('harness',False);print('FAIL',error,flush=True)
    totals={key:sum(row[key] for row in results.values()) for key in ('passed','failed','skipped')}
    encoded=json.dumps(dict(results=results,commands=commands,totals=totals),indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Reduction branch:',totals,'artifacts='+str(out),flush=True)
    return int(bool(totals['failed']))


if __name__=='__main__':raise SystemExit(main())
