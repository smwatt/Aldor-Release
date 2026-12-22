#!/usr/bin/env python3
# foam-chain-loop.py: Counted native chains: independent
# graph/alias/remainder and effect controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Counted native chains: independent graph/alias/remainder and effect controls.

The fixtures express ordinary scalar FOAM. Python arbitrary-precision arithmetic
is the oracle, including sequential semantics for shifted overlaps (which must
use the original path). The native and forced-portable products execute exactly
the same cases. No timing assertion belongs to this correctness gate.
"""
from pathlib import Path
import argparse,importlib.util,json,os,random,re,shlex,subprocess,tempfile,struct
spec=importlib.util.spec_from_file_location('chain_loop_fixture',Path(__file__).with_name('foam-loop-arithmetic.py'));f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)

def fixture(operation,reentry=False,effect=False,reset=False,live=False,payload=64):
    product=operation.startswith('MulAdd')
    source='(Cast TR (Loc 5))'if reentry else'(Par 1)'
    left=f'(TRElt 5 {source} (BCall Nat64_Add (Par 4) (Loc 0)) 0)'
    right='(TRElt 5 (Par 2) (BCall Nat64_Add (Par 5) (Loc 0)) 0)'
    addend=right if operation=='MulAddArray' else f.bits(64,int(operation=='MulAddExtra'))
    call=f'(BCall Chain64_MulAdd (Loc 1) {addend} (Par 8) {left})'if product else f'(BCall Bits{payload}_{operation} (Loc 1) {left} {right})'
    body=f'''(Set (Loc 0) {f.bits(64,0)}) (Set (Loc 1) (Par 7))
 {'(Set (Loc 2) '+f.bits(64,0)+')'if live else''}
 (Label 0) (If (BCall Nat64_LT (Loc 0) (Par 6)) 1) (Goto 2) (Label 1)
 {'(Set (Loc 1) (Par 7))'if reset else''}
 (Set (Values (Loc 2) (Loc 3)) (MFmt 6 {call}))
 (Set (TRElt 5 (Par 0) (BCall Nat64_Add (Par 3) (Loc 0)) 0) (Loc 2))
 (Set (Loc 1) (Loc 3))
 {'(OCall NOp (Const 2) (Env 0))'if effect else''}
 (Set (Loc 0) (BCall Nat64_Add (Loc 0) {f.bits(64,1)})) (Goto 0) (Label 2)'''
    if reentry:
        body=f'''(Set (Loc 4) {f.bits(64,0)}) (Set (Loc 5) (Cast Word (Par 1)))
 (Label 3) (If (BCall Nat64_LT (Loc 4) {f.bits(64,2)}) 4) (Goto 5) (Label 4)
 {body}
 (Set (Loc 5) (Cast Word (Par 2))) (Set (Loc 4) (BCall Nat64_Add (Loc 4) {f.bits(64,1)})) (Goto 3) (Label 5)'''
    body+=' (Set (Glo 1) (Loc 1))'+(' (Set (Glo 2) (Loc 2))'if live else'')
    globals='(GDecl Bits1 "carry" -1 4 0 Foam)'+(' (GDecl Bits64 "effects" -1 4 0 Foam)'if effect else'')+(f' (GDecl Bits{payload} "low" -1 4 0 Foam)'if live else'')
    locals=' '.join(f'(Decl {t} "v{i}" -1 4)'for i,t in enumerate(('Bits64','Bits1','Bits'+str(payload),'Bits1','Bits64','Word')))
    params=' '.join(f'(Decl {t} "p{i}" {5 if t=="TR"else -1} 4)'for i,t in enumerate(('TR','TR','TR','Bits64','Bits64','Bits64','Bits64','Bits1')))
    formats=f'(DDecl TrailingArray (Decl NOp "" -1 1) (Decl Bits64 "length" -1 4) (Decl Bits{payload} "" -1 4)) (DDecl Multis (Decl Bits{payload} "low" -1 4) (Decl Bits1 "carry" -1 4))'
    text=f.unit(globals,locals,params,body,'',formats,labels=6 if reentry else 3)
    if effect:
        text=text.replace('(Decl Prog "kernel" -1 4))','(Decl Prog "kernel" -1 4) (Decl Prog "effect" -1 4))')
        helper=f'(Def (Const 2) (Prog 0 0 NOp 0 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4) (Seq (Set (Glo 2) (BCall Nat64_Add (Glo 2) {f.bits(64,1)})) (Return (Values))))) '
        text=text.replace('(Def (Glo 0)',helper+'(Def (Glo 0)',1)
    if product:
        text=text.replace('(GDecl Bits1 "carry"','(GDecl Bits64 "carry"').replace('(Decl Bits1 "v1"','(Decl Bits64 "v1"').replace('(Decl Bits1 "v3"','(Decl Bits64 "v3"')
        text=text.replace('(Decl Bits1 "p7" -1 4)', '(Decl Bits64 "p7" -1 4) (Decl Bits64 "multiplier" -1 4)')
        text=text.replace('(Decl Bits1 "carry"','(Decl Bits64 "carry"')
    return text

def driver(generated,operation,factor,reentry,effect,reset=False,live=False,payload=64):
    mask=(1<<payload)-1;rng=random.Random(502250);capacity=80;cases=[]
    product=operation.startswith('MulAdd')
    lengths=sorted(set((0,1,2,factor-1,factor,factor+1,2*factor-1,2*factor,2*factor+1,64,65)))
    for n in lengths:
      for alias in range(6):
       for seed in ((0,1,mask)if product else(0,1)):
        for pattern in range(4 if product else 2):
         multiplier=(0,1,mask,rng.getrandbits(64))[pattern]if product else 0
         a=[rng.getrandbits(payload)if pattern else mask for _ in range(capacity)]
         b=[rng.getrandbits(payload)if pattern else 1 if i==4 else 0 for i in range(capacity)]
         r=[rng.getrandbits(payload)for _ in range(capacity)];aa=a.copy();bb=b.copy();rr=r.copy()
         x=aa;y=aa if alias==5 else bb;dest=aa if alias in (1,3,4,5)else bb if alias==2 else rr
         sx=2;sy=2 if alias==5 else 4;sr={0:6,1:2,2:4,3:3,4:1,5:2}[alias]
         for passIndex in range(2 if reentry else 1):
          carry=seed;xx=y if passIndex else x
          for i in range(n):
           if reset:carry=seed
           z=xx[sx+i]*multiplier+carry+(y[sy+i] if operation=='MulAddArray' else int(operation=='MulAddExtra'))if product else xx[sx+i]+y[sy+i]+carry if operation=='AddCarry'else xx[sx+i]-y[sy+i]-carry
           dest[sr+i]=z&mask;carry=z>>payload if product or operation=='AddCarry'else int(z<0)
         def vector(v):return '{'+','.join('UINT64_C('+str(x)+')'for x in v)+'}'
         cases.append('{'+f'{n},{alias},UINT64_C({seed}),{sr},{sx},{sy},UINT64_C({carry}),UINT64_C({multiplier}),'+','.join(vector(v)for v in (a,b,r,dest))+'}')
    carryName=re.search(r'FiBits'+('64'if product else'1')+r'\s+(G_\w+_carry)\b',generated)[1]
    effectsName=re.search(r'FiBits64\s+(G_\w+_effects)\b',generated)[1]if effect else''
    lowName=re.search(r'FiBits'+str(payload)+r'\s+(G_\w+_low)\b',generated)[1]if live else''
    code='''#include "smoke.c"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
struct Case{unsigned n,alias;uint64_t seed;unsigned sr,sx,sy;uint64_t carry,multiplier,a[80],b[80],r[80],expected[80];};
static const struct Case cases[]={'''+','.join(cases)+'''};
int main(void){PFmt5 a=calloc(1,sizeof(*a)+80*sizeof(a->tail[0])),b=calloc(1,sizeof(*b)+80*sizeof(b->tail[0])),r=calloc(1,sizeof(*r)+80*sizeof(r->tail[0]));if(!a||!b||!r)return 2;
for(unsigned t=0;t<sizeof(cases)/sizeof(*cases);++t){const struct Case*c=&cases[t];
for(unsigned i=0;i<80;++i){a->tail[i].X0=c->a[i];b->tail[i].X0=c->b[i];r->tail[i].X0=c->r[i];}
PFmt5 d=c->alias==0?r:c->alias==2?b:a;PFmt5 y=c->alias==5?a:b;
RESET_EFFECT
CF1_kernel(0,(FiWord)(uintptr_t)d,(FiWord)(uintptr_t)a,(FiWord)(uintptr_t)y,c->sr,c->sx,c->sy,c->n,STATE_ARGUMENTS);
if(CARRY!=c->carry){fprintf(stderr,"carry case%u n%u alias%u got%u expected%u\\n",t,c->n,c->alias,(unsigned)CARRY,c->carry);return 1;}
for(unsigned i=0;i<80;++i)if(d->tail[i].X0!=c->expected[i]){fprintf(stderr,"payload case%u n%u alias%u at%u\\n",t,c->n,c->alias,i);return 1;}
CHECK_EFFECT
CHECK_LOW
}free(a);free(b);free(r);puts("PASS COUNT native loop graph/alias/remainder controls");return 0;}
'''
    return code.replace('STATE_ARGUMENTS','(FiBits64)c->seed,c->multiplier'if product else'(FiBits1)c->seed').replace('CARRY',carryName).replace('COUNT',str(len(cases))).replace('RESET_EFFECT',effectsName+'=0;'if effect else'').replace('CHECK_EFFECT',f'if({effectsName}!=c->n)return 1;'if effect else'').replace('CHECK_LOW',f'if({lowName}!=(c->n?c->expected[c->sr+c->n-1]:0))return 1;'if live else'')

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('source',type=Path);p.add_argument('--factor',type=int,choices=(2,4,8,16),default=4);p.add_argument('--case',action='append',default=[]);p.add_argument('--width',type=int,choices=(32,64),default=64);a=p.parse_args();root=a.root.resolve()
 scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
 out=Path(tempfile.mkdtemp(prefix='chain-loop-',dir=scratch))
 env=dict(os.environ,ALDORROOT=str(root));cc=shlex.split(os.environ.get('HOST_CC','cc'));box=re.search(r'^boxing=([12])$',(root/'.aldor-build-profile').read_text(),re.M)
 if not box:raise SystemExit('Missing verified boxing profile')
 commands=[];results={};options=['-Q0','-Qunroll','-Qunroll-factor='+str(a.factor),'-Qmemory-schedule','-Qnative-chain','-Qnative-loop-chain']
 def check(name,ok,count=1):
  results[name]=dict(passed=count if ok else 0,failed=int(not ok),skipped=0)
  if not ok:raise RuntimeError(name)
 def run(w,label,args):
  args=list(map(str,args));r=subprocess.run(args,cwd=w,env=env,capture_output=True,text=True,timeout=90);(w/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(argv=args,cwd=str(w),exit=r.returncode));check(w.name+'/'+label,r.returncode==0);return r
 try:
  cases=[(op+suffix,op,reentry,effect,False,False)for op in ('AddCarry','SubBorrow')for suffix,reentry,effect in (('',False,False),('-reentry',True,False),('-effect',False,True))]
  cases += [(op+suffix,op,reentry,effect,False,False)for op in ('MulAdd',)for suffix,reentry,effect in (('',False,False),('-reentry',True,False),('-effect',False,True))]
  cases += [('MulAdd-array-addend','MulAddArray',False,False,False,False),('MulAdd-array-reentry','MulAddArray',True,False,False,False),('MulAdd-extra-addend','MulAddExtra',False,False,False,False),('MulAdd-reset','MulAdd',False,False,True,False),('MulAdd-live-low','MulAdd',False,False,False,True)]
  cases += [('AddCarry-reset','AddCarry',False,False,True,False),('SubBorrow-live-low','SubBorrow',False,False,False,True)]
  if a.width==32:cases=[x for x in cases if not x[1].startswith('MulAdd')]
  if set(a.case)-{x[0]for x in cases}:raise RuntimeError('Unknown case')
  for name,op,reentry,effect,reset,live in cases:
   if a.case and name not in a.case:continue
   w=out/name;w.mkdir();(w/'smoke.fm').write_text(fixture(op,reentry,effect,reset,live,a.width));run(w,'generate',[root/'bin/aldor',*options,'-Fc','smoke.fm']);c=(w/'smoke.c').read_text();selected=('FOAMC_CHAIN'+str(a.width)+'_LOOP_BEGIN')in c
   check(name+'/selection',selected==(not(effect or reset or live or op=='MulAddExtra' or (op=='MulAddArray' and a.factor>8)) and struct.calcsize('P')==8))
   (w/'driver.c').write_text(driver(c,op,a.factor,reentry,effect,reset,live,a.width))
   run(w,'AO-write',[root/'bin/aldor',*options,'-Fao','smoke.fm']);run(w,'AO-read',[root/'bin/aldor',*options,'-Fc=roundtrip.c','smoke.ao']);check(name+'/AO-selection',(('FOAMC_CHAIN'+str(a.width)+'_LOOP_BEGIN')in(w/'roundtrip.c').read_text())==selected)
   for mode,extra in [('native',[]),('portable',['-DFOAMC_PORTABLE_CHAIN=1'])]:
    (w/'smoke.c').write_text(c)
    run(w,mode+'-build',cc+['-std=c99','-O2','-DFOAM_BOX_REP='+box[1],*extra,'-I'+str(root/'include'),'driver.c',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o',w/mode])
    r=run(w,mode+'-run',[w/mode]);m=re.search(r'PASS (\d+)',r.stdout);check(name+'/'+mode+'-oracle',m is not None,int(m[1])if m else 1)
 except Exception as error:
  if not any(x['failed']for x in results.values()):results['harness']=dict(passed=0,failed=1,skipped=0)
  (out/'failure.txt').write_text(str(error));print('FAIL',error,flush=True)
 (out/'results.json').write_text(json.dumps(dict(results=results,commands=commands),indent=2)+'\n')
 if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_bytes((out/'results.json').read_bytes())
 totals={k:sum(x[k]for x in results.values())for k in ('passed','failed','skipped')};print('Native chain loops: PASS={passed} FAIL={failed} SKIP={skipped}'.format(**totals));print('artifacts='+str(out));return int(bool(totals['failed']))
if __name__=='__main__':raise SystemExit(main())
