#!/usr/bin/env python3
# datatype-cache.py: Natural constructor cache keys retain every raw
# representation word.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Natural constructor cache keys retain every raw representation word."""
# Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
root,src=(Path(x).resolve() for x in sys.argv[1:3])
sys.path.insert(0,str(src/'modernization/tests'))
from native_test_toolchain import box_representation, cc_command, cxx_command
sys.path.insert(0,str(src/'modernization'))
from process_runner import run_bounded
scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
out=Path(tempfile.mkdtemp(prefix='datatype-cache-',dir=scratch))
env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',PATH=str(root/'bin')+os.pathsep+os.environ['PATH'])
results={};commands=[];start=time.monotonic()
def check(name,ok,count=1):
    results[name]=dict(passed=count if ok else 0,failed=0 if ok else 1,skipped=0,incomplete=0)
    if not ok:print('FAIL: '+name,flush=True)
    return ok
def run(work,label,argv):
    argv=list(map(str,argv));t=time.monotonic()
    try:p=run_bounded(argv,cwd=work,env=env,timeout=90)
    except (OSError,subprocess.SubprocessError)as e:p=subprocess.CompletedProcess(argv,125,b'',str(e).encode())
    (work/(label+'.out')).write_bytes(p.stdout);(work/(label+'.err')).write_bytes(p.stderr)
    commands.append(dict(argv=argv,cwd=str(work),exit=p.returncode,seconds=time.monotonic()-t));return p
def execute(name,p):
    match=re.fullmatch(rb'CACHE-VALUES PASS checks=([1-9][0-9]*)\n',p.stdout)
    if check(name,p.returncode==0 and match is not None and not p.stderr):check(name+'/checks',True,int(match[1]))
symbols=run(out,'symbols',['nm','-g',root/'lib/libfoam.a']).stdout
box='2' if box_representation(symbols.decode()) == 'NanBox' else '1'
for q in (0,3):
    work=out/('Q'+str(q));work.mkdir();ready=True
    for stem,fixture in [('wide',src/'modernization/tests/datatype-int128.as'),('kstore',src/'modernization/tests/datatype-cache/provider.as'),('kclient',src/'modernization/tests/datatype-cache/client.as')]:
        shutil.copyfile(fixture,work/(stem+'.as'))
        p=run(work,stem+'-generate',[root/'bin/aldor','-Q'+str(q),'-Qno-del-assert','-Wcheck','-Fao','-Ffm','-Fc',stem+'.as'])
        if not check('Q%d/%s/generate'%(q,stem),p.returncode==0 and not p.stdout and not p.stderr):ready=False;break
        if stem!='kclient':(work/(stem+'.as')).rename(work/(stem+'.as.retained'))
    if not ready:continue
    init=re.findall(r'^extern FiClos (G_\w+_kclient);',(work/'kclient.c').read_text(),re.M)
    if len(init)!=1:raise ValueError('ambiguous client initializer')
    (work/'driver.c').write_text('#include "foam_c.h"\nextern int INIT__0_wide(void),INIT__0_kstore(void),INIT__0_kclient(void);\nextern FiClos '+init[0]+';\nint main(void){fiInitialiseFpu();INIT__0_wide();INIT__0_kstore();INIT__0_kclient();((FiWord(*)(FiEnv))'+init[0]+'->prog->fun)('+init[0]+'->env);return 0;}\n')
    compiled=True
    for stem in ('wide','kstore','kclient','driver'):
        p=run(work,stem+'-C99',cc_command()+['-std=c99','-pedantic-errors','-O'+str(0 if q==0 else 2),'-DFOAM_BOX_REP='+box,'-I'+str(root/'include'),'-c',stem+'.c','-o',stem+'.o'])
        if not check('Q%d/%s/C99'%(q,stem),p.returncode==0 and not p.stdout and not p.stderr):compiled=False;break
    if compiled:
        p=run(work,'link',cxx_command()+['wide.o','kstore.o','kclient.o','driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','program'])
        if check('Q%d/link'%q,p.returncode==0 and not p.stdout and not p.stderr):execute('Q%d/native'%q,run(work,'native',[work/'program']))
    interpreted=work/'interpreted';interpreted.mkdir()
    for name in ('wide.ao','kstore.ao','kclient.as'):
        shutil.copyfile(work/name,interpreted/name)
    execute('Q%d/interpreter'%q,run(interpreted,'interpreter',[root/'bin/aldor','-Q'+str(q),'-Qno-del-assert','-Ginterp','kclient.as']))
totals={k:sum(r[f]for r in results.values())for k,f in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped'),('INCOMPLETE','incomplete')]}
encoded=json.dumps(dict(results=results,totals=totals,commands=commands,seconds=time.monotonic()-start,artifact_dir=str(out),compiler_sha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest()),indent=2)+'\n';(out/'results.json').write_text(encoded)
if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
print('DataType cache: '+' '.join('%s=%d'%i for i in totals.items()));print('Artifacts: '+str(out))
raise SystemExit(int(totals['FAIL']!=0 or totals['INCOMPLETE']!=0))
