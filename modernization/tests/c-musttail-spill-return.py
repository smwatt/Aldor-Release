#!/usr/bin/env python3
# c-musttail-spill-return.py: D095: statically large result publication
# after nested extra-buffer resizing.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""D095: statically large result publication after nested extra-buffer resizing."""
# Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
import argparse
import json
import os
from pathlib import Path
from native_test_toolchain import DIRECT_BRANCH, INDIRECT_BRANCH, assembly_function
from native_test_toolchain import cc_command, cxx_command, has_thread_state_symbol, thread_state_definitions
import re
import subprocess
import sys
import tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from process_runner import run_bounded


def fixture(count, mixed=False, tail=False, protect=False, caught=False):
    decl = lambda t, n: f'(Decl {t} "{n}" -1 4)'
    types = [('Word', 'SInt', 'DFlo', 'Bool')[i % 4] if mixed else 'Word' for i in range(count)]
    if count: types[0] = types[-1] = 'Word'
    def value(i):
        if i == 0 or i == count-1: return '(CCall Word (Par 0))'
        t = types[i]
        return {'Word': f'(Word {0 if i % 3 == 0 else 17*i+3})', 'SInt': f'(SInt {-i-7})',
                'DFlo': '(DFlo 3.5)', 'Bool': '(Bool 0)'}[t]
    def check(i):
        t = types[i];loc = f'(Loc {i})'
        v = 41 if i == 0 else 42 if i == count-1 else 0 if i%3==0 else 17*i+3
        if t == 'DFlo': return f'(BCall DFloEQ {loc} (DFlo 3.5))'
        if t == 'Bool': return f'(BCall BoolNot {loc})'
        if t == 'SInt': v = -i-7
        return f'(BCall SIntEQ (Cast SInt {loc}) (SInt {v}))'
    outputs = ' '.join(f'(Loc {i})' for i in range(count))
    sentinels = ' '.join(f'(Set (Loc {i}) ({t} '+('99.5' if t=='DFlo' else '1' if t=='Bool' else str(900+i))+'))' for i,t in enumerate(types))
    assertions = ' '.join(f'(If {check(i)} {i}) (BCall Halt (SInt 104)) (Label {i})' for i in range(count))
    producer = '(Return (Values '+ ' '.join(value(i) for i in range(count))+'))'
    if protect:
        # Cleanup calls the callback again and can shrink storage after body
        # results were produced. Protect must snapshot results before cleanup.
        producer = f'(Protect (Values {outputs}) (MFmt 5 (CCall Word (Clos (Env 0) (Const 3)) (Par 0))) (CCall Word (Par 0))) (Return (Values {outputs}))'
    if caught:
        producer = '(Set (Values (Loc 0) (Loc 1) (Loc 2)) (MFmt 6 (Catch (Clos (Env 0) (Const 4)) (Nil)))) (If (BCall BoolNot (Loc 0)) 0) (BCall Halt (SInt 104)) (Label 0) (If (BCall SIntEQ (Cast SInt (Loc 2)) (SInt 77)) 1) (BCall Halt (SInt 104)) (Label 1) '+producer
    if tail:
        producer = f'(Set (Values {outputs}) (MFmt 5 (CCall NOp (Clos (Env 0) (Const 3)) (Par 0)))) (Return (Values {outputs}))'
    p_locals = (' '.join(decl(t,str(i)) for i,t in enumerate(types)) if protect or tail else '') + ('(Decl Bool "ok" -1 4)(Decl Word "value" -1 4)(Decl Word "exn" -1 4)' if caught else '')
    ordinary = '(Return (Values '+ ' '.join(value(i) for i in range(count))+'))'
    def prog(body, ret='NOp', fmt=5, params='', locals_='', labels=0):
        return f'(Prog 0 {labels} {ret} {fmt} 0 0 0 0 (DDecl Params {params}) (DDecl Locals {locals_}) (DFluid) (DEnv 4) (Seq {body}))'
    provider_params=decl('Clos','callback')
    return f'''(Unit (DFmt
     (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl Clos "provider" -1 4 0 Foam) (GDecl Clos "probe" -1 4 0 Foam))
     (DDecl Consts {' '.join(decl('Prog',n) for n in ['smoke','provider','probe','leaf','thrower'])})
     (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv)
     (DDecl Multis {' '.join(decl(t,str(i)) for i,t in enumerate(types))})
     (DDecl Multis (Decl Bool "ok" -1 4)(Decl Word "value" -1 4)(Decl Word "exn" -1 4)))
     (DDef
      (Def (Const 0) {prog('(Return (Values))',fmt=0)})
      (Def (Const 1) {prog(producer,params=provider_params,locals_=p_locals,labels=2 if caught else 0)})
      (Def (Const 2) {prog(sentinels+f' (Set (Values {outputs}) (MFmt 5 (CCall Word (Par 0) (Par 1)))) '+assertions+' (Return (Word 1))',ret='Word',fmt=4,params=decl('Clos','provider')+decl('Clos','callback'),locals_=' '.join(decl(t,str(i)) for i,t in enumerate(types)),labels=count)})
      (Def (Const 3) {prog(ordinary,params=provider_params)})
      (Def (Const 4) {prog('(Throw (Word 0) (Word 77)) (Return (Word 0))',ret='Word',fmt=4)})
      (Def (Glo 0) (Clos (Env 0) (Const 0)))
      (Def (Glo 1) (Clos (Env 0) (Const 1)))
      (Def (Glo 2) (Clos (Env 0) (Const 2)))))'''


