#!/usr/bin/env python3
# foam-managed-box-gate.py: Milestone-1 native Box safety gate and ordinary
# collector regression.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Milestone-1 native Box safety gate and ordinary collector regression."""
import argparse,json,os,re,shlex,shutil,subprocess,tempfile
from types import SimpleNamespace
from native_box_support import deferred_native_execution
from pathlib import Path
DIAGNOSTIC='Native managed Box references are temporarily unavailable until modernization milestone 4.'
MANAGED=('bits128','bits64','int64','nat64','flo64','rec','unbox-rec','pair','pair-car','pair-cdr','pair-setcar','pair-setcdr','box-pair','unbox-pair','arr','unbox-arr','het','unbox-het','gar','unbox-gar','unbox-bits128','unbox-bits64','unbox-int64','unbox-nat64','unbox-flo64','isbox-cell')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);a=ap.parse_args();root=a.build_root.resolve();src=a.source_root.resolve();tests=src/'modernization/tests'
 scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
 out=Path(tempfile.mkdtemp(prefix='managed-box-gate-',dir=scratch))
 results={};commands=[]
 cc=shlex.split(os.getenv('HOST_CC','cc'));cxx=shlex.split(os.getenv('HOST_CXX','c++'));env=dict(os.environ,ALDORROOT=str(root))
 def check(name,ok,n=1,**more):results[name]=dict(passed=n if ok else 0,failed=0 if ok else 1,skipped=0,**more)
 def run(name,argv):
  argv=list(map(str,argv))
  try:p=subprocess.run(argv,cwd=out,env=env,capture_output=True,text=True,timeout=120);rc,so,se=p.returncode,p.stdout,p.stderr
  except (OSError,subprocess.TimeoutExpired) as e:rc,so,se=125,'',str(e)
  safe=re.sub('[^A-Za-z0-9_.-]','_',name);(out/(safe+'.out')).write_text(so);(out/(safe+'.err')).write_text(se);commands.append(dict(argv=argv,exit=rc));return rc,so,se
 for fixture in ('foam-managed-box-gate','foam-historical-scanner','foam-box-gc'):
  rc,_,_=run(fixture+'/C99',cc+['-std=c99','-pedantic-errors','-O2','-I'+str(root/'include'),'-c',tests/(fixture+'.c'),'-o',fixture+'.o']);check(fixture+'/C99',rc==0)
  if rc:continue
  rc,_,_=run(fixture+'/link',cxx+[fixture+'.o',root/'lib/libfoam.a','-lm','-o',fixture]);check(fixture+'/link',rc==0)
  if rc:continue
  if fixture=='foam-box-gc':
   rc,so,_=run('managed-GC-deferred',[out/fixture])
   ok=rc==77 and 'SKIP: native managed Box GC support is deferred' in so
   results['managed-GC-deferred']=dict(passed=0,failed=int(not ok),skipped=int(ok),reason='Milestone 1: tagged managed-reference liveness deferred to milestone 4.')
  elif fixture=='foam-historical-scanner':
   rc,so,_=run('ordinary-scanner',[out/fixture]);m=re.search(r'ORDINARY SCANNER PASS (\d+)',so);check('ordinary-scanner/values-and-pressure',rc==0 and bool(m),int(m[1]) if m else 1)
  else:
   rc,so,_=run('immediate',[out/fixture,'immediates']);check('immediate-Boxes-operational',rc==0 and 'IMMEDIATE BOXES PASS' in so)
   for case in MANAGED:
    rc,_,se=run('managed/'+case,[out/fixture,case]);check('managed/'+case+'/explicit-rejection',rc==2 and DIAGNOSTIC in se,exit=rc)
 # The runtime-only NanBox variant exercises the same gate independently of
 # compiler representation selection. Other archive members use no Box ABI.
 nan=out/'nanbox';nan.mkdir();nanlib=nan/'libfoam.a';shutil.copy2(root/'lib/libfoam.a',nanlib)
 rc,_,_=run('NanBox/runtime',cxx+['-std=c++20','-DFOAM_RTS','-DFOAM_BOX_REP=2','-O2','-DNDEBUG','-I'+str(src/'aldor/src'),'-c',src/'aldor/src/foam_c.cpp','-o',nan/'foam_c.o'])
 check('NanBox/runtime',rc==0)
 if rc==0:
  rc,_,_=run('NanBox/archive',['ar','r',nanlib,nan/'foam_c.o']);check('NanBox/archive',rc==0)
  if rc==0:
   rc,_,_=run('NanBox/C99',cc+['-std=c99','-pedantic-errors','-DFOAM_BOX_REP=2','-O2','-I'+str(root/'include'),'-c',tests/'foam-managed-box-gate.c','-o',nan/'probe.o']);check('NanBox/C99',rc==0)
   if rc==0:
    rc,_,_=run('NanBox/link',cxx+[nan/'probe.o',nanlib,'-lm','-o',nan/'probe']);check('NanBox/link',rc==0)
    if rc==0:
     rc,so,_=run('NanBox/immediate',[nan/'probe','immediates']);check('NanBox/immediate',rc==0 and 'IMMEDIATE BOXES PASS' in so)
     for case in MANAGED:
      rc,_,se=run('NanBox/managed/'+case,[nan/'probe',case]);check('NanBox/managed/'+case,rc==2 and DIAGNOSTIC in se,exit=rc)
 # A deferred native operation must not hide a crash, hosted failure, or
 # generation/compilation error merely because a diagnostic is present.
 for label,rc,message,expected in [
  ('Q0/interpreter',1,DIAGNOSTIC,True),('Q3/C99-execute',2,DIAGNOSTIC,True),
  ('Q3/native-run',2,DIAGNOSTIC,True),('Q0/SBCL-source',1,DIAGNOSTIC,False),
  ('Q3/Clang21-execute',2,DIAGNOSTIC,True),('Q3/GCC14.3-execute',2,DIAGNOSTIC,True),
  ('Q3/SBCL-compiled-run',2,DIAGNOSTIC,False),('Q3/Guile-compiled-execute',2,DIAGNOSTIC,False),
  ('Q3/tool-run',2,DIAGNOSTIC,False),('Q3/compile-execute',2,DIAGNOSTIC,False),
  ('Q0/C99-compile',2,DIAGNOSTIC,False),('Q0/interpreter',-11,DIAGNOSTIC,False),
  ('Q0/interpreter',1,'different failure',False),('Q0/interpreter',0,DIAGNOSTIC,False)]:
  check('classification/'+label+'/'+str(rc)+'/'+str(expected),deferred_native_execution(label,SimpleNamespace(returncode=rc,stdout='',stderr=message))==expected)
 for fault in ('Program fault (segmentation violation).', 'Segmentation fault', '#1 (Fatal Error) Missing library'):
  check('classification/reject-caught-fault/'+fault,
        not deferred_native_execution('Q0/interpreter',SimpleNamespace(returncode=1,stdout=fault,stderr=DIAGNOSTIC)))
 # Rejection is a capability boundary, not an attempt to run the unsupported
 # operation through the interpreter's language-exception reporting machinery.
 # In particular, a trapped segmentation fault must never become a SKIP.
 for kind,value in [('record','(BCall BoxRec (RNew 5))'),
                    ('wide','(BCall BoxBits128 (Bits128 1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0))'),
                    ('array','(BCall BoxArr (ANew Word (SInt 2)))')]:
  for profile,flag in [('legacy','-Qno-musttail'),('n3v2','-Qmusttail')]:
   stem='rejected-'+kind+'-'+profile
   (out/(stem+'.fm')).write_text('''(Unit (DFmt
    (DDecl Globals (GDecl Clos "'''+stem+'''" -1 4 0 Init))
    (DDecl Consts (Decl Prog "'''+stem+'''" -1 4))
    (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv)
    (DDecl Records (Decl SInt "value" -1 4)))
    (DDef (Def (Const 0) (Prog 0 0 NOp 0 8192 0 0 0
    (DDecl Params) (DDecl Locals (Decl Box "unsupported" -1 4))
    (DFluid) (DEnv 4) (Seq (Set (Loc 0) '''+value+''') (Return (Values)))))
    (Def (Glo 0) (Clos (Env 0) (Const 0)))))''')
   rc,_,_=run(stem+'/AO29',[root/'bin/aldor','-Q0',flag,'-Fao',stem+'.fm'])
   check(stem+'/AO29',rc==0)
   if rc==0:
    rc,so,se=run(stem+'/interpreter',[root/'bin/aldor',flag,'-Ginterp','-lfoamlib','-laxllib',stem+'.ao'])
    check(stem+'/clean-rejection',rc==2 and DIAGNOSTIC in se and
          'Program fault' not in so+se and 'Fatal Error' not in so+se,
          exit=rc,output=so+se)
 capability=out/'capability.c';capability.write_text('#include "foam_c.h"\nint main(void){return FI_NATIVE_MANAGED_BOXES || fiNativeManagedBoxesSupported();}\n')
 rc,_,_=run('capability/C99',cc+['-std=c99','-pedantic-errors','-I'+str(root/'include'),'-c',capability,'-o','capability.o']);check('capability/C99',rc==0)
 if rc==0:
  rc,_,_=run('capability/link',cxx+['capability.o',root/'lib/libfoam.a','-lm','-o','capability']);check('capability/link',rc==0)
  if rc==0:rc,_,_=run('capability/run',[out/'capability']);check('capability/disabled',rc==0)
 data=dict(results=results,commands=commands,artifact_dir=str(out));encoded=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(encoded)
 if os.getenv('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
 totals={key:sum(x[key] for x in results.values()) for key in ('passed','failed','skipped')};print('Managed Box gate:',totals);print('Artifacts:',out);return int(totals['failed']!=0)
if __name__=='__main__':raise SystemExit(main())
