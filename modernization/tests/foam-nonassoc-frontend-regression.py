#!/usr/bin/env python3
# foam-nonassoc-frontend-regression.py: Retained expression parentheses and
# existing declaration/call/type syntax.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Retained expression parentheses and existing declaration/call/type syntax."""
import argparse,hashlib,json,os,re,shlex,shutil,subprocess,tempfile
from pathlib import Path
from native_test_toolchain import cxx_command
from historical_reader import resolve as historical_reader, environment as historical_environment

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);a=ap.parse_args()
 root=a.build_root.resolve();src=a.source_root.resolve();tests=src/'modernization/tests'
 scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
 out=Path(tempfile.mkdtemp(prefix='nonassoc-frontend-',dir=scratch))
 env=dict(os.environ,ALDORROOT=str(root));results={};commands=[];fingerprint=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest()
 def check(k,ok,n=1):results[k]=dict(passed=n if ok else 0,failed=0 if ok else 1,skipped=0)
 def run(k,args,where=out,override=None):
  try:p=subprocess.run(list(map(str,args)),cwd=where,env=override or env,input='',capture_output=True,text=True,timeout=90)
  except (OSError,subprocess.TimeoutExpired) as e:p=subprocess.CompletedProcess(args,125,'',repr(e))
  (where/(k+'.out')).write_text(p.stdout);(where/(k+'.err')).write_text(p.stderr);commands.append(dict(argv=list(map(str,args)),cwd=str(where),exit=p.returncode));return p
 def clean(p):return p.returncode==0 and not any(s in p.stdout+p.stderr for s in ['(Error)','(Fatal Error)','Program fault','Unhandled Exception'])
 # Clang diagnoses redundant equality parentheses separately; GCC does not
 # implement that warning name. Probe it while retaining the common warning
 # and strict C99 checks on both compilers; never suppress a warning.
 warning_flags=['-Werror=parentheses']
 p=run('parentheses-warning-probe',shlex.split(env.get('HOST_CC','cc'))+['-std=c99','-Werror=parentheses-equality','-x','c','-fsyntax-only','-'])
 if p.returncode==0:warning_flags.append('-Werror=parentheses-equality')
 conditions=out/'conditions'
 p=run('conditions-build',cxx_command()+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),tests/'nonassoc-c-conditions.cpp',root/'lib/libascomp.a','-lm','-lz','-o',conditions]);check('conditions-driver-build',clean(p))
 if clean(p):
  p=run('conditions-render',[conditions,out/'conditions.c']);m=re.search(r'CONDITIONS (\d+)',p.stdout);check('conditions-rendering',clean(p) and bool(m),int(m[1]) if m else 1)
  if clean(p):
   p=run('conditions-C99',shlex.split(env.get('HOST_CC','cc'))+['-std=c99','-pedantic-errors',*warning_flags,out/'conditions.c','-o',out/'conditions-c']);check('conditions-strict-C99',clean(p))
   if clean(p):p=run('conditions-execute',[out/'conditions-c']);check('conditions-native',clean(p))
 driver=out/'frontend';p=run('build',cxx_command()+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),tests/'nonassoc-frontend.cpp',root/'lib/libascomp.a','-lm','-lz','-o',driver]);check('driver-build',clean(p))
 if clean(p):
  p=run('direct',[driver]);match=re.search(r'PASS=(\d+) FAIL=0 SKIP=0',p.stdout);check('direct-normalization-copy-semantics',clean(p) and bool(match),int(match[1]) if match else 1)
 historical=None
 if env.get('ALDOR_TEST_LEVEL','full')!='routine':
  old_root,old_record=historical_reader(src,root,'frontend',env.get('ALDOR_NONASSOC_FRONTEND_OLD_COMPILER') or env.get('ALDOR_NONASSOC_OLD_COMPILER'))
  old=old_root/'bin/aldor'
  historical=dict(root=str(old_root),revision=old_record['revision'],archive_sha256=old_record['archive_sha256'],manifest_sha256=hashlib.sha256((old_root/'.aldor-instruction-compiler.json').read_bytes()).hexdigest())
 for q in range(4):
  work=out/('Q'+str(q));work.mkdir()
  shutil.copyfile(tests/'nonassoc-declaration-lists.as',work/'declarations.as')
  p=run('declaration-lists',[root/'bin/aldor',f'-Q{q}','-Fc','declarations.as'],work);check(work.name+'/declaration-list-grammar',clean(p))
  shutil.copyfile(tests/'nonassoc-record-alias.as',work/'record.as')
  p=run('record-alias',[root/'bin/aldor',f'-Q{q}','-Fc','record.as'],work);check(work.name+'/protected-record-alias',clean(p))
  if clean(p):
   code=(work/'record.c').read_text();f=re.search(r'\b(CF\d+_f)\(FiEnv',code);check(work.name+'/record-function',bool(f))
   if f:
    (work/'record-driver.c').write_text('#include "record.c"\nint main(void){fiInitialiseFpu();return '+f[1]+'(fiNil,42)!=42 || '+f[1]+'(fiNil,43)!=43;}\n')
    p=run('record-C99',shlex.split(env.get('HOST_CC','cc'))+['-std=c99','-pedantic-errors','-O2','-Werror=uninitialized',*warning_flags,'-I'+str(root/'include'),'-c','record-driver.c','-o','record-driver.o'],work);ok=clean(p);check(work.name+'/record-definite-initialization',ok)
    if ok:p=run('record-link',cxx_command()+['record-driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','record-driver'],work);ok=clean(p)
    if ok:p=run('record-run',[work/'record-driver'],work);ok=clean(p)
    check(work.name+'/record-native',ok,2)
  for fixture in ('dependent-category','qualified-application','single-map-parameter','conditional-export'):
   shutil.copyfile(tests/('nonassoc-'+fixture+'.as'),work/(fixture+'.as'))
   p=run(fixture,[root/'bin/aldor',f'-Q{q}','-Fao','-Fc',fixture+'.as'],work);check(work.name+'/'+fixture,clean(p))
   if clean(p):
    p=run(fixture+'-C99',shlex.split(env.get('HOST_CC','cc'))+['-std=c99','-pedantic-errors',*warning_flags,'-I'+str(root/'include'),'-fsyntax-only',fixture+'.c'],work);check(work.name+'/'+fixture+'-C99',clean(p))
  p=run('conditional-export-negative',[root/'bin/aldor',f'-Q{q}','-DTestErrorsToo','-Fc','conditional-export.as'],work)
  check(work.name+'/conditional-export-negative',p.returncode!=0 and 'The rejected type is Marker(Empty)' in p.stdout+p.stderr and 'Program fault' not in p.stdout+p.stderr)
  # Retyping can create a local below NonAssoc before an outer cast asks
  # for its type. The declaration still lives in the growing local box.
  shutil.copyfile(tests/'nonassoc-retype-sfloat.as',work/'retype.as')
  p=run('retype-sfloat',[root/'bin/aldor',f'-Q{q}','-Fc','retype.as'],work)
  check(work.name+'/new-sfloat-local-through-grouping',clean(p))
  shutil.copyfile(tests/'nonassoc-category-where.as',work/'category.as')
  p=run('category-where',[root/'bin/aldor',f'-Q{q}','-Fao','-Fc','category.as'],work);check(work.name+'/grouped-category-where-scope',clean(p) and 'might not be constant' not in p.stdout+p.stderr)
  shutil.copyfile(tests/'nonassoc-archive-meanings.as',work/'archive.as')
  p=run('archive-meanings',[root/'bin/aldor',f'-Q{q}','-Fao','-Fc','archive.as'],work);check(work.name+'/grouped-cast-semantic-archive',clean(p))
  shutil.copyfile(tests/'nonassoc-conditional-signature.as',work/'signature.as')
  p=run('conditional-signature',[root/'bin/aldor',f'-Q{q}','-Fc','signature.as'],work);check(work.name+'/conditional-map-signature-scope',clean(p))
  if clean(p):
   p=run('signature-C99',shlex.split(env.get('HOST_CC','cc'))+['-std=c99','-pedantic-errors',*warning_flags,'-I'+str(root/'include'),'-fsyntax-only','signature.c'],work);check(work.name+'/conditional-signature-C99',clean(p))
  shutil.copyfile(tests/'nonassoc-grouped-with.as',work/'with.as')
  p=run('grouped-with',[root/'bin/aldor',f'-Q{q}','-Fc','with.as'],work);check(work.name+'/grouped-with-type-hash',clean(p))
  shutil.copyfile(tests/'nonassoc-return-imports.as',work/'return-imports.as')
  p=run('return-imports',[root/'bin/aldor','-laldor',f'-Q{q}','-Fc','return-imports.as'],work);check(work.name+'/grouped-return-type-imports',clean(p))
  if clean(p):
   p=run('return-imports-C99',shlex.split(env.get('HOST_CC','cc'))+['-std=c99','-pedantic-errors',*warning_flags,'-I'+str(root/'include'),'-fsyntax-only','return-imports.c'],work);check(work.name+'/grouped-return-imports-C99',clean(p))
  shutil.copyfile(tests/'nonassoc-overloaded-test.as',work/'overload.as')
  p=run('overloaded-test',[root/'bin/aldor',f'-Q{q}','-Fc','overload.as'],work);check(work.name+'/grouped-overloaded-guard',clean(p))
  shutil.copyfile(tests/'nonassoc-map-types.as',work/'map.as')
  p=run('map-types',[root/'bin/aldor',f'-Q{q}','-Fc','map.as'],work);check(work.name+'/grouped-map-result-types',clean(p))
  if clean(p):
   p=run('map-C99',shlex.split(env.get('HOST_CC','cc'))+['-std=c99','-pedantic-errors',*warning_flags,'-I'+str(root/'include'),'-fsyntax-only','map.c'],work);check(work.name+'/grouped-map-C99',clean(p))
  shutil.copyfile(tests/'nonassoc-array-cast.as',work/'array.as')
  p=run('array-cast',[root/'bin/aldor',f'-Q{q}','-Fc','array.as'],work);check(work.name+'/grouped-array-generation',clean(p))
  if clean(p):
   p=run('array-C99',shlex.split(env.get('HOST_CC','cc'))+['-std=c99','-pedantic-errors',*warning_flags,'-I'+str(root/'include'),'-fsyntax-only','array.c'],work);check(work.name+'/grouped-array-C99',clean(p))
  shutil.copyfile(tests/'nonassoc-frontend.as',work/'smoke.as')
  p=run('source',[root/'bin/aldor',f'-Q{q}','-Fap=typed.ap','-Fao','-Fc','smoke.as'],work);check(work.name+'/syntax-typing',clean(p))
  if not clean(p):continue
  ast=(work/'typed.ap').read_text();check(work.name+'/typed-expression-parentheses',bool(re.search(r'\(Label\s+id\s+\(Paren\s+x\)\)',ast)))
  if q==0:
   # Compare identical original expressions at the parser boundary. The
   # library/include declarations belong to typing, tested above and below;
   # they must not make this parse-only control borrow a current AO library.
   original=(tests/'nonassoc-frontend.as').read_text()
   parser_source='\n'.join(line for line in original.splitlines()
       if not line.startswith(('#assert','#include')))+'\n'
   (work/'parse-only.as').write_text(parser_source)
   p=run('current-parse',[root/'bin/aldor','-Q0','-Fap=current-parse.ap','parse-only.as'],work)
   check('baseline/current-parser-control',clean(p) and not p.stdout+p.stderr and '(Paren ' in (work/'current-parse.ap').read_text())
   if historical:
    p=run('baseline',[old,'-Q0','-Fap=baseline.ap','parse-only.as'],work,override=historical_environment(old_root,env))
    check('baseline-existing-language',clean(p) and not p.stdout+p.stderr)
    check('baseline-parentheses-were-erased',clean(p) and not p.stdout+p.stderr and '(Paren ' not in (work/'baseline.ap').read_text())
  p=run('interpreter',[root/'bin/aldor',f'-Q{q}','-laxllib','-Ginterp','smoke.ao'],work);check(work.name+'/interpreter',clean(p),21)
  code=(work/'smoke.c').read_text();clos=re.search(r'extern FiClos (G_\w+_smoke);',code);init=re.search(r'\b(INIT__0_\w+)\(void\)',code);check(work.name+'/native-symbols',bool(clos and init))
  if clos and init:
   (work/'driver.c').write_text('#include "smoke.c"\nint main(void){FiBool ok=0;FiWord exn=0;fiInitialiseFpu();'+init[1]+'();fiVoidBlock(ok,exn,((void(*)(FiEnv))'+clos[1]+'->prog->fun)('+clos[1]+'->env));if(!ok){fiUnhandledException(exn);return 1;}return 0;}\n')
   p=run('C-compile',shlex.split(env.get('HOST_CC','cc'))+['-std=c99','-pedantic-errors',*warning_flags,'-O2','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'],work);ok=clean(p)
   if ok:p=run('C-link',cxx_command()+['driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','driver'],work);ok=clean(p)
   if ok:p=run('C-run',[work/'driver'],work);ok=clean(p)
   check(work.name+'/C99',ok,21)
 check('compiler-stable',hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest()==fingerprint)
 report=dict(results=results,commands=commands,historical_reader=historical, deferred=[] if historical else ['full/stress: source-pinned predecessor parser comparison'],compiler_sha256=fingerprint,artifact_dir=str(out));encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
 if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
 counts={k:sum(r[v] for r in results.values()) for k,v in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped')]};print('NonAssoc frontend: '+' '.join(f'{k}={v}' for k,v in counts.items()));print('Artifacts: '+str(out));return int(counts['FAIL']>0)
if __name__=='__main__':raise SystemExit(main())
