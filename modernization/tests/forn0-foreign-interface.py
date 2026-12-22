#!/usr/bin/env python3
# forn0-foreign-interface.py: Real forn0 AO client: borrowed getenv
# pointers and native puts int results.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Real forn0 AO client: borrowed getenv pointers and native puts int results."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from axllib_ao_contracts import PROFILES, digest
from native_test_toolchain import CYGWIN, compiler_family, cxx_command


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path)
    ap.add_argument('source_root',type=Path)
    a=ap.parse_args()
    root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='forn0-foreign-',dir=scratch))
    tests=src/'lib/axllib/test'
    fixtures=src/'modernization/tests'
    env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',
             ALDOR_FORN0_VALUE='original environment',ALDOR_FORN0_EMPTY='')
    env.pop('ALDOR_FORN0_MISSING',None)
    results,commands={},[]
    spec=importlib.util.spec_from_file_location('hl',src/'hosted-link.py')
    hl=importlib.util.module_from_spec(spec);spec.loader.exec_module(hl)
    linker=hl.HostedLinker(root,src,cache=out/'interface-cache')

    def check(name,ok,reason=''):
        results[name]=dict(passed=int(ok),failed=int(not ok),skipped=0,incomplete=0,reason=reason)

    def run(label,argv,work,cwd=None):
        argv=list(map(str,argv))
        p=subprocess.run(argv,cwd=cwd or work,env=env,capture_output=True,timeout=180)
        (work/(label+'.stdout')).write_bytes(p.stdout)
        (work/(label+'.stderr')).write_bytes(p.stderr)
        commands.append(dict(argv=argv,cwd=str(cwd or work),exit=p.returncode))
        return p

    text=(tests/'forn0.as').read_text()
    lisp='import\n\tCONS: (Pointer, Pointer) -> Pointer\n\tCAR:  Pointer -> Pointer\n\tCDR:  Pointer -> Pointer\nfrom Foreign Lisp'
    check('original-Lisp-imports-and-values',lisp in text and text.endswith('CONS\nCAR\nCDR\n'))
    gcc=shutil.which('gcc-mp-15') or shutil.which('gcc-15')
    if CYGWIN:
        gcc=gcc or shutil.which('gcc')
    compilers=[('Clang22' if CYGWIN else 'Clang21',shutil.which('clang')),('GCC15',gcc)]
    for host,cc in compilers:
        check(host+'/available',bool(cc))
        if cc:
            p=run(host+'-version',[cc,'--version'],out)
            if CYGWIN:
                version=compiler_family([cc])==host
            else:
                pattern=rb'\b21\.' if host=='Clang21' else rb'\b15\.'
                version=bool(re.search(pattern,p.stdout))
            check(host+'/required-version',p.returncode==0 and version)
    for profile,flags in PROFILES.items():
        # Q0 deliberately retains the original unused Lisp function values.
        # Verify real AO generation/auditing and the established C rejection;
        # never create native providers for those hosted-only bindings.
        q0=out/profile/'Q0';q0.mkdir(parents=True)
        p=run('source',[root/'bin/aldor',*flags,'-Q0','-Fao','-Ffm','-R',q0,'forn0.as'],q0,tests)
        check(profile+'/Q0/mixed-AO-generation',p.returncode==0 and not p.stdout and not p.stderr)
        if p.returncode==0:
            metadata=linker.interface(q0/'forn0.ao')
            hl.write_json(q0/'interface.json',metadata)
            check(profile+'/Q0/real-Lisp-declarations',{g['identity'] for g in metadata['globals'] if g['protocol']=='Lisp'}=={'CONS','CAR','CDR'})
            audited=q0/'audited';audited.mkdir()
            p=run('audit',[root/'bin/aldor','-Q0','-Wcheck','-Fao','-R',audited,q0/'forn0.fm'],q0)
            check(profile+'/Q0/mixed-FOAM-audit',p.returncode==0 and not p.stdout and not p.stderr and (audited/'forn0.ao').is_file())
            p=run('reject-native-Lisp',[root/'bin/aldor','-Q0','-Fc',q0/'forn0.ao'],q0)
            check(profile+'/Q0/native-Lisp-correct-rejection',p.returncode!=0 and
                  b'Foreign Lisp binding CONS is unsupported by the C99 backend; select the hosted provider backend' in p.stdout and
                  not p.stderr and not (q0/'forn0.c').exists())
        for level,optimization in [('default',[]),('Q3',['-Q3'])]:
            work=out/profile/level;work.mkdir(parents=True)
            label=profile+'/'+level
            # Reproduce the original single-output directives independently.
            p=run('module-AO',[root/'bin/aldor',*flags,*optimization,'-R',work,'forn0.as'],work,tests)
            okay=p.returncode==0 and not p.stdout and not p.stderr
            p=run('module-FOAM',[root/'bin/aldor','-Q0','-Ffm','-R',work,work/'forn0.ao'],work)
            okay=okay and p.returncode==0 and not p.stdout and not p.stderr
            cdir=work/'C';cdir.mkdir()
            p=run('module-C',[root/'bin/aldor',*flags,*optimization,'-Fc','-R',cdir,'forn0.as'],work,tests)
            okay=okay and p.returncode==0 and not p.stdout and not p.stderr
            check(label+'/real-module-generation',okay)
            if not okay:continue
            if level=='default':
                reference=tests.parent/'testout/forn0.c'
                historical=reference.parent/'profiles/historical/forn0.c'
                if profile=='historical' and historical.is_file():reference=historical
                check(label+'/executed-C-exact-reference',(cdir/'forn0.c').read_bytes()==reference.read_bytes())
            metadata=linker.interface(work/'forn0.ao')
            hl.write_json(work/'interface.json',metadata)
            for identity,argument,result in [('forn0GetEnvBorrowed','Arr','Ptr'),('forn0Puts','Ptr','SInt')]:
                entries=[g for g in metadata['globals'] if g['identity']==identity+'-forn0c.h' and g['protocol']=='C']
                okay=len(entries)==1 and entries[0]['return_carrier']==result
                if okay:
                    fields=metadata['formats'][entries[0]['format']]['fields']
                    okay=len(fields)==1 and fields[0]['carrier']==argument
                check(label+'/'+identity+'/actual-FOAM-signature',okay)
            audited=work/'audited';audited.mkdir()
            p=run('audit',[root/'bin/aldor','-Q0','-Wcheck','-Fao','-R',audited,work/'forn0.fm'],work)
            check(label+'/serialized-FOAM-audit',p.returncode==0 and not p.stdout and not p.stderr and (audited/'forn0.ao').is_file())
            for control in ['normal','broken-pipe']:
                case=work/control;case.mkdir()
                shutil.copyfile(fixtures/'forn0-foreign-client.as',case/'client.as')
                shutil.copyfile(work/'forn0.ao',case/'forn0.ao')
                options=['-DBrokenPipeControl'] if control=='broken-pipe' else []
                p=run('client',[root/'bin/aldor',*flags,*optimization,*options,'-Fc','client.as'],case)
                check(label+'/'+control+'/actual-AO-client',p.returncode==0 and not p.stdout and not p.stderr)
                if p.returncode:continue
                code=(case/'client.c').read_text()
                entry=re.search(r'extern FiClos (G_\w+_client);',code)
                check(label+'/'+control+'/entry-identity',bool(entry))
                if not entry:continue
                (case/'driver.c').write_text('#include "client.c"\nint main(void){fiInitialiseFpu();INIT__0_client();fiCall0(void,'+entry[1]+');return 0;}\n')
                for host,cc in compilers:
                    if not cc:continue
                    native=case/host;native.mkdir()
                    includes=['-I'+str(root/'include'),'-I'+str(tests),'-I'+str(fixtures),'-I'+str(case)]
                    common=[cc,'-std=c99','-pedantic-errors','-Werror','-O2','-D_POSIX_C_SOURCE=200809L',*includes,'-include','stdio.h','-include','stdlib.h']
                    p=run('module-compile',[*common,'-c',cdir/'forn0.c','-o','forn0.o'],native)
                    check(label+'/'+control+'/'+host+'/module-strict-C99',p.returncode==0 and not p.stderr)
                    if p.returncode:continue
                    p=run('client-compile',[*common,'-c',case/'driver.c','-o','driver.o'],native)
                    check(label+'/'+control+'/'+host+'/client-strict-C99',p.returncode==0 and not p.stderr)
                    if p.returncode:continue
                    p=run('link',[*cxx_command(),'driver.o','forn0.o',root/'lib/libaxllib.a',root/'lib/libfoam.a','-lm','-o','program'],native)
                    check(label+'/'+control+'/'+host+'/real-library-link',p.returncode==0 and not p.stderr)
                    if p.returncode:continue
                    p=run('execute',[native/'program'],native)
                    expected=b'original environment\n\nchanged environment\nchanged environment\n' if control=='normal' else b''
                    check(label+'/'+control+'/'+host+'/real-foreign-execution',p.returncode==0 and p.stdout==expected and not p.stderr,
                          'Real environment/empty/missing/update and return checks' if control=='normal' else 'Real EPIPE puts failure and signed native EOF transport')
    commands.extend(linker.commands)
    data=dict(results=results,commands=commands,artifact_dir=str(out),compiler_sha256=digest(root/'bin/aldor'),
        source_hashes={str(p.relative_to(src)):digest(p) for p in [tests/'forn0.as',tests/'forn0c.h',fixtures/'forn0-foreign-client.as',fixtures/'forn0control.h']},
        scope='Original mixed-import module plus actual AO client; real libc only. Foreign Lisp declarations retained; no C providers, Lisp calls or owning Strings fabricated. POSIX execution setup is separate from portable C99 adapter.')
    data['counts']={k:sum(r[k] for r in results.values()) for k in ('passed','failed','skipped','incomplete')}
    encoded=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('forn0 foreign interface: '+str(data['counts'])+' artifacts '+str(out))
    return int(bool(data['counts']['failed'] or data['counts']['incomplete']))


if __name__=='__main__':raise SystemExit(main())
