#!/usr/bin/env python3
# native-collector-context.py: Real C tracer registration/clearing across
# native and interpreted FOAM.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Real C tracer registration/clearing across native and interpreted FOAM."""
import argparse,hashlib,json,os,pathlib,re,shutil,subprocess,tempfile
from native_test_toolchain import cc_command,cxx_command

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=pathlib.Path);ap.add_argument('source_root',type=pathlib.Path);a=ap.parse_args()
 root,src=a.build_root.resolve(),a.source_root.resolve();tests=src/'modernization/tests'
 scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
 out=pathlib.Path(tempfile.mkdtemp(prefix='native-collector-context-',dir=scratch))
 env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
 match=re.search(r'^boxing=([12])$',(root/'.aldor-build-profile').read_text(),re.M)
 if not match:raise ValueError('native Box profile is required')
 box='-DFOAM_BOX_REP='+match[1];results={};commands=[]
 paths=[root/'bin/aldor',root/'lib/libascomp.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a',root/'lib/libaxllib.a',root/'.aldor-build-profile',src/'aldor/src/store.cpp',src/'aldor/src/sto_btree.c0',tests/'native-collector-context.fm',tests/'native-collector-context.cpp',tests/'native-collector-context.py']
 inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
 def run(label,argv,work):
  argv=list(map(str,argv));p=subprocess.run(argv,cwd=work,env=env,capture_output=True,timeout=180)
  (work/(label+'.out')).write_bytes(p.stdout);(work/(label+'.err')).write_bytes(p.stderr);commands.append(dict(label=label,argv=argv,cwd=str(work),exit=p.returncode));return p
 def check(label,p,output=b''):
  okay=p.returncode==0 and p.stdout==output and not p.stderr;results[label]=dict(passed=int(okay),failed=int(not okay),skipped=0,incomplete=0);return okay
 # Test-only compilation enables existing creator-supplied tracer code. The
 # four native build defaults and installed collector are never changed.
 p=run('collector-build',[*cxx_command(),'-std=c++20','-g','-DSTO_USER_CAN_TRACE=1',box,'-I'+str(root/'include'),'-I'+str(src/'aldor/src'),'-c',src/'aldor/src/store.cpp','-o',out/'trace-store.o'],out)
 if not check('real-context-collector-build',p):return finish(results,commands,out,inputs)
 for profile,flags in [('modern',['-Qscalar-emit','-Qcfold-new','-Qpeep-new']),('historical',['-Qno-scalar-emit','-Qno-cfold-new','-Qno-peep-new'])]:
  for q in (0,3):
   label=profile+'/Q'+str(q);work=out/profile/('Q'+str(q));work.mkdir(parents=True);shutil.copyfile(tests/'native-collector-context.fm',work/'smoke.fm')
   p=run('generate',[root/'bin/aldor','-Q'+str(q),*flags,'-Qno-musttail','-Wcheck','-Fao','-Fc','smoke.fm'],work)
   if not check(label+'/audited-generation',p):continue
   code=(work/'smoke.c').read_text();match=re.search(r'extern FiClos (G_\w+_probe);',code)
   if not match:raise ValueError('missing actual exported probe')
   p=run('C99',[*cc_command(),'-std=c99','-pedantic-errors','-g',box,'-I'+str(root/'include'),'-c','smoke.c','-o','smoke.o'],work)
   if not check(label+'/C99',p):continue
   p=run('host-link',[*cxx_command(),'-std=c++20','-g',box,'-DNATIVE_PROBE='+match[1],'-I'+str(root/'include'),'-I'+str(src/'aldor/src'),tests/'native-collector-context.cpp',out/'trace-store.o','smoke.o',root/'lib/libascomp.a',root/'lib/libaxllib.a',root/'lib/libfoamlib.a',root/'lib/libfoam.a','-lm','-lz','-o','host'],work)
   if not check(label+'/host-link',p):continue
   for mode in ('direct','compiled','interpreter'):
    check(label+'/'+mode+'/actual-callback-mark-recode-clear',run(mode,[work/'host',mode],work),b'GC context PASS\n')
 return finish(results,commands,out,inputs)

def finish(results,commands,out,inputs):
 results['producer-inputs-stable']=dict(passed=int(all(pathlib.Path(p).is_file() and hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()==sha for p,sha in inputs.items())),failed=0,skipped=0,incomplete=0)
 results['producer-inputs-stable']['failed']=1-results['producer-inputs-stable']['passed']
 counts={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped','incomplete')};data=dict(results=results,counts=counts,commands=commands,artifact_dir=str(out),input_sha256=inputs,scope='Actual production collector with test-only existing tracer feature enabled; default installed collector unchanged. Real C function pointer, actual GC and mark/recode/registration/clearing; no hosted callback contract invented.')
 encoded=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(encoded)
 if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):pathlib.Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
 print('Native collector context: '+str(counts)+'; artifacts: '+str(out));return int(bool(counts['failed'] or counts['incomplete']))
if __name__=='__main__':raise SystemExit(main())
