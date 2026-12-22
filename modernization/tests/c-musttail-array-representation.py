#!/usr/bin/env python3
# c-musttail-array-representation.py: D094N: array declarations must agree
# with typed element access after unpacking.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""D094N: array declarations must agree with typed element access after unpacking."""
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile


def fixture(element, interpreter=False):
    literal = {'HInt': '(HInt -7)', 'SInt': '(SInt -43)', 'Byte': '(Byte 250)',
               'Char': '(Char 81)', 'Word': '(Word 99)', 'SFlo': '(SFlo 1.5)',
               'DFlo': '(DFlo 3.25)', 'Ptr': '(Cast Ptr (Loc 3))',
               'Arr': '(Loc 3)'}[element]
    # Explicitly include the original generic Arr/format-4 declaration. Format
    # 4 collides numerically with HInt; AElt may omit its cast on that basis.
    decl = lambda t, n: f'(Decl {t} "{n}" -1 4)'
    read = lambda i: f'(AElt {element} (SInt 1) (Loc {i}))'
    if element in ('SFlo', 'DFlo'):
        equal = lambda i: f'(BCall {element}EQ {read(i)} {literal})'
    elif element in ('Ptr', 'Arr'):
        equal = lambda i: f'(BCall SIntEQ (Cast SInt {read(i)}) (Cast SInt (Loc 3)))'
    else:
        equal = lambda i: f'(BCall SIntEQ (Cast SInt {read(i)}) (Cast SInt {literal}))'
    checks = []
    for i in (0, 1, 2):
        checks += [f'(If {equal(i)} {i})', '(Return (Word 0))', f'(Label {i})']
    init_check = '''(If (BCall SIntEQ (Cast SInt (CCall Word (Clos (Env 0) (Const 1))
       (Clos (Env 0) (Const 2)))) (SInt 1)) 0)
       (BCall Halt (SInt 104)) (Label 0)''' if interpreter else ''
    return f'''(Unit (DFmt
 (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl Clos "touch" -1 4 0 Foam))
 (DDecl Consts {" ".join(decl('Prog', n) for n in ('smoke','probe','touch','wideFirst','wideLast','pair','identity'))})
 (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv)
 (DDecl Multis {decl('Word','arrayBits')} {decl('SInt','marker')}))
 (DDef
 (Def (Const 0) (Prog 0 {int(interpreter)} NOp 0 0 0 0 0 (DDecl Params) (DDecl Locals)
  (DFluid) (DEnv 4) (Seq (Set (Glo 1) (Clos (Env 0) (Const 2))) {init_check} (Return (Values)))))
 (Def (Const 1) (Prog 0 5 Word 4 0 0 0 0 (DDecl Params {decl('Clos','callback')})
  (DDecl Locals {decl('Arr','a')} {decl('Arr','b')} {decl('Arr','c')} {decl('Arr','inner')} {decl('SInt','marker')} {decl('Word','arrayBits')})
  (DFluid) (DEnv 4) (Seq
   (Set (Loc 3) (ANew Word (SInt 1)))
   (Set (AElt Word (SInt 0) (Loc 3)) (Word 123))
   (Set (Loc 0) (ANew {element} (SInt 2)))
   (Set (Loc 1) (CCall Arr (Par 0) (Loc 0) {literal}))
   (Set (Loc 2) (CCall Arr (Clos (Env 0) (Const 3)) (Loc 1) (Word 1) (Word 2) (Word 3)))
   (Set (Loc 2) (CCall Arr (Clos (Env 0) (Const 4)) (Word 1) (Word 2) (Word 3) (Loc 2)))
   (Set (Loc 4) (SInt 777))
   (Set (Loc 5) (Word 888))
   (Set (Values (Loc 5) (Loc 4)) (MFmt 5 (CCall Word (Clos (Env 0) (Const 5)) (Loc 2))))
   (Set (Loc 2) (Cast Arr (Loc 5)))
   (BCall StoForceGC)
   {" ".join(checks)}
   (If (BCall SIntEQ (Loc 4) (SInt 0)) 3) (Return (Word 0)) (Label 3)
   (Set (Loc 2) (ANew {element} (SInt 0)))
   (Set (Loc 1) (CCall Arr (Clos (Env 0) (Const 6)) (Loc 2)))
   (If (BCall SIntEQ (Cast SInt (Loc 1)) (Cast SInt (Loc 2))) 4) (Return (Word 0)) (Label 4)
   (Return (Word 1)))))
 (Def (Const 2) (Prog 0 0 Arr 4 0 0 0 0 (DDecl Params {decl('Arr','a')} {decl(element,'v')})
  (DDecl Locals) (DFluid) (DEnv 4)
  (Seq (Set (AElt {element} (SInt 1) (Par 0)) (Par 1)) (Return (Par 0)))))
 (Def (Const 3) (Prog 0 0 Arr 4 0 0 0 0 (DDecl Params {decl('Arr','a')} {decl('Word','x')} {decl('Word','y')} {decl('Word','z')})
  (DDecl Locals) (DFluid) (DEnv 4)
  (Seq (Set (AElt {element} (SInt 1) (Par 0)) (AElt {element} (SInt 1) (Par 0))) (Return (Par 0)))))
 (Def (Const 4) (Prog 0 0 Arr 4 0 0 0 0 (DDecl Params {decl('Word','x')} {decl('Word','y')} {decl('Word','z')} {decl('Arr','a')})
  (DDecl Locals) (DFluid) (DEnv 4)
  (Seq (Set (AElt {element} (SInt 1) (Par 3)) (AElt {element} (SInt 1) (Par 3))) (Return (Par 3)))))
 (Def (Const 5) (Prog 0 0 NOp 5 0 0 0 0 (DDecl Params {decl('Arr','a')})
  (DDecl Locals) (DFluid) (DEnv 4) (Seq (Return (Values (Cast Word (Par 0)) (SInt 0))))))
 (Def (Const 6) (Prog 0 0 Arr 4 0 0 0 0 (DDecl Params {decl('Arr','a')})
  (DDecl Locals) (DFluid) (DEnv 4) (Seq (Return (Par 0)))))
 (Def (Glo 0) (Clos (Env 0) (Const 0)))
 (Def (Glo 1) (Clos (Env 0) (Const 2)))))
'''


