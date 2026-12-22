#!/usr/bin/env python3
# calling-convention-canonical-environments.py: Typed captured storage and
# procedure adapters across the interpreter boundary.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Typed captured storage and procedure adapters across the interpreter boundary."""
import json
import os
import shlex
from pathlib import Path
from native_test_toolchain import (archive_group, cxx_command)
from musttail_support import native_profiles
import re
import subprocess
import sys
import tempfile


def fixture():
    fields = [('Char','c',4),('HInt','h',4),('SFlo','s',4),('DFlo','d',4),
              ('Word','w',4),('Bits128','wide',4),('Rec','record',6),
              ('Arr','array',8),('Clos','self',4),('Int8','i8',4),('Int16','i16',4),('Int32','i32',4)]
    decls = ' '.join(f'(Decl {t} "{n}" -1 {f})' for t,n,f in fields)
    values = ['(Char 65)','(HInt 123)','(SFlo 1.5)','(DFlo 2.5)',
              '(Word 42)','(Bits128 7 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0)',
              '(RNew 6)','(ANew Word (SInt 2))','(Clos (Env 0) (Const 2))',
              '(Cast Int8 (Bits8 5))','(Cast Int16 (Bits16 6 0))','(Cast Int32 (Bits32 7 0 0 0))']
    sets = ' '.join(f'(Set (Lex 0 {i}) {v})' for i,v in enumerate(values))
    checks = ['(BCall CharEQ (Lex 1 0) (Char 65))',
              '(BCall SIntEQ (Cast SInt (Lex 1 1)) (SInt 123))',
              '(BCall SFloEQ (Lex 1 2) (SFlo 1.5))',
              '(BCall DFloEQ (Lex 1 3) (DFlo 2.5))',
              '(Cast Bool (BitsOp Bits1 4 (Lex 1 5) (Bits128 7 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0)))',
              '(BCall CharEQ (RElt 6 (Lex 1 6) 0) (Char 66))',
              '(BCall DFloEQ (RElt 6 (Lex 1 6) 1) (DFlo 3.5))',
              '(BCall SIntEQ (Cast SInt (RElt 6 (Lex 1 6) 2)) (SInt 77))',
              '(BCall SIntEQ (Cast SInt (AElt Word (SInt 1) (Lex 1 7))) (SInt 88))',
              '(BCall SIntEQ (Cast SInt (Lex 1 9)) (SInt 5))',
              '(BCall SIntEQ (Cast SInt (Lex 1 10)) (SInt 6))',
              '(BCall SIntEQ (Cast SInt (Lex 1 11)) (SInt 7))']
    tests=' '.join(f'(If {v} {i}) (Return (Word 0)) (Label {i})' for i,v in enumerate(checks))
    return f'''(Unit (DFmt
(DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl Clos "maker" -1 4 0 Foam) (GDecl Clos "empty" -1 4 0 Foam) (GDecl Clos "ensure" -1 4 0 Foam) (GDecl Clos "makeLazy" -1 4 0 Foam))
(DDecl Consts (Decl Prog "smoke" -1 4) (Decl Prog "maker" -1 4) (Decl Prog "read" -1 4) (Decl Prog "empty" -1 4) (Decl Prog "ensure" -1 4) (Decl Prog "lazy" -1 4) (Decl Prog "makeLazy" -1 4))
(DDecl LocalEnv) (DDecl Fluids (Decl Word "x" -1 4)) (DDecl LocalEnv) (DDecl LocalEnv {decls})
(DDecl Records (Decl Char "c" -1 4) (Decl DFlo "d" -1 4) (Decl Word "w" -1 4)) (DDecl LocalEnv (Decl Word "count" -1 4) (Decl Word "value" -1 4)))
(DDef
(Def (Const 0) (Prog 0 0 NOp 0 8192 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4)
(Seq (Set (Glo 3) (Clos (Env 0) (Const 4))) (Set (Glo 4) (Clos (Env 0) (Const 6))) (Set (Glo 2) (Clos (Env 0) (Const 3))) (Set (Glo 1) (Clos (Env 0) (Const 1))) (Return (Values)))))
(Def (Const 1) (Prog 0 0 Clos 4 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 5)
(Seq {sets} (Set (RElt 6 (Lex 0 6) 0) (Char 66))
(Set (RElt 6 (Lex 0 6) 1) (DFlo 3.5)) (Set (RElt 6 (Lex 0 6) 2) (Word 77))
(Set (AElt Word (SInt 1) (Lex 0 7)) (Word 88)) (Return (Lex 0 8)))))
(Def (Const 2) (Prog 0 {len(checks)+2} Word 4 0 0 0 0 (DDecl Params (Decl Word "next" -1 4))
(DDecl Locals) (DFluid) (DEnv 4 5) (Seq {tests}
(If (BCall SIntEQ (Cast SInt (Par 0)) (SInt 999)) {len(checks)})
(If (BCall SIntEQ (Cast SInt (Par 0)) (SInt 0)) {len(checks)+1})
(Set (Lex 1 4) (Par 0)) (Label {len(checks)+1}) (Return (Lex 1 4))
(Label {len(checks)}) (Return (CCall Word (Lex 1 8) (Word 0))))))
(Def (Const 3) (Prog 0 0 Word 4 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4) (Seq (Return (Cast Word (Env 0))))))
(Def (Const 4) (Prog 0 0 Word 4 0 0 0 0 (DDecl Params (Decl Env "target" -1 4)) (DDecl Locals) (DFluid) (DEnv 4) (Seq (EEnsure (Par 0)) (Return (EElt 7 (Par 0) 0 1)))))
(Def (Const 5) (Prog 0 0 Word 4 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid 0) (DEnv 4 7)
(Seq (Set (EInfo (Env 1)) (Word 0)) (Set (Fluid 0) (Word 9))
(Set (Lex 1 0) (Cast Word (BCall SIntPlus (Cast SInt (Lex 1 0)) (SInt 1))))
(Set (Lex 1 1) (Word 99)) (Return (Word 0)))))
(Def (Const 6) (Prog 0 0 Clos 4 0 0 0 0 (DDecl Params (Decl Env "target" -1 4)) (DDecl Locals) (DFluid) (DEnv 4) (Seq (Return (Clos (Par 0) (Const 5))))))
(Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (Clos (Env 0) (Const 1))) (Def (Glo 2) (Clos (Env 0) (Const 3))) (Def (Glo 3) (Clos (Env 0) (Const 4))) (Def (Glo 4) (Clos (Env 0) (Const 6)))))''', fields


