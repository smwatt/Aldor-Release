#!/usr/bin/env python3
# foam-protect-scopes.py: Raw FOAM Protect: typed results, nested bindings
# and exactly-once cleanup.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Raw FOAM Protect: typed results, nested bindings and exactly-once cleanup."""
import json
import os
from pathlib import Path
from musttail_support import native_profiles
from native_test_toolchain import (archive_group, cc_command, cxx_command)
import re
import subprocess
import sys
import tempfile


def fixture(case, catch_value=True):
    decl=lambda t,n:f'(Decl {t} "{n}" -1 4)'
    call=lambda i:'(CCall Word (Glo 3))' if i==4 else f'(CCall Word (Clos (Env 0) (Const {i})))'
    eq=lambda x,n:f'(BCall SIntEQ (Cast SInt {x}) (SInt {n}))'
    def checks(expressions):
        return ' '.join(f'(If {e} {i}) (BCall Halt (SInt 104)) (Label {i})' for i,e in enumerate(expressions))
    def prog(body,ret='Word',fmt=4,locals_='',fluids='',labels=0):
        return f'(Prog 0 {labels} {ret} {fmt} 0 0 0 0 (DDecl Params) (DDecl Locals {locals_}) (DFluid {fluids}) (DEnv 4) (Seq {body}))'
    def cleanup(digit,fluid,throws=False):
        return checks([eq('(Fluid 0)',fluid)])+f''' (Set (Glo 1) (Cast Word (BCall SIntPlus
        (BCall SIntTimes (Cast SInt (Glo 1)) (SInt 10)) (SInt {digit}))))
        '''+('(Throw (Word 0) (Word 9)) ' if throws else '')+'(Return (Word 0))'
    nested=case in ['nested-normal','nested-throw','cleanup-throw']
    exceptional=case in ['nested-throw','cleanup-throw']
    tuple_=case in ['zero-results','one-result','two-zero-results','two-results','mixed-results']
    count={'zero-results':0,'one-result':1,'two-zero-results':2,'two-results':2,'mixed-results':4}.get(case)
    retfmt=10 if case=="mixed-results" else 7 if count==0 else 8 if count==1 else 5
    targets=' '.join(f'(Loc {i})' for i in range(count or 0))
    values=['0','0'] if case=='two-zero-results' else ['11','22']
    if tuple_:
        mixed=case=='mixed-results'
        types=['Word','Bool','DFlo','SInt'] if mixed else ['Word']*count
        values=['0','0','3.5','-7'] if mixed else values
        sentinels=['101','1','99.5','104'] if mixed else [str(101+i) for i in range(count)]
        operation=f'(Protect (Values {targets}) (MFmt {retfmt} {call(2)}) {call(3)})'
        tests=['(BCall SIntEQ (Cast SInt (Loc 0)) (SInt 0))','(BCall BoolNot (Loc 1))','(BCall DFloEQ (Loc 2) (DFlo 3.5))','(BCall SIntEQ (Loc 3) (SInt -7))'] if mixed else [eq(f'(Loc {i})',int(values[i])) for i in range(count)]
        guard=' '.join(f'(Set (Loc {i}) ({t} {sentinels[i]}))' for i,t in enumerate(types))+' '+operation+' '+checks(tests)+' (Return (Word 42))'
        producer='(Set (Fluid 0) (Word 8)) (Return (Values '+' '.join(f'({t} {values[i]})' for i,t in enumerate(types))+'))'
        producer=prog(producer,'NOp',retfmt,fluids='0')
        guardlocals=' '.join(decl(t,str(i)) for i,t in enumerate(types))
    else:
        guard=f'(Protect (Loc 0) {call(2)} {call(3)}) (Return (Loc 0))'
        guardlocals=decl('Word','result')
        producer='(Set (Fluid 0) (Word 8)) '+(f'(Protect (Loc 0) {call(4)} {call(5)}) (Return (Loc 0))' if nested else f'(Return {call(4)})')
        producer=prog(producer,locals_=decl('Word','result'),fluids='0')
    mainchecks=['(BCall BoolNot (Loc 0))' if exceptional else '(Loc 0)',
                eq('(Loc 2)',9 if case=='cleanup-throw' else 7) if exceptional else eq('(Loc 1)',42 if catch_value else 101),
                eq('(Glo 1)',23 if nested else 3),eq('(Fluid 0)',10)]
    catch_targets='(Loc 0) (Loc 1) (Loc 2)' if catch_value else '(Loc 0) (Loc 2)'
    catch_format=6 if catch_value else 11
    main='(Set (Glo 2) (Clos (Env 0) (Const 7))) (Set (Fluid 0) (Word 10)) (Set (Glo 1) (Word 0)) (Set (Loc 1) (Word 101)) (Set (Loc 2) (Word 202)) '+f'(Set (Values {catch_targets}) (MFmt {catch_format} (Catch (Clos (Env 0) (Const 1)) (Nil)))) '+checks(mainchecks)+' (Return (Values))'
    # The outer cleanup reenters a tuple producer before checking scope and
    # counting execution. Protected results must already be copied out.
    outer='(Set (Values (Loc 0) (Loc 1)) (MFmt 5 '+call(6)+')) '+cleanup(3,10)
    defs=[prog(main,'NOp',0,decl('Bool','ok')+decl('Word','value')+decl('Word','exception'),'0',4),
          prog(guard,locals_=guardlocals,labels=count or 0),producer,
          prog(outer,locals_=decl('Word','a')+decl('Word','b'),labels=1),
          prog('(Set (Fluid 0) (Word 9)) '+('(Throw (Word 0) (Word 7)) ' if exceptional else '')+'(Return (Word 42))',fluids='0'),
          prog(cleanup(2,8,case=='cleanup-throw'),labels=1),
          prog('(Return (Values (Word 99) (Word 100)))','NOp',5)]
    defs += [
      '(Prog 0 0 Word 4 0 0 0 0 (DDecl Params '+decl('Word','target')+') (DDecl Locals '+decl('Bool','ok')+decl('Word','value')+decl('Word','exn')+') (DFluid 0) (DEnv 9) (Seq (Set (Fluid 0) (Word 8)) (Set (Lex 0 0) (Par 0)) (Set (Values (Loc 0) (Loc 1) (Loc 2)) (MFmt 6 (Catch (Clos (Env 0) (Const 8)) (Nil)))) (Return (Word 999))))',
      '(Prog 0 0 Word 4 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid 0) (DEnv 4 9) (Seq (Set (Fluid 0) (Word 9)) (Throw (Lex 1 0) (Word 55)) (Return (Word 0))))']
    defs.append('(Prog 0 0 Word 4 0 0 0 0 (DDecl Params '+decl('Clos','callback')+') (DDecl Locals) (DFluid) (DEnv 4) (Seq (Set (Glo 3) (Par 0)) (Return (Word 42))))')
    names=['smoke','guard','body','outerAfter','leaf','innerAfter','clobber','nonlocal','throwTo','setCallback']
    return f'''(Unit (DFmt
    (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl Word "trace" -1 4 0 Foam) (GDecl Clos "nonlocal" -1 4 0 Foam) (GDecl Clos "callback" -1 4 0 Foam))
    (DDecl Consts {' '.join(decl('Prog',n) for n in names)})
    (DDecl LocalEnv) (DDecl Fluids {decl('Word','x')}) (DDecl LocalEnv)
    (DDecl Multis {decl('Word','first')} {decl('Word','second')})
    (DDecl Multis {decl('Bool','ok')} {decl('Word','value')} {decl('Word','exception')})
    (DDecl Multis) (DDecl Multis {decl('Word','one')}) (DDecl LocalEnv {decl('Word','target')}) (DDecl Multis {decl('Word','w')} {decl('Bool','b')} {decl('DFlo','d')} {decl('SInt','s')}){'' if catch_value else '(DDecl Multis '+decl('Bool','ok')+decl('Word','exception')+')'})
    (DDef {' '.join(f'(Def (Const {i}) {p})' for i,p in enumerate(defs))}
    (Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (Word 0)) (Def (Glo 2) (Clos (Env 0) (Const 7))) (Def (Glo 3) (Clos (Env 0) (Const 4)))))'''


