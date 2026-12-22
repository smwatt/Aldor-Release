#!/usr/bin/env python3
# datatype-values.py: Domain-table values use typed transport; library
# globals retain native ABI.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Domain-table values use typed transport; library globals retain native ABI."""
# Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
import hashlib, importlib.util, json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
root,src=(Path(x).resolve() for x in sys.argv[1:3])
fixtures=src/"modernization/tests/datatype-values"
sys.path.insert(0,str(src/'modernization/tests'))
from native_test_toolchain import box_representation, cc_command, cxx_command
sys.path.insert(0,str(src/'modernization'))
from process_runner import run_bounded
old_reader=None
if sys.argv[3:]:
    if len(sys.argv)!=5 or sys.argv[3]!='--old-reader':raise ValueError('expected --old-reader PATH')
    old_reader=Path(sys.argv[4]).resolve()
spec=importlib.util.spec_from_file_location('datatype_ao',src/'modernization/tests/datatype-concrete.py')
ao=importlib.util.module_from_spec(spec);spec.loader.exec_module(ao)
scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
out=Path(tempfile.mkdtemp(prefix='domain-values-',dir=scratch))
env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',PATH=str(root/'bin')+os.pathsep+os.environ['PATH'])
results={};commands=[];start=time.monotonic()
def check(name,ok,count=1):
    results[name]=dict(passed=count if ok else 0,failed=0 if ok else 1,skipped=0,incomplete=0)
    if not ok: print('FAIL: '+name,flush=True)
    return ok
def run(work,label,argv):
    argv=list(map(str,argv));t=time.monotonic()
    try: p=run_bounded(argv,cwd=work,env=env,timeout=90)
    except (OSError,subprocess.SubprocessError) as e: p=subprocess.CompletedProcess(argv,125,b'',str(e).encode())
    (work/(label+'.out')).write_bytes(p.stdout);(work/(label+'.err')).write_bytes(p.stderr)
    commands.append(dict(argv=argv,cwd=str(work),exit=p.returncode,seconds=time.monotonic()-t))
    return p