HOST = r'''#include "axltop.h"
#include "fint.h"
#include "foam_c.h"
#include "archive.h"
#include <cstdio>
#include <string>
#include <cstring>
extern String compRootDir;
extern "C" int NATIVE_INIT(void);
extern "C" FiClos NATIVE_MAKER;
extern "C" FiClos NATIVE_EMPTY;
extern "C" int canonicalLayout(void);
extern "C" int canonicalContents(FiEnv);
using Entry=FiWord(*)(FiEnv,FiWord,FiWord,FiWord);
static FiWord call(FiClos c,FiWord a=0){return ((Entry)c->prog->fcall)(c->env,a,0,0);}
struct LazyPayload{FiWord count,value;};
static FiWord typedInit(FiEnv e){
 FiDynamicScope scope=fiDynamicScopeEnter(FI_DYN_FLUID);
 FiFluid x=fiAddFluid((char*)"x");fiSetFluid(x,9);
 auto *p=(LazyPayload*)e->level;++p->count;p->value=99;e->info=0;
 fiDynamicScopeLeave(scope);return 0;
}
static FiWord uniformInit(FiEnv e,FiWord,FiWord,FiWord){return typedInit(e);}
int main(int argc,char**argv){
 osInit();compRootDir=osGetEnv("ALDORROOT");compInit();
 fintBridgePrepare();fintFile(FileName::parse("smoke.ao"));fintBridgeSetActive(1);
 FiClos maker=fintBridgeMakeClosure((char*)"maker");
 LazyPayload payload={0,42};struct _FiEnv target={};target.level=&payload;
 FiClos ensureHandle=fintBridgeMakeClosure((char*)"ensure");
 FiClos lazyHandle=fintBridgeMakeClosureInEnv((char*)"lazy",&target);
 FiClos emptyHandle=fintBridgeMakeClosure((char*)"empty");
 if(!maker){std::puts("missing maker");return 1;}
 if(NATIVE_INIT()){std::puts("native init failed");return 1;}
 if(!canonicalLayout()){std::puts("layout differs");return 1;}
 if(argc>1){
   struct _FiProg initProg={};struct _FiClos initClosure={};
   initClosure.env=&target;initClosure.prog=&initProg;initProg.fun=(FiFun)typedInit;
   bool runtime=std::strcmp(argv[1],"ensure-runtime-fint")==0;
   if(runtime){
     FiClos lazy=lazyHandle;
     if(!lazy || lazy->env!=&target)return 12;
     target.info=(FiWord)lazy;
   }else{
     if(std::strcmp(argv[1],"ensure-fint-uniform")==0)initProg.fcall=(FiFun)uniformInit;
     target.info=(FiWord)&initClosure;
   }
   FiDynamicScope base=fiThreadState.dynamicScopes;
   FiDynamicScope scope=fiDynamicScopeEnter(FI_DYN_FLUID);
   FiFluid x=fiAddFluid((char*)"x");fiSetFluid(x,10);
   FiClos ensure=ensureHandle;if(!ensure)return 13;
   for(int i=0;i<3;++i){
     fiStoForceGC();
     if(runtime)fiEnvEnsureFun(&target);
     else if(call(ensure,(FiWord)&target)!=99)return 14;
     if(target.info || payload.count!=1 || payload.value!=99 ||
        fiFluidValue(fiGetFluid((char*)"x"))!=10 || fiThreadState.dynamicScopes!=scope){
       std::fprintf(stderr,"ensure info=%lu count=%lu value=%lu fluid=%lu scope=%p expected=%p\n",target.info,payload.count,payload.value,fiFluidValue(fiGetFluid((char*)"x")),(void*)fiThreadState.dynamicScopes,(void*)scope);return 15;
     }
   }
   fiDynamicScopeLeave(scope);if(fiThreadState.dynamicScopes!=base)return 16;
   fintBridgeSetActive(0);fintFini();compFini();return 0;
 }
 FiClos iEmpty=emptyHandle;
 for(FiClos c: {iEmpty,NATIVE_EMPTY}){
   if(!c)return 9;
   auto make=[&](){return (FiEnv)(c->prog->fcall ? ((Entry)c->prog->fcall)(c->env,0,0,0) : ((FiWord(*)(FiEnv))c->prog->fun)(c->env));};
   FiEnv a=make(),b=make();
   if(!a || !b || a==b || a->level || b->level || a->next!=c->env || b->next!=c->env || a->info || b->info){std::puts("empty activation link was shared or changed");return 10;}
   a->info=(FiWord)c;
   FiEnv next=make();
   if(b->info || next->info || a->info!=(FiWord)c)return 11;
 }
 FiClos interpreted=(FiClos)call(maker),native=(FiClos)call(NATIVE_MAKER);
 if(!interpreted || !native || interpreted->env->info || native->env->info)return 2;
 if(!canonicalContents(interpreted->env) || !canonicalContents(native->env))return 8;
 FiClos shared=fintBridgeMakeClosureInEnv((char*)"read",native->env);
 if(!shared || shared->env!=native->env)return 3; // canonical CEnv, no prefix
 // A different procedure descriptor can share exactly the same environment.
 if(shared->prog==maker->prog || !shared->prog->fcall)return 4;
 struct _FiClos nativeView={};
 nativeView.prog=native->prog; nativeView.env=interpreted->env;
 // Native code sees exactly the same typed interpreter-created objects.
 // The legacy leg uses a typed data-access boundary, without assuming that a
 // legacy CCall can invoke a null-.fun interpreted callback.
 for(int i=0;i<100;++i){
  if(i%10==0)fiStoForceGC();
  FiWord next=100+i;
  if(call(shared,next)!=next || call(native)!=next || call(native,999)!=next ||
     call(interpreted,next)!=next || call(&nativeView)!=next ||
     call(&nativeView,next+1)!=next+1 || call(interpreted)!=next+1 ||
     call(interpreted,999)!=next+1)return 5;
 }
 std::puts("typed layout; canonical chain; shared mutation; recursive closures; records/arrays; repeat/GC PASS");
 fintBridgeSetActive(0);fintFini();compFini();return 0;
}'''


