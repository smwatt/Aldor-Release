#!/usr/bin/env python3
# foam-memory-schedule.py: Native scheduling: exact correspondence, shifted
# overlap and sequential oracle.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Native scheduling: exact correspondence, shifted overlap and sequential oracle."""
from pathlib import Path
import argparse,importlib.util,json,os,random,re,shlex,struct,subprocess,tempfile
p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('source',type=Path);p.add_argument('--factor',type=int,choices=(2,4,8),default=4);p.add_argument('--case',action='append',default=[]);a=p.parse_args()
root=a.root.resolve();src=a.source.resolve();test=src/'modernization/tests';spec=importlib.util.spec_from_file_location('loop_fixture',test/'foam-loop-arithmetic.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
out=Path(tempfile.mkdtemp(prefix='memory-schedule-',dir=scratch))
results={};commands=[];env=dict(os.environ,ALDORROOT=str(root));cc=shlex.split(os.environ.get('HOST_CC','cc'));boxing=re.search(r'^boxing=([12])$',(root/'.aldor-build-profile').read_text(),re.M)
if not boxing:raise SystemExit('Missing verified native boxing profile')
boxflag='-DFOAM_BOX_REP='+boxing[1]
def run(w,label,args):
 args=list(map(str,args));r=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=45);commands.append(dict(argv=args,cwd=str(w),exit=r.returncode));(w/(label+'.out')).write_text(r.stdout);(w/(label+'.err')).write_text(r.stderr);results[str(w.relative_to(out))+'/'+label]=dict(passed=int(r.returncode==0),failed=int(r.returncode!=0),skipped=0)
 if r.returncode:raise RuntimeError(label+': '+r.stdout+r.stderr)
 return r

