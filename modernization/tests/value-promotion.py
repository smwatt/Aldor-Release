#!/usr/bin/env python3
# value-promotion.py: Focused aggregate value promotion and exact inverse
# box/unbox controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Focused aggregate value promotion and exact inverse box/unbox controls."""
import argparse,json,os,re,subprocess,tempfile,shutil
from pathlib import Path
from native_test_toolchain import sbcl_path, cc_command,cxx_command

def unit(body,decls,fmt='',answer='DFlo',default='(DFlo 0.0)'):
 labels=[int(x)for x in re.findall(r'\(Label (\d+)\)',body)]
 return f'''(Unit (DFmt (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl {answer} "answer" -1 4 0 Foam))
 (DDecl Consts (Decl Prog "smoke" -1 4)) (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv) {fmt})
 (DDef (Def (Const 0) (Prog 0 {max(labels,default=-1)+1} NOp 0 8192 0 0 0 (DDecl Params) (DDecl Locals {decls}) (DFluid) (DEnv 4)
 (Seq {body} (Return (Values))))) (Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) {default})))'''

def fixtures():
 # The general promotion pass has no copy component here: the legacy merger
 # must recognize the allocation through its ordinary Word identity carrier.
 for carrier,allocation,read,fmt,expected in [
  ('Word','(RNew 5)','(RElt 5 (Cast Rec (Loc 0)) 0)','(DDecl Records (Decl DFlo "value" -1 4))',0),
  ('Word','(ANew DFlo (SInt 1))','(AElt DFlo (SInt 0) (Cast Arr (Loc 0)))','',0),
  ('Ptr','(RNew 5)','(RElt 5 (Cast Rec (Loc 0)) 0)','(DDecl Records (Decl DFlo "value" -1 4))',1),
  ('Word','(ANew DFlo (Loc 1))','(AElt DFlo (SInt 0) (Cast Arr (Loc 0)))','',1)]:
  name=('Word-Rec-creation'if allocation=='(RNew 5)'else'Word-Arr-creation')if carrier=='Word'and expected==0 else'Ptr-creation-retained'if carrier=='Ptr'else'Word-dynamic-array-retained'
  body=f'(Set (Loc 1) (SInt 1)) (Set (Loc 0) (Cast {carrier} {allocation})) (Set {read} (DFlo 42.0)) (Set (Glo 1) {read}) (If (BCall DFloEQ (Glo 1) (DFlo 42.0)) 0) (BCall Halt (SInt 126)) (Label 0)'
  yield name,unit(body,f'(Decl {carrier} "storage" -1 4) (Decl SInt "extent" -1 4)',fmt),expected
 for kind in ['Rec','Arr','Het','Gar','LegacyBox','ScalarBox']:
  rawtype={'Rec':'Rec','Arr':'Arr','Het':'RRec','Gar':'TR','LegacyBox':'Word','ScalarBox':'Box'}[kind]
  fmt='';prefix=''
  if kind=='Rec':
   fmt='(DDecl Records (Decl DFlo "value" -1 4))';new='(RNew 5)';get=lambda l:f'(RElt 5 (Loc {l}) 0)'
  elif kind=='Arr':
   new='(ANew DFlo (SInt 1))';get=lambda l:f'(AElt DFlo (SInt 0) (Loc {l}))'
  elif kind=='Het':
   rf='(RRFmt (Values (BCall RawRepSize (BCall TypeDFlo))))';new=f'(RRNew 1 {rf})';get=lambda l:f'(AElt DFlo (SInt 0) (Cast Arr (RRElt 0 {rf} (Loc {l}))))'
  elif kind=='Gar':
   fmt='(DDecl TrailingArray (Decl NOp "" -1 1) (Decl SInt "header" -1 4) (Decl DFlo "tail" -1 4))';new='(TRNew 5 (SInt 1))';get=lambda l:f'(TRElt 5 (Loc {l}) (SInt 0) 0)'
  else:
   new='';get=lambda l:f'(Cast DFlo (Loc {l}))'if kind=='LegacyBox'else f'(BCall UnboxFlo64 (Loc {l}))'
  def allocate(l,value):
   if kind=='LegacyBox':return f'(Set (Loc {l}) (Cast Word {value})) '
   if kind=='ScalarBox':return f'(Set (Loc {l}) (BCall BoxFlo64 {value})) '
   header=f'(Set (IRElt 5 (Loc {l}) 0) (SInt 17)) 'if kind=='Gar'else''
   return f'(Set (Loc {l}) {new}) {header}(Set {get(l)} {value}) '
  init=allocate(0,'(DFlo 0.0)')+'(Set (Loc 1) (Loc 0)) (Set (Loc 3) (SInt 0)) '
  update=allocate(2,f'(BCall DFloPlus {get(1)} (DFlo 1.0))')
  loop=init+'(Label 0) '+update+'(Set (Loc 1) (Loc 2)) (Set (Loc 3) (BCall SIntPlus (Loc 3) (SInt 1))) (If (BCall SIntLT (Loc 3) (SInt 42)) 0) '
  guard=f'(Set (Glo 1) {get(1)}) (If (BCall DFloEQ (Glo 1) (DFlo 42.0)) 1) (BCall Halt (SInt 119)) (Label 1)'
  decls=f'(Decl {rawtype} "initial" -1 5) (Decl {rawtype} "sum" -1 5) (Decl {rawtype} "next" -1 5) (Decl SInt "i" -1 4)'
  original=unit(loop+guard,decls,fmt)
  yield kind+'-loop',original,0
  if kind=='Het':yield 'Het-literal-loop',original.replace('(BCall RawRepSize (BCall TypeDFlo))','(SInt 8)'),0
  if kind=='Het':
   dynamic=original.replace('(BCall RawRepSize (BCall TypeDFlo))','(Loc 4)').replace('(Decl SInt "i" -1 4)','(Decl SInt "i" -1 4) (Decl SInt "bytes" -1 4)').replace('(Seq ', '(Seq (Set (Loc 4) (SInt 8)) ',1)
   yield 'Het-dynamic-layout-retained',dynamic,2
  # Insert before the integer induction local, so its original index 3 remains
  # fixed by appending the new local after that declaration instead.
  snapshot=original.replace('(Decl SInt "i" -1 4)',f'(Decl SInt "i" -1 4) (Decl {rawtype} "snapshot" -1 5)')
  snapshot=snapshot.replace('(Set (Loc 1) (Loc 0))','(Set (Loc 1) (Loc 0)) (Set (Loc 4) (Loc 1))')
  snapshot=snapshot.replace('(Set (Glo 1) '+get(1)+')','(Set (Glo 1) (BCall DFloPlus '+get(1)+' '+get(4)+'))')
  yield kind+'-snapshot',snapshot,0
  early=original.replace('(If (BCall SIntLT (Loc 3) (SInt 42)) 0)','(If (BCall SIntEQ (Loc 3) (SInt 10)) 3) (If (BCall SIntLT (Loc 3) (SInt 42)) 0) (Label 3)')
  early=early.replace('(Set (Glo 1) '+get(1)+')','(Set (Glo 1) (BCall DFloPlus '+get(1)+' (DFlo 32.0)))').replace('(Prog 0 2 NOp','(Prog 0 4 NOp')
  yield kind+'-early-exit',early,0

  if kind=='Rec':
   managed=original.replace('(Decl DFlo "value" -1 4))','(Decl DFlo "value" -1 4) (Decl Rec "child" -1 6)) (DDecl Records (Decl SInt "payload" -1 4))')
   managed=managed.replace('(Decl SInt "i" -1 4)','(Decl SInt "i" -1 4) (Decl Rec "root" -1 6)')
   managed=managed.replace('(Set (Loc 0) (RNew 5))','(Set (Loc 4) (RNew 6)) (Set (RElt 6 (Loc 4) 0) (SInt 99)) (Set (Loc 0) (RNew 5))')
   managed=managed.replace('(Set (RElt 5 (Loc 0) 0) (DFlo 0.0))','(Set (RElt 5 (Loc 0) 0) (DFlo 0.0)) (Set (RElt 5 (Loc 0) 1) (Loc 4))')
   managed=managed.replace('(Set (Loc 1) (Loc 0))','(Set (Loc 1) (Loc 0)) (Set (Loc 4) (Cast Rec (Nil)))')
   managed=managed.replace('(Set (Loc 1) (Loc 2))','(Set (RElt 5 (Loc 2) 1) (RElt 5 (Loc 1) 1)) (BCall StoForceGC) (Set (Loc 1) (Loc 2))')
   managed=managed.replace('(Set (Glo 1)', '(If (BCall SIntEQ (RElt 6 (RElt 5 (Loc 1) 1) 0) (SInt 99)) 2) (BCall Halt (SInt 122)) (Label 2) (Set (Glo 1)',1)
   # Added Label 2 must be reflected in the explicit FOAM maxLabel.
   managed=managed.replace('(Prog 0 2 NOp','(Prog 0 3 NOp')
   yield 'Rec-managed-GC',managed,1
   boxed_managed=managed.replace('(Decl Rec "child" -1 6)', '(Decl Box "child" -1 4)')
   boxed_managed=boxed_managed.replace('(Set (RElt 5 (Loc 0) 1) (Loc 4))','(Set (RElt 5 (Loc 0) 1) (BCall BoxRec (Loc 4)))')
   boxed_managed=boxed_managed.replace('(RElt 6 (RElt 5 (Loc 1) 1) 0)','(RElt 6 (BCall UnboxRec (RElt 5 (Loc 1) 1)) 0)')
   # Preserve the child allocation and its reference-tagging operation.
   yield 'Rec-Box-managed-GC',boxed_managed,2
   def wide(v):return '(Bits128 '+' '.join(str((v>>(8*i))&255)for i in range(16))+')'
   seed=7<<64
   wide_body=f'(Set (Loc 0) (RNew 5)) (Set (RElt 5 (Loc 0) 0) {wide(seed)}) (Set (Loc 1) (Loc 0)) (Set (Loc 3) (SInt 0)) (Label 0) (Set (Loc 2) (RNew 5)) (Set (RElt 5 (Loc 2) 0) (BCall Int128_Add (RElt 5 (Loc 1) 0) {wide(1)})) (Set (Loc 1) (Loc 2)) (Set (Loc 3) (BCall SIntPlus (Loc 3) (SInt 1))) (If (BCall SIntLT (Loc 3) (SInt 42)) 0) (If (BCall Bits128_EQ (RElt 5 (Loc 1) 0) {wide(seed+42)}) 1) (BCall Halt (SInt 125)) (Label 1) (Set (Glo 1) (DFlo 42.0))'
   yield 'Rec-wide-loop',unit(wide_body,decls,'(DDecl Records (Decl Bits128 "wide" -1 4))'),0

  if kind in ['Rec','Arr','Het','Gar']:
   paired=original.replace(get(1),get(1).replace('(Loc 1)',f'(BCall Unbox{kind} (BCall Box{kind} (Loc 1)))'))
   yield kind+'-direct-pair',paired,0
  # Escape only at the output boundary, then inspect through the escaped value.
  escaped_get=get(1).replace('(Loc 1)','(Glo 2)')
  escaped_guard=guard.replace(get(1),escaped_get)
  if kind=='Gar':escaped_guard+=' (If (BCall SIntEQ (IRElt 5 (Glo 2) 0) (SInt 17)) 2) (BCall Halt (SInt 120)) (Label 2)'
  escaped=unit(loop+'(Set (Glo 2) (Loc 1)) '+escaped_guard,decls,fmt)
  escaped=escaped.replace('(GDecl DFlo "answer" -1 4 0 Foam))',f'(GDecl DFlo "answer" -1 4 0 Foam) (GDecl {rawtype} "saved" -1 5 0 Foam))')
  default_box='(SInt 0)'if rawtype=='Box'else'(Nil)'
  escaped=escaped.rstrip()[:-2]+f' (Def (Glo 2) (Cast {rawtype} {default_box}))))'
  yield kind+'-escape',escaped,1
  if kind in ['Rec','Arr','Het','Gar']:
   boxed=escaped.replace(f'(GDecl {rawtype} "saved" -1 5', '(GDecl Box "saved" -1 5')
   boxed=boxed.replace(f'(Cast {rawtype} (Nil))','(Cast Box (SInt 0))')
   boxed=boxed.replace('(Set (Glo 2) (Loc 1))',f'(Set (Glo 2) (BCall Box{kind} (Loc 1)))')
   boxed=boxed.replace(escaped_get,escaped_get.replace('(Glo 2)',f'(BCall Unbox{kind} (Glo 2))'))
   if kind=='Gar':boxed=boxed.replace('(IRElt 5 (Glo 2) 0)',f'(IRElt 5 (BCall Unbox{kind} (Glo 2)) 0)')
   # One materialized container plus its reference-tagging operation.
   yield kind+'-boxed-escape',boxed,2

  if kind=='Het':yield 'Het-literal-escape',escaped.replace('(BCall RawRepSize (BCall TypeDFlo))','(SInt 8)'),1
  if kind=='Arr':
   dynamic=original.replace('(Set (Loc 3) (SInt 0))','(Set (Loc 4) (SInt 0)) (Set (Loc 3) (SInt 0))').replace('(Decl SInt "i" -1 4)','(Decl SInt "i" -1 4) (Decl SInt "index" -1 4)').replace('(AElt DFlo (SInt 0) (Loc 1))','(AElt DFlo (Loc 4) (Loc 1))')
   yield 'Arr-dynamic-index-retained',dynamic,2

 # Direct exact inverses. The Pair and constrained-width box constructors have
 # validations of their own and are intentionally not algebraic identities.
 for name,payload,value in [('Bits32','Bits32','(Bits32 42 0 0 0)'),('Int32','Bits32','(Bits32 42 0 0 0)'),('Flo32','SFlo','(SFlo 42.0)'),('Bits64','Bits64','(Bits64 42 0 0 0 0 0 0 0)'),('Int64','Bits64','(Bits64 42 0 0 0 0 0 0 0)'),('Nat64','Bits64','(Bits64 42 0 0 0 0 0 0 0)'),('Flo64','DFlo','(DFlo 42.0)'),('Bits128','Bits128','(Bits128 42 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0)')]:
  compare={'SFlo':'SFloEQ','DFlo':'DFloEQ'}.get(payload,payload+'_EQ')
  body=f'(Set (Glo 1) (BCall Unbox{name} (BCall Box{name} {value}))) (If (Cast Bool (BCall {compare} (Glo 1) {value})) 1) (BCall Halt (SInt 121)) (Label 1)'
  zero='(SFlo 0.0)'if payload=='SFlo'else'(DFlo 0.0)'if payload=='DFlo'else'('+payload+' '+' '.join(['0']*(int(payload[4:])//8))+')'
  yield 'pair-'+name,unit(body,'',answer=payload,default=zero),0

 # Removing an inverse pair must retain exactly one effectful operand call.
 effect=unit('(Set (Glo 1) (BCall UnboxFlo64 (BCall BoxFlo64 (OCall DFlo (Const 1) (Env 0))))) (If (BCall DFloEQ (Glo 1) (DFlo 42.0)) 1) (BCall Halt (SInt 123)) (Label 1) (If (BCall SIntEQ (Glo 2) (SInt 1)) 2) (BCall Halt (SInt 124)) (Label 2)','')
 effect=effect.replace('(GDecl DFlo "answer" -1 4 0 Foam))','(GDecl DFlo "answer" -1 4 0 Foam) (GDecl SInt "effects" -1 4 0 Foam))').replace('(Decl Prog "smoke" -1 4))','(Decl Prog "smoke" -1 4) (Decl Prog "effect" -1 4))')
 helper='(Def (Const 1) (Prog 0 0 DFlo 4 1 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4) (Seq (Set (Glo 2) (BCall SIntPlus (Glo 2) (SInt 1))) (Return (DFlo 42.0)))))'
 effect=effect.replace('(Def (Glo 0)',helper+' (Def (Glo 0)',1)
 effect=effect.rstrip()[:-2]+' (Def (Glo 2) (SInt 0))))'
 yield 'pair-once-only',effect,0

def main():
 ap=argparse.ArgumentParser();ap.add_argument('root',type=Path);ap.add_argument('source',type=Path);ap.add_argument('--case',action='append');ap.add_argument('--native-only',action='store_true',help='Native/interpreter controls; hosted equivalents execute in the first routine world');a=ap.parse_args();root=a.root.resolve();src=a.source.resolve()
 scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
 out=Path(tempfile.mkdtemp(prefix='value-promotion-',dir=scratch))
 env=dict(os.environ,ALDORROOT=str(root),ALDORTMP=str(out));results={};commands=[]
 def check(key,ok):results[key]=dict(passed=int(ok),failed=int(not ok),skipped=0)
 def run(key,args,folder):
  args=list(map(str,args));p=subprocess.run(args,cwd=folder,env=env,capture_output=True,text=True,timeout=90);(folder/(key+'.out')).write_text(p.stdout);(folder/(key+'.err')).write_text(p.stderr);commands.append(dict(key=key,args=args,cwd=str(folder),exit=p.returncode));return p
 driver=out/'optimizer';p=run('build',cxx_command()+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),src/'modernization/tests/foam-nonassoc-optimizer.cpp',root/'lib/libascomp.a','-lm','-lz','-o',driver],out);check('build',p.returncode==0)
 if p.returncode:return 1
 for name,text,expected in fixtures():
  if a.case and name not in a.case:continue
  folder=out/name;folder.mkdir();(folder/'input.fm').write_text(text)
  p=run('promote',[driver,'emerg','input.fm','smoke.fm','3'],folder);check(name+'/audit',p.returncode==0 and 'AUDIT 1' in p.stdout)
  if p.returncode:continue
  optimized=(folder/'smoke.fm').read_text();sites=len(re.findall(r'\((?:RNew|ANew|RRNew|TRNew)\b',optimized));boxes=len(re.findall(r'\(BCall\s+Box\w+',optimized))
  legacy=len(re.findall(r'\(Cast\s+Word\s+\(Loc',optimized))if name.startswith('LegacyBox')else 0
  check(name+'/allocation-removal',sites+boxes+legacy==expected)
  if name=='Rec-Box-managed-GC':check(name+'/one-child-and-reference-tag',sites==1 and boxes==1)
  if name.replace('-literal','').replace('-boxed','') in [k+'-'+suffix for k in ['Rec','Arr','Het','Gar','LegacyBox','ScalarBox']for suffix in ['loop','escape']]:
   p=run('pipeline',[driver,'pipeline','input.fm','pipeline.fm','3'],folder);check(name+'/pipeline-audit',p.returncode==0 and 'AUDIT 1'in p.stdout)
   optimized_pipeline=(folder/'pipeline.fm').read_text()if p.returncode==0 else''
   p=run('pipeline-C99',[root/'bin/aldor','-Q0','-Fc=pipeline.c','pipeline.fm'],folder);check(name+'/pipeline-C99',p.returncode==0)
   generated=(folder/'pipeline.c').read_text()if p.returncode==0 else''
   sites=len(re.findall(r'\((?:RNew|ANew|RRNew|TRNew)\b',optimized_pipeline))+len(re.findall(r'\(BCall\s+Box\w+',optimized_pipeline))
   if name.startswith('LegacyBox'):sites+=generated.count('fiBoxDFlo(')
   check(name+'/pipeline-allocation-removal',p.returncode==0 and sites==expected)
   if p.returncode==0:(folder/'smoke.fm').write_text(optimized_pipeline)
   # Subsequent interpreter/native/hosted checks execute full-pipeline output.
  p=run('interpreter',[root/'bin/aldor','-Q0','-laxllib','-Ginterp','smoke.fm'],folder);check(name+'/interpreter',p.returncode==0 and not re.search(r'(?i)error|exception|fault',p.stdout+p.stderr))
  p=run('C99-generate',[root/'bin/aldor','-Q0','-Fc','smoke.fm'],folder);check(name+'/C99-generate',p.returncode==0)
  if p.returncode:continue
  code=(folder/'smoke.c').read_text();entry=re.search(r'extern FiClos (G_\w+_smoke);',code)[1]
  (folder/'driver.c').write_text('#include "smoke.c"\nint main(void){FiBool ok=0;FiWord exn=0;fiInitialiseFpu();INIT__0_smoke();fiVoidBlock(ok,exn,((void(*)(FiEnv))'+entry+'->prog->fun)('+entry+'->env));return ok?0:1;}\n')
  p=run('C99-compile',cc_command()+['-std=c99','-pedantic-errors','-O1','-ffp-contract=off','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'],folder);check(name+'/C99-compile',p.returncode==0)
  if p.returncode:continue
  p=run('C99-link',cxx_command()+['driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','driver'],folder);check(name+'/C99-link',p.returncode==0)
  if p.returncode:continue
  p=run('native',[folder/'driver'],folder);check(name+'/native',p.returncode==0 and not re.search(r'(?i)error|exception|fault',p.stdout+p.stderr))
  # Production hosted runtimes, including actual compiled-file execution.
  for host,option,extension,runtime in [('SBCL','-Scommon','lsp','sbcl'),('Guile','-Sscheme','scm','guile')]:
   if a.native_only:continue
   executable=shutil.which(runtime)
   if not executable:
    required=os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+('LISP'if host=='SBCL'else'SCHEME'))=='1'
    results[name+'/'+host]=dict(passed=0,failed=int(required),skipped=int(not required));continue
   p=run(host+'-generate',[root/'bin/aldor','-Q0',option,'-Flsp=smoke.'+extension,'smoke.fm'],folder);check(name+'/'+host+'/generate',p.returncode==0)
   if p.returncode:continue
   for mode in ['source','compiled']:
    path=folder/(host+'-'+mode+'.'+extension)
    if host=='SBCL':
     generated=json.dumps(sbcl_path(folder/'smoke.lsp'));load='(load '+generated+')'if mode=='source'else'(load (compile-file '+generated+'))'
     path.write_text('(load '+json.dumps(sbcl_path(root/'lib/foam_l.lsp'))+')\n'+load+'\n(in-package "FOAM-USER")\n(|CCall| |G-smoke|)\n(assert (= |G-answer| 42))\n(format t "VALUE-PROMOTION PASS~%")\n')
     args=[executable,'--dynamic-space-size','4096','--noinform','--no-userinit','--no-sysinit','--script',sbcl_path(path)]
    else:
     generated=json.dumps(str(folder/'smoke.scm'));load='(load '+generated+')'if mode=='source'else'(load-compiled (compile-file '+generated+' #:env (current-module) #:output-file '+json.dumps(str(folder/'smoke.go'))+'))'
     path.write_text('(use-modules (system base compile))\n(load '+json.dumps(str(root/'lib/foam_s.scm'))+')\n'+load+'\n(|CCall| |G-smoke|)\n(if (not (= |G-answer| 42)) (error "wrong result"))\n(display "VALUE-PROMOTION PASS\\n")\n')
     args=[executable,'--no-auto-compile','-s',path]
    p=run(host+'-'+mode,args,folder);check(name+'/'+host+'/'+mode,p.returncode==0 and 'VALUE-PROMOTION PASS' in p.stdout)
 # These operations are deliberately not inverse identities.
 for name,expression,required in [
  ('wrong-tag','(BCall UnboxInt32 (BCall BoxBits32 (Bits32 42 0 0 0)))',['UnboxInt32','BoxBits32']),
  ('checked-width','(BCall UnboxFlo64 (BCall Box32Flo64 (DFlo 42.0)))',['UnboxFlo64','Box32Flo64']),
  ('reverse','(BCall BoxFlo64 (BCall UnboxFlo64 (Par 0)))',['BoxFlo64','UnboxFlo64'])]:
  folder=out/('preserve-'+name);folder.mkdir()
  # A structural production-pass probe: no native success is claimed for the
  # two correctly failing expressions or the opaque reverse-pair parameter.
  text=unit('(Set (Glo 1) '+expression+')','')
  if name=='reverse':text=text.replace('(DDecl Params)','(DDecl Params (Decl Box "opaque" -1 4))').replace('(GDecl DFlo "answer"','(GDecl Box "answer"').replace('(Def (Glo 1) (DFlo 0.0))','(Def (Glo 1) (Cast Box (SInt 0)))')
  elif name=='wrong-tag':text=text.replace('(GDecl DFlo "answer"','(GDecl Bits32 "answer"').replace('(Def (Glo 1) (DFlo 0.0))','(Def (Glo 1) (Bits32 0 0 0 0))')
  (folder/'input.fm').write_text(text);p=run('promote',[driver,'emerg','input.fm','output.fm','3'],folder)
  output=(folder/'output.fm').read_text()if p.returncode==0 else''
  check('preserve-'+name,p.returncode==0 and 'AUDIT 1'in p.stdout and all(op in output for op in required))
 # Opaque/cast reference carriers do not prove pointer representability or
 # allocator ownership. Matching operations must retain their diagnostics.
 for kind,carrier,value in [('Rec','Rec','(Cast Rec (SInt 1))'),('Arr','Arr','(Cast Arr (SInt 1))'),('Gar','TR','(Cast TR (Nil))')]:
  name='invalid-reference-'+kind;folder=out/name;folder.mkdir()
  expression=f'(BCall Unbox{kind} (BCall Box{kind} {value}))'
  text=unit('(Set (Glo 1) '+expression+')','',answer=carrier,default='(Cast '+carrier+' (Nil))')
  (folder/'input.fm').write_text(text);p=run('promote',[driver,'emerg','input.fm','output.fm','3'],folder)
  output=(folder/'output.fm').read_text()if p.returncode==0 else''
  check(name+'/validation-retained',p.returncode==0 and 'AUDIT 1'in p.stdout and all(op in output for op in ['Unbox'+kind,'Box'+kind]))
  if kind=='Arr':
   # Exercise the diagnostic, not just retained syntax. The raw and optimized
   # programs must both throw a non-null runtime exception, never SIGSEGV.
   text=text.replace('(GDecl Arr "answer" -1 4 0 Foam))','(GDecl Arr "answer" -1 4 0 Foam) (GDecl Clos "rtexns" -1 4 1 Init))').replace('(Seq ', '(Seq (CCall NOp (Glo 2)) ',1)
   for mode in ['raw','optimized']:
    probe=folder/mode;probe.mkdir();(probe/'input.fm').write_text(text)
    if mode=='raw':shutil.copy2(probe/'input.fm',probe/'smoke.fm')
    else:
     p=run('promote',[driver,'emerg','input.fm','smoke.fm','3'],probe);check(name+'/'+mode+'/audit',p.returncode==0 and 'AUDIT 1'in p.stdout)
     if p.returncode:continue
    p=run('generate',[root/'bin/aldor','-Q0','-Fc','smoke.fm'],probe);check(name+'/'+mode+'/generate',p.returncode==0)
    if p.returncode:continue
    code=(probe/'smoke.c').read_text();entry=re.search(r'extern FiClos (G_\w+_smoke);',code)[1]
    (probe/'driver.c').write_text('#include "smoke.c"\n#include <stdio.h>\nint main(void){FiBool ok=0;FiWord exn=0;fiInitialiseFpu();INIT__0_smoke();fiVoidBlock(ok,exn,((void(*)(FiEnv))'+entry+'->prog->fun)('+entry+'->env));if(!ok && exn){fputs("REFERENCE VALIDATION REJECTED\\n",stderr);return 7;}return ok?0:8;}\n')
    p=run('compile',cc_command()+['-std=c99','-pedantic-errors','-O1','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'],probe);check(name+'/'+mode+'/C99',p.returncode==0)
    if p.returncode:continue
    p=run('link',cxx_command()+['driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','driver'],probe);check(name+'/'+mode+'/link',p.returncode==0)
    if p.returncode:continue
    p=run('execute',[probe/'driver'],probe);check(name+'/'+mode+'/diagnostic',p.returncode==7 and p.stderr=='REFERENCE VALIDATION REJECTED\n')
 # Actual Aldor-source ordinary DoubleFloat representation and IEEE controls.
 for q in [0,3]:
  if a.case and 'DoubleFloat' not in a.case:continue
  folder=out/('DoubleFloat-Q'+str(q));folder.mkdir();shutil.copy2(src/'modernization/tests/value-promotion-doublefloat.as',folder/'numeric.as')
  p=run('generate',[root/'bin/aldor','-Q'+str(q),'-Fc','-Ffm','numeric.as'],folder);check('DoubleFloat/Q'+str(q)+'/generate',p.returncode==0)
  if p.returncode:continue
  c=(folder/'numeric.c').read_text()
  boxed=re.search(r'static FiWord (CF\d+_boxedSum)\(',c)[1];raw=re.search(r'static FiDFlo (CF\d+_rawSum)\(',c)[1]
  boxg=re.search(r'extern FiClos (G_\w+__boxedSum__\w+);',c)[1];rawg=re.search(r'extern FiClos (G_\w+__rawSum__\w+);',c)[1];init=re.search(r'extern FiClos (G_\w+_numeric);',c)[1]
  template=(src/'modernization/tests/value-promotion-doublefloat.c').read_text()
  for key,value in {'@FMT@':'struct NumericBox','@BOXED@':boxed,'@RAW@':raw,'@INIT@':init,'@BENV@':boxg+'->env','@RENV@':rawg+'->env','@Q@':str(q)}.items():template=template.replace(key,value)
  (folder/'driver.c').write_text(template)
  p=run('compile',cc_command()+['-std=c99','-pedantic-errors','-O1','-ffp-contract=off','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'],folder);check('DoubleFloat/Q'+str(q)+'/C99',p.returncode==0)
  if p.returncode:continue
  p=run('link',cxx_command()+['driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','driver'],folder);check('DoubleFloat/Q'+str(q)+'/link',p.returncode==0)
  if p.returncode:continue
  p=run('native',[folder/'driver'],folder);check('DoubleFloat/Q'+str(q)+'/IEEE-and-allocation',p.returncode==0 and 'DOUBLEFLOAT PASS values=96' in p.stdout)
 # Counted ranges exposed the Word-wrapped allocation regression in providers.
 for q in [0,3,5]:
  if a.case and 'CountedRange' not in a.case:continue
  folder=out/('CountedRange-Q'+str(q));folder.mkdir();shutil.copy2(src/'modernization/tests/value-promotion-range.as',folder/'range.as')
  p=run('generate',[root/'bin/aldor','-Q'+str(q),'-Qinline-all','-laldor','-Fc','-Ffm','range.as'],folder);check('CountedRange/Q'+str(q)+'/generate',p.returncode==0)
  if p.returncode:continue
  c=(folder/'range.c').read_text();template=(src/'modernization/tests/value-promotion-range.c').read_text()
  exports={'@SUM@':re.search(r'extern FiClos (G_\w+__summedRange__\w+);',c)[1],'@STRIDE@':re.search(r'extern FiClos (G_\w+__stridedRange__\w+);',c)[1],'@INIT@':re.search(r'extern FiClos (G_\w+_range);',c)[1],'@Q@':str(int(q!=0)),'@LEVEL@':str(q)}
  for key,value in exports.items():template=template.replace(key,value)
  (folder/'driver.c').write_text(template)
  p=run('compile',cc_command()+['-std=c99','-pedantic-errors','-O3','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'],folder);check('CountedRange/Q'+str(q)+'/C99',p.returncode==0)
  if p.returncode:continue
  p=run('link',cxx_command()+['driver.o',root/'lib/libaldor.a',root/'lib/libfoam.a','-lm','-o','driver'],folder);check('CountedRange/Q'+str(q)+'/link',p.returncode==0)
  if p.returncode:continue
  p=run('native',[folder/'driver'],folder);check('CountedRange/Q'+str(q)+'/values-and-allocation',p.returncode==0 and 'RANGE PASS' in p.stdout)
 report=dict(results=results,commands=commands,artifact_dir=str(out));(out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
 if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps(report,indent=2)+'\n')
 totals={k:sum(r[v]for r in results.values())for k,v in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped')]};print(totals);print(out)
 for k,r in results.items():
  if r['failed']:print('FAIL',k)
 return int(bool(totals['FAIL']))
if __name__=='__main__':raise SystemExit(main())