def pressure_fixture():
    n=1500
    fm='(Unit (DFmt (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) '+ ' '.join(f'(GDecl Clos "p{i}" -1 4 0 Foam)' for i in range(1,n+1))+') (DDecl Consts '+ ' '.join(f'(Decl Prog "p{i}" -1 4)' for i in range(n+1))+') (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv)) (DDef '
    fm+='(Def (Const 0) (Prog 0 0 NOp 0 8192 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4) (Seq '+ ' '.join(f'(Set (Glo {i}) (Clos (Env 0) (Const {i})))' for i in range(1,n+1))+' (Return (Values))))) '
    fm+=' '.join(f'(Def (Const {i}) (Prog 0 0 Word 4 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4) (Seq (Return (Word {i})))))' for i in range(1,n+1))+' (Def (Glo 0) (Clos (Env 0) (Const 0)))))'
    return fm


PRESSURE_HOST = r'''
#include "axltop.h"
#include "fint.h"
#include "foam_c.h"
#include <cstdio>
#include <cstring>
#ifdef __APPLE__
@OS_MEM_REGION_INFO@
extern int osFindMemRegions(int,osMemRegionInfo *);
#endif
extern String compRootDir;
using Entry=FiWord(*)(FiEnv,FiWord,FiWord,FiWord);
int main(){osInit();compRootDir=osGetEnv("ALDORROOT");compInit();fintBridgePrepare();fintFile(FileName::parse("smoke.ao"));fintBridgeSetActive(1);
for(int i=1;i<=1500;i++){char name[30];std::snprintf(name,sizeof(name),"p%d",i);FiClos c=fintBridgeMakeClosure(name);if(!c || !c->prog->fcall || ((Entry)c->prog->fcall)(c->env,0,0,0)!=(FiWord)i)return 2;if(i%50==0){std::printf("promoted %d\n",i);std::fflush(stdout);fiStoForceGC();}}
#ifdef __APPLE__
osMemRegionInfo bounded[2];std::memset(bounded,0xa5,sizeof(bounded));
int count=osFindMemRegions(1,bounded);
for(unsigned char b: reinterpret_cast<unsigned char(&)[sizeof(osMemRegionInfo)]>(bounded[1]))if(b!=0xa5)return 3;
std::printf("complete region count=%d; bounded enumeration canary intact\n",count);
#endif
for(int i=1;i<=1500;i+=37){char name[30];std::snprintf(name,sizeof(name),"p%d",i);FiClos c=fintBridgeMakeClosure(name);if(!c || ((Entry)c->prog->fcall)(c->env,0,0,0)!=(FiWord)i)return 4;}
std::puts("1500 promoted procedures with exact values and forced GC PASS");return 0;}
'''


