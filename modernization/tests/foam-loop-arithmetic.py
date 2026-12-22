#!/usr/bin/env python3
# foam-loop-arithmetic.py: Focused legality, mathematical and executable
# controls for general FOAM passes.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Focused legality, mathematical and executable controls for general FOAM passes."""
from pathlib import Path
import argparse,json,os,random,re,shlex,subprocess,tempfile

def bits(width,value):
    return '(Bits%d %s)'%(width,' '.join(str((value>>(8*i))&255) for i in range(max(1,width//8))))

def unit(globals,locals,params,body,initial,formats='',labels=0,initlabels=0):
    globaldefs=' '.join(f'(Def (Glo {i}) {bits(int(t[4:]),0)})'
                        for i,t in enumerate(re.findall(r'GDecl (Bits\d+)',globals),1))
    return f'''(Unit (DFmt
 (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) {globals})
 (DDecl Consts (Decl Prog "smoke" -1 4) (Decl Prog "kernel" -1 4))
 (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv) {formats})
 (DDef
 (Def (Const 0) (Prog 0 {initlabels} NOp 0 8192 0 0 0
 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4)
 (Seq {initial} (Return (Values)))))
 (Def (Const 1) (Prog 0 {labels} NOp 0 0 0 0 0
 (DDecl Params {params}) (DDecl Locals {locals}) (DFluid) (DEnv 4)
 (Seq {body} (Return (Values)))))
 (Def (Glo 0) (Clos (Env 0) (Const 0))) {globaldefs}))'''

def check(expr,label):
    # Scalar predicates return Bits1; FOAM If consumes Bool/Word. Spell the
    # normal representation conversion explicitly, as source-generated FOAM
    # does, rather than relying on a native C truth test of a draft Bits1 If.
    return f'(If (Cast Bool (Cast Word {expr})) {label}) (BCall Halt (SInt 101)) (Label {label})'

def carry_fixture(w,operation,extra=False,alias=False):
    t='Bits'+str(w);mask=(1<<w)-1;rng=random.Random(5022+w)
    vectors=[(c,a0,a1,b0,b1) for c in (0,1) for a0,a1,b0,b1 in
             [(0,0,0,0),(mask,mask,0,0),(mask,mask,mask,mask),(0,0,mask,mask),(mask,0,1,mask)]]
    vectors += [(rng.randrange(2),*(rng.getrandbits(w) for _ in range(4))) for _ in range(6)]
    initial=[];label=0
    for c,a0,a1,b0,b1 in vectors:
        a=a0+(a1<<w);b=b0+(b1<<w)
        value=a+b+c if operation=='AddCarry' else a-b-c
        out=(value&mask,(value>>w)&mask,int(value>>(2*w)!=0) if operation=='AddCarry' else int(value<0))
        args=' '.join([bits(1,c),*(bits(w,x) for x in (a0,a1,b0,b1))])
        initial.append(f'(OCall NOp (Const 1) (Env 0) {args})')
        for i,(width,x) in enumerate(zip((w,w,1),out),1):
            initial.append(check(f'(BCall Bits{width}_EQ (Glo {i}) {bits(width,x)})',label));label+=1
        if extra:
            middle=int(a0+b0+c>mask) if operation=='AddCarry' else int(a0-b0-c<0)
            initial.append(check(f'(BCall Bits1_EQ (Glo 4) (Bits1 {middle}))',label));label+=1
    body=f'''(Set (Values (Loc 0) (Loc 1)) (MFmt 5 (BCall {t}_{operation} (Par 0) (Par 1) (Par 3))))
 {'(Set (Loc 4) (Loc 1))' if alias else ''}
 (Set (Values (Loc 2) (Loc 3)) (MFmt 5 (BCall {t}_{operation} {'(Loc 4)' if alias else '(Loc 1)'} (Par 2) (Par 4))))
 (Set (Glo 1) (Loc 0)) (Set (Glo 2) (Loc 2)) (Set (Glo 3) (Loc 3))
 {'(Set (Glo 4) (Loc 1))' if extra else ''}'''
    globals=' '.join(f'(GDecl {typ} "out{i}" -1 4 0 Foam)' for i,typ in enumerate((t,t,'Bits1','Bits1'),1))
    locals=' '.join(f'(Decl {typ} "v{i}" -1 4)' for i,typ in enumerate((t,'Bits1',t,'Bits1','Bits1')))
    params=' '.join(f'(Decl {typ} "p{i}" -1 4)' for i,typ in enumerate(('Bits1',t,t,t,t)))
    fmt=f'(DDecl Multis (Decl {t} "low" -1 4) (Decl Bits1 "carry" -1 4))'
    return unit(globals,locals,params,body,' '.join(initial),fmt,initlabels=label)

def loop_fixture(kind,full_range=True):
    signed=kind in ('signed','normalizing-cast');op='Int64' if signed else 'Nat64';mask=(1<<64)-1
    intervals=[(0,n) for n in (0,1,2,3,4,5,7,8,9,15,16,17,33)]
    if signed:intervals += [(-5,4)]
    if signed and full_range:intervals += [(-(1<<63),-(1<<63)+9),((1<<63)-10,(1<<63)-1)]
    if kind=='normalizing-cast':intervals=[(-4,0)]
    if kind=='constant-bound':intervals=[(0,33)]
    initial=[];label=0
    for start,end in intervals:
        n=1 if kind=='normalizing-cast' else end-start;acc=((1<<n)-1)&mask
        initial.append(f'(Set (Glo 2) {bits(64,0)}) (OCall NOp (Const 1) (Env 0) {bits(64,start&mask)} {bits(64,end&mask)})')
        for i,value in ((1,acc),(2,n)):
            initial.append(check(f'(BCall Bits64_EQ (Glo {i}) {bits(64,value)})',label));label+=1
    body=f'''(Set (Loc 0) (Par 0)) (Set (Loc 1) {bits(64,0)})
 (Label 0) (If (BCall {op}_LT (Loc 0) (Par 1)) 1) (Goto 2)
 (Label 1)
 (Set (Loc 1) (BCall Nat64_Add (BCall Nat64_Mul (Loc 1) {bits(64,2)}) {bits(64,1)}))
 (Set (Glo 2) (BCall Nat64_Add (Glo 2) {bits(64,1)}))
 (Set (Loc 0) (BCall {op}_Add (Loc 0) {bits(64,1)})) (Goto 0)
 (Label 2) (Set (Glo 1) (Loc 1))'''
    if kind=='normalizing-cast':
        body=body.replace(f'(BCall {op}_Add (Loc 0) {bits(64,1)})',
                          f'(Cast Bits64 (Cast Bool (BCall {op}_Add (Loc 0) {bits(64,1)})))')
    if kind=='constant-bound':
        body=body.replace('(Par 1)',bits(64,33)).replace('(Set (Loc 0) (Par 0))',f'(Set (Loc 0) {bits(64,0)})')
    return unit('(GDecl Bits64 "out1" -1 4 0 Foam) (GDecl Bits64 "out2" -1 4 0 Foam)',
                '(Decl Bits64 "i" -1 4) (Decl Bits64 "acc" -1 4)',
                '(Decl Bits64 "start" -1 4) (Decl Bits64 "limit" -1 4)',body,' '.join(initial),labels=3,initlabels=label)

def packing_fixture(half,effect=False):
    wide=2*half;h='Bits'+str(half);w='Bits'+str(wide);rng=random.Random(502300+half)
    initial=[];label=0
    for a,b,x in [(0,0,0),((1<<half)-1,1,(1<<wide)-1),*(tuple(rng.getrandbits(z) for z in (half,half,wide))for _ in range(4))]:
        initial.append(f'(OCall NOp (Const 1) (Env 0) {bits(half,a)} {bits(half,b)} {bits(wide,x)})')
        expected=[(1,half,b),(4,half,a)] if effect else [(1,half,b),(2,half,a),(3,wide,x)]
        for i,width,value in expected:
            initial.append(check(f'(BCall Bits{width}_EQ (Glo {i}) {bits(width,value)})',label));label+=1
    high='(OCall Bits64 (Const 2) (Env 0) (Par 0))' if effect else '(Par 0)'
    body=f'(Set (Glo 1) (BCall {w}_Trunc{half} (BCall {w}_Concat {high} (Par 1))))'
    if not effect:
        body+=f''' (Set (Glo 2) (BCall {w}_Trunc{half} (BCall {w}_ShR (BCall {w}_Concat (Par 0) (Par 1)) {bits(64,half)})))
 (Set (Glo 3) (BCall {w}_Concat (BCall {w}_Trunc{half} (BCall {w}_ShR (Par 2) {bits(64,half)})) (BCall {w}_Trunc{half} (Par 2))))'''
    globals=' '.join(f'(GDecl {t} "out{i}" -1 4 0 Foam)'for i,t in enumerate((h,h,w,h),1))
    result=unit(globals,'',f'(Decl {h} "hi" -1 4) (Decl {h} "lo" -1 4) (Decl {w} "value" -1 4)',body,' '.join(initial),initlabels=label)
    if effect:
        # A normalized effectful call, rather than Set nested as an operand,
        # exercises the same preservation proof on every existing backend.
        result=result.replace('(Decl Prog "kernel" -1 4))','(Decl Prog "kernel" -1 4) (Decl Prog "effect" -1 4))')
        result=result.replace('(Def (Glo 0)',f'(Def (Const 2) (Prog 0 0 {h} 0 0 0 0 0 (DDecl Params (Decl {h} "x" -1 4)) (DDecl Locals) (DFluid) (DEnv 4) (Seq (Set (Glo 4) (Par 0)) (Return (Par 0))))) (Def (Glo 0)')
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('source',type=Path);p.add_argument('--case',action='append',default=[]);a=p.parse_args()
    root=a.root.resolve();src=a.source.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='loop-arithmetic-',dir=scratch))
    profile=(root/'.aldor-build-profile').read_text()
    boxing=re.search(r'^boxing=([12])$',profile,re.M)
    if not boxing:raise SystemExit('Missing native boxing identity in build profile')
    boxflag='-DFOAM_BOX_REP='+boxing[1]
    env=dict(os.environ,ALDORROOT=str(root));cc=shlex.split(os.environ.get('HOST_CC','cc'));cxx=shlex.split(os.environ.get('HOST_CXX','c++'))
    commands=[];results={}
    def run(w,label,args):
        args=list(map(str,args))
        try:r=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=30)
        except subprocess.TimeoutExpired:
            r=subprocess.CompletedProcess(args,124,'','Execution timeout (30 seconds)')
        commands.append(dict(argv=args,cwd=str(w),exit=r.returncode));(w/(label+'.out')).write_text(r.stdout);(w/(label+'.err')).write_text(r.stderr)
        results[str(w.relative_to(out))+'/'+label]=dict(passed=int(r.returncode==0),failed=int(r.returncode!=0),skipped=0)
        if r.returncode:raise RuntimeError(str(w)+' '+label+': '+r.stdout+r.stderr)
        return r
    driver=out/'transform'
    try:
        run(out,'build',cxx+['-std=c++20',boxflag,'-I'+str(src/'aldor/src'),'-I'+str(root/'include'),src/'modernization/tests/foam-loop-arithmetic.cpp',root/'lib/libascomp.a','-lm','-lz','-o',driver])
        fixtures=[]
        for kind in ('unsigned','signed'):
            for factor in (2,4,8):fixtures.append((kind+'-'+str(factor),str(factor),loop_fixture(kind),1))
        for width in (1,2,4,8,16,32,64):
            for op in ('AddCarry','SubBorrow'):
                fixtures.append((op+str(width),'coalesce',carry_fixture(width,op,alias=True),1))
        fixtures.append(('intermediate-use','coalesce',carry_fixture(64,'AddCarry',extra=True),0))
        fixtures.append(('maximum-width','coalesce',carry_fixture(128,'SubBorrow'),0))
        fixtures.append(('normalizing-cast','4',loop_fixture('normalizing-cast'),0))
        fixtures.append(('constant-bound','4',loop_fixture('constant-bound'),1))
        for half in (1,2,4,8,16,32,64):fixtures.append(('packing-'+str(half),'wide',packing_fixture(half),1))
        fixtures.append(('packing-effect','wide',packing_fixture(64,effect=True),0))
        if a.case:
            if set(a.case)-{f[0] for f in fixtures}:raise RuntimeError('Unknown case selection')
            fixtures=[f for f in fixtures if f[0] in a.case]
        for name,mode,text,expected in fixtures:
            w=out/name;w.mkdir();(w/'input.fm').write_text(text)
            run(w,'transform',[driver,mode,'input.fm','smoke.fm',expected])
            # A second expansion must leave the scalar remainder untouched.
            if mode not in ('coalesce','wide'):run(w,'repeat',[driver,mode,'smoke.fm','repeat.fm',0])
            iw=w
            if name.startswith('signed-'):
                # Sealed 1.5.9 also fails to terminate at the extreme signed
                # endpoints. Keep those native checks intact; exercise the
                # identical transformed kernel with bounded interpreter inputs.
                iw=w/'interpreter-bounded';iw.mkdir()
                (iw/'input.fm').write_text(loop_fixture('signed',full_range=False))
                run(iw,'transform',[driver,mode,'input.fm','smoke.fm',expected])
            run(iw,'interpreter',[root/'bin/aldor','-Q0','-Ginterp','smoke.fm'])
            run(w,'C',[root/'bin/aldor','-Q0','-Fc','smoke.fm'])
            if name in ('unsigned-4','AddCarry64'):
                run(w,'AO-write',[root/'bin/aldor','-Q0','-Fao','smoke.fm'])
                run(w,'AO-read',[root/'bin/aldor','-Q0','-Ffm=roundtrip.fm','smoke.ao'])
                run(w,'AO-repeat',[driver,mode,'roundtrip.fm','roundtrip-checked.fm',0])
            generated=(w/'smoke.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',generated)[1];closure=re.search(r'extern FiClos (G_\w+_smoke);',generated)[1]
            (w/'driver.c').write_text(f'#include "smoke.c"\nint main(void){{{init}();((void(*)(FiEnv)){closure}->prog->fun)({closure}->env);return 0;}}\n')
            run(w,'native-build',cc+['-std=c99','-O2',boxflag,'-I'+str(root/'include'),'driver.c',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','test'])
            run(w,'native',[w/'test'])
    except (RuntimeError,subprocess.TimeoutExpired) as error:
        if not any(v['failed'] for v in results.values()):
            results['harness']=dict(passed=0,failed=1,skipped=0)
        print('FAIL',error,flush=True)
    report=dict(results=results,commands=commands,artifact_dir=str(out),
                limitations=['Signed full-range loop endpoints are native-qualified; the sealed interpreter times out on the original endpoint controls. Interpreter loop coverage uses bounded signed inputs.'])
    encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped')};print('Loop/arithmetic:',totals,'artifacts='+str(out),flush=True)
    return int(bool(totals['failed']))
if __name__=='__main__':raise SystemExit(main())
