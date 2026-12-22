#!/usr/bin/env python3
# primitive-timesplus-oracle.py: D011 fusion, IEEE boundary cases,
# generated C/interpreter, and folding.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""D011 fusion, IEEE boundary cases, generated C/interpreter, and folding.
Usage: primitive-timesplus-oracle.py ALDORROOT [distro-source-root]
Tests default round-to-nearest. Cygwin checks RTimesPlus separately.
"""
import argparse
import json
import math
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import time

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('build_root',type=Path)
p.add_argument('source_root',type=Path,nargs='?',default=Path(__file__).resolve().parents[2])
a=p.parse_args();root,src=a.build_root.resolve(),a.source_root.resolve()
scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
out=Path(tempfile.mkdtemp(prefix='primitive-timesplus-oracle-',dir=scratch))
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
commands=[];results={};errors=[];start=time.monotonic()

def run(label,argv):
    tick=time.monotonic()
    r=subprocess.run(list(map(str,argv)),cwd=out,env=env,text=True,capture_output=True,timeout=60)
    commands.append(dict(label=label,argv=list(map(str,argv)),cwd=str(out),status=r.returncode,seconds=time.monotonic()-tick))
    (out/(label+'.out')).write_text(r.stdout);(out/(label+'.err')).write_text(r.stderr)
    (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    if r.returncode:
        raise RuntimeError(f'{label}: exit {r.returncode}; logs in {out}')
    return r.stdout

header='''#include "axllib"
macro SI == SingleInteger;
macro SF == SingleFloat;
macro DF == DoubleFloat;
macro FS == SFlo$Machine;
macro FD == DFlo$Machine;
import from SI,SF,DF;
macro MB == Bool$Machine;
import {
 SFloTimesPlus:(FS,FS,FS)->FS; DFloTimesPlus:(FD,FD,FD)->FD;
 SFloEQ:(FS,FS)->MB; SFloNE:(FS,FS)->MB; SFloDivide:(FS,FS)->FS;
 DFloEQ:(FD,FD)->MB; DFloNE:(FD,FD)->MB; DFloDivide:(FD,FD)->FD;
 SFlo0:()->FS; SFlo1:()->FS; DFlo0:()->FD; DFlo1:()->FD;
 SFloPlus:(FS,FS)->FS; SFloMinus:(FS,FS)->FS; SFloTimes:(FS,FS)->FS; SFloNegate:FS->FS;
 DFloPlus:(FD,FD)->FD; DFloMinus:(FD,FD)->FD; DFloTimes:(FD,FD)->FD; DFloNegate:FD->FD;
} from Builtin;
'''
text=header
for typ,raw,tag,op in [('SF','FS','single','SFlo'),('DF','FD','double','DFlo')]:
    text+=f'''
check{tag}(i:SI,a:{raw},b:{raw},c:{raw},e:{raw},nan?:Boolean):() == {{
 r:{raw} := {op}TimesPlus(a,b,c);
 pass?:Boolean := if nan? then {op}NE(r,r) pretend Boolean
   else if {op}EQ(e,{op}0()) pretend Boolean then
     ({op}EQ(r,e) pretend Boolean) and
     ({op}EQ({op}Divide({op}1(),r),{op}Divide({op}1(),e)) pretend Boolean)
   else {op}EQ(r,e) pretend Boolean;
 print << "F {tag} " << i << " " << pass? << newline;
}}
'''

def lit(v,t):
    if math.isnan(v):return f'((0.0@{t})/(0.0@{t}))'
    if math.isinf(v):return ('-' if v<0 else '')+f'((1.0@{t})/(0.0@{t}))'
    if v==0 and math.copysign(1,v)<0:return f'(-(0.0@{t}))'
    return f'({repr(float(v))}@{t})'

def raw_lit(v,t):
    value=lit(v,t)
    return f'(({value}) pretend FS)' if t=='SF' else f'(retract({value})@FD)'

vectors={}
for t,tag,k,emin,subexp,precision in [('SF','single',13,-126,-149,24),('DF','double',27,-1022,-1074,53)]:
    delta=math.ldexp(1.0,-k);tiny=math.ldexp(1.0,subexp);normal=math.ldexp(1.0,emin)
    maximum=math.ldexp(2.0-math.ldexp(1.0,1-precision),-emin+1)
    vs=[('fusion',1+delta,1-delta,-1,-delta*delta,False),
        ('subnormal',tiny,1,0,tiny,False),('subnormal-round',tiny,.5,tiny,2*tiny,False),
        ('underflow-tie',tiny,.5,0,0,False),('normal-boundary',normal,1,-tiny,normal-tiny,False),
        ('cancel',1,1,-1,0,False),('overflow-cancel',maximum,2,-maximum,maximum,False),
        ('overflow',maximum,2,maximum,math.inf,False),('negative-zero',-0.0,1,-0.0,-0.0,False),
        ('mixed-zero',-0.0,1,0.0,0.0,False),('infinity',math.inf,2,1,math.inf,False),
        ('negative-infinity',-math.inf,2,-1,-math.inf,False),('nan-input',math.nan,1,1,0,True),
        ('invalid-product',0,math.inf,1,0,True),('invalid-sum',math.inf,1,-math.inf,0,True)]
    vectors[tag]=[x[0] for x in vs]
    for i,(name,x,y,z,e,nan) in enumerate(vs):
        text+=f'check{tag}({i},{raw_lit(x,t)},{raw_lit(y,t)},{raw_lit(z,t)},{raw_lit(e,t)},{str(nan).lower()});\n'
(out/'special.as').write_text(text)
# Separate exactly representable residuals exercise floating constant folding.
fold=header
for t,raw,op,k in [('SF','FS','SFlo',13),('DF','FD','DFlo',27)]:
    one=f'{op}1()'
    two=f'{op}Plus({one},{one})'
    def power2(n):
        if n==0:return one
        if n==1:return two
        h=power2(n//2)
        value=f'{op}Times({h},{h})'
        return f'{op}Times({value},{two})' if n%2 else value
    delta=f'{op}Divide({one},{power2(k)})'
    fold+=f'print << "F fold {t} " << ({op}EQ({op}TimesPlus({op}Plus({one},{delta}),{op}Minus({one},{delta}),{op}Negate({one})),{op}Negate({op}Times({delta},{delta}))) pretend Boolean) << newline;\n'
(out/'fold.as').write_text(fold)

def check(label,text,expected):
    rows=[line for line in text.splitlines() if line.startswith('F ')]
    assert len(rows)==expected,f'{label}: expected {expected} result rows, got {len(rows)}'
    passed=sum(line.endswith(' true') for line in rows)
    results[label]=dict(passed=passed,failed=expected-passed)
    print(f'{label}: PASS={passed} FAIL={expected-passed}')

try:
    cc=shlex.split(os.environ.get('HOST_CC','cc'))
    run('c99-link',cc+['-std=c99','-pedantic-errors','-ffp-contract=off','-I'+str(root/'include'),
        src/'modernization/tests/primitive-timesplus-special.c',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o',out/'special-c99'])
    check('C99-runtime',run('c99-run',[out/'special-c99']),30)
    if sys.platform == 'cygwin':
        # Exercise both the installed runtime and an isolated fallback build.
        # Never change the host's FMA dispatch or floating-point controls.
        cxx=shlex.split(os.environ.get('HOST_CXX','c++'))
        profile=dict(line.split('=',1) for line in (root/'.aldor-build-profile').read_text().splitlines()
                     if '=' in line)
        flags=['-O2','-ffp-contract=off','-fno-builtin-fma','-fno-builtin-fmaf',
               '-DFOAM_BOX_REP='+profile['boxing']]
        for label in ('cygwin-dispatch','cygwin-fallback'):
            extra=[]
            objects=[]
            if label=='cygwin-fallback':
                extra=['-DFOAMC_TEST_FORCE_FMA_FALLBACK']
                objects=[out/'foam_c.o']
                run(label+'-runtime',cxx+['-std=c++20','-D_POSIX_C_SOURCE=200809L',
                    '-DFOAM_RTS','-DNDEBUG',*flags,*extra,'-I'+str(src/'aldor/src'),
                    '-c',src/'aldor/src/foam_c.cpp','-o',objects[0]])
            run(label+'-compile',cc+['-std=c99','-pedantic-errors',
                '-D_POSIX_C_SOURCE=200809L','-DFOAMC_TEST_CYGWIN_FMA',
                *flags,*extra,'-I'+str(root/'include'),'-c',
                src/'modernization/tests/primitive-timesplus-special.c','-o',out/'special.o'])
            run(label+'-link',cxx+[out/'special.o',*objects,root/'lib/libfoam.a',
                root/'lib/libfoamlib.a','-lm','-o',out/label])
            check(label,run(label,[out/label]),71)
    aldor=root/'bin/aldor'
    for opt in (0,3):
        # Special values are executed at runtime. The separate fixture below
        # verifies that enabled finite folding retains fused semantics.
        run(f'c-q{opt}-compile',[aldor,f'-q{opt}','-Qno-ffold','-Fx','-Fc','-Ffm',
            '-Cargs=-ffp-contract=off','-laxllib','special.as'])
        check(f'C-q{opt}',run(f'c-q{opt}',[out/'special']),30)
        check(f'interpreter-q{opt}',run(f'interpreter-q{opt}',[aldor,f'-q{opt}','-Qno-ffold','-Ginterp','-laxllib','special.as']),30)
    run('fold-compile',[aldor,'-q3','-Fx','-Fc','-Ffm','-laxllib','fold.as'])
    check('constant-folding',run('fold-run',[out/'fold']),2)
    if 'TimesPlus' in (out/'fold.fm').read_text():raise AssertionError('finite fused calls were not folded')
except (OSError,RuntimeError,AssertionError,ValueError,subprocess.TimeoutExpired) as exc:
    errors.append(str(exc));print('ERROR:',exc)
report=dict(vectors=vectors,results=results,errors=errors,seconds=time.monotonic()-start)
report["artifact_dir"] = str(out)
(out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
if os.environ.get("ALDOR_PRIMITIVE_RESULT_FILE"):
    Path(os.environ["ALDOR_PRIMITIVE_RESULT_FILE"]).write_text(json.dumps(report,indent=2)+"\n")
print(f'Artifacts: {out}; elapsed={report["seconds"]:.3f}s')
raise SystemExit(2 if errors else 1 if any(v['failed'] for v in results.values()) else 0)