PROGRAM_DATA_FM = r"""(Unit (DFmt
(DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl Clos "target" -1 4 0 Foam) (GDecl Clos "read" -1 4 0 Foam) (GDecl Clos "write" -1 4 0 Foam))
(DDecl Consts (Decl Prog "smoke" -1 4) (Decl Prog "target" -1 4) (Decl Prog "read" -1 4) (Decl Prog "write" -1 4))
(DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv))
(DDef
(Def (Const 0) (Prog 0 0 NOp 0 8192 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4) (Seq
(Set (PRef 0 (Const 1)) (SInt 19))
(Set (Glo 1) (Clos (Env 0) (Const 1))) (Set (Glo 2) (Clos (Env 0) (Const 2))) (Set (Glo 3) (Clos (Env 0) (Const 3))) (Return (Values)))))
(Def (Const 1) (Prog 0 0 Word 4 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4) (Seq (Return (Word 42)))))
(Def (Const 2) (Prog 0 0 Word 4 0 0 0 0 (DDecl Params (Decl Clos "c" -1 4)) (DDecl Locals) (DFluid) (DEnv 4) (Seq (Return (Cast Word (PRef 0 (CProg (Par 0))))))))
(Def (Const 3) (Prog 0 0 Word 4 0 0 0 0 (DDecl Params (Decl Clos "c" -1 4) (Decl Word "v" -1 4)) (DDecl Locals) (DFluid) (DEnv 4) (Seq (Set (PRef 0 (CProg (Par 0))) (Cast SInt (Par 1))) (Return (Word 42)))))
(Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (Clos (Env 0) (Const 1))) (Def (Glo 2) (Clos (Env 0) (Const 2))) (Def (Glo 3) (Clos (Env 0) (Const 3)))))"""