HOST = r'''#include "axltop.h"
#include "fint.h"
#include "archive.h"
#include "foam_c.h"
#include "store.h"
#include <cstdio>
#include <string>
extern String compRootDir;
extern "C" int MODULE_INIT(void);
extern "C" FiClos MODULE;
extern "C" FiClos TOUCH;
int main() {
  osInit(); compRootDir=osGetEnv("ALDORROOT"); compInit();
  std::string root=compRootDir;
  arAddLibraryFile(strCopy((root+"/lib/libaxllib.al").c_str()));
  fintBridgePrepare(); fintFile(FileName::parse("smoke.ao"));
  if(MODULE_INIT()) return 2;
  ((void(*)(FiEnv))MODULE->prog->fun)(MODULE->env);
  FiClos probe=fintBridgeMakeClosure((char*)"probe");
  if(!probe || !probe->prog->fcall || !TOUCH->prog->fcall) return 3;
  fintBridgeSetActive(1);
  for(int n=0;n<8;++n) {
    if(n==4) stoGc();
    if(((FiGenericEntry)probe->prog->fcall)(probe->env,(FiWord)TOUCH,0,0)!=1) return 4;
  }
  std::puts("compiled-to-interpreted-to-compiled array mutation and results PASS");
  return 0;
}'''