HOST = r'''#include "axltop.h"
#include "fint.h"
#include "foam_c.h"
#include "archive.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
extern String compRootDir;
extern "C" int NATIVE_INIT(void);
extern "C" FiClos NATIVE_PROVIDER;
extern "C" FiClos NATIVE_PROBE;
static int callbacks, saw128, mode;
static unsigned long savedH, savedGrowCalls, savedAllocations, savedCapacity;
__attribute__((noinline)) static FiWord demand101(FiEnv,FiWord a,FiWord,FiWord) {
 return (*fiMustTailExtraBufferRef())[100]+a;
}
static FiWord callback(FiEnv,FiWord,FiWord,FiWord) {
 ++callbacks;
 if(mode==1) {
   fiMustTailPrepareExtraBuffer(300);
   for(int i=0;i<7;++i)fiMustTailPrepareExtraBuffer(101);
 } else {
   // Alternate actual outgoing sizes; each complete H interval may halve.
   fiMustTailPrepareExtraBuffer(callbacks%2?200:513);
   for(int i=0;i<96;++i) {
     fiMustTailPrepareExtraBuffer(101);
     (*fiMustTailExtraBufferRef())[100]=17;
     if(demand101(nullptr,3,0,0)!=20)std::abort();
   }
   if(fiThreadState.exceptionalCapacity==128)++saw128;
 }
 savedH=fiMustTailExtraLowDemandCount;
 FiSpillTestStats stats;fiMustTailSpillTestGetStats(&stats);savedGrowCalls=stats.growOnlyCalls;savedAllocations=stats.allocations;savedCapacity=stats.capacity;
 return callbacks==1?41:42;
}
static FiWord legacyCallback(FiEnv e){return callback(e,0,0,0);}
int main(int argc,char**argv) {
 if(argc!=2)return 64;
 osInit();compRootDir=osGetEnv("ALDORROOT");compInit();
 std::string root=compRootDir;arAddLibraryFile(strCopy((root+"/lib/libaxllib.al").c_str()));
 fintBridgePrepare();fintFile(FileName::parse("smoke.ao"));fintBridgeSetActive(1);
 if(NATIVE_INIT())return 2;
 FiClos provider=NATIVE_PROVIDER,probe=NATIVE_PROBE;
 if(!std::strcmp(argv[1],"interpreted-provider")||!std::strcmp(argv[1],"both-interpreted"))provider=fintBridgeMakeClosure((char*)"provider");
 if(!std::strcmp(argv[1],"interpreted-probe")||!std::strcmp(argv[1],"both-interpreted"))probe=fintBridgeMakeClosure((char*)"probe");
 struct _FiProg cbp={};cbp.fun=(FiFun)legacyCallback;cbp.fcall=(FiFun)callback;
 struct _FiClos cb={};cb.prog=&cbp;
 for(int repeat=0;repeat<6;++repeat) {
  fiMustTailSpillTestReset();callbacks=saw128=0;mode=repeat%2;
  fiMustTailSpillTestForceMovingAllocation(1);
  FiWord result=probe->prog->fcall?((FiGenericEntry)probe->prog->fcall)(probe->env,(FiWord)provider,(FiWord)&cb,0):((FiWord(*)(FiEnv,FiClos,FiClos))probe->prog->fun)(probe->env,provider,&cb);
  if(result!=1)return 3;
  if(callbacks!=CALLBACKS)return 4;
  if(callbacks && fiMustTailExtraLowDemandCount!=savedH)return 5;
  FiSpillTestStats stats;fiMustTailSpillTestGetStats(&stats);
  const bool sharedReturn=std::strcmp(argv[1],"both-interpreted")!=0;
  if(LARGE && UNIFORM && callbacks && (stats.growOnlyCalls!=savedGrowCalls+(sharedReturn?RETURN_ASSURANCES:0) || (sharedReturn && fiThreadState.exceptionalCapacity<RESULT_SPILL)))return 6;
  if(!mode && LARGE && callbacks && !saw128)return 7;
  if(UNIFORM && LARGE && callbacks && stats.allocations!=savedAllocations+(sharedReturn && savedCapacity<RESULT_SPILL?1:0))return 8;
  fiStoForceGC();
 }
 fintBridgeSetActive(0);fintFini();compFini();
 std::puts("sentinels, nested resize, result order, return hysteresis and repeat/GC PASS");return 0;
}'''


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path);ap.add_argument('distro',type=Path)
    ap.add_argument('--runtime-object',type=Path,required=True);ap.add_argument('--out',type=Path)
    a=ap.parse_args();root=a.root.resolve();src=a.distro.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=a.out.resolve() if a.out else Path(tempfile.mkdtemp(prefix='spill-return-',dir=scratch))
    if a.out:out.mkdir(parents=True,exist_ok=False)
    env=dict(os.environ,ALDORROOT=str(root));results={};commands=[];measurements={}
    def check(name,ok):results[name]=bool(ok);print(name+': '+('PASS' if ok else 'FAIL'),flush=True)
    def run(work,label,argv):
        argv=list(map(str,argv))
        try:p=run_bounded(argv,cwd=work,env=env,timeout=120);rc,so,se=p.returncode,p.stdout,p.stderr
        except subprocess.TimeoutExpired as e:rc,so,se=124,e.output or b'',e.stderr or b''
        (work/(label+'.out')).write_bytes(so);(work/(label+'.err')).write_bytes(se)
        commands.append(dict(argv=argv,cwd=str(work),exit=rc));return rc,so.decode(errors='replace'),se.decode(errors='replace')
    def finish():
        totals=dict(PASS=sum(results.values()),FAIL=sum(not x for x in results.values()),SKIP=0,INCOMPLETE=sum(r['exit']==124 for r in commands))
        (out/'results.json').write_text(json.dumps(dict(results=results,totals=totals,commands=commands,measurements=measurements,artifact_dir=str(out)),indent=2)+'\n')
        print('Spill return publication: '+' '.join(f'{k}={v}' for k,v in totals.items()));print('Artifacts: '+str(out));return int(totals['FAIL']>0 or totals['INCOMPLETE']>0)
    rc,symbols,_=run(out,'runtime-symbols',['nm','-g',root/'lib/libfoam.a'])
    representations=set(re.findall(r'(?m)^[0-9a-fA-F]+ T _?fiBoxBits32_(LoBox|NanBoxU48)$',symbols))
    check('runtime/Box-representation-detected',rc==0 and len(representations)==1)
    if rc or len(representations)!=1:return finish()
    rc,symbols,_=run(out,'instrumented-symbols',['nm','-g',a.runtime_object.resolve()])
    actual=set(re.findall(r'(?m)^[0-9a-fA-F]+ T _?fiBoxBits32_(LoBox|NanBoxU48)$',symbols))
    check('runtime/instrumented-Box-representation-matches',rc==0 and actual==representations)
    if rc or actual!=representations:return finish()
    box_flag='-DFOAM_BOX_REP='+('1' if 'LoBox' in representations else '2')
    cases=[('empty',0,False,False,False,False)]+[(f'R{r}',r+1,False,False,False,False) for r in (0,1,99,100,101,200,201)]+[('mixed',202,True,False,False,False),('tail',201,False,True,False,False),('protect',201,False,False,True,False),('caught',201,False,False,False,True)]
    for profile,flag in [('legacy','-Qno-musttail'),('n3v2','-Qmusttail')]:
      for name,count,mixed,tail,protect,caught in cases:
        label=profile+'/'+name;work=out/(profile+'-'+name);work.mkdir()
        text=fixture(count,mixed,tail,protect,caught)
        for stem in ('native','smoke'):(work/(stem+'.fm')).write_text(text)
        ready=True
        for stem,kind in [('native','-Fc'),('smoke','-Fao')]:
            rc,_,_=run(work,stem,[root/'bin/aldor','-Q0','-Qno-self-tail',flag,kind,stem+'.fm']);ready &= rc==0
        check(label+'/generation',ready)
        if not ready:continue
        # Nested rooted-return compounds can close at column zero. Match the
        # complete function by brace depth, skipping C strings and comments.
        code=(work/'native.c').read_text();body=None
        start=re.search(r'(?m)^CFU\d+_provider\(',code)
        if start:
            begin=code.index('{',start.start());depth=0
            for token in re.finditer(r'"(?:\\.|[^"\\])*"|/\*.*?\*/|[{}]',code[begin:],re.S):
                if token[0]=='{':depth+=1
                elif token[0]=='}':
                    depth-=1
                    if not depth:
                        body=[code[start.start():begin+token.end()]]
                        break
        if profile=='n3v2':
            check(label+'/caller-maximum-preparation', 'fiMustTailPrepareExtraBuffer('+str(max(0,count-1)) in code.replace(' ', '') if count>101 else 'fiMustTailPrepareExtraBuffer' not in code)
            check(label+'/static-return-assurance',body is not None and body[0].count('fiMustTailEnsureExceptionalBuffer')==(int(count>101)))
            check(label+'/no-return-hysteresis',body is not None and ('fiMustTailPrepareExtraBuffer' not in body[0] or tail or protect))
        init=re.search(r'(?m)^INIT__0_\w+\(void\)',code)
        provider=re.search(r'extern FiClos (G_\w*provider);',code);probe=re.search(r'extern FiClos (G_\w*probe);',code)
        if not init or not provider or not probe:check(label+'/symbols',False);continue
        host=HOST.replace('NATIVE_INIT',init[0].split('(')[0]).replace('NATIVE_PROVIDER',provider[1]).replace('NATIVE_PROBE',probe[1])
        for old,new in [('CALLBACKS',str(0 if count==0 else 1 if count==1 else 3 if protect else 2)),('LARGE',str(int(count>101))),('UNIFORM',str(int(profile=='n3v2'))),('RETURN_ASSURANCES','1'),('RESULT_SPILL',str(max(0,count-1)))]:host=host.replace(old,new)
        (work/'host.cpp').write_text(host)
        rc,_,_=run(work,'compile',cc_command()+['-std=c99','-pedantic-errors','-O2',box_flag,'-I'+str(root/'include'),'-c','native.c','-o','native.o']);check(label+'/strict-C99',rc==0)
        if rc:continue
        # Static archives are searched left to right on ELF. axllib
        # introduces references to the runtime initializer in libfoam.
        link = cxx_command()+['-std=c++20', '-O2', box_flag, '-DALDOR_SPILL_TESTING',
                              '-I'+str(root/'include'), '-I'+str(src/'aldor/src'),
                              'host.cpp', 'native.o', a.runtime_object.resolve(),
                              root/'lib/libascomp.a', root/'lib/libaxllib.a',
                              root/'lib/libfoam.a', '-lm', '-lz', '-o', 'host']
        rc,_,_=run(work,'link',link)
        check(label+'/link',rc==0)
        if rc:continue
        modes=['native'] if profile=='legacy' else ['native','interpreted-provider','interpreted-probe','both-interpreted']
        for mode in modes:
            rc,so,_=run(work,'execute-'+mode,[work/'host',mode]);check(label+'/'+mode,rc==0 and so.endswith('repeat/GC PASS\n'))
        rc,_,_=run(work,'assembly',cc_command()+['-std=c99','-O2',box_flag,'-I'+str(root/'include'),'-S','native.c','-o','native.s']);check(label+'/assembly-build',rc==0)
        if profile=='n3v2' and rc==0:
            asm = (work/'native.s').read_text()
            native = assembly_function(asm, r"CFU\d+_provider")
            assurance = r'\b_?fiMustTailEnsureExceptionalBuffer\b'
            check(label+'/machine-return-assurance', native is not None and
                  bool(re.search(assurance, native[0])) == (count > 101))
            if count <= 101:
                check(label+'/small-return-no-extra-metadata',
                      native is not None and 'fiMustTail' not in native[0])
            if tail:
                check(label+'/physical-tail', native is not None and
                      bool(re.search(INDIRECT_BRANCH, native[0])) and
                      '__attribute__((musttail)) return' in body[0])
        measurements[label]=dict(C_bytes=len(code.encode()),object_bytes=(work/'native.o').stat().st_size)
    return finish()

if __name__=='__main__':raise SystemExit(main())