def fixture(kind):
 if kind=='metadata-copy':
  text=metadata_fixture(False)
  text=text.replace('(Label 1)','(Label 1) (Set (Loc 7) (Cast Word (Par 1)))')
  return text.replace('(RElt 6 (Par 1) ','(RElt 6 (Cast Rec (Loc 7)) ')
 if kind in ('metadata','metadata-reentry'):return metadata_fixture(kind=='metadata-reentry')
 tr='(DDecl TrailingArray (Decl NOp "" -1 1) (Decl Bits64 "length" -1 4) (Decl Bits64 "" -1 4))'
 exact=kind=='exact';fresh=kind=='fresh';after=kind=='read-after-write';iw=32 if kind=='index32'else 64;index='Bits'+str(iw);nat='Nat'+str(iw)
 x='(Cast TR (Loc 7))' if kind in ('reentry','changing-base') else '(Loc 5)' if fresh else '(Par 0)' if exact or after else '(Par 1)';r='(Loc 4)'if fresh else '(Par 0)'
 ix=f'(BCall {nat}_Add (Loc 0) {"(Par 2)" if exact or after else "(Par 3)"})';ir=f'(BCall {nat}_Add (Loc 0) (Par 2))'
 read=f'(Set (Loc 2) (TRElt 5 {x} {ix} 0))';write=f'(Set (TRElt 5 {r} {ir} 0) (Loc 3))'
 math='(Set (Loc 3) (BCall Nat64_Add (Loc 2) (Loc 1))) (Set (Loc 1) (Loc 3))'
 body='(Set (Loc 0) '+m.bits(iw,0)+') (Set (Loc 1) (Par 5))'
 if fresh:
  # Both allocations are live, immutable bindings through the complete loop.
  # Their distinct reaching definitions prove independence without guards.
  body+=' (Set (Loc 4) (TRNew 5 '+m.bits(64,64)+')) (Set (Loc 5) (TRNew 5 '+m.bits(64,64)+'))'
 body+=f' (Label 0) (If (BCall {nat}_LT (Loc 0) (Par 4)) 1) (Goto 2) (Label 1) (NOp)'
 if after:body+=' (Set (Loc 3) (Loc 1)) '+write+' '+read+' '+math
 else:body+=' '+read+' '+math+' '+write
 if kind=='changing-base':
  # A changing original root cannot share a cached base-address proof.
  body+=' (Set (Loc 7) (Cast Word (Par 0)))'
 body+=f' (Set (Loc 0) (BCall {nat}_Add (Loc 0) '+m.bits(iw,1)+')) (Goto 0) (Label 2)'
 if kind=='changing-base':body='(Set (Loc 7) (Cast Word (Par 1))) '+body
 params=' '.join(f'(Decl {t} "p{i}" {5 if t=="TR"else -1} 4)'for i,t in enumerate(('TR','TR',index,index,index,'Bits64')))
 locals=' '.join(f'(Decl {t} "v{i}" {5 if t=="TR"else -1} 4)'for i,t in enumerate((index,'Bits64','Bits64','Bits64','TR','TR','Bits64','Word')))
 if kind=='reentry':
  body=f'(Set (Loc 6) {m.bits(64,0)}) (Set (Loc 7) (Cast Word (Par 1))) (Label 3) (If (BCall Nat64_LT (Loc 6) {m.bits(64,2)}) 4) (Goto 5) (Label 4) '+body
  body+=f' (Set (Loc 7) (Cast Word (Par 0))) (Set (Loc 6) (BCall Nat64_Add (Loc 6) {m.bits(64,1)})) (Goto 3) (Label 5)'
 if kind=='heap-bound':
  # The expanded hint belongs to the whole program. A shape-compatible
  # three-block loop must independently prove its bound is invariant.
  bound='(TRElt 5 (Par 1) '+m.bits(64,0)+' 0)'
  step=read+' '+math+' '+write+' (Set (Loc 0) (BCall Nat64_Add (Loc 0) '+m.bits(64,1)+'))'
  body=f'(Set (Loc 0) {m.bits(64,0)}) (Set (Loc 1) (Par 5)) (Label 0) (If (BCall Nat64_LT (Loc 0) {bound}) 3) (Goto 2) (Label 3) (If (BCall Nat64_LT (BCall Nat64_Sub {bound} (Loc 0)) {m.bits(64,a.factor)}) 4) (Label 1) '+(' '+step)*a.factor+' (Goto 0) (Label 4) (Goto 2) (Label 2)'
  text=m.unit('',locals,params,body,'(NOp)',tr,labels=5)
  return text.replace('(Prog 0 5 NOp 0 0','(Prog 0 5 NOp 0 16384')
 return m.unit('',locals,params,body,'(NOp)',tr,labels=6 if kind=='reentry'else 3)

def metadata_fixture(reentry):
 # The second field can alias the destination's first payload word. A failed
 # metadata guard must preserve its repeated reads. Reentry changes both the
 # metadata owner and bias, requiring a fresh successful cache initialization.
 text=fixture('reentry' if reentry else 'general')
 trailing='(DDecl TrailingArray (Decl NOp "" -1 1) (Decl Bits64 "length" -1 4) (Decl Bits64 "" -1 4))'
 record='(DDecl Records (Decl Bits64 "" -1 4) (Decl Bits64 "" -1 4))'
 text=text.replace(trailing,trailing+' '+record)
 text=text.replace('(Decl TR "p1" 5 4)','(Decl Rec "p1" 6 4)')
 text=text.replace('(Decl Bits64 "p5" -1 4))','(Decl Bits64 "p5" -1 4) (Decl Rec "p6" 6 4))')
 owner='(Cast Rec (Loc 7))' if reentry else '(Par 1)'
 old='(Cast TR (Loc 7))' if reentry else '(Par 1)'
 data='(Cast TR (Cast Word (RElt 6 '+owner+' 0)))'
 text=text.replace('(TRElt 5 '+old+' ','(TRElt 5 '+data+' ')
 text=text.replace('(BCall Nat64_Add (Loc 2) (Loc 1))','(BCall Nat64_Add (BCall Nat64_Add (Loc 2) (Loc 1)) (RElt 6 '+owner+' 1))')
 if reentry:text=text.replace('(Set (Loc 7) (Cast Word (Par 0)))','(Set (Loc 7) (Cast Word (Par 6)))')
 return text