def main():
    root, src = (Path(p).resolve() for p in sys.argv[1:3])
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='array-representation-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='',
               PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    cc = shlex.split(os.environ.get('HOST_CC', '/usr/bin/clang'))
    cxx = shlex.split(os.environ.get('HOST_CXX', '/usr/bin/clang++'))
    records, commands, skips = {}, [], {}
    def run(work, label, argv):
        cmd = list(map(str, argv))
        try:
            p = subprocess.run(cmd, cwd=work, env=env, capture_output=True, text=True, timeout=180)
            rc, so, se = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired as e:
            rc, so, se = 124, '', str(e)
        (work/(label+'.out')).write_text(so); (work/(label+'.err')).write_text(se)
        commands.append(dict(argv=cmd, cwd=str(work), exit=rc))
        return rc, so, se
    def record(name, ok):
        records[name] = bool(ok); print(name+': '+('PASS' if ok else 'FAIL'), flush=True)
    for element in ('HInt','Word','SInt','Byte','Char','Ptr','SFlo','DFlo','Arr'):
        for profile, flag in (('legacy','-Qno-musttail'),('n3v2','-Qmusttail')):
            work=out/(element+'-'+profile); work.mkdir()
            fm=fixture(element); (work/'smoke.fm').write_text(fm)
            # The interpreter control invokes the same value assertions.
            interp=work/'interpreter';interp.mkdir()
            (interp/'smoke.fm').write_text(fixture(element,interpreter=True))
            rc,so,se=run(interp,'interpreter',[root/'bin/aldor',flag,'-Ginterp','smoke.fm'])
            key=element+'/'+profile+'/interpreter'
            record(key,rc==0)
            rc,_,_=run(work,'generate',[root/'bin/aldor',flag,'-Q3','-Fc','-Fao','smoke.fm'])
            code=(work/'smoke.c').read_text() if (work/'smoke.c').exists() else ''
            record(element+'/'+profile+'/generate',rc==0 and bool(code) and ('fiMustTailAbiN3V2' in code)==(profile=='n3v2'))
            init=re.search(r'\b(INIT__0_\w+)\(void\)',code)
            module=re.search(r'extern FiClos (G_\w+_smoke);',code)
            touch=re.search(r'extern FiClos (G_\w+_touch);',code)
            if not (init and module and touch):
                record(element+'/'+profile+'/entries',False); continue
            # Separate C99 translation units use the generated typed entry.
            probe=re.search(r'\b(CF\d+_probe)\(FiEnv',code)
            (work/'native.c').write_text('#include "smoke.c"\n#include <stdio.h>\nint main(void){'+init[1]+'();((void(*)(FiEnv))'+module[1]+'->prog->fun)('+module[1]+'->env);for(int i=0;i<8;i++){if('+probe[1]+'(NULL,'+touch[1]+')!=1)return 1;}puts("array values PASS");return 0;}\n')
            rc,_,_=run(work,'strict-c99',cc+['-std=c99','-pedantic-errors','-O2','-I'+str(root/'include'),'-c','native.c','-o','native.o'])
            record(element+'/'+profile+'/strict-c99',rc==0)
            if rc: continue
            rc,_,_=run(work,'native-link',cxx+['native.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-lz','-o','native'])
            if rc==0: rc,so,_=run(work,'native-execute',[work/'native'])
            else: so=''
            record(element+'/'+profile+'/values',rc==0 and so=='array values PASS\n')
            if profile=='n3v2':
                rc,_,_=run(work,'provider-object',cc+['-std=c99','-pedantic-errors','-O2','-I'+str(root/'include'),'-c','smoke.c','-o','provider.o'])
                host=HOST.replace('MODULE_INIT',init[1]).replace('MODULE',module[1]).replace('TOUCH',touch[1])
                (work/'host.cpp').write_text(host)
                if rc==0: rc,_,_=run(work,'host-link',cxx+['-std=c++20','-O2','-I'+str(root/'include'),'-I'+str(src/'aldor/src'),'host.cpp','provider.o',root/'lib/libascomp.a',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-lz','-o','host'])
                if rc==0: rc,_,_=run(work,'mixed-repeat-gc',[work/'host'])
                record(element+'/mixed-repeat-gc',rc==0)
    # Exercise the original checked-in AxlLib generator path, without installing
    # or overwriting any library from the test installation.
    for profile,flag in (('legacy','-Qno-musttail'),('n3v2','-Qmusttail')):
        work=out/('hinteger-'+profile);work.mkdir()
        shutil.copyfile(src/'lib/axllib/src/hinteger.as',work/'hinteger.as')
        rc,_,_=run(work,'generate',[root/'bin/aldor',flag,'-Q3','-Qinline-all','-Wcheck','-Qno-del-assert','-Fc','hinteger.as'])
        if rc==0: rc,_,_=run(work,'strict-c99',cc+['-std=c99','-pedantic-errors','-I'+str(root/'include'),'-fsyntax-only','hinteger.c'])
        record('hinteger/'+profile,rc==0)
    passed=sum(records.values());failed=len(records)-passed
    (out/'results.json').write_text(json.dumps(dict(results=records,commands=commands,skips=skips),indent=2)+'\n')
    print(f'Array representations: {passed} PASS / {failed} FAIL / {len(skips)} SKIP')
    print('Artifacts: '+str(out))
    return int(bool(failed))


if __name__=='__main__':
    raise SystemExit(main())
