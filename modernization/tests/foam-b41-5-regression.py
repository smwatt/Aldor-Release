#!/usr/bin/env python3
# foam-b41-5-regression.py: B41.5 production scalar emission and typed
# array scalar replacement.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.5 production scalar emission and typed array scalar replacement."""
import argparse,importlib.util,json,os,re,shlex,subprocess,sys,tempfile
from pathlib import Path
from native_test_toolchain import source_calling_flag

def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);ap.add_argument('--quick',action='store_true');a=ap.parse_args()
    root=a.build_root.resolve();src=a.source_root.resolve();tests=src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='B41.5-',dir=scratch))
    results={};commands=[]
    env=dict(os.environ,ALDORROOT=str(root),PYTHONDONTWRITEBYTECODE='1',PATH=str(root/'bin')+os.pathsep+os.environ['PATH'])
    def check(name,ok,count=1,reason=''):
        results[name]=dict(passed=count if ok else 0,failed=int(not ok),skipped=0,reason=reason)
        if not ok:print('FAIL '+name,flush=True)
    def run(name,argv,work=out):
        argv=list(map(str,argv))
        try:
            p=subprocess.run(argv,cwd=work,env=env,capture_output=True,text=True,timeout=300);rc,so,se=p.returncode,p.stdout,p.stderr
        except(OSError,subprocess.TimeoutExpired)as e:rc,so,se=125,'',repr(e)
        (work/(name+'.out')).write_text(so);(work/(name+'.err')).write_text(se);commands.append(dict(argv=argv,cwd=str(work),exit=rc));return rc,so,se
    cxx=shlex.split(os.getenv('HOST_CXX','/usr/bin/clang++'));driver=out/'driver'
    rc,_,_=run('build',cxx+['-std=c++20','-O2','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),tests/'foam-b41-5.cpp',root/'lib/libascomp.a','-lm','-lz','-o',driver]);check('driver/build',rc==0)
    if rc:return 1
    rc,so,se=run('unit',[driver,'unit']);m=re.search(r'UNIT (\d+) PASS (\d+) FAIL',so);check('semantic-construction-and-target-models',rc==0 and bool(m) and m[2]=='0',int(m[1])if m else 1)
    f=load('b415cases',tests/'foam-b41-5-cases.py');cases=[]
    for w in (1,2,4,8,16,32,64,128):
        size=min(4,(1<<w)-1)
        for i in range(size):cases.append((f'Bits{w}-{i}',f.array_fixture(f.bits(w,size),f.bits(w,i)),0))
    for label,extent,index,want in [('legacy','(SInt 4)','(SInt 0)',0),
       ('cast-modern','(Cast SInt '+f.bits(64,4)+')','(Cast SInt '+f.bits(16,0)+')',0),
       ('truncate-positive','(Cast Bits2 (SInt 5))','(SInt 0)',0),
       ('truncate-zero','(Cast Bits2 (SInt 4))','(SInt 0)',1),
       ('negative-extent','(SInt -1)','(SInt 0)',1),
       ('overflow-extent',f.bits(128,1<<100),'(SInt 0)',1),
       ('index-count-overflow',f.bits(64,2147483647),'(SInt 0)',1),
       ('expanded-locals-overflow',f.bits(64,2147483645),'(SInt 0)',1),
       ('negative-index','(SInt 4)','(SInt -1)',1),
       ('index-past-end','(SInt 4)','(SInt 4)',1),
       ('large-index','(SInt 4)',f.bits(128,1<<100),1),
       ('nonconstant-extent','(Glo 1)','(SInt 0)',1),
       ('nonconstant-index','(SInt 4)','(Glo 1)',1),
       ('truncated-zero','(Cast Bits2 (SInt 4))','(SInt 0)',1)]:cases.append((label,f.array_fixture(extent,index),want))
    for name,text,want in cases:
        work=out/name;work.mkdir();(work/'input.fm').write_text(text)
        rc,so,se=run('emerg',[driver,'emerg','input.fm','output.fm','3','legacy','old','old'],work);check(name+'/audit',rc==0 and 'AUDIT 1'in so)
        after=(work/'output.fm').read_text()if(work/'output.fm').exists()else''
        check(name+'/allocation-structure',rc==0 and len(re.findall(r'\(ANew\b',after))==want)
    # The same input reaches the actual normal pipeline under all four choices.
    for scalar,folder,peep in [('legacy','old','old'),('legacy','new','new'),('modern','old','old'),('modern','new','new')]:
        work=out/('-'.join((scalar,folder,peep)));work.mkdir();(work/'input.fm').write_text(f.array_fixture('(SInt 4)'))
        rc,so,se=run('pipeline',[driver,'pipeline','input.fm','output.fm','3',scalar,folder,peep],work);check(work.name+'/audit',rc==0 and 'AUDIT 1'in so);check(work.name+'/selection',('ENTER scalar-emit'in so)==(scalar=='modern'))
    # Real Aldor generation exercises private generator state, loops, arrays,
    # records, imports, domain operations and compiled/interpreted crossings.
    for program in ('source','domain'):
        for q in (0,3):
            for scalar,folder,peep in [('legacy','old','old'),('legacy','new','new'),('modern','old','old'),('modern','new','new')]:
                work=out/(f'{program}-Q{q}-'+scalar+'-'+folder+'-'+peep);work.mkdir()
                (work/'smoke.as').write_text((tests/('foam-b41-5-'+program+'.as')).read_text())
                flags=[f'-Q{q}',source_calling_flag(),'-Qscalar-emit'if scalar=='modern'else'-Qno-scalar-emit',
                       '-Qcfold-new'if folder=='new'else'-Qno-cfold-new','-Qpeep-new'if peep=='new'else'-Qno-peep-new']
                rc,so,se=run('source',[root/'bin/aldor',*flags,'-Fao','-Ffm=generated.fm','-Fx=native','-laxllib','smoke.as'],work)
                check(work.name+'/compile',rc==0)
                if rc:continue
                text=(work/'generated.fm').read_text()
                # Compiler-private generator indices use Bits32 in modern
                # mode. B41.6 libraries can inline their own fixed-Nat64 count
                # locals even with historical emission; these are not a change
                # to compiler-generated index representation.
                check(work.name+'/private-index-declaration',
                      ('(Decl Bits32' in text) == (scalar=='modern'))
                for mode,argv in [('native',[work/'native']),('interpreter',[root/'bin/aldor',*flags,'-Ginterp','-laxllib','smoke.ao'])]:
                    rc,so,se=run(mode,argv,work);check(work.name+'/'+mode,rc==0 and ('B41.5 '+program.upper()+' PASS')in so and 'Dunno'not in so)
                    baseline=out/(f'{program}-Q{q}-legacy-old-old')/(mode+'.out')
                    check(work.name+'/'+mode+'-equivalence',baseline.exists() and baseline.read_text()==so)
    # Exercise the interpreter's actual narrow/wide index carriers before the
    # emitter can normalize constant structural operands to Bits32.
    m=load('b415raw',tests/'foam-b41-0-regression.py')
    text,assertions=f.backend_fixture(m)
    for q in(0,3):
        work=out/('raw-index-interpreter-Q'+str(q));work.mkdir();(work/'smoke.fm').write_text(text)
        flags=[f'-Q{q}','-Qno-scalar-emit','-Qcfold-new','-Qpeep-new']
        rc,so,se=run('compile',[root/'bin/aldor',*flags,'-Fao','smoke.fm'],work)
        check(work.name+'/compile',rc==0)
        if rc==0:
            rc,so,se=run('execute',[root/'bin/aldor',*flags,'-Ginterp','smoke.ao'],work)
            check(work.name+'/execution',rc==0 and not any(x in so+se for x in('Dunno','Program fault','Fatal Error')),assertions)
    # Valid raw Protect input must retain the loader's historical optimizer
    # boundary. Merely requesting scalar lowering must not propagate constants
    # into Protect's writable result destinations.
    profile=out/'modern-profile';(profile/'bin').mkdir(parents=True)
    for name in('include','lib','share','toolbin'):
        (profile/name).symlink_to(root/name,target_is_directory=True)
    for name in('aldor_t','unicl'):
        if(root/'bin'/name).exists():(profile/'bin'/name).symlink_to(root/'bin'/name)
    for name in('testout','tmp'):(profile/name).mkdir()
    wrapper=profile/'bin/aldor'
    wrapper.write_text('#!/bin/sh\nexec '+shlex.quote(str(root/'bin/aldor'))+' -Qscalar-emit -Qcfold-new -Qpeep-new "$@"\n')
    wrapper.chmod(0o700)
    rc,so,se=run('protect',[sys.executable,tests/'foam-protect-scopes.py',profile,src])
    totals=re.search(r'FOAM Protect scopes: (\d+) PASS / (\d+) FAIL / (\d+) SKIP',so)
    check('raw-Protect/runner',rc==0 and bool(totals))
    if totals:
        results['raw-Protect/executed-checks']=dict(passed=int(totals[1]),failed=int(totals[2]),skipped=int(totals[3]),
            reason='Legacy compiled null-.fun and raw null-.fcall crossings retain their existing unsupported diagnoses; adapted and N3V2 paths must execute.')
    # Reload already-modern textual FOAM too: detecting a new builtin must not
    # bypass the raw-Protect boundary and rewrite writable tuple destinations.
    protect=load('b415protect',tests/'foam-protect-scopes.py')
    work=out/'raw-Protect-modern-roundtrip';work.mkdir();lowered=work/'lowered';lowered.mkdir()
    (work/'smoke.fm').write_text(protect.fixture('mixed-results'))
    flags=['-Q3',source_calling_flag(),'-Qscalar-emit','-Qcfold-new','-Qpeep-new']
    rc,so,se=run('lower',[root/'bin/aldor',*flags,'-Ffm='+str(lowered/'smoke.fm'),'smoke.fm'],work)
    check('raw-Protect/modern-text',rc==0 and (lowered/'smoke.fm').exists())
    if rc==0:
        rc,so,se=run('interpret',[root/'bin/aldor',*flags,'-Ginterp','smoke.fm'],lowered)
        check('raw-Protect/modern-reload-interpreter',rc==0 and not so and not se)
        rc,so,se=run('generate',[root/'bin/aldor',*flags,'-Fc=smoke.c','smoke.fm'],lowered)
        check('raw-Protect/modern-reload-C99',rc==0 and (lowered/'smoke.c').exists())
    # B41.5a repairs special-constructor packing. Require the actual type names,
    # not just a marker printed after a potentially malformed construction.
    witnesses=[]
    for scalar in ('legacy','modern'):
        work=out/('runtime-tuple-witness-'+scalar);work.mkdir()
        (work/'smoke.as').write_text((tests/'foam-b41-5-counts.as').read_text())
        flags=['-Q0',source_calling_flag(),'-Qscalar-emit'if scalar=='modern'else'-Qno-scalar-emit','-Qcfold-new','-Qpeep-new']
        rc,so,se=run('compile',[root/'bin/aldor',*flags,'-Fx=native','-laxllib','smoke.as'],work)
        execution,output,error=run('execute',[work/'native'],work)if rc==0 else(None,'','')
        correct=rc==0 and execution==0 and output.splitlines()==[
            'Record(())','Record((SingleInteger))','Record((SingleInteger, String))','B41.5 COUNTS PASS']
        witnesses.append(dict(scalar=scalar,compile_exit=rc,execution_exit=execution,correct=correct,artifact_dir=str(work)))
    complete=all(w['correct']for w in witnesses)
    results['runtime-tuple-source-integration']=dict(passed=len(witnesses)if complete else 0,failed=0,skipped=0,incomplete=int(not complete),
        reason=''if complete else'B41.5a regression: dynamic Record(T) type names did not match their Tuple Type argument.')
    if not a.quick:
        nested=out/'backends.json';env['ALDOR_PRIMITIVE_RESULT_FILE']=str(nested)
        rc,so,se=run('backends',[sys.executable,tests/'foam-b41-0-regression.py',root,src,'--case','scalar-transition','--cfold-new','--peep-new','--scalar-emit']);check('executed-backend-runner',rc==0)
        if nested.exists():results.update({'backends/'+k:v for k,v in json.loads(nested.read_text())['results'].items()})
        env.pop('ALDOR_PRIMITIVE_RESULT_FILE',None)
    report=dict(step='B41.5',results=results,commands=commands,known_integration_witnesses=witnesses,artifact_dir=str(out));encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.getenv('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={k:sum(v.get(k,0)for v in results.values())for k in('passed','failed','skipped','incomplete')};print(json.dumps(totals));print('Artifacts: '+str(out));return int(bool(totals['failed']or totals['incomplete']))
if __name__=='__main__':raise SystemExit(main())