def metadata_driver(c,reentry):
 # All accessed fields have the same Bits64 C type. The aliased record overlays
 # the array header and first payload word; only the latter is mutated. Its
 # pointer field stays outside all stores. Ordinary metadata records are disjoint.
 # This is a byte-overlap control, not a claim that unequal pointers are disjoint.
 guards=c.count('fiScheduleIndependent(')
 return r'''#include "foam_c.h"
static unsigned guardCalls;
static int observedGuard(const void*d,size_t ds,size_t dz,const void*s,size_t ss,size_t sz,uint64_t n,int metadata,int exact){
 ++guardCalls;return fiScheduleIndependent(d,ds,dz,s,ss,sz,n,metadata,exact);
}
#define fiScheduleIndependent observedGuard
#include "smoke.c"
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
int main(void){
 PFmt5 a=calloc(1,sizeof(*a)+64*sizeof(a->tail[0])),b=calloc(1,sizeof(*b)+64*sizeof(b->tail[0]));
 if(!a||!b)return 2;unsigned checks=0;
 for(unsigned n=0;n<=17;++n)for(unsigned mode=0;mode<5;++mode)for(unsigned seed=0;seed<2;++seed){
  uint64_t expected[64],source[64];
  for(unsigned i=0;i<64;++i){a->tail[i].X0=i+2;b->tail[i].X0=3*i+1;expected[i]=i+2;source[i]=3*i+1;}
  unsigned rs=mode==2?1:0,xs=mode==3?1:0;int alias=mode!=0;
  struct Fmt6 first={0},second={0};
  PFmt6 active=mode==4?(PFmt6)a:&first;
  active->X0=(uint64_t)(uintptr_t)(alias?a:b);
  if(mode!=4)active->X1=7;
  second.X0=(uint64_t)(uintptr_t)a;second.X1=11;
  for(unsigned pass=0;pass<PASSES;++pass){uint64_t carry=seed;
   for(unsigned i=0;i<n;++i){uint64_t coefficient=pass?11:mode==4?expected[0]:7;
    carry+=(pass||alias?expected[xs+i]:source[xs+i])+coefficient;expected[rs+i]=carry;
   }
  }
  unsigned before=guardCalls;
  CF1_kernel((FiEnv)0,(FiWord)(uintptr_t)a,(FiWord)(uintptr_t)active,rs,xs,n,seed,(FiWord)(uintptr_t)&second);
  unsigned wanted=GUARDS && n>=FACTOR?(mode==2||mode==3?GUARDS-1:GUARDS)*PASSES:0;
  if(guardCalls-before!=wanted){fprintf(stderr,"metadata cache guards n=%u mode=%u actual=%u expected=%u\n",n,mode,guardCalls-before,wanted);return 1;}
  for(unsigned i=0;i<64;++i)if(a->tail[i].X0!=expected[i]){fprintf(stderr,"metadata n=%u mode=%u seed=%u index=%u actual=%llu expected=%llu\n",n,mode,seed,i,(unsigned long long)a->tail[i].X0,(unsigned long long)expected[i]);return 1;}
  ++checks;
 }
 free(a);free(b);printf("PASS %u metadata alias/reentry controls\n",checks);return 0;
}
'''.replace('PASSES',str(2 if reentry else 1)).replace('FACTOR',str(a.factor)).replace('GUARDS',str(guards))

