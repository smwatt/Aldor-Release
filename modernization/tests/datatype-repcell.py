#!/usr/bin/env python3
# datatype-repcell.py: Bounded DataType scalar cells across C99,
# interpreter and real hosted runtimes.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Bounded DataType scalar cells across C99, interpreter and real hosted runtimes."""
# Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from native_test_toolchain import sbcl_path, cc_command,cxx_command,source_calling_flag
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from process_runner import run_bounded


def main():
    root,src=(Path(a).resolve() for a in sys.argv[1:3])
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='datatype-repcell-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',GUILE_AUTO_COMPILE='0')
    results={};commands=[];start=time.monotonic()
    def check(name,okay,skip=False):
        results[name]=dict(passed=int(okay),failed=int(not okay and not skip),skipped=int(skip),incomplete=0)
        if not okay and not skip:print('FAIL: '+name,flush=True)
        return okay
    def run(work,name,argv):
        argv=list(map(str,argv));tick=time.monotonic()
        try:
            p=run_bounded(argv,cwd=work,env=env,timeout=90)
            rc,so,se=p.returncode,p.stdout,p.stderr
        except (OSError,subprocess.TimeoutExpired) as error:
            rc,so,se=125,b'',str(error).encode()
        (work/(name+'.out')).write_bytes(so);(work/(name+'.err')).write_bytes(se)
        commands.append(dict(argv=argv,cwd=str(work),exit=rc,seconds=time.monotonic()-tick))
        return rc,so,se
    _,symbols,_=run(out,'runtime-symbols',['nm','-g',root/'lib/libfoam.a'])
    boxes=set(re.findall(rb'(?m)^[0-9a-fA-F]+ T _?fiBoxBits32_(LoBox|NanBoxU48)$',symbols))
    if not check('runtime/Box-profile',len(boxes)==1):return 1
    box='-DFOAM_BOX_REP='+('1' if boxes=={b'LoBox'} else '2')
    rc,so,se=run(out,'representation-C99',cc_command()+['-std=c99','-pedantic-errors',
        '-Wall','-Wextra','-Werror',box,'-I'+str(root/'include'),
        src/'modernization/tests/datatype-representation.c','-o',out/'representation'])
    if check('representation/C99',rc==0 and not so and not se):
        rc,so,se=run(out,'representation-values',[out/'representation'])
        check('representation/values',rc==0 and re.search(rb'REPRESENTATION PASS [1-9][0-9]*\n$',so) is not None and not se)
    for q in (0,3):
        work=out/('Q'+str(q));work.mkdir();shutil.copyfile(src/'modernization/tests/datatype-repcell.fm',work/'smoke.fm')
        transport=work/'transport-only';transport.mkdir()
        shutil.copyfile(src/'modernization/tests/datatype-transport-version.fm',transport/'smoke.fm')
        rc,so,se=run(transport,'generate',[root/'bin/aldor','-Q'+str(q),'-Fao','smoke.fm'])
        if check('Q%d/transport-only/generation'%q,rc==0 and not so and not se):
            data=(transport/'smoke.ao').read_bytes()
            (transport/'smoke.fm').rename(transport/'smoke.fm.retained')
            check('Q%d/transport-only/AO29.3'%q,int.from_bytes(data[12:14],'little')==3)
            rc,so,se=run(transport,'read',[root/'bin/aldor','-Ginterp','smoke.ao'])
            check('Q%d/transport-only/read'%q,rc==0 and not so and not se)
            for minor in (0,1,2):
                rejected=transport/('minor-'+str(minor));rejected.mkdir()
                broken=bytearray(data);broken[12:14]=minor.to_bytes(2,'little')
                (rejected/'smoke.ao').write_bytes(broken)
                rc,so,se=run(rejected,'read',[root/'bin/aldor','-Ginterp','smoke.ao'])
                check('Q%d/transport-only/reject-%d'%(q,minor),rc==1 and b'Fatal Error' in so+se and b'Program fault' not in so+se)
        rc,so,se=run(work,'interpreter',[root/'bin/aldor','-Q'+str(q),'-Ginterp','smoke.fm'])
        check('Q%d/interpreter'%q,rc==0 and not so and not se)
        rc,so,se=run(work,'C-generate',[root/'bin/aldor','-Q'+str(q),source_calling_flag(),'-Fao','-Fc','smoke.fm'])
        if check('Q%d/C-generation'%q,rc==0 and not so and not se):
            original=(work/'smoke.ao').read_bytes()
            check('Q%d/AO29.2'%q,int.from_bytes(original[12:14],'little')==2)
            first_c=(work/'smoke.c').read_bytes()
            rc,so,se=run(work,'C-generate-repeat',[root/'bin/aldor','-Q'+str(q),source_calling_flag(),'-Fao','-Fc','smoke.fm'])
            check('Q%d/deterministic-generation'%q,rc==0 and not so and not se and
                  original==(work/'smoke.ao').read_bytes() and first_c==(work/'smoke.c').read_bytes())
            for minor in (0,1):
                rejected=work/('forged-minor-'+str(minor));rejected.mkdir()
                broken=bytearray(original);broken[12:14]=minor.to_bytes(2,'little')
                (rejected/'smoke.ao').write_bytes(broken)
                for mode,flags in [('decode',['-Ffm=decoded.fm']),('interpreter',['-Ginterp'])]:
                    rc,so,se=run(rejected,mode,[root/'bin/aldor']+flags+['smoke.ao'])
                    check('Q%d/AO/reject-minor-%d/%s'%(q,minor,mode),
                          rc==1 and b'Fatal Error' in so+se and b'Program fault' not in so+se
                          and not (rejected/'decoded.fm').exists())
            reread=work/'AO-read';reread.mkdir();shutil.copyfile(work/'smoke.ao',reread/'smoke.ao')
            rc,so,se=run(reread,'decode',[root/'bin/aldor','-Ffm=decoded.fm','smoke.ao'])
            check('Q%d/AO/read'%q,rc==0 and not so and not se and
                  'RepCell' in (reread/'decoded.fm').read_text())
            rc,so,se=run(reread,'interpreter',[root/'bin/aldor','-Ginterp','smoke.ao'])
            check('Q%d/AO/interpreter'%q,rc==0 and not so and not se)
            code=(work/'smoke.c').read_text()
            closure=re.search(r'extern FiClos (G_\w+_smoke);',code);answer=re.search(r'extern FiSInt (G_\w+_answer);',code);init=re.search(r'\b(INIT__0_\w+)\(void\)',code)
            identity=re.search(r'static FiRepCell (CF\d+_cellIdentity)\(FiEnv \w+, FiRepCell \w+\);',code)
            if check('Q%d/native-interface'%q,bool(closure and answer and init and identity)):
                (work/'driver.c').write_text('#include "smoke.c"\n#include <stdio.h>\nextern unsigned long stoBytesAlloc;\nint main(void) { unsigned long start=stoBytesAlloc, setup, before; FiRepCell value; FiRepCell (*volatile identity)(FiEnv,FiRepCell)='+identity[1]+'; '+init[1]+'(); ((void(*)(FiEnv))'+closure[1]+'->prog->fun)('+closure[1]+'->env); if('+answer[1]+'!=42)return 1; setup=stoBytesAlloc-start; value=fiRepCellFromBits128((FiBits128){UINT64_C(81985529216486895),UINT64_C(18364758544493064720)}); before=stoBytesAlloc; for(int i=0;i<1000;++i)value=identity((FiEnv)0,value); if(value.fiBits128.lo!=UINT64_C(81985529216486895)||value.fiBits128.hi!=UINT64_C(18364758544493064720)||stoBytesAlloc!=before||!setup)return 2; printf("REP-CELL PASS setup=%lu steady=%lu\\n",setup,stoBytesAlloc-before); return 0; }\n')
                rc,so,se=run(work,'C-compile',cc_command()+['-std=c99','-pedantic-errors','-O'+str(0 if q==0 else 2),box,'-I'+str(root/'include'),'-c','driver.c','-o','driver.o'])
                if check('Q%d/C99'%q,rc==0 and not so and not se):
                    rc,so,se=run(work,'link',cxx_command()+['driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','program'])
                    if check('Q%d/link'%q,rc==0 and not so and not se):
                        rc,so,se=run(work,'native',[work/'program']);check('Q%d/native'%q,rc==0 and re.fullmatch(rb'REP-CELL PASS setup=[1-9][0-9]* steady=0\n',so) is not None and not se)
        # Isolate the implicit front-end paths from the explicit FOAM transport
        # checks above: wide apply, indexed set, multiple and empty results.
        implicit = work / 'implicit'
        implicit.mkdir()
        shutil.copyfile(src / 'modernization/tests/datatype-implicit.as',
                        implicit / 'implicit.as')
        rc, so, se = run(implicit, 'build', [root / 'bin/aldor', '-Q' + str(q),
                '-Qno-del-assert', source_calling_flag(), '-laxllib',
                '-Fao', '-Ffm', '-Fc', '-Fx=program', 'implicit.as'])
        if check('Q%d/implicit/build' % q, rc == 0 and not so and not se):
            rc, so, se = run(implicit, 'native', [implicit / 'program'])
            check('Q%d/implicit/native' % q,
                  rc == 0 and so == b'IMPLICIT-TYPED PASS\n' and not se)
            interpreted = implicit / 'interpreter'
            interpreted.mkdir()
            shutil.copyfile(implicit / 'implicit.as', interpreted / 'implicit.as')
            # Match datatype-dependent.py's source/interpreter path. The AO
            # emitted for C can still contain unnormalized expression nodes.
            rc, so, se = run(interpreted, 'run', [root / 'bin/aldor', '-Ginterp',
                    '-laxllib', '-Q' + str(q), '-Qno-inline',
                    '-Qno-del-assert', 'implicit.as'])
            check('Q%d/implicit/interpreter' % q,
                  rc == 0 and so == b'IMPLICIT-TYPED PASS\n' and not se)
        rejected = implicit / 'false-control'
        rejected.mkdir()
        rejected_source = (implicit / 'implicit.as').read_text().replace(
                'if sets ~= 1', 'if sets = 1')
        (rejected / 'implicit.as').write_text(rejected_source)
        rc, so, se = run(rejected, 'build', [root / 'bin/aldor', '-Q' + str(q),
                '-Qno-del-assert', source_calling_flag(), '-laxllib',
                '-Fx=program', 'implicit.as'])
        if check('Q%d/implicit/false-build' % q, rc == 0 and not so and not se):
            rc, so, se = run(rejected, 'native', [rejected / 'program'])
            # The legacy RuntimeError wrapper can exit zero after Halt.
            # Require the exact failure, rather than accepting that status
            # as a successful value check (as in partial-datatype.py).
            check('Q%d/implicit/false-rejected' % q,
                  rc in (0, 1) and not se and
                  so == b'IMPLICIT set count failure\n'
                        b'Unhandled Exception: RuntimeError(??)\n'
                        b'(Aldor error) Halt\n')
        for host,option,suffix,runtime,required in [('SBCL','-Scommon','lsp','foam_l.lsp','LISP'),('Guile','-Sscheme','scm','foam_s.scm','SCHEME')]:
            hostwork=work/host;hostwork.mkdir();shutil.copyfile(work/'smoke.fm',hostwork/'smoke.fm')
            source=hostwork/('smoke.'+suffix)
            rc,so,se=run(hostwork,host+'-generate',[root/'bin/aldor','-Q'+str(q),option,'-Flsp='+str(source),'smoke.fm'])
            if not check('Q%d/%s-generation'%(q,host),rc==0 and not so and not se):continue
            for mode in ('source','compiled'):
                name='Q%d/%s/%s'%(q,host,mode)
                binary=shutil.which('sbcl' if host=='SBCL' else 'guile')
                if not binary:
                    check(name,False,skip=os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+required)!='1');continue
                if host=='SBCL':
                    load='(load '+json.dumps(sbcl_path(source))+')'
                    if mode=='compiled':
                        load='(multiple-value-bind (file warnings failure) (compile-file '+json.dumps(sbcl_path(source))+' :output-file '+json.dumps(sbcl_path(hostwork/'smoke.fasl'))+' :verbose nil :print nil) (assert (and file (not warnings) (not failure))) (load file))'
                    driver=hostwork/('driver-'+mode+'.lsp')
                    driver.write_text('(load '+json.dumps(sbcl_path(root/'lib'/runtime))+')\n'+load+'\n(in-package "FOAM-USER")\n(|CCall| |G-smoke|)\n(assert (= |G-answer| 42))\n(format t "REP-CELL PASS~%")\n')
                    argv=[binary,'--dynamic-space-size','4096','--noinform','--no-userinit','--no-sysinit','--script',sbcl_path(driver)]
                else:
                    load='(load '+json.dumps(str(source))+')'
                    if mode=='compiled':load='(use-modules (system base compile))\n(compile-file '+json.dumps(str(source))+' #:output-file '+json.dumps(str(hostwork/'smoke.go'))+' #:env (current-module))\n(load-compiled '+json.dumps(str(hostwork/'smoke.go'))+')'
                    driver=hostwork/('driver-'+mode+'.scm')
                    driver.write_text('(load '+json.dumps(str(root/'lib'/runtime))+')\n'+load+'\n(|CCall| |G-smoke|)\n(unless (= |G-answer| 42) (error "wrong cell result"))\n(display "REP-CELL PASS\\n")\n')
                    argv=[binary,'--no-auto-compile','-s',driver]
                rc,so,se=run(hostwork,host+'-'+mode,argv);check(name,rc==0 and so==b'REP-CELL PASS\n' and not se)
        rejected=work/'invalid-carrier';rejected.mkdir()
        (rejected/'smoke.fm').write_text((work/'smoke.fm').read_text().replace(
            '(Cast RepCell (Bool 1))','(Cast RepCell (Loc 0))'))
        for backend,flags in [('C',['-Fc']),('interpreter',['-Ginterp']),
                              ('SBCL',['-Scommon','-Flsp']),('Guile',['-Sscheme','-Flsp'])]:
            rc,so,se=run(rejected,backend,[root/'bin/aldor','-Q'+str(q)]+flags+['smoke.fm'])
            check('Q%d/reject-closure/%s'%(q,backend),rc==1 and b'Unsupported RepCell' in so+se
                  and b'Fatal Error' in so+se and b'Program fault' not in so+se)
        for carrier in ('Rec','Arr','RRec','TR','Ptr','Env','Prog','BInt'):
            # A pointer-sized reference is not a numerical scalar cast merely
            # because its bytes fit in the bounded cell. Word round-trips and
            # existing reference APIs retain their independent contracts.
            rejected=work/('invalid-'+carrier);rejected.mkdir()
            (rejected/'smoke.fm').write_text((work/'smoke.fm').read_text().replace(
                '(Cast RepCell (Bool 1))','(Cast RepCell (Cast '+carrier+' (Nil)))'))
            backends=[('C',['-Fc']),('interpreter',['-Ginterp'])]
            if carrier=='Rec':backends += [('SBCL',['-Scommon','-Flsp']),('Guile',['-Sscheme','-Flsp'])]
            for backend,flags in backends:
                rc,so,se=run(rejected,backend,[root/'bin/aldor','-Q'+str(q)]+flags+['smoke.fm'])
                check('Q%d/reject-%s/%s'%(q,carrier,backend),rc==1 and b'Unsupported RepCell' in so+se
                      and b'Fatal Error' in so+se and b'Program fault' not in so+se)
    totals={k:sum(r[f] for r in results.values()) for k,f in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped'),('INCOMPLETE','incomplete')]}
    report=dict(results=results,totals=totals,commands=commands,seconds=time.monotonic()-start,artifact_dir=str(out),compiler_sha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest(),fixture_sha256=hashlib.sha256((src/'modernization/tests/datatype-repcell.fm').read_bytes()).hexdigest(),representation_fixture_sha256=hashlib.sha256((src/'modernization/tests/datatype-representation.c').read_bytes()).hexdigest(),transport_fixture_sha256=hashlib.sha256((src/'modernization/tests/datatype-transport-version.fm').read_bytes()).hexdigest())
    text=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('DataType scalar cells: '+' '.join('%s=%d'%x for x in totals.items()));print('Artifacts: '+str(out))
    return int(totals['FAIL']!=0 or totals['INCOMPLETE']!=0)


if __name__=='__main__':raise SystemExit(main())