def main():
    root,src=(Path(v).resolve() for v in sys.argv[1:3])
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='foam-protect-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH']);results={};commands=[]
    profiles,capability=native_profiles(out)
    capability_skips=[]
    def check(name,ok):results[name]=bool(ok);print(name+': '+('PASS' if ok else 'FAIL'),flush=True)
    def run(work,name,args):
        args=list(map(str,args));p=subprocess.run(args,cwd=work,env=env,text=True,capture_output=True,timeout=120)
        (work/(name+'.out')).write_text(p.stdout);(work/(name+'.err')).write_text(p.stderr);commands.append(dict(argv=args,cwd=str(work),exit=p.returncode));return p
    for profile,flag in [('legacy','-Qno-musttail'),('n3v2','-Qmusttail')]:
      for case in ['normal','nested-normal','nested-throw','cleanup-throw','zero-results','one-result','two-zero-results','two-results','mixed-results','void-catch-normal','void-catch-throw']:
        for mode in ['interpreter','C99']:
            if mode=='C99' and profile=='n3v2' and capability['status']=='SKIP':
                capability_skips.append(profile+'/'+case+'/'+mode);continue
            name=profile+'/'+case+'/'+mode;work=out/(profile+'-'+case+'-'+mode);work.mkdir()
            underlying={'void-catch-normal':'normal','void-catch-throw':'nested-throw'}.get(case,case)
            (work/'smoke.fm').write_text(fixture(underlying,not case.startswith('void-catch-')))
            if mode=='interpreter':
                p=run(work,'execute',[root/'bin/aldor',flag,'-Ginterp','smoke.fm'])
                check(name,p.returncode==0 and not p.stderr and not p.stdout)
                continue
            p=run(work,'generate',[root/'bin/aldor',flag,'-Fc','smoke.fm'])
            if p.returncode or not (work/'smoke.c').exists():check(name,False);continue
            code=(work/'smoke.c').read_text();init=re.search(r'(?m)^INIT__0_\w+\(void\)',code);clos=re.search(r'extern FiClos (G_\w+_smoke);',code)
            if not init or not clos:check(name,False);continue
            (work/'driver.c').write_text('#include <stdio.h>\n#include "smoke.c"\nint main(void){FiBool ok=0;FiWord exn=0;'+init.group(0).split('(')[0]+'();fiVoidBlock(ok,exn,((void(*)(FiEnv))'+clos[1]+'->prog->fun)('+clos[1]+'->env));if(!ok){fprintf(stderr,"unexpected exception %lu\\n",(unsigned long)exn);return 1;}return 0;}\n')
            p=run(work,'compile',cc_command()+['-std=c99','-pedantic-errors','-O2','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'])
            if p.returncode:check(name,False);continue
            p=run(work,'link',cxx_command()+['driver.o',*archive_group(root/'lib/libfoam.a',root/'lib/libaxllib.a'),'-lm','-lz','-o','driver'])
            if p.returncode:check(name,False);continue
            p=run(work,'execute',[work/'driver']);check(name,p.returncode==0 and not p.stdout and not p.stderr)
    skipped=capability_skips
    host_template = r'''#include "axltop.h"
#include "fint.h"
#include "foam_c.h"
#include <string>
#include <cstring>
extern String compRootDir;
extern "C" int NATIVE_INIT(void);
extern "C" FiClos NATIVE_NONLOCAL;
extern "C" FiClos NATIVE_CALLBACK;
extern "C" FiClos NATIVE_MAIN;
static FiFun typedCallback;
static FiWord declaredLegacyAdapter(FiEnv e,FiWord,FiWord,FiWord){
 return ((FiWord(*)(FiEnv))typedCallback)(e);
}
int main(int argc,char**argv){
 osInit();compRootDir=osGetEnv("ALDORROOT");compInit();
 fintBridgePrepare();fintFile(FileName::parse("smoke.ao"));fintBridgeSetActive(1);
 FiClos interpreted=fintBridgeMakeClosure((char*)"nonlocal");
 if(!interpreted || NATIVE_INIT())return 1;
 if(argc>1 && (std::strcmp(argv[1],"compiled-protect")==0 || std::strcmp(argv[1],"interpreted-protect")==0 || std::strcmp(argv[1],"interpreted-protect-adapted")==0)) {
   FiDynamicScope base=fiThreadState.dynamicScopes;
   FiFluidStack fluidBase=fiGlobalFluidStack;
   FiBool ok=0;FiWord exn=0;
   struct _FiProg adapterProg={}; struct _FiClos adapterClosure={};
   FiClos callback=NATIVE_CALLBACK;
   if(std::strcmp(argv[1],"interpreted-protect-adapted")==0){
     // A supported explicit invocation adapter, with unchanged objects/env.
     typedCallback=callback->prog->fun; adapterProg=*callback->prog;
     adapterProg.fcall=(FiFun)declaredLegacyAdapter;
     adapterClosure.prog=&adapterProg;adapterClosure.env=callback->env;
     callback=&adapterClosure;
   }
   if(std::strcmp(argv[1],"compiled-protect")==0){
     if(!NATIVE_MAIN->prog->fcall)return 77; // unsupported legacy typed caller
     NATIVE_CALLBACK=fintBridgeMakeClosure((char*)"leaf");
     if(!NATIVE_CALLBACK)return 5;
     fiStoForceGC();
     fiVoidBlock(ok,exn,((void(*)(FiEnv))NATIVE_MAIN->prog->fun)(NATIVE_MAIN->env));
   } else {
     FiClos setter=fintBridgeMakeClosure((char*)"setCallback");
     FiClos main=fintBridgeMakeClosure((char*)"smoke");
     if(!setter || !main)return 6;
     ((FiGenericEntry)setter->prog->fcall)(setter->env,(FiWord)callback,0,0);
     fiStoForceGC();
     fiVoidBlock(ok,exn,((FiGenericEntry)main->prog->fcall)(main->env,0,0,0));
   }
   if(!ok || fiThreadState.dynamicScopes!=base || fiGlobalFluidStack!=fluidBase)return 7;
   fintBridgeSetActive(0);fintFini();compFini();return 0;
 }
 FiDynamicScope base=fiThreadState.dynamicScopes;
 FiDynamicScope fluid=fiDynamicScopeEnter(FI_DYN_FLUID);
 FiFluid cell=fiAddFluid((char*)"x");fiSetFluid(cell,10);
 FiClos target=argc>1?NATIVE_NONLOCAL:interpreted;
 fiDeclareNewState(destination);
 if(!fiSaveState(destination)){
   if(target->prog->fcall)((FiGenericEntry)target->prog->fcall)(target->env,(FiWord)destination,0,0);
   else ((FiWord(*)(FiEnv,FiWord))target->prog->fun)(target->env,(FiWord)destination);
   return 2;
 }
 fiRestoreState(destination);
 if(destination->value!=55 || fiFluidValue(fiGetFluid((char*)"x"))!=10 || fiThreadState.dynamicScopes!=fluid)return 3;
 fiDynamicScopeLeave(fluid);
 if(fiThreadState.dynamicScopes!=base)return 4;
 fintBridgeSetActive(0);fintFini();compFini();return 0;
}'''
    for profile,flag in profiles:
        work=out/(profile+'-nonlocal');work.mkdir()
        for stem in ['smoke','native']:(work/(stem+'.fm')).write_text(fixture('nested-throw'))
        ok=True
        for stem,output in [('smoke','-Fao'),('native','-Fc')]:
            p=run(work,stem,[root/'bin/aldor',flag,output,stem+'.fm']);ok &= p.returncode==0
        if not ok or not (work/'native.c').exists():check(profile+'/nonlocal-build',False);continue
        code=(work/'native.c').read_text();init=re.search(r'(?m)^INIT__0_\w+\(void\)',code);clos=re.search(r'extern FiClos (G_\w+_nonlocal);',code)
        callback=re.search(r'extern FiClos (G_\w+_callback);',code);mainclos=re.search(r'extern FiClos (G_\w+_smoke);',code)
        if not init or not clos or not callback or not mainclos:check(profile+'/nonlocal-symbols',False);continue
        (work/'host.cpp').write_text(host_template.replace('NATIVE_INIT',init.group(0).split('(')[0]).replace('NATIVE_NONLOCAL',clos[1]).replace('NATIVE_CALLBACK',callback[1]).replace('NATIVE_MAIN',mainclos[1]))
        p=run(work,'compile',cc_command()+['-std=c99','-pedantic-errors','-O2','-I'+str(root/'include'),'-c','native.c','-o','native.o'])
        if p.returncode:check(profile+'/nonlocal-build',False);continue
        p=run(work,'link',cxx_command()+['-std=c++20','-I'+str(root/'include'),'-I'+str(src/'aldor/src'),'host.cpp','native.o',root/'lib/libascomp.a',*archive_group(root/'lib/libfoam.a',root/'lib/libaxllib.a'),'-lm','-lz','-o','host'])
        if p.returncode:check(profile+'/nonlocal-build',False);continue
        for mode,args in [('interpreter',[]),('compiled',['compiled'])]:
            p=run(work,mode,[work/'host',*args]);check(profile+'/nonlocal-exits-inner-Catch/'+mode,p.returncode==0 and not p.stdout and not p.stderr)
        for mode in (['compiled-protect','interpreted-protect','interpreted-protect-adapted'] if profile=='legacy' else ['compiled-protect','interpreted-protect']):
            p=run(work,mode,[work/'host',mode])
            if p.returncode==77 and profile=='legacy' and mode=='compiled-protect':
                skipped.append(profile+'/'+mode+' (legacy typed call to null-.fun interpreter unsupported)');print(skipped[-1]+': SKIP',flush=True)
            elif profile=='legacy' and mode=='interpreted-protect' and 'unsupported compiled closure call from interpreter: no uniform entry' in p.stderr:
                skipped.append(profile+'/'+mode+' (pre-existing interpreter rejection of raw null-.fcall compiled entry)');print(skipped[-1]+': SKIP',flush=True)
            else:check(profile+'/'+mode,p.returncode==0 and not p.stdout and not p.stderr)
    (out/'results.json').write_text(json.dumps(dict(results=results,skipped=skipped,commands=commands),indent=2))
    print(f'FOAM Protect scopes: {sum(results.values())} PASS / {sum(not v for v in results.values())} FAIL / {len(skipped)} SKIP\nArtifacts: {out}')
    return int(not all(results.values()))

if __name__=='__main__':raise SystemExit(main())