PROGRAM_DATA_HOST = r"""#include "axltop.h"
#include "fint.h"
#include "foam_c.h"
#include "archive.h"
#include <cstdio>
#include <initializer_list>
extern String compRootDir;
extern "C" int nativeInit(void);
extern "C" FiClos nativeTarget(void);
extern "C" FiWord nativeRead(FiClos);
extern "C" void nativeWrite(FiClos,FiWord);
using Entry=FiWord(*)(FiEnv,FiWord,FiWord,FiWord);
static FiWord call(FiClos c,FiWord a=0,FiWord b=0){return ((Entry)c->prog->fcall)(c->env,a,b,0);}
int main(){
 osInit();compRootDir=osGetEnv("ALDORROOT");compInit();
 fintBridgePrepare();fintFile(FileName::parse("smoke.ao"));fintBridgeSetActive(1);
 FiClos t=fintBridgeMakeClosure((char*)"target");
 if(!t)return 1;
 FiClos again=fintBridgeMakeClosureInEnv((char*)"target",t->env);
 FiClos read=fintBridgeMakeClosureInEnv((char*)"read",t->env),write=fintBridgeMakeClosureInEnv((char*)"write",t->env);
 if(!t||!again||!read||!write||nativeInit())return 1;
 if(t==again||t->prog!=again->prog||t->env!=again->env)return 2;
 if(nativeRead(t)!=call(read,(FiWord)t)){std::printf("initial program data interpreted=%lu native=%lu\n",call(read,(FiWord)t),nativeRead(t));return 10;}
 FiClos init=fintBridgeMakeClosure((char*)"smoke");if(!init||call(init)!=0)return 11;
 FiClos n=nativeTarget();
 for(FiClos c:{t,n}){
  if(nativeRead(c)!=19 || call(read,(FiWord)c)!=19){
   std::printf("initial program data interpreted=%lu native=%lu expected=19\n",call(read,(FiWord)c),nativeRead(c));return 3;
  }
  for(FiWord value:{FiWord(0),FiWord(17),FiWord(55),~FiWord(0)}){
   nativeWrite(c,value);fiStoForceGC();
   if(call(read,(FiWord)c)!=value)return 4;
   FiWord next=value^FiWord(0x55);
   if(call(write,(FiWord)c,next)!=42)return 5;
   fiStoForceGC();
   if(nativeRead(c)!=next||call(read,(FiWord)c)!=next)return 6;
   if(c==t && (nativeRead(again)!=next||call(c)!=42||call(again)!=42))return 7;
  }
 }
 // Different procedures sharing the same captured chain own different data.
 if(t->prog==read->prog||t->env!=read->env||nativeRead(read)!=0)return 8;
 nativeWrite(read,123);if(nativeRead(t)==123||call(read,(FiWord)t)!=nativeRead(t))return 9;
 std::puts("program data; native/interpreted PRef; shared procedure identity; repeat/GC PASS");
 fintBridgeSetActive(0);fintFini();compFini();return 0;
}
"""