def muladd_fixture(broadcast=False,reentry=False):
 tr='(DDecl TrailingArray (Decl NOp "" -1 1) (Decl Bits64 "length" -1 4) (Decl Bits64 "" -1 4))'
 pair='(DDecl Multis (Decl Bits64 "low" -1 4) (Decl Bits64 "high" -1 4))'
 coefficient='(TRElt 5 '+('(Loc 5)' if reentry else '(Par 6)')+' '+m.bits(64,0)+' 0)' if broadcast else '(Par 6)'
 body=f'''(Set (Loc 0) {m.bits(64,0)}) (Set (Loc 1) (Par 5))
 (Label 0) (If (BCall Nat64_LT (Loc 0) (Par 4)) 1) (Goto 2) (Label 1)
 (Set (Values (Loc 2) (Loc 3)) (MFmt 6 (BCall Chain64_MulAdd (Loc 1)
   (TRElt 5 (Par 0) (Loc 0) 0) {coefficient} (TRElt 5 (Par 1) (Loc 0) 0))))
 (Set (TRElt 5 (Par 0) (Loc 0) 0) (Loc 2)) (Set (Loc 1) (Loc 3))
 (Set (Loc 0) (BCall Nat64_Add (Loc 0) {m.bits(64,1)})) (Goto 0)
 (Label 2) (Set (Glo 1) (Loc 1))'''
 params=' '.join(f'(Decl {typ} "p{i}" {5 if typ=="TR"else -1} 4)'for i,typ in enumerate(('TR','TR','Bits64','Bits64','Bits64','Bits64','TR' if broadcast else 'Bits64')))
 locals=' '.join(f'(Decl Bits64 "v{i}" -1 4)'for i in range(4))
 if reentry:
  locals+=' (Decl Bits64 "pass" -1 4) (Decl TR "coefficient" 5 4)'
  body=f'(Set (Loc 4) {m.bits(64,0)}) (Set (Loc 5) (Par 6)) (Label 3) (If (BCall Nat64_LT (Loc 4) {m.bits(64,2)}) 4) (Goto 5) (Label 4) '+body
  body+=f' (Set (Loc 5) (Par 0)) (Set (Loc 4) (BCall Nat64_Add (Loc 4) {m.bits(64,1)})) (Goto 3) (Label 5)'
 return m.unit('(GDecl Bits64 "carry" -1 4 0 Foam)',locals,params,body,'',tr+' '+pair,labels=6 if reentry else 3)