symbols=run(out,'runtime-symbols',['nm','-g',root/'lib/libfoam.a']).stdout
box='2' if box_representation(symbols.decode()) == 'NanBox' else '1'
for q in (0,3):
    work=out/('Q'+str(q));work.mkdir()
    shutil.copyfile(src/'modernization/tests/datatype-int128.as',work/'wide.as')
    shutil.copyfile(fixtures/'scalars.as',work/'vscalar.as')
    shutil.copyfile(fixtures/'category.as',work/'vcategory.as')
    shutil.copyfile(fixtures/'provider.as',work/'vprovider.as')
    shutil.copyfile(fixtures/'client.as',work/'vclient.as')
    (work/'vclient.as').write_text((work/'vclient.as').read_text().replace('"provider.ao"','"vprovider.ao"'))
    ready=True
    for stem in ('wide','vcategory','vscalar','vprovider'):
        p=run(work,stem+'-compile',[root/'bin/aldor','-Q'+str(q),'-Qno-del-assert','-Qno-inline','-Wcheck','-Fao','-Ffm','-Fc',stem+'.as'])
        if not check('Q%d/%s/producer'%(q,stem),p.returncode==0 and not p.stdout and not p.stderr):ready=False;break
        (work/(stem+'.as')).rename(work/(stem+'.as.retained'))
    if not ready:continue
    for stem in ('vcategory','vscalar','vprovider'):
        check('Q%d/%s/AO29.8'%(q,stem),int.from_bytes((work/(stem+'.ao')).read_bytes()[12:14],'little')==8)
    provider=(work/'vprovider.ao').read_bytes();sections=ao.ao_sections(provider)
    symec=int.from_bytes(sections[5][:2],'little');types=sections[9]
    flags=types[-symec:]
    check('Q%d/AO/typed-contracts'%q,symec>0 and set(flags)<={0,1} and 1 in flags)
    downgraded=bytearray(provider);downgraded[12:14]=(7).to_bytes(2,'little')
    cases=[('missing-contract',ao.replace_ao_section(provider,9,types[:-symec]+bytes(symec)),'lacks typed transport contract'),
           ('invalid-contract',ao.replace_ao_section(provider,9,types[:-1]+bytes([2])),'invalid or incompatible .ao'),
           ('short-trailer',ao.replace_ao_section(provider,9,types[:-1]),'invalid or incompatible .ao'),
           ('forged-minor7',downgraded,'invalid or incompatible .ao')]
    negative='#include "axllib"\n#library WP "wide.ao"\n#library VP "vprovider.ao"\nimport from WP,VP;\nread():Int128$WP == high$Bank;\n'
    for name,data,diagnostic in cases:
        rejected=work/name;rejected.mkdir()
        for f in ('wide.ao','vcategory.ao'):shutil.copyfile(work/f,rejected/f)
        (rejected/'vprovider.ao').write_bytes(data);(rejected/'negative.as').write_text(negative)
        p=run(rejected,'reject',[root/'bin/aldor','-Q'+str(q),'-Qno-del-assert','-Fao','-Fc','negative.as'])
        text=(p.stdout+p.stderr).decode(errors='replace')
        check('Q%d/AO/reject/%s'%(q,name),p.returncode==1 and diagnostic in text and 'Program fault' not in text)
    ordinary=work/'ordinary';ordinary.mkdir();shutil.copyfile(fixtures/'ordinary.as',ordinary/'ordinary.as')
    p=run(ordinary,'generate',[root/'bin/aldor','-Q'+str(q),'-Qno-del-assert','-Qno-inline','-Fao','-Fc','ordinary.as'])
    if check('Q%d/ordinary/generate'%q,p.returncode==0 and not p.stdout and not p.stderr):
        check('Q%d/ordinary/AO29.0'%q,int.from_bytes((ordinary/'ordinary.ao').read_bytes()[12:14],'little')==0)
    if old_reader:
        legacy=work/'old-reader';legacy.mkdir()
        for f in ('wide.ao','vcategory.ao','vprovider.ao'):shutil.copyfile(work/f,legacy/f)
        (legacy/'negative.as').write_text(negative)
        p=run(legacy,'new-producer',[old_reader,'-Q'+str(q),'-Qno-del-assert','-Fao','negative.as'])
        text=(p.stdout+p.stderr).decode(errors='replace')
        check('Q%d/old-reader/new-producer'%q,p.returncode==1 and '29.7' in text and 'Program fault' not in text)
        shutil.copyfile(fixtures/'ordinary.as',legacy/'ordinary.as')
        p=run(legacy,'ordinary',[old_reader,'-Q'+str(q),'-Qno-del-assert','-Qno-inline','-Fao','-Fc','ordinary.as'])
        if check('Q%d/old-reader/ordinary'%q,p.returncode==0 and not p.stdout and not p.stderr):
            check('Q%d/ordinary/identical-AO'%q,(ordinary/'ordinary.ao').read_bytes()==(legacy/'ordinary.ao').read_bytes())
        (legacy/'legacy.as').write_text('#include "axllib"\n#library WP "wide.ao"\nimport from WP;\nLegacy:with{value:Int128$WP;}==add{value:Int128$WP==one()$Int128$WP;}\n')
        p=run(legacy,'legacy-producer',[old_reader,'-Q'+str(q),'-Qno-del-assert','-Qno-inline','-Fao','-Fc','legacy.as'])
        if check('Q%d/old-reader/legacy-producer'%q,p.returncode==0 and not p.stdout and not p.stderr):
            (legacy/'readlegacy.as').write_text('#include "axllib"\n#library WP "wide.ao"\n#library LP "legacy.ao"\nimport from WP,LP;\nread():Int128$WP==value$Legacy;\n')
            p=run(legacy,'legacy-reject',[root/'bin/aldor','-Q'+str(q),'-Qno-del-assert','-Fao','-Fc','readlegacy.as'])
            text=(p.stdout+p.stderr).decode(errors='replace')
            check('Q%d/new-reader/legacy-producer'%q,p.returncode==1 and 'lacks typed transport contract' in text and 'Program fault' not in text)
    guard=work/'assertion-control';guard.mkdir()
    (guard/'guard.as').write_text('#include "axllib"\nimport from Boolean;\nassert(false);\nimport from TextWriter,String,Character;\nprint << "ASSERTION-WAS-DELETED" << newline;\n')
    p=run(guard,'enabled',[root/'bin/aldor','-Q'+str(q),'-Qno-del-assert','-Ginterp','guard.as'])
    text=(p.stdout+p.stderr).decode(errors='replace')
    check('Q%d/assertion-control'%q,'Assert failed' in text and 'ASSERTION-WAS-DELETED' not in text and 'Program fault' not in text)
    client_flags=['-Qno-inline'] if q==0 else []
    p=run(work,'native-generate',[root/'bin/aldor','-Q'+str(q),'-Qno-del-assert',*client_flags,'-Wcheck','-Fao','-Ffm','-Fc','vclient.as'])
    if check('Q%d/native/generate'%q,p.returncode==0 and not p.stdout and not p.stderr):
        compiled=True
        code=(work/'vclient.c').read_text()
        init=re.findall(r'^extern FiClos (G_\w+_vclient);',code,re.M)
        if len(init)!=1:raise ValueError('ambiguous client initializer')
        (work/'driver.c').write_text('#include "foam_c.h"\nextern int INIT__0_wide(void),INIT__0_vcategory(void),INIT__0_vscalar(void),INIT__0_vprovider(void),INIT__0_vclient(void);\nextern FiClos '+init[0]+';\nint main(void){fiInitialiseFpu();INIT__0_wide();INIT__0_vcategory();INIT__0_vscalar();INIT__0_vprovider();INIT__0_vclient();((FiWord(*)(FiEnv))'+init[0]+'->prog->fun)('+init[0]+'->env);return 0;}\n')
        for stem in ('wide','vcategory','vscalar','vprovider','vclient','driver'):
            p=run(work,stem+'-C99',cc_command()+['-std=c99','-pedantic-errors','-O'+str(0 if q==0 else 2),'-DFOAM_BOX_REP='+box,'-I'+str(root/'include'),'-c',stem+'.c','-o',stem+'.o'])
            if not check('Q%d/%s/C99'%(q,stem),p.returncode==0 and not p.stdout and not p.stderr):compiled=False;break
        if compiled:
            p=run(work,'link',cxx_command()+['wide.o','vcategory.o','vscalar.o','vprovider.o','vclient.o','driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','program'])
            if check('Q%d/link'%q,p.returncode==0 and not p.stdout and not p.stderr):
                p=run(work,'native',[work/'program'])
                match=re.fullmatch(rb'DOMAIN-VALUES PASS checks=([1-9][0-9]*)\n',p.stdout)
                if check('Q%d/native/execute'%q,p.returncode==0 and match is not None and not p.stderr):check('Q%d/native/assertions'%q,True,int(match[1]))
    if q==3:
        shutil.copyfile(fixtures/'constant.as',work/'vconstant.as')
        p=run(work,'constant-generate',[root/'bin/aldor','-Q3','-Qno-del-assert','-Wcheck','-Fao','-Fc','vconstant.as'])
        if check('Q3/constant/generate',p.returncode==0 and not p.stdout and not p.stderr):
            code=(work/'vconstant.c').read_text();init=re.findall(r'^extern FiClos (G_\w+_vconstant);',code,re.M)
            if len(init)!=1:raise ValueError('ambiguous constant initializer')
            (work/'constant-driver.c').write_text('#include "foam_c.h"\nextern int INIT__0_wide(void),INIT__0_vcategory(void),INIT__0_vscalar(void),INIT__0_vprovider(void),INIT__0_vconstant(void);\nextern FiClos '+init[0]+';\nint main(void){fiInitialiseFpu();INIT__0_wide();INIT__0_vcategory();INIT__0_vscalar();INIT__0_vprovider();INIT__0_vconstant();((FiWord(*)(FiEnv))'+init[0]+'->prog->fun)('+init[0]+'->env);return 0;}\n')
            compiled=True
            for stem in ('vconstant','constant-driver'):
                p=run(work,stem+'-C99',cc_command()+['-std=c99','-pedantic-errors','-O2','-DFOAM_BOX_REP='+box,'-I'+str(root/'include'),'-c',stem+'.c','-o',stem+'.o'])
                if not check('Q3/%s/C99'%stem,p.returncode==0 and not p.stdout and not p.stderr):compiled=False;break
            if compiled:
                p=run(work,'constant-link',cxx_command()+['wide.o','vcategory.o','vscalar.o','vprovider.o','vconstant.o','constant-driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','constant-program'])
                if check('Q3/constant/link',p.returncode==0 and not p.stdout and not p.stderr):
                    p=run(work,'constant-native',[work/'constant-program'])
                    check('Q3/constant/execute',p.returncode==0 and p.stdout==b'DOMAIN-CONSTANT PASS\n' and not p.stderr)
    interpreted=work/'interpreted';interpreted.mkdir()
    for name in ('wide.ao','vcategory.ao','vscalar.ao','vprovider.ao','vclient.as'):shutil.copyfile(work/name,interpreted/name)
    p=run(interpreted,'interpreter',[root/'bin/aldor','-Q'+str(q),'-Qno-del-assert',*client_flags,'-Ginterp','vclient.as'])
    match=re.fullmatch(rb'DOMAIN-VALUES PASS checks=([1-9][0-9]*)\n',p.stdout)
    if check('Q%d/interpreter/execute'%q,p.returncode==0 and match is not None and not p.stderr):check('Q%d/interpreter/assertions'%q,True,int(match[1]))
totals={k:sum(r[f]for r in results.values())for k,f in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped'),('INCOMPLETE','incomplete')]}
report=dict(results=results,totals=totals,commands=commands,seconds=time.monotonic()-start,artifact_dir=str(out),compiler_sha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest())
encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
print('Domain values: '+' '.join('%s=%d'%i for i in totals.items()));print('Artifacts: '+str(out))
raise SystemExit(int(totals['FAIL']!=0 or totals['INCOMPLETE']!=0))