def main():
    root,src=(Path(v).resolve() for v in sys.argv[1:3])
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='canonical-environments-',dir=scratch))
    profiles,capability=native_profiles(out)
    env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    results={};commands=[]
    def run(work,name,argv):
        argv=list(map(str,argv));p=subprocess.run(argv,cwd=work,env=env,capture_output=True,text=True,timeout=120)
        (work/(name+'.out')).write_text(p.stdout);(work/(name+'.err')).write_text(p.stderr)
        commands.append(dict(argv=argv,cwd=str(work),exit=p.returncode));return p
    def check(name,ok):results[name]=bool(ok);print(name+': '+('PASS' if ok else 'FAIL'),flush=True)
    fm,fields=fixture()
    for profile,flag in profiles:
        work=out/profile;work.mkdir();(work/'native.fm').write_text(fm);(work/'smoke.fm').write_text(fm)
        for stem,output in [('native','-Fc'),('smoke','-Fao')]:
            p=run(work,stem,[root/'bin/aldor',flag,output,stem+'.fm']);check(profile+'/'+stem,p.returncode==0)
        if not (work/'native.c').exists():continue
        c=(work/'native.c').read_text()
        maker=re.search(r'extern FiClos (G_[A-Za-z0-9_]*maker);',c)
        empty=re.search(r'extern FiClos (G_[A-Za-z0-9_]*empty);',c)
        init=re.search(r'(?m)^INIT__0_[A-Za-z0-9_]+\(void\)',c)
        if not maker or not empty or not init:raise ValueError(c)
        # Independent canonical C layout, with exact field widths/alignment.
        ctypes=['FiChar','FiHInt','FiSFlo','FiDFlo','FiWord','FiBits128','FiRec','FiWord *','FiClos','FiBits8','FiBits16','FiBits32']
        canonical='struct Canonical {'+';'.join(t+' '+n for t,(_,n,_) in zip(ctypes,fields))+';};'
        comparisons=['sizeof(struct Fmt5)==sizeof(struct Canonical)']+[f'offsetof(struct Fmt5,X{i}_{n})==offsetof(struct Canonical,{n})' for i,(_,n,_) in enumerate(fields)]
        (work/'layout.c').write_text('#include <stddef.h>\n#include <stdio.h>\n#include "native.c"\n'+canonical+'\nint canonicalLayout(void){return '+' && '.join(comparisons)+';}\n'+r'''
int canonicalContents(FiEnv env){
 struct Canonical *p=(struct Canonical*)env->level;
 if(p->i8!=5 || p->i16!=6 || p->i32!=7){
  printf("alias byte offsets=%lu,%lu,%lu values=%lu,%lu,%lu\n",
    (unsigned long)offsetof(struct Canonical,i8),(unsigned long)offsetof(struct Canonical,i16),(unsigned long)offsetof(struct Canonical,i32),
    (unsigned long)p->i8,(unsigned long)p->i16,(unsigned long)p->i32);return 0;
 }
 return p->c==65 && p->h==123 && p->s==1.5 && p->d==2.5 && p->wide.lo==7 && p->wide.hi==0;
}
''')
        # The native legacy side has a typed one-word entry, also callable by
        # this host via an explicit local adapter, without altering objects.
        host=HOST.replace('NATIVE_INIT',init.group(0).split('(')[0]).replace('NATIVE_MAKER',maker.group(1)).replace('NATIVE_EMPTY',empty.group(1))
        if profile=='legacy':
            host=host.replace('return ((Entry)c->prog->fcall)(c->env,a,0,0);','return c->prog->fcall ? ((Entry)c->prog->fcall)(c->env,a,0,0) : ((FiWord(*)(FiEnv,FiWord))c->prog->fun)(c->env,a);')
            host=host.replace('(FiClos)call('+maker.group(1)+')','((FiClos(*)(FiEnv))'+maker.group(1)+'->prog->fun)('+maker.group(1)+'->env)')
        (work/'host.cpp').write_text(host)
        ok=run(work,'c99',shlex.split(os.environ.get('HOST_CC','cc'))+['-std=c99','-pedantic-errors','-O2','-I'+str(root/'include'),'-c','layout.c','-o','native.o']).returncode==0
        check(profile+'/strict-C99',ok)
        if not ok:continue
        p=run(work,'link',cxx_command()+['-std=c++20','-I'+str(root/'include'),'-I'+str(src/'aldor/src'),'host.cpp','native.o',root/'lib/libascomp.a',*archive_group(root/'lib/libfoam.a',root/'lib/libaxllib.a'),'-lm','-lz','-o','host']);check(profile+'/host',p.returncode==0)
        if p.returncode==0:
            p=run(work,'values',[work/'host']);check(profile+'/layout-values-shared-recursion-GC',p.returncode==0 and p.stdout.endswith('repeat/GC PASS\n'))
            for case in ['ensure-fint-uniform','ensure-fint-legacy','ensure-runtime-fint']:
                p=run(work,case,[work/'host',case]);check(profile+'/'+case,p.returncode==0 and not p.stdout and not p.stderr)
    # Runtime archives must remain linkable with the ordinary C driver,
    # including their collector/OS substrate; a C++ compiler host masks this.
    work=out/'runtime-C99';work.mkdir()
    (work/'runtime.c').write_text('#include "foam_c.h"\n#include <stdio.h>\nint main(void) {\n    FiWord *volatile value=(FiWord *)fiAlloc(sizeof(FiWord));\n    *value=42;\n    fiStoForceGC();\n    if(*value!=42)return 1;\n    puts("C99 runtime value/GC PASS");\n    return 0;\n}\n')
    p=run(work,'link',shlex.split(os.environ.get('HOST_CC','cc'))+['-std=c99','-pedantic-errors','-O2','-I'+str(root/'include'),'runtime.c',root/'lib/libfoam.a','-lm','-o','runtime'])
    ok=p.returncode==0
    if ok:
        p=run(work,'execute',[work/'runtime'])
        ok=p.returncode==0 and p.stdout=='C99 runtime value/GC PASS\n' and not p.stderr
    check('runtime-C99/link-values-GC',ok)
    # Exceed the historical OS map capacity with distinct promoted programs.
    # Their metadata remains rooted through the loaded unit across collections.
    work=out/'promotion-pressure';work.mkdir()
    (work/'smoke.fm').write_text(pressure_fixture())
    # This internal descriptor evolves with the mapper. Use its authoritative
    # declaration rather than an independently maintained ABI mirror.
    region = re.search(r'^struct osMemRegionInfo \{.*?^\};',
        (src/'aldor/src/os_macosx_vm.c0').read_text(), re.M | re.S)[0]
    (work/'host.cpp').write_text(PRESSURE_HOST.replace('@OS_MEM_REGION_INFO@', region))
    p=run(work,'ao',[root/'bin/aldor','-Qmusttail','-Fao','smoke.fm'])
    check('promotion-pressure/ao',p.returncode==0)
    p=run(work,'link',cxx_command()+['-std=c++20','-I'+str(root/'include'),'-I'+str(src/'aldor/src'),'host.cpp',root/'lib/libascomp.a',*archive_group(root/'lib/libfoam.a',root/'lib/libaxllib.a'),'-lm','-lz','-o','host'])
    check('promotion-pressure/host',p.returncode==0)
    if p.returncode==0:
        p=run(work,'execute',[work/'host'])
        check('promotion-pressure/values-GC-region-bounds',p.returncode==0 and not p.stderr and '1500 promoted procedures with exact values and forced GC PASS' in p.stdout)
    # Program-data/PRef is an existing mutable word shared by compiled and
    # interpreted observers; it must never carry an invocation identity tag.
    for profile,flag in profiles:
        work=out/('program-data-'+profile);work.mkdir()
        for stem in ['smoke','native']:(work/(stem+'.fm')).write_text(PROGRAM_DATA_FM)
        prefix='program-data/'+profile
        p=run(work,'ao',[root/'bin/aldor',flag,'-Fao','smoke.fm']);check(prefix+'/ao',p.returncode==0)
        p=run(work,'c',[root/'bin/aldor',flag,'-Fc','native.fm']);check(prefix+'/c',p.returncode==0)
        if p.returncode:continue
        c=(work/'native.c').read_text()
        def global_name(name):
            return re.search(r'extern FiClos (G_[A-Za-z0-9_]*'+name+r');',c).group(1)
        init=re.search(r'(?m)^INIT__0_[A-Za-z0-9_]+(?=\(void\))',c).group(0)
        target,read,write=[global_name(n) for n in ['target','read','write']]
        readcall=f'((FiWord(*)(FiEnv,FiWord,FiWord,FiWord)){read}->prog->fcall)({read}->env,(FiWord)c,0,0)' if profile=='n3v2' else f'((FiWord(*)(FiEnv,FiClos)){read}->prog->fun)({read}->env,c)'
        writecall=f'((FiWord(*)(FiEnv,FiWord,FiWord,FiWord)){write}->prog->fcall)({write}->env,(FiWord)c,v,0)' if profile=='n3v2' else f'((FiWord(*)(FiEnv,FiClos,FiWord)){write}->prog->fun)({write}->env,c,v)'
        smoke=global_name('smoke')
        initcall=f'((FiWord(*)(FiEnv,FiWord,FiWord,FiWord)){smoke}->prog->fcall)({smoke}->env,0,0,0)' if profile=='n3v2' else f'((void(*)(FiEnv)){smoke}->prog->fun)({smoke}->env)'
        helper='#include "native.c"\n'+f'int nativeInit(void){{int rc={init}();if(!rc){{(void){initcall};}}return rc;}}\nFiClos nativeTarget(void){{return {target};}}\nFiWord nativeRead(FiClos c){{return {readcall};}}\nvoid nativeWrite(FiClos c,FiWord v){{(void){writecall};}}\n'
        (work/'native-helper.c').write_text(helper);(work/'host.cpp').write_text(PROGRAM_DATA_HOST)
        p=run(work,'c99',shlex.split(os.environ.get('HOST_CC','cc'))+['-std=c99','-pedantic-errors','-I'+str(root/'include'),'-c','native-helper.c','-o','native.o']);check(prefix+'/strict-C99',p.returncode==0)
        if p.returncode:continue
        p=run(work,'host',cxx_command()+['-std=c++20','-I'+str(root/'include'),'-I'+str(src/'aldor/src'),'host.cpp','native.o',root/'lib/libascomp.a',*archive_group(root/'lib/libfoam.a',root/'lib/libaxllib.a'),'-lm','-lz','-o','host']);check(prefix+'/host',p.returncode==0)
        if p.returncode:continue
        p=run(work,'values',[work/'host']);check(prefix+'/values',p.returncode==0 and not p.stderr and p.stdout.endswith('repeat/GC PASS\n'))
    (out/'results.json').write_text(json.dumps(dict(results=results,commands=commands),indent=2))
    print(f'Canonical environments: {sum(results.values())} PASS / {sum(not v for v in results.values())} FAIL / {int(capability["status"]=="SKIP")} SKIP\nArtifacts: {out}')
    return int(not all(results.values()))

if __name__=='__main__':raise SystemExit(main())
