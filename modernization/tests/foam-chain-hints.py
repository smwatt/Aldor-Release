#!/usr/bin/env python3
# foam-chain-hints.py: Explicit native chain composition and sound
# advisory-hint fallback controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Explicit native chain composition and sound advisory-hint fallback controls."""
from pathlib import Path
from native_test_toolchain import sbcl_path
import argparse, importlib.util, json, os, random, re, shlex, subprocess, tempfile, shutil

# Reuse the existing normalized FOAM fixture builders and assertion convention.
spec=importlib.util.spec_from_file_location('loop_fixtures',Path(__file__).with_name('foam-loop-arithmetic.py'))
f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)


def random_samples(count):
    # Keep all explicit boundary vectors and a reproducible prefix per shape.
    if os.environ.get('ALDOR_TEST_LEVEL') == 'routine':
        return 8
    return count


def fixture(operation, variant='connected'):
    if operation.endswith('32'):
        text=f.carry_fixture(32,operation[:-2],extra=variant=='extra-use',alias=variant=='alias')
        return text,text.count('(BCall Halt (SInt 101))')
    if operation=='MulAdd':return muladd_fixture(variant)
    if variant=='interleaved':return interleaved_bit_fixture(operation)
    if variant in ('extra-use','alias'):
        text=f.carry_fixture(64,operation,extra=variant=='extra-use',alias=variant=='alias')
        return text,text.count('(BCall Halt (SInt 101))')
    mask=(1<<64)-1; rng=random.Random(502240); initial=[]; label=0
    vectors=[(c,a,b) for c in (0,1) for a,b in
             [(0,0),((1<<256)-1,0),((1<<256)-1,(1<<256)-1),(0,1),(1,(1<<256)-1)]]
    vectors += [(rng.randrange(2),rng.getrandbits(256),rng.getrandbits(256)) for _ in range(random_samples(96))]
    for vectorIndex,(cin,a,b) in enumerate(vectors):
        args=[f.bits(1,cin)]+[f.bits(64,(v>>(64*i))&mask) for v in (a,b) for i in range(4)]
        initial.append('(OCall NOp (Const 1) (Env 0) '+' '.join(args)+')')
        carry=cin;expected=[]
        for i in range(4):
            if variant=='disconnected' and i==2:carry=cin
            x=(a>>(64*i))&mask;y=(b>>(64*i))&mask
            value=x+y+carry if operation=='AddCarry' else x-y-carry
            expected.append(value&mask)
            carry=int(value>mask) if operation=='AddCarry' else int(value<0)
        expected.append(carry)
        for i,value in enumerate(expected):
            width=64 if i<4 else 1
            initial.append(f.check(f'(BCall Bits{width}_EQ (Glo {i+1}) {f.bits(width,value)})',label));label+=1
        if variant=='effectful':
            initial.append(f.check(f'(BCall Bits64_EQ (Glo 6) {f.bits(64,(vectorIndex+1)*4)})',label));label+=1
    hints=(1,2,0,3) if variant=='stale' else (1,2,2,3)
    body=[]
    for i,hint in enumerate(hints):
        cin='(Par 0)' if i==0 or (variant=='disconnected' and i==2) else '(Loc 4)'
        hintExpression='(OCall Bits2 (Const 2) (Env 0))' if variant=='effectful' else f.bits(2,hint)
        body.append(f'(Set (Values (Loc {i}) (Loc 4)) (MFmt 5 (BCall Bits64_{operation}Hint {cin} (Par {i+1}) (Par {i+5}) {hintExpression})))')
    body += [f'(Set (Glo {i+1}) (Loc {i}))' for i in range(5)]
    globals=' '.join(f'(GDecl {t} "out{i+1}" -1 4 0 Foam)' for i,t in enumerate(['Bits64']*4+['Bits1']+(['Bits64']if variant=='effectful'else[])))
    locals=' '.join(f'(Decl {t} "v{i}" -1 4)' for i,t in enumerate(['Bits64']*4+['Bits1']))
    params=' '.join(f'(Decl {t} "p{i}" -1 4)' for i,t in enumerate(['Bits1']+['Bits64']*8))
    text=f.unit(globals,locals,params,' '.join(body),' '.join(initial),
                  formats='(DDecl Multis (Decl Bits64 "low" -1 4) (Decl Bits1 "carry" -1 4))',initlabels=label)
    if variant=='effectful':
        text=text.replace('(Decl Prog "kernel" -1 4))','(Decl Prog "kernel" -1 4) (Decl Prog "hintEffect" -1 4))')
        helper='(Def (Const 2) (Prog 0 0 Bits2 0 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4) (Seq (Set (Glo 6) (BCall Nat64_Add (Glo 6) '+f.bits(64,1)+')) (Return (Bits2 2))))) '
        text=text.replace('(Def (Glo 0)',helper+'(Def (Glo 0)',1)
    return text,label