def muladd_driver(c,broadcast=False,reentry=False):
 # Python arbitrary-precision arithmetic is independent of both the original
 # primitive and its two-bit-carry decomposition. Test both full-word addends,
 # maximum operands and incoming full-word carry, including empty spans.
 mask=(1<<64)-1;rng=random.Random(502303);cases=[]
 def vector(v):return '{'+','.join('UINT64_C('+str(x)+')'for x in v)+'}'
 for n in ((0,1,4,5,7,8,9,15) if broadcast else (0,1,8,9)):
  for alias in (0,1):
   for pattern in range(3):
    aa=[rng.getrandbits(64)if pattern==0 else mask if pattern==1 else 0 for _ in range(16)]
    bb=[rng.getrandbits(64)if pattern==0 else mask if pattern==1 else 0 for _ in range(16)]
    d=rng.getrandbits(64)if pattern==0 else mask if pattern==1 else 1
    for seed in (0,1,mask):
     for coefficient in (range(3) if broadcast else (0,)):
      expected=aa.copy()
      for iteration in range(2 if reentry else 1):
       carry=seed
       for i in range(n):
        multiplier=(expected[0] if iteration or coefficient==1 or coefficient==2 and alias else bb[0] if coefficient==2 else d)
        value=(expected[i]if alias else bb[i])*multiplier+expected[i]+carry
        expected[i]=value&mask;carry=value>>64
      cases.append('{'+f'{n},{alias},{coefficient},UINT64_C({seed}),UINT64_C({d}),UINT64_C({carry}),'+','.join(vector(x)for x in (aa,bb,expected))+'}')
 name=re.search(r'FiBits64\s+(G_\w+_carry)\b',c)[1]
 coefficient_arg='(FiWord)(uintptr_t)(t->n?coefficient:NULL)' if broadcast else 't->d'
 prefix=r'''#include "foam_c.h"
static unsigned broadcastAllowed,broadcastRejected;
static int observedGuard(const void*d,size_t ds,size_t dz,const void*s,size_t ss,size_t sz,uint64_t n,int metadata,int exact){
 int result=fiScheduleIndependent(d,ds,dz,s,ss,sz,n,metadata,exact);
 if(metadata){if(result)++broadcastAllowed;else ++broadcastRejected;}return result;
}
#define fiScheduleIndependent observedGuard
''' if broadcast else ''
 verify=f'''if(broadcastAllowed!=(t->n>={a.factor} && !(t->coefficient==1 || (t->coefficient==2 && t->alias))) ||
 broadcastRejected!=(t->n>={a.factor}?((t->coefficient==1 || (t->coefficient==2 && t->alias))+{int(reentry)}):0)){{fprintf(stderr,"broadcast guard case %u failed\\n",k);return 1;}}
''' if broadcast else ''
 return prefix+'#include "smoke.c"\n#include <stdio.h>\n#include <stdlib.h>\n'+'''struct Case{unsigned n,alias,coefficient;uint64_t seed,d,carry,a[16],b[16],expected[16];};
static const struct Case cases[]={'''+','.join(cases)+'''};
int main(void){PFmt5 a=calloc(1,sizeof(*a)+16*sizeof(a->tail[0])),b=calloc(1,sizeof(*b)+16*sizeof(b->tail[0])),scalar=calloc(1,sizeof(*scalar)+sizeof(scalar->tail[0]));
if(!a||!b||!scalar)return 2;
for(unsigned k=0;k<sizeof(cases)/sizeof(cases[0]);++k){const struct Case*t=&cases[k];
for(unsigned i=0;i<16;++i){a->tail[i].X0=t->a[i];b->tail[i].X0=t->b[i];}
scalar->tail[0].X0=t->d;PFmt5 coefficient=t->coefficient==1?a:t->coefficient==2?(t->alias?a:b):scalar;
'''+('broadcastAllowed=broadcastRejected=0;\n' if broadcast else '')+'''
CF1_kernel((FiEnv)0,(FiWord)(uintptr_t)a,(FiWord)(uintptr_t)(t->alias?a:b),0,0,t->n,t->seed,'''+coefficient_arg+''');
'''+verify+'''
if('''+name+'''!=t->carry){fprintf(stderr,"full-word carry case %u failed\\n",k);return 1;}
for(unsigned i=0;i<16;++i)if(a->tail[i].X0!=t->expected[i]){fprintf(stderr,"product case %u index %u failed\\n",k,i);return 1;}
}free(a);free(b);free(scalar);puts("PASS '''+str(len(cases))+''' full-word MulAdd controls");return 0;}
'''