def reduction_fixture(width,saturating=False,variant="ordinary"):
    """Ordinary counter/normalization diamonds; no division precondition."""
    mask=(1<<width)-1;rng=random.Random(502250+width);vectors=[]
    for x in (0,1,mask//2,mask):
      for b in (0,1,mask):
       for d in (0,1,mask):
        for q in (0,mask):vectors.append((x,b,d,q))
    vectors += [tuple(rng.getrandbits(width)for _ in range(4))for _ in range(random_samples(64))]
    initial=[];label=0
    for x,b,d,q in vectors:
        initial.append('(OCall NOp (Const 1) (Env 0) '+' '.join(f.bits(width,z)for z in ((x,b,d,q,0)if variant=='explicit-return'else(x,b,d,q)))+')')
        if x>b:
            q=max(0,q-1)if saturating else(q-1)&mask
            if variant=="narrow":q &= 255
            adjustment=q if variant=="dependent" else d
            x=min(mask,x+adjustment)if saturating else(x+adjustment)&mask
        if x>=d:x=(x-d)&mask;q=min(mask,q+1)if saturating else(q+1)&mask
        for i,z in enumerate((x,q),1):
            initial.append(f.check(f'(BCall Bits{width}_EQ (Glo {i}) {f.bits(width,z)})',label));label+=1
    body=f'''(Set (Loc 0) (Par 0)) (Set (Loc 1) (Par 3))
 (If (Cast Bool (Cast Word (BCall Nat{width}_GT (Loc 0) (Par 1)))) 1)
 (Label 2) (If (Cast Bool (Cast Word (BCall Nat{width}_GE (Loc 0) (Par 2)))) 3)
 (Label 4) (Set (Glo 1) (Loc 0)) (Set (Glo 2) (Loc 1)) (Goto 5)
 (Label 3) (Set (Loc 1) (BCall Nat{width}_Add (Loc 1) {f.bits(width,1)}))
 (Set (Loc 0) (BCall Nat{width}_Sub (Loc 0) (Par 2))) (Goto 4)
 (Label 1) (Set (Loc 1) (BCall Nat{width}_Sub (Loc 1) {f.bits(width,1)}))
 (Set (Loc 0) (BCall Nat{width}_Add (Loc 0) (Par 2))) (Goto 2) (Label 5)'''
    if variant=="dependent":
        body=body.replace(f'(BCall Nat{width}_Add (Loc 0) (Par 2))',f'(BCall Nat{width}_Add (Loc 0) (Loc 1))')
    if variant=="narrow":
        expression=f'(BCall Nat{width}_Sub (Loc 1) {f.bits(width,1)})'
        body=body.replace(expression,f'(Cast Bits{width} (Cast Bits8 {expression}))')
    if variant=='explicit-return':body=f'(If (Cast Bool (Cast Word (BCall Nat{width}_IsZero (Par 4)))) 6) (BCall Halt (SInt 101)) (Label 6) '+body
    if saturating:body=body.replace(f'Nat{width}_Add ',f'Nat{width}_AddSat ').replace(f'Nat{width}_Sub ',f'Nat{width}_SubSat ')
    globals=' '.join(f'(GDecl Bits{width} "out{i}" -1 4 0 Foam)'for i in (1,2))
    locals=' '.join(f'(Decl Bits{width} "v{i}" -1 4)'for i in (0,1))
    params=' '.join(f'(Decl Bits{width} "p{i}" -1 4)'for i in range(5 if variant=='explicit-return'else 4))
    return f.unit(globals,locals,params,body,' '.join(initial),labels=7 if variant=='explicit-return'else 6,initlabels=label),label


def division_fixture(width,variant='linked'):
    """Exact mathematical divisions; native caching follows proofs, never hint assertions."""
    B=1<<width;mask=B-1;rng=random.Random(502270+width);initial=[];label=0
    divisors=[1,2,3,1<<(width-1),(1<<(width-1))+1,mask]
    divisors += [rng.randrange(1,B)for _ in range(12)]
    for vectorIndex,d in enumerate(divisors):
        hi=rng.randrange(d);a=rng.getrandbits(width);b=rng.getrandbits(width)
        q0,r0=divmod(hi*B+a,d)
        d1=(d%mask)+1 if variant in ('changed-divisor','overwrite-divisor','join-kill')else d
        hi1=0 if variant=='join-kill'else rng.randrange(d1)if variant in('independent','changed-divisor','overwrite-divisor')else r0
        expected_divisor=d1 if variant!='join-kill' or b%2==0 else d
        q1,r1=divmod(hi1*B+b,expected_divisor)
        args=[a,hi,d,b,hi1,d1]
        initial.append('(OCall NOp (Const 1) (Env 0) '+' '.join(f.bits(width,x)for x in args)+')')
        for i,x in enumerate((q0,r0,q1,r1),1):
            initial.append(f.check(f'(BCall Bits{width}_EQ (Glo {i}) {f.bits(width,x)})',label));label+=1
        if variant in ('effectful','identified-effectful'):
            initial.append(f.check(f'(BCall Bits64_EQ (Glo 5) {f.bits(64,2*(vectorIndex+1))})',label));label+=1
    hints=(0,0)if variant=='none'else(3,2)if variant=='stale'else(1,3)
    hi1='(Par 4)'if variant in('independent','changed-divisor','overwrite-divisor','join-kill')else'(Loc 1)'
    divisor='(Par 5)'if variant=='changed-divisor'else'(Par 2)'
    body=f"""(Set (Values (Loc 0) (Loc 1)) (MFmt 5
 (BCall Chain{width}_DivStepHint (Par 0) (Par 1) (Par 2) (Bits2 {hints[0]}))))
 (Set (Values (Loc 2) (Loc 3)) (MFmt 5
 (BCall Chain{width}_DivStepHint (Par 3) {hi1} {divisor} (Bits2 {hints[1]}))))
 """+' '.join(f'(Set (Glo {i+1}) (Loc {i}))'for i in range(4))
    globals=' '.join(f'(GDecl Bits{width} "out{i}" -1 4 0 Foam)'for i in range(1,5))
    locals=' '.join(f'(Decl {t} "v{i}" -1 4)'for i,t in enumerate([f'Bits{width}']*4))
    params=' '.join(f'(Decl Bits{width} "p{i}" -1 4)'for i in range(6))
    formats=f'(DDecl Multis (Decl Bits{width} "q" -1 4) (Decl Bits{width} "r" -1 4))'
    labels=0
    split=body.index('(Set (Values (Loc 2)');prefix=body[:split];suffix=body[split:]
    if variant=='overwrite-divisor':body=prefix+'(Set (Par 2) (Par 5)) '+suffix
    if variant in ('join-kill','join-preserve'):
        test='(If (Cast Bool (Cast Word (BCall Nat64_IsZero (BCall Bits64_And (Par 3) '+f.bits(width,1)+')))) 1)'
        assignment='(Set (Par 2) (Par 5))'if variant=='join-kill'else'(Set (Par 4) (Par 5))'
        body=prefix+test+' (Goto 2) (Label 1) '+assignment+' (Goto 2) (Label 2) '+suffix;labels=3
    if variant=='reverse-labels':
        split=suffix.index('(Set (Glo 1)');second=suffix[:split];outputs=suffix[split:]
        body='(Goto 3) (Label 1) '+second+' (Goto 2) (Label 3) '+prefix+' (Goto 1) (Label 2) '+outputs;labels=4
    if variant=='explicit-return':
        body='(If (Cast Bool (Cast Word (BCall Nat64_IsZero (Par 2)))) 1) (Goto 2) (Label 1) (Return (Values)) (Label 2) '+body
    if variant in ('effectful','identified-effectful'):
        globals+=' (GDecl Bits64 "effects" -1 4 0 Foam)'
        if variant=='identified-effectful':
            body=body.replace('Chain64_DivStepHint','Chain64_DivStepChain')
            body=body.replace('(Bits2 1)',f.bits(32,17)+' (Bits2 1)').replace('(Bits2 3)',f.bits(32,17)+' (Bits2 3)')
        body=body.replace('(Bits2 1)','(OCall Bits2 (Const 2) (Env 0))').replace('(Bits2 3)','(OCall Bits2 (Const 2) (Env 0))')
    text=f.unit(globals,locals,params,body,' '.join(initial),formats,labels=3 if variant=='explicit-return'else labels,initlabels=label)
    if variant in ('effectful','identified-effectful'):
        text=text.replace('(Decl Prog "kernel" -1 4))','(Decl Prog "kernel" -1 4) (Decl Prog "positionEffect" -1 4))')
        helper='(Def (Const 2) (Prog 0 0 Bits2 0 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4) (Seq (Set (Glo 5) (BCall Nat64_Add (Glo 5) '+f.bits(64,1)+')) (Return (Bits2 1))))) '
        text=text.replace('(Def (Glo 0)',helper+'(Def (Glo 0)',1)
    return text,label




def interleaved_bit_fixture(operation):
    B=1<<64;mask=B-1;rng=random.Random(502290);initial=[];label=0
    for _ in range(24):
        cs=[rng.randrange(2),rng.randrange(2)];xs=[rng.getrandbits(128)for _ in range(4)]
        args=[f.bits(1,c)for c in cs]+[f.bits(64,(x>>(64*j))&mask)for x in xs for j in (0,1)]
        initial.append('(OCall NOp (Const 1) (Env 0) '+' '.join(args)+')')
        result=[]
        for k in range(2):
            z=xs[2*k]+xs[2*k+1]+cs[k]if operation=='AddCarry'else xs[2*k]-xs[2*k+1]-cs[k]
            result += [(64,z&mask),(64,(z>>64)&mask),(1,int(z>=B*B)if operation=='AddCarry'else int(z<0))]
        for i,(width,x)in enumerate(result,1):
            initial.append(f.check(f'(BCall Bits{width}_EQ (Glo {i}) {f.bits(width,x)})',label));label+=1
    steps=[(0,1,0,2,4),(4,5,1,6,8),(2,3,-1,3,5),(6,7,-5,7,9)]
    body=[]
    for step,(lo,carry,cin,x,y)in enumerate(steps):
        incoming=f'(Par {cin})'if cin>=0 else f'(Loc {-cin})'
        pos=1 if step==0 else 3 if step==3 else 2
        body.append(f'(Set (Values (Loc {lo}) (Loc {carry})) (MFmt 5 (BCall Bits64_{operation}Chain {incoming} (Par {x}) (Par {y}) (Bits32 17 0 0 0) (Bits2 {pos}))))')
    for i,j in enumerate((0,2,3,4,6,7),1):body.append(f'(Set (Glo {i}) (Loc {j}))')
    globals=' '.join(f'(GDecl {t} "out{i}" -1 4 0 Foam)'for i,t in enumerate(('Bits64','Bits64','Bits1')*2,1))
    locals=' '.join(f'(Decl {t} "v{i}" -1 4)'for i,t in enumerate(('Bits64','Bits1')*4))
    params=' '.join(f'(Decl {t} "p{i}" -1 4)'for i,t in enumerate(('Bits1',)*2+('Bits64',)*8))
    fmt='(DDecl Multis (Decl Bits64 "low" -1 4) (Decl Bits1 "carry" -1 4))'
    return f.unit(globals,locals,params,' '.join(body),' '.join(initial),fmt,initlabels=label),label

def interleaved_division_fixture(same_divisor):
    B=1<<64;rng=random.Random(502280+int(same_divisor));initial=[];label=0
    for _ in range(24):
        da=rng.randrange(1,B);db=da if same_divisor else rng.randrange(1,B)
        values=[rng.getrandbits(64),rng.randrange(da),da,rng.getrandbits(64),rng.randrange(db),db,rng.getrandbits(64),rng.getrandbits(64)]
        qa,ra=divmod(values[1]*B+values[0],da);qb,rb=divmod(values[4]*B+values[3],db)
        qa1,ra1=divmod(ra*B+values[6],da);qb1,rb1=divmod(rb*B+values[7],db)
        initial.append('(OCall NOp (Const 1) (Env 0) '+' '.join(f.bits(64,x)for x in values)+')')
        for i,x in enumerate((qa,qa1,ra1,qb,qb1,rb1),1):
            initial.append(f.check(f'(BCall Bits64_EQ (Glo {i}) {f.bits(64,x)})',label));label+=1
    # Deliberately stale IDs claim a single chain. Recognition must replace
    # them with two independent evolving states even for identical divisors.
    body='''
 (Set (Values (Loc 0) (Loc 2)) (MFmt 5 (BCall Chain64_DivStepChain (Par 0) (Par 1) (Par 2) (Bits32 17 0 0 0) (Bits2 1))))
 (Set (Values (Loc 3) (Loc 5)) (MFmt 5 (BCall Chain64_DivStepChain (Par 3) (Par 4) (Par 5) (Bits32 17 0 0 0) (Bits2 2))))
 (Set (Values (Loc 1) (Loc 2)) (MFmt 5 (BCall Chain64_DivStepChain (Par 6) (Loc 2) (Par 2) (Bits32 17 0 0 0) (Bits2 2))))
 (Set (Values (Loc 4) (Loc 5)) (MFmt 5 (BCall Chain64_DivStepChain (Par 7) (Loc 5) (Par 5) (Bits32 17 0 0 0) (Bits2 3))))
 '''+ ' '.join(f'(Set (Glo {i+1}) (Loc {i}))'for i in range(6))
    if same_divisor:body=body.replace('(Par 5)', '(Par 2)')
    globals=' '.join(f'(GDecl Bits64 "out{i}" -1 4 0 Foam)'for i in range(1,7))
    locals=' '.join(f'(Decl Bits64 "v{i}" -1 4)'for i in range(6))
    params=' '.join(f'(Decl Bits64 "p{i}" -1 4)'for i in range(8))
    fmt='(DDecl Multis (Decl Bits64 "q" -1 4) (Decl Bits64 "r" -1 4))'
    return f.unit(globals,locals,params,body,' '.join(initial),fmt,initlabels=label),label

def muladd_fixture(variant):
    # Independent Python integers establish each full-word step, including
    # cin=max and the exact B^2-1 upper bound. No Bits1 truncation is involved.
    count=8 if variant=='eight' else 4;mask=(1<<64)-1;rng=random.Random(502244)
    vectors=[(cin,a,b,c) for cin in (0,1,mask) for a,b,c in
             ((0,0,0),(mask,mask,mask),(mask,0,mask),(0,mask,mask),(mask,1,mask))]
    vectors += [(rng.getrandbits(64),*[rng.getrandbits(64*count)for _ in range(3)])for _ in range(random_samples(32))]
    initial=[];label=0
    for v,(cin,a,b,c) in enumerate(vectors):
        # Boundary patterns repeat the selected word through the entire vector.
        if v<15:a,b,c=(sum(x<<(64*i)for i in range(count))for x in (a,b,c))
        args=[f.bits(64,cin)]+[f.bits(64,(x>>(64*i))&mask)for x in (a,b,c)for i in range(count)]
        initial.append('(OCall NOp (Const 1) (Env 0) '+' '.join(args)+')')
        carry=cin;expected=[];middle=0
        for i in range(count):
            if variant=='disconnected'and i==2:carry=cin
            value=((b>>(64*i))&mask)*((c>>(64*i))&mask)+((a>>(64*i))&mask)+carry
            expected.append(value&mask);carry=value>>64
            if i==1:middle=carry
        expected.append(carry)
        if variant=='live-high':expected.append(middle)
        for i,value in enumerate(expected):
            initial.append(f.check(f'(BCall Bits64_EQ (Glo {i+1}) {f.bits(64,value)})',label));label+=1
        if variant=='effectful':
            initial.append(f.check(f'(BCall Bits64_EQ (Glo {count+2}) {f.bits(64,(v+1)*count)})',label));label+=1
    body=[]
    for i in range(count):
        hint=1 if i==0 else 3 if i==count-1 else 2
        if variant=='stale'and i==2:hint=0
        hintExpression='(OCall Bits2 (Const 2) (Env 0))'if variant=='effectful'else f.bits(2,hint)
        cin='(Par 0)'if i==0 or(variant=='disconnected'and i==2)else f'(Loc {count})'
        arguments=' '.join([cin]+[f'(Par {1+i+j*count})'for j in range(3)]+[hintExpression])
        body.append(f'(Set (Values (Loc {i}) (Loc {count})) (MFmt 5 (BCall Chain64_MulAddHint {arguments})))')
        if variant=='live-high'and i==1:body.append(f'(Set (Glo {count+2}) (Loc {count}))')
    body += [f'(Set (Glo {i+1}) (Loc {i}))'for i in range(count+1)]
    extra=int(variant in ('live-high','effectful'))
    globals=' '.join(f'(GDecl Bits64 "out{i+1}" -1 4 0 Foam)'for i in range(count+1+extra))
    locals=' '.join(f'(Decl Bits64 "v{i}" -1 4)'for i in range(count+1))
    params=' '.join(f'(Decl Bits64 "p{i}" -1 4)'for i in range(1+3*count))
    text=f.unit(globals,locals,params,' '.join(body),' '.join(initial),
                formats='(DDecl Multis (Decl Bits64 "low" -1 4) (Decl Bits64 "high" -1 4))',initlabels=label)
    if variant=='effectful':
        text=text.replace('(Decl Prog "kernel" -1 4))','(Decl Prog "kernel" -1 4) (Decl Prog "hintEffect" -1 4))')
        helper='(Def (Const 2) (Prog 0 0 Bits2 0 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4) (Seq (Set (Glo '+str(count+2)+') (BCall Nat64_Add (Glo '+str(count+2)+') '+f.bits(64,1)+')) (Return (Bits2 2))))) '
        text=text.replace('(Def (Glo 0)',helper+'(Def (Glo 0)',1)
    return text,label


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('source',type=Path)
    p.add_argument('--automatic',action='store_true',help='Recompute supplied hints from authoritative value flow')
    p.add_argument('--case',action='append',default=[],help='Focused case name, e.g. unused-results')
    p.add_argument('--shared-controls', action='store_true',
                   help='Explicit suite already ran nullable and unused-result controls')
    a=p.parse_args()
    if a.shared_controls and (not a.automatic or a.case):
        p.error('shared controls require the complete automatic suite')
    root=a.root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='chain-hints-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root));cc=shlex.split(os.environ.get('HOST_CC','cc'))
    profile=(root/'.aldor-build-profile').read_text();box=re.search(r'^boxing=([12])$',profile,re.M)
    if not box:raise SystemExit('Missing verified boxing profile')
    commands=[];results={};optimization=['-Qnative-chain'] if a.automatic else []
    def check(name,ok,count=1):
        results[name]=dict(passed=count if ok else 0,failed=0 if ok else 1,skipped=0)
        if not ok:raise RuntimeError(name)
    def run(w,label,argv):
        argv=list(map(str,argv));r=subprocess.run(argv,cwd=w,env=env,text=True,capture_output=True,timeout=60)
        (w/(label+'.log')).write_text(r.stdout+r.stderr)
        commands.append(dict(argv=argv,cwd=str(w),exit=r.returncode))
        check(w.name+'/'+label,r.returncode==0)
        return r
    # Neither control passes the automatic-recognition switch.
    def common_controls():
        nullable=out/'nullable';nullable.mkdir()
        (nullable/'test.c').write_text('#include "foam_c.h"\n#include "foamc_adapter.h"\nint main(void) {\n for(unsigned h=0;h<4;++h) {\n  FiBits64 lo=17;FiBits1 carry=0;\n  foamc_Bits64_AddCarryHint(1,UINT64_MAX,0,(FiChainHint)h,&lo,0);\n  if(lo!=0)return 1;\n  foamc_Bits64_AddCarryHint(1,UINT64_MAX,0,(FiChainHint)h,0,&carry);\n  if(carry!=1)return 2;\n  foamc_Bits64_SubBorrowHint(1,0,UINT64_MAX,(FiChainHint)h,&lo,0);\n  if(lo!=0)return 3;\n  foamc_Bits64_SubBorrowHint(1,0,UINT64_MAX,(FiChainHint)h,0,&carry);\n  if(carry!=1)return 4;\n  foamc_Bits64_AddCarryHint(1,UINT64_MAX,0,(FiChainHint)h,0,0);\n  foamc_Bits64_SubBorrowHint(1,0,UINT64_MAX,(FiChainHint)h,0,0);\n }\n return 0;\n}\n')
        # Direct hinted calls must retain full-word mathematics and nullable
        # outputs for every hint, independently of compiler composition.
        nullableText=(nullable/'test.c').read_text()
        nullableText=nullableText.replace(' }\n return 0;',r'''
  FiBits64 high=17;
  foamc_Chain64_MulAddHint(UINT64_MAX,UINT64_MAX,UINT64_MAX,UINT64_MAX,(FiChainHint)h,&lo,0);
  if(lo!=UINT64_MAX)return 5;
  foamc_Chain64_MulAddHint(UINT64_MAX,UINT64_MAX,UINT64_MAX,UINT64_MAX,(FiChainHint)h,0,&high);
  if(high!=UINT64_MAX)return 6;
  foamc_Chain64_MulAddHint(UINT64_MAX,0,UINT64_MAX,UINT64_MAX,(FiChainHint)h,&lo,&high);
  if(lo!=0||high!=UINT64_MAX)return 7;
  foamc_Chain64_MulAddHint(UINT64_MAX,UINT64_MAX,UINT64_MAX,UINT64_MAX,(FiChainHint)h,0,0);
 }
 return 0;''')
        (nullable/'test.c').write_text(nullableText)
        for mode,extra in [('native',[]),('portable',['-DFOAMC_PORTABLE_CHAIN=1'])]:
            run(nullable,mode+'-build',cc+['-std=c99','-O2','-DFOAM_BOX_REP='+box[1],*extra,'-I'+str(root/'include'),'test.c','-o',nullable/mode])
            run(nullable,mode+'-run',[nullable/mode]);check('nullable/'+mode+'-assertions',True,28)
        if not a.case or 'unused-results' in a.case:
            w=out/'unused-results';w.mkdir()
            initial='(BCall Chain64_DivLoHIHint '+f.bits(64,42)+' '+f.bits(64,0)+' '+f.bits(64,2)+' (Bits2 0))'
            (w/'smoke.fm').write_text(f.unit('','','','',initial))
            run(w,'generate',[root/'bin/aldor','-Q0','-Fc','smoke.fm'])
            generated=(w/'smoke.c').read_text()
            init=re.search(r'\b(INIT__0_\w+)\(void\)',generated)[1]
            closure=re.search(r'extern FiClos (G_\w+_smoke);',generated)[1]
            (w/'driver.c').write_text(f'#include "smoke.c"\nint main(void){{{init}();((void(*)(FiEnv)){closure}->prog->fun)({closure}->env);return 0;}}\n')
            run(w,'build',cc+['-std=c99','-O2','-DFOAM_BOX_REP='+box[1],'-I'+str(root/'include'),'driver.c',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o',w/'native'])
            run(w,'execute',[w/'native'])
            run(w,'interpreter',[root/'bin/aldor','-Q0','-Ginterp','smoke.fm'])

    try:
        if not a.shared_controls:
            common_controls()
        if a.automatic and (not a.case or 'machine-interface' in a.case):
            w=out/'machine-interface';w.mkdir()
            shutil.copyfile(a.source/'lib/axllib/src/machine-new.as',w/'machine-new.as')
            client=(a.source/'modernization/tests/machine-new/chain-id.as').read_text()
            run(w,'provider-AO',[root/'bin/aldor','-laxllib','-Q3','-Fao','-Fc','machine-new.as'])
            driver='''#include "client.c"
int main(void) {
 FiBits64 words[]={0,1,UINT64_MAX,UINT64_C(1)<<63};
 for(unsigned c=0;c<2;++c)for(unsigned a=0;a<4;++a)for(unsigned b=0;b<4;++b) {
  FiBits64 lo;FiBits1 hi;
  chainSingle(c,words[a],words[b],&lo,&hi);
  __uint128_t z=(__uint128_t)words[a]+words[b]+c;
  if(lo!=(FiBits64)z || hi!=(FiBits1)(z>>64))return 1;
  chainRequest(c,words[a],words[b],&lo,&hi);
  if(lo!=words[a]-words[b]-c || hi!=(FiBits1)(words[a]<words[b] || (words[a]==words[b] && c)))return 2;
 } return 0;
}
'''
            (w/'driver.c').write_text(driver)
            for q in range(4):
                (w/'client.as').write_text(client)
                run(w,'client-Q'+str(q),[root/'bin/aldor','-laxllib','-Q'+str(q),'-Fao','-Fc','client.as'])
                source_c=(w/'client.c').read_text()
                run(w,'AO-Q'+str(q),[root/'bin/aldor','-Q'+str(q),'-Fc=roundtrip.c','client.ao'])
                for mode in ('source','roundtrip'):
                    generated=source_c if mode=='source'else(w/'roundtrip.c').read_text()
                    check('machine-interface/Q'+str(q)+'/'+mode+'-selector','foamc_Bits64_AddCarryChain(' in generated and 'foamc_Bits64_SubBorrowChain(' in generated)
                    (w/'client.c').write_text(generated)
                    run(w,'build-Q'+str(q)+'-'+mode,cc+['-std=c99','-O2','-DFOAM_BOX_REP='+box[1],'-I'+str(root/'include'),'driver.c','machine-new.c','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o',w/'source-test'])
                    run(w,'execute-Q'+str(q)+'-'+mode,[w/'source-test']);check('machine-interface/Q'+str(q)+'/'+mode+'-oracle',True,64)
            (w/'bad.as').write_text(client.split('export {')[0]+'export {badId:(Bits32,Bits1,Bits64,Bits64)->(Bits64,Bits1);} to Foreign C;\nbadId(id:Bits32,c:Bits1,a:Bits64,b:Bits64):(Bits64,Bits1)==Bits64__AddCarry(c,a,b,id,Single);\n')
            argv=list(map(str,[root/'bin/aldor','-laxllib','-Q3','-Fc','bad.as']))
            r=subprocess.run(argv,cwd=w,env=env,text=True,capture_output=True,timeout=60)
            (w/'runtime-ID-rejection.log').write_text(r.stdout+r.stderr);commands.append(dict(argv=argv,cwd=str(w),exit=r.returncode,expected='diagnostic'))
            check('machine-interface/runtime-ID-rejected',r.returncode>0 and 'chain identity must be a nonnegative Bits32 literal'in r.stdout+r.stderr)
        if a.automatic:
            for width,saturating,variant in ((32,False,'ordinary'),(64,False,'ordinary'),(32,True,'ordinary'),(64,True,'ordinary'),(32,False,'dependent'),(64,False,'dependent'),(32,False,'narrow'),(64,False,'explicit-return')):
                name='Reduction-'+str(width)+('-Sat'if saturating else'')+('-'+variant if variant!='ordinary'else'')
                if a.case and name not in a.case:continue
                w=out/name;w.mkdir();text,assertions=reduction_fixture(width,saturating,variant);(w/'smoke.fm').write_text(text)
                run(w,'generate',[root/'bin/aldor','-Q0',*optimization,'-Fc','smoke.fm']);generated=(w/'smoke.c').read_text()
                check(name+'/branch-selection',generated.count('__asm__ goto(')==1)
                check(name+'/pair-selection',generated.count('__asm__(')==int(not saturating and variant in('ordinary','explicit-return')))
                run(w,'interpreter',[root/'bin/aldor','-Q0',*optimization,'-Ginterp','smoke.fm']);check(name+'/interpreter-oracle',True,assertions)
                run(w,'AO-write',[root/'bin/aldor','-Q0',*optimization,'-Fao','smoke.fm']);run(w,'AO-read',[root/'bin/aldor','-Q0',*optimization,'-Fc=roundtrip.c','smoke.ao'])
                check(name+'/AO-selection',(w/'roundtrip.c').read_text().count('__asm__ goto(')==1)
                (w/'smoke.c').write_text(generated);init=re.search(r'\b(INIT__0_\w+)\(void\)',generated)[1];closure=re.search(r'extern FiClos (G_\w+_smoke);',generated)[1]
                (w/'driver.c').write_text(f'#include "smoke.c"\nint main(void){{{init}();((void(*)(FiEnv)){closure}->prog->fun)({closure}->env);return 0;}}\n')
                for mode,extra in [('native',[]),('portable',['-DFOAMC_PORTABLE_CHAIN=1'])]:
                    run(w,mode+'-build',cc+['-std=c99','-O2','-DFOAM_BOX_REP='+box[1],*extra,'-I'+str(root/'include'),'driver.c',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o',w/mode]);run(w,mode+'-run',[w/mode]);check(name+'/'+mode+'-oracle',True,assertions)
        if a.automatic:
            for variant in ('linked','independent','changed-divisor','none','stale','explicit-return','interleaved-same','interleaved-distinct','overwrite-divisor','join-kill','join-preserve','reverse-labels','effectful','identified-effectful'):
                name='Division-'+variant
                if a.case and name not in a.case:continue
                w=out/name;w.mkdir();text,assertions=interleaved_division_fixture(variant=='interleaved-same')if variant.startswith('interleaved-')else division_fixture(64,variant);(w/'smoke.fm').write_text(text)
                run(w,'generate',[root/'bin/aldor','-Q0',*optimization,'-Fc','smoke.fm'])
                generated=(w/'smoke.c').read_text()
                expected=0 if variant in ('changed-divisor','overwrite-divisor','join-kill','effectful','identified-effectful')else 4 if variant.startswith('interleaved-')else 2
                check(name+'/cache-selection',generated.count('foamc_divstep64_chain(')==expected)
                if variant.startswith('interleaved-'):
                    cells=re.findall(r'\b(T\w+_chainState)\b',generated)
                    check(name+'/separate-activation-cells',len(set(cells))==2)
                if expected:
                    facts=1 if variant=='independent'else 3
                    check(name+'/reuse-proof',bool(re.search(r'FiChain(?:Middle|Last),\s*'+str(facts)+r'L?,',generated)))
                run(w,'interpreter',[root/'bin/aldor','-Q0',*optimization,'-Ginterp','smoke.fm']);check(name+'/interpreter-oracle',True,assertions)
                run(w,'AO-write',[root/'bin/aldor','-Q0',*optimization,'-Fao','smoke.fm'])
                run(w,'AO-read',[root/'bin/aldor','-Q0',*optimization,'-Fc=roundtrip.c','smoke.ao'])
                check(name+'/AO-selection',(w/'roundtrip.c').read_text().count('foamc_divstep64_chain(')==expected)
                if variant in ('interleaved-same','identified-effectful'):
                    run(w,'independent-generate',[root/'bin/aldor','-Q0','-Fc=independent.c','smoke.fm'])
                    independent=(w/'independent.c').read_text()
                    check(name+'/independent-fallback','foamc_Chain64_DivStepChain(' in independent and 'foamc_divstep64_chain(' not in independent)
                    init0=re.search(r'\b(INIT__0_\w+)\(void\)',independent)[1];clos0=re.search(r'extern FiClos (G_\w+_smoke);',independent)[1]
                    (w/'independent-driver.c').write_text(f'#include "independent.c"\nint main(void){{{init0}();((void(*)(FiEnv)){clos0}->prog->fun)({clos0}->env);return 0;}}\n')
                    run(w,'independent-build',cc+['-std=c99','-O2','-DFOAM_BOX_REP='+box[1],'-I'+str(root/'include'),'independent-driver.c',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o',w/'independent'])
                    run(w,'independent-run',[w/'independent']);check(name+'/independent-oracle',True,assertions)
                    for backend,program,runtime,suffix in [('common','sbcl','foam_l.lsp','lsp'),('scheme','guile','foam_s.scm','scm')]:
                        executable=shutil.which(program)
                        if not executable:
                            required=os.environ.get('ALDOR_PRIMITIVE_REQUIRE_LISP'if backend=='common'else'ALDOR_PRIMITIVE_REQUIRE_SCHEME')=='1'
                            if required:check(name+'/'+backend+'-available',False)
                            results[name+'/'+backend]=dict(passed=0,failed=0,skipped=1);continue
                        run(w,backend+'-generate',[root/'bin/aldor','-Q0','-S'+backend,'-Flsp=smoke.'+suffix,'smoke.fm'])
                        output=w/('smoke.'+suffix);driver=w/('driver.'+suffix)
                        filename = sbcl_path if backend == 'common' else str
                        forms='(load '+json.dumps(filename(root/'lib'/runtime))+')\n(load '+json.dumps(filename(output))+')\n'
                        if backend=='common':
                            forms+='(in-package "FOAM-USER")\n(|CCall| |G-smoke|)\n(format t "CHAIN-IDENTITY PASS~%")\n'
                            argv=[executable,'--noinform','--script',driver.name]
                        else:
                            forms+='(|CCall| |G-smoke|)\n(display "CHAIN-IDENTITY PASS\\n")\n'
                            argv=[executable,'--no-auto-compile','-s',driver]
                        driver.write_text(forms);r=run(w,backend+'-run',argv)
                        check(name+'/'+backend+'-oracle','CHAIN-IDENTITY PASS'in r.stdout,assertions)

                (w/'smoke.c').write_text(generated)
                init=re.search(r'\b(INIT__0_\w+)\(void\)',generated)[1];closure=re.search(r'extern FiClos (G_\w+_smoke);',generated)[1]
                (w/'driver.c').write_text(f'#include "smoke.c"\nint main(void){{{init}();((void(*)(FiEnv)){closure}->prog->fun)({closure}->env);return 0;}}\n')
                for mode,extra in [('native',[]),('portable',['-DFOAMC_PORTABLE_CHAIN=1'])]:
                    run(w,mode+'-build',cc+['-std=c99','-O2','-DFOAM_BOX_REP='+box[1],*extra,'-I'+str(root/'include'),'driver.c',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o',w/mode])
                    run(w,mode+'-run',[w/mode]);check(name+'/'+mode+'-oracle',True,assertions)
        for operation in ('AddCarry','SubBorrow','MulAdd')+(('AddCarry32','SubBorrow32')if a.automatic else()):
            variants=('connected','stale','disconnected','effectful','eight','live-high') if operation=='MulAdd' else (('connected','stale','disconnected','extra-use','alias','effectful','interleaved') if a.automatic else ('connected','stale','disconnected','effectful'))
            if operation.endswith('32'):variants=('connected','extra-use','alias')
            for variant in variants:
                if a.case and operation+'-'+variant not in a.case:continue
                w=out/(operation+'-'+variant);w.mkdir();text,assertions=fixture(operation,variant)
                (w/'smoke.fm').write_text(text)
                run(w,'generate',[root/'bin/aldor','-Q0',*optimization,'-Fc','-Ffm=annotated.fm','smoke.fm'])
                generated=(w/'smoke.c').read_text()
                expected=(2 if variant=='disconnected' else int(variant in ('connected','stale'))) if a.automatic else int(variant=='connected')
                if operation=='MulAdd':
                    if variant=='disconnected' and not a.automatic:
                        # The disconnected first pair cannot use its supplied
                        # unfinished hints. Its final Middle/Last pair is still
                        # a valid independently checked full-word suffix; no
                        # implicit processor state crosses that boundary.
                        expected=1
                    elif variant=='eight':expected=2
                    elif variant=='live-high':
                        # Recomputed hints split at the observed high word and
                        # permit BOTH independent two-step chains. Explicit
                        # hints leave the first pair unterminated; only the
                        # second pair composes. The Glo6 oracle must still see
                        # the materialized intermediate state in either mode.
                        expected=2 if a.automatic else 1
                check(w.name+'/composition',generated.count('__asm__(')==expected)
                if a.automatic and variant=='interleaved':
                    annotated=(w/'annotated.fm').read_text()
                    check(w.name+'/independent-identities',all(f'(Bits32 {i} 0 0 0)' in annotated for i in (1,2)))
                if a.automatic and variant in ('connected','alias'):
                    annotated=(w/'annotated.fm').read_text()
                    check(w.name+'/literal-chain-id','Chain' in annotated and '(Bits32 1 0 0 0)' in annotated)
                if variant=='alias':check(w.name+'/alias-identity',(w/'annotated.fm').read_text().count(('Bits32_'+operation[:-2]if operation.endswith('32')else'Bits64_'+operation)+'Chain')==2)
                if variant=='extra-use':check(w.name+'/retained-state',('foamc_Bits64_'+operation+'Hint') not in generated)
                run(w,'interpreter',[root/'bin/aldor','-Q0',*optimization,'-Ginterp','smoke.fm'])
                check(w.name+'/interpreter-oracle',True,assertions)
                if variant=='connected':
                    run(w,'AO-write',[root/'bin/aldor','-Q0',*optimization,'-Fao','smoke.fm'])
                    run(w,'AO-read',[root/'bin/aldor','-Q0',*optimization,'-Fc=roundtrip.c','smoke.ao'])
                    check(w.name+'/AO-composition',(w/'roundtrip.c').read_text().count('__asm__(')==1)
                # AO-only compilation may remove the earlier transient C file.
                (w/'smoke.c').write_text(generated)
                init=re.search(r'\b(INIT__0_\w+)\(void\)',generated)[1]
                closure=re.search(r'extern FiClos (G_\w+_smoke);',generated)[1]
                (w/'driver.c').write_text(f'#include "smoke.c"\nint main(void){{{init}();((void(*)(FiEnv)){closure}->prog->fun)({closure}->env);return 0;}}\n')
                for mode,extra in [('native',[]),('portable',['-DFOAMC_PORTABLE_CHAIN=1'])]:
                    binary=w/mode
                    run(w,mode+'-build',cc+['-std=c99','-O2','-DFOAM_BOX_REP='+box[1],*extra,'-I'+str(root/'include'),'driver.c',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o',binary])
                    run(w,mode+'-run',[binary]);check(w.name+'/'+mode+'-oracle',True,assertions)
        if a.automatic:
            bad=out/'malformed';bad.mkdir()
            text,_=fixture('AddCarry')
            for label,replacement in [('carrier',f.bits(64,1)),('arity','')]:
                (bad/'smoke.fm').write_text(text.replace(f.bits(2,1),replacement,1))
                for backend,flags in [('C',['-Fc']),('interpreter',['-Ginterp'])]:
                    argv=list(map(str,[root/'bin/aldor','-Q0','-Qnative-chain',*flags,'smoke.fm']))
                    r=subprocess.run(argv,cwd=bad,env=env,text=True,capture_output=True,timeout=60)
                    (bad/(label+'-'+backend+'.log')).write_text(r.stdout+r.stderr)
                    commands.append(dict(argv=argv,cwd=str(bad),exit=r.returncode,expected='diagnostic'))
                    check('malformed/'+label+'/'+backend,r.returncode>0)
    except Exception as error:
        if not any(r['failed'] for r in results.values()):results['harness']=dict(passed=0,failed=1,skipped=0)
        (out/'failure.txt').write_text(str(error));print('FAIL:',error)
    (out/'results.json').write_text(json.dumps(dict(results=results,commands=commands),indent=2)+'\n')
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_bytes((out/'results.json').read_bytes())
    totals={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped')}
    print(('Automatic' if a.automatic else 'Explicit')+' chain hints: PASS=%d FAIL=%d SKIP=%d'%(totals['passed'],totals['failed'],totals['skipped']))
    print('artifacts='+str(out));return int(bool(totals['failed']))

if __name__=='__main__':raise SystemExit(main())