DRIVER=r'''
#include "foam_c.h"
static unsigned guardCalls;
static int observedGuard(const void *d,size_t ds,size_t dz,const void *s,size_t ss,size_t sz,uint64_t n,int metadata,int exact){
 ++guardCalls;return fiScheduleIndependent(d,ds,dz,s,ss,sz,n,metadata,exact);
}
#define fiScheduleIndependent observedGuard
#include "smoke.c"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(void){
 size_t capacity=64;PFmt5 a=calloc(1,sizeof(*a)+capacity*sizeof(a->tail[0])),b=calloc(1,sizeof(*b)+capacity*sizeof(b->tail[0]));
 if(!a||!b)return 2;unsigned checks=0;
 for(unsigned n=0;n<=17;++n)for(unsigned mode=0;mode<5;++mode)for(unsigned seed=0;seed<2;++seed){
  uint64_t expected[64],source[64];for(unsigned i=0;i<64;++i){a->tail[i].X0=i+2;b->tail[i].X0=3*i+1;expected[i]=i+2;source[i]=3*i+1;}
  unsigned rs=mode==2?1:0,xs=mode==3?1:0;int alias=mode!=0;
  for(unsigned pass=0;pass<(REENTRY?2:1);++pass){uint64_t carry=seed;int aliases=pass?1:alias;
  for(unsigned i=0;i<n;++i){
#if AFTER
   expected[rs+i]=carry;carry=expected[xs+i]+carry;
#else
   carry+=(aliases?expected[xs+i]:source[xs+i]);expected[rs+i]=carry;
#endif
  }
  }
  unsigned before=guardCalls;
  CF1_kernel((FiEnv)0,(FiWord)(uintptr_t)a,(FiWord)(uintptr_t)(alias?a:b),rs,xs,n,seed);
  unsigned wanted=DYNAMIC && n>=FACTOR ? (REENTRY?2:1):0;
  if(guardCalls-before!=wanted){fprintf(stderr,"guard cache n=%u mode=%u actual=%u expected=%u\n",n,mode,guardCalls-before,wanted);return 1;}
  for(unsigned i=0;i<64;++i)if(a->tail[i].X0!=expected[i]){fprintf(stderr,"n=%u mode=%u seed=%u index=%u actual=%llu expected=%llu\n",n,mode,seed,i,(unsigned long long)a->tail[i].X0,(unsigned long long)expected[i]);return 1;}
  ++checks;
 }
 printf("PASS %u sequential alias/remainder controls\n",checks);free(a);free(b);return 0;
}
'''
GUARD=r'''#include "foam_c.h"
#include <stdio.h>
int main(void){uint64_t a[64];unsigned n=0;
#define CHECK(EXPECT,...) do{if(fiScheduleIndependent(__VA_ARGS__)!=(EXPECT)){fprintf(stderr,"guard %u failed\n",n);return 1;}++n;}while(0)
 CHECK(1,a,8,8,a,8,8,16,0,1);
 CHECK(0,a,8,8,a,8,8,16,0,0);
 CHECK(0,a,8,8,a+1,8,8,16,0,1);
 CHECK(0,a+1,8,8,a,8,8,16,0,1);
 CHECK(1,a,8,8,a+16,8,8,16,0,0);
 CHECK(1,a+16,8,8,a,8,8,16,0,0);
 CHECK(0,a,8,8,a,8,8,16,1,1);
 CHECK(1,a+16,8,8,a,8,8,16,1,0);
 CHECK(0,a,8,8,a+16,8,8,UINT64_MAX,0,1);
 CHECK(0,a,8,8,a+16,8,8,0,0,1);
 CHECK(0,a,8,0,a+16,8,8,16,0,1);
 CHECK(0,a,4,8,a+16,8,8,16,0,1);
 CHECK(0,a,8,8,a+16,4,8,16,0,1);
 CHECK(0,a,8,8,a,16,8,16,0,1);
 printf("PASS %u guard boundary controls\n",n);return 0;}
'''
try:
 w=out/'guard';w.mkdir();(w/'guard.c').write_text(GUARD)
 run(w,'build',cc+['-std=c99','-O2',boxflag,'-I'+str(root/'include'),'guard.c','-o','test'])
 result=run(w,'native',[w/'test']);results['guard/native']['passed']=int(re.search(r'PASS (\d+)',result.stdout)[1])
 kinds=('general','exact','fresh','read-after-write','reentry','index32','changing-base','heap-bound','muladd','muladd-broadcast','muladd-broadcast-reentry','metadata','metadata-reentry','metadata-copy')
 if set(a.case)-set(kinds):raise RuntimeError('Unknown case')
 for kind in (a.case or kinds):
  if kind.startswith('metadata') and struct.calcsize('P')!=8:
   results[kind+'/native-layout']=dict(passed=0,failed=0,skipped=1);continue
  w=out/kind;w.mkdir();(w/'smoke.fm').write_text(muladd_fixture('broadcast' in kind,kind.endswith('-reentry'))if kind.startswith('muladd')else fixture(kind));run(w,'C',[root/'bin/aldor','-Q0','-Qunroll','-Qunroll-factor='+str(a.factor),'-Qmemory-schedule',*(['-Qnative-chain','-Qnative-loop-chain']if 'broadcast' in kind else []),'-Fc','smoke.fm'])
  c=(w/'smoke.c').read_text();scheduled='_scheduled' in c;guard='fiScheduleIndependent' in c
  if kind in ('general','reentry','muladd','muladd-broadcast','muladd-broadcast-reentry','metadata','metadata-reentry','metadata-copy') or (kind=='index32' and struct.calcsize('P')==4):ok=scheduled and guard
  elif kind in ('exact','fresh'):ok=scheduled and not guard
  else:ok=not scheduled and not guard
  results[kind+'/selection']=dict(passed=int(ok),failed=int(not ok),skipped=0)
  if not ok:raise RuntimeError(kind+' incorrect scheduling/guard selection')
  if kind in ('fresh','changing-base','heap-bound'):continue # Allocation-source proof; initialized numerical controls use parameters.
  driver=DRIVER
  if kind=='exact':
   # The static exact fixture reads its destination, regardless of p1.
   driver=driver.replace('int alias=mode!=0;','int alias=1;xs=rs;')
  if kind=='read-after-write':driver=driver.replace('int alias=mode!=0;','int alias=1;xs=rs;')
  driver=metadata_driver(c,kind=='metadata-reentry')if kind.startswith('metadata')else muladd_driver(c,'broadcast' in kind,kind.endswith('-reentry'))if kind.startswith('muladd')else (('#define AFTER 1\n'if kind=='read-after-write'else'#define AFTER 0\n')+('#define REENTRY 1\n'if kind=='reentry'else'#define REENTRY 0\n')+f'#define FACTOR {a.factor}\n#define DYNAMIC {int(guard)}\n'+driver)
  (w/'driver.c').write_text(driver)
  # The adversarial record/array overlay requires conservative native alias
  # semantics. Scalar and transformed controls use this SAME diagnostic flag;
  # ordinary cases and all performance measurements retain their normal flags.
  aliasflags=['-fno-strict-aliasing'] if kind.startswith('metadata') else []
  run(w,'build',cc+['-std=c99','-O2',*aliasflags,boxflag,'-I'+str(root/'include'),'driver.c',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','test'])
  result=run(w,'native',[w/'test']);match=re.search(r'PASS (\d+)',result.stdout)
  if not match:raise RuntimeError('Missing numerical result')
  results[kind+'/native']['passed']=int(match[1])
  if 'broadcast' in kind:
   run(w,'portable-build',cc+['-std=c99','-O2','-DFOAMC_PORTABLE_CHAIN=1',boxflag,'-I'+str(root/'include'),'driver.c',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','portable-test'])
   result=run(w,'portable-native',[w/'portable-test']);match=re.search(r'PASS (\d+)',result.stdout)
   if not match:raise RuntimeError('Missing portable broadcast oracle')
   results[kind+'/portable-native']['passed']=int(match[1])
  if kind.startswith('metadata'):
   run(w,'scalar-C',[root/'bin/aldor','-Q0','-Fc=scalar.c','smoke.fm'])
   scalar=(w/'scalar.c').read_text();(w/'smoke.c').write_text(c)
   (w/'scalar-driver.c').write_text(metadata_driver(scalar,kind=='metadata-reentry').replace('#include "smoke.c"','#include "scalar.c"'))
   run(w,'scalar-build',cc+['-std=c99','-O2',*aliasflags,boxflag,'-I'+str(root/'include'),'scalar-driver.c',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','scalar-test'])
   result=run(w,'scalar-native',[w/'scalar-test']);match=re.search(r'PASS (\d+)',result.stdout)
   if not match:raise RuntimeError('Missing scalar metadata oracle')
   results[kind+'/scalar-native']['passed']=int(match[1])
except (RuntimeError,subprocess.TimeoutExpired) as e:
 if not any(r['failed']for r in results.values()):results['harness']=dict(passed=0,failed=1,skipped=0)
 print('FAIL',e,flush=True)
report=dict(results=results,commands=commands,artifact_dir=str(out));(out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_bytes((out/'results.json').read_bytes())
totals={k:sum(r[k]for r in results.values())for k in ('passed','failed','skipped')};print('Memory scheduling:',totals,'artifacts='+str(out),flush=True)
raise SystemExit(int(bool(totals['failed'])))
