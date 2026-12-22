#!/usr/bin/env python3
# foam-darwin-roots.py: Test the reviewed Darwin GC candidate with strict
# roots and the real mapper.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Test the reviewed Darwin GC candidate with strict roots and the real mapper."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from native_test_toolchain import cxx_command,cc_command,source_calling_flag
from pgc1_observer import prepare as pgc1_observed
from musttail_support import probe


def observed_store(text):
    """Observation-only private copy, following the original investigation.

    Count bytes admitted at the real outer gateway during implicit OS roots;
    explicit registrations retain their independent intentional semantics.
    Production collector sources acquire no counters or runtime overhead.
    """
    marker='local int\nstoGcMark(void)'
    assert text.count(marker)==1
    text=text.replace(marker,'static ULong darwinRootOwnedBytes, darwinRootForeignBytes;\nstatic bool darwinRootImplicit;\n'+marker,1)
    marker='for (; (*mm)->use != OSMEM_END; ++mm)'
    assert text.count(marker)==1
    text=text.replace(marker,'darwinRootImplicit=true;\n        '+marker,1)
    marker='/* Scan additional marked root sets.  */'
    assert text.count(marker)==1
    text=text.replace(marker,'darwinRootImplicit=false;\n        '+marker,1)
    marker='stoGcMarkRangeOuter(void * *lo, void * *hi, int check, CBool baseOnly)\n{'
    assert text.count(marker)==1
    observation='''
    if (darwinRootImplicit) {
        uintptr_t p=(uintptr_t)lo, end=(uintptr_t)hi;
        while(p<end) {
            uintptr_t stop=end;
            if(p<(uintptr_t)heapStart) {
                if(stop>(uintptr_t)heapStart)stop=(uintptr_t)heapStart;
                darwinRootForeignBytes+=stop-p;
            } else if(p<(uintptr_t)heapEnd) {
                Length i=(p-(uintptr_t)heapStart)>>LgPgSize;
                uintptr_t next=(uintptr_t)heapStart+((uintptr_t)(i+1)<<LgPgSize);
                if(stop>next)stop=next;
                if(pgMap[i]==PgForeign)darwinRootForeignBytes+=stop-p;
                else darwinRootOwnedBytes+=stop-p;
            } else darwinRootForeignBytes+=stop-p;
            p=stop;
        }
    }
'''
    return text.replace(marker,marker+observation,1)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    ap.add_argument('--section',choices=('all','ffi','globals','image-roots'),default='all')
    args=ap.parse_args();root=args.build_root.resolve();src=args.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='darwin-roots-',dir=scratch))
    tests=Path(__file__).resolve().parent;results={};commands=[]
    def run(name,argv,extra=None,work=None):
        env=dict(os.environ);env.pop('WHOLE_ONLY',None);env['ALDORROOT']=str(root);env.update(extra or {})
        argv=list(map(str,argv))
        try:
            p=subprocess.run(argv,cwd=work or out,env=env,text=True,capture_output=True,timeout=60)
            rc,stdout,stderr=p.returncode,p.stdout,p.stderr
        except (OSError,subprocess.TimeoutExpired) as e:
            rc,stdout,stderr=125,'',str(e)
        (out/(name+'.out')).write_text(stdout);(out/(name+'.err')).write_text(stderr)
        commands.append(dict(argv=argv,cwd=str(work or out),exit=rc,environment=dict(ALDORROOT=str(root),**(extra or {}))))
        match=re.search(r'(?:DARWIN ROOT (?:REGRESSION|INTERVALS)|BOX SCANNER|STACK MAP|PGC1 STORAGE|PGC1 FOREIGN) PASS (\d+)',stdout)
        ok=rc==0 and not stderr and not re.search(r'\bWarning\b',stdout) and (name.endswith(('-compile','-generate','-link')) or match is not None)
        results[name]=dict(passed=int(match[1]) if ok and match else int(ok),failed=int(not ok),skipped=0)
        return ok
    rep=re.search(r'^boxing=([12])$',(root/'.aldor-build-profile').read_text(),re.M)
    if not rep:raise RuntimeError('verified Box build profile required')
    cxx=cxx_command()
    if args.section!='all':
        pass
    elif sys.platform!='darwin':
        results['platform']=dict(passed=0,failed=0,skipped=1,reason='Darwin VM root selection; other native GC gates remain applicable')
    else:
        overlay=out/'observed-store';overlay.mkdir()
        text=(src/'aldor/src/sto_btree.c0').read_text()
        (overlay/'store.cpp').write_bytes((src/'aldor/src/store.cpp').read_bytes())
        (overlay/'sto_btree.c0').write_text(observed_store(text))
        flags=['-std=c++20','-DFOAM_RTS','-DSTO_USER_CAN_TRACE=1','-DDARWIN_ROOT_AUDIT','-DFOAM_BOX_REP='+rep[1],'-I'+str(overlay),'-I'+str(src/'aldor/src')]
        modes=[('O2',['-O2'])]
        if os.environ.get('ALDOR_TEST_LEVEL','routine')!='routine':modes.append(('production',['-O','-DNDEBUG']))
        for mode,opt in modes:
            for geometry,extra in [('contiguous',[]),('noncontiguous',['-DNONCONTIGUOUS'])]:
                label=mode+'-'+geometry;exe=out/label
                if not run(label+'-compile',cxx+flags+opt+extra+[tests/'foam-darwin-roots.cpp',root/'lib/libfoam.a','-lm','-o',exe]):continue
                run(label+'-strict',[exe]);run(label+'-heap-start',[exe],{'WHOLE_ONLY':'1'})
                run(label+'-real-mapper',[exe,'real-mapper'])
        # Check the actual OS classifier independently of scanner correctness.
        # This catches unrelated data mappings mislabeled as native stacks.
        if run('stack-map-compile',cxx+['-std=c++20','-O2','-I'+str(src/'aldor/src'),tests/'foam-stack-map.cpp',root/'lib/libfoam.a','-lm','-o',out/'stack-map']):
            run('stack-map',[out/'stack-map'])
        if run('stack-map-failure-compile',cxx+['-std=c++20','-O2','-DALDOR_STACK_MAP_FAULT','-I'+str(src/'aldor/src'),tests/'foam-stack-map.cpp',root/'lib/libfoam.a','-lm','-o',out/'stack-map-failure']):
            run('stack-map-failure',[out/'stack-map-failure'])
        # The old foreign-span clipping helper is retired with indiscriminate
        # scanning; its historical interval evidence remains in Git/archive.
        # Small independent shadow-oracle controls; no arithmetic campaign or
        # alternative reclamation policy is added to normal validation.
        observed=pgc1_observed(src,out/'pgc1-observed')
        flags=['-std=c++20','-DFOAM_RTS','-DALDOR_PGC_SHADOW','-DSTO_USER_CAN_TRACE=1','-O2',
               '-I'+str(observed),'-I'+str(tests),'-I'+str(src/'aldor/src')]
        if run('shadow-controls-compile',cxx+flags+['-DFOAM_BOX_REP='+rep[1],tests/'foam-darwin-roots.cpp',root/'lib/libfoam.a','-lm','-o',out/'shadow-controls']):
            run('shadow-controls',[out/'shadow-controls','stack-shadow'])
        if run('shadow-LoBox-union-compile',cxx+flags+['-DFOAM_BOX_REP=1',tests/'foam-box-scanner.cpp',root/'lib/libfoam.a','-lm','-o',out/'shadow-LoBox-union']):
            # Existing fixture prints its own result label.
            run('shadow-LoBox-union',[out/'shadow-LoBox-union'])
    if args.section in ('all','image-roots') and sys.platform=='darwin':
        # No interposition: changing dyld image order must neither omit compiler
        # globals nor admit unrelated library data as compiler-owned roots.
        library_source=out/'image-library.c'
        library_source.write_text('int aldorImageRootForeign = 42;\n')
        library=out/'image-library.dylib'
        injected=run('image-library-compile',cc_command()+['-std=c99','-dynamiclib',library_source,'-o',library])
        # Allocation classifications must hold before compiler obInit or runtime
        # export setup. The compiler Store has a distinct default census path.
        kindflags=['-std=c++20','-O2','-DSTO_USER_CAN_TRACE=1','-DFOAM_BOX_REP='+rep[1],'-I'+str(src/'aldor/src')]
        for role,extra in [('runtime',['-DFOAM_RTS']),('compiler',[])]:
            exe=out/('kind-init-'+role)
            if run('kind-init-'+role+'-compile',cxx+kindflags+extra+[tests/'foam-darwin-roots.cpp',root/'lib/libfoam.a','-lm','-o',exe]):
                run('kind-init-'+role,[exe,'kind-init'])
                run('implementation-static-'+role,[exe,'implementation-static'])
                if injected:
                    run('implementation-static-injected-'+role,[exe,'implementation-static'],
                        {'DYLD_INSERT_LIBRARIES':str(library),'ALDOR_IMAGE_ROOT_TEST':'1'})
    elif args.section=='image-roots':
        results['platform']=dict(passed=0,failed=0,skipped=1,reason='Darwin executable-image roots')
    # Constructor-to-Store coverage belongs in this already integrated
    # native gate on all platforms; VM-geometry checks alone are Darwin-specific.
    cc=cc_command()
    for q in ((0,3) if args.section=='all' else ()):
        work=out/('storage-Q'+str(q));work.mkdir()
        (work/'smoke.as').write_bytes((tests/'pgc1-storage.as').read_bytes())
        # Keep every command's working directory explicit in its receipt.
        def storage_run(label,argv):return run(label,argv,work=work)
        if not storage_run('storage-Q'+str(q)+'-generate',[root/'bin/aldor','-Q'+str(q),source_calling_flag(),'-laxllib','-laldorstd','-Fao','-Fc','smoke.as']):continue
        text=(work/'smoke.c').read_text();closure=re.search(r'extern FiClos (G_\w+_smoke);',text)[1]
        (work/'driver.c').write_text('#include "smoke.c"\nint main(void){FiBool ok=0;FiWord exn=0;fiInitialiseFpu();INIT__0_smoke();fiVoidBlock(ok,exn,fiCall0(void,'+closure+'));return ok?0:1;}\n')
        tag='storage-Q'+str(q)
        if not storage_run(tag+'-helper-compile',cc+['-std=c99','-O2','-DFOAM_BOX_REP='+rep[1],'-I'+str(root/'include'),'-c',tests/'pgc1-storage.c','-o','helper.o']):continue
        if not storage_run(tag+'-client-compile',cc+['-std=c99','-O2','-DFOAM_BOX_REP='+rep[1],'-I'+str(root/'include'),'-c','driver.c','-o','driver.o']):continue
        if storage_run(tag+'-link',cxx+['driver.o','helper.o',root/'lib/libaldorstd.a',root/'lib/libaxllib.a',root/'lib/libfoam.a','-lm','-o',work/'driver']):storage_run(tag+'-execute',[work/'driver'])

    # Same existing native-root gate, now with direct protocol-derived C/Aldor
    # callback controls. This is execution, not inference from C declarations.
    profiles=[]
    if args.section in ('all','ffi'):
        capability=probe(out/'ffi-musttail-capability',cc)
        commands.extend(capability['commands'])
        results['ffi-musttail-capability']=dict(passed=int(capability['status']=='PASS'),
            failed=int(capability['status']=='FAIL'),skipped=int(capability['status']=='SKIP'),reason=capability['reason'])
        profiles=[('default-Q0',0,'-Qno-musttail'),('default-Q3',3,'-Qno-musttail')]
        if capability['status']=='PASS':profiles.append(('n3v2-Q3',3,'-Qmusttail'))
    for profile,q,calling in profiles:
        work=out/('ffi-'+profile);work.mkdir()
        (work/'smoke.as').write_bytes((tests/'pgc1-foreign-callbacks.as').read_bytes())
        tag='ffi-'+profile
        if not run(tag+'-generate',[root/'bin/aldor','-Q'+str(q),calling,'-laxllib','-Fc','smoke.as'],work=work):continue
        text=(work/'smoke.c').read_text();closure=re.search(r'extern FiClos (G_\w+_smoke);',text)[1]
        (work/'driver.c').write_text('#include "smoke.c"\nint main(void){FiBool ok=0;FiWord exn=0;fiInitialiseFpu();INIT__0_smoke();fiVoidBlock(ok,exn,fiCall0(void,'+closure+'));return ok?0:1;}\n')
        for opt in (0,2):
            label=tag+'-O'+str(opt)
            common=['-std=c99','-pedantic-errors','-O'+str(opt),'-DFOAM_BOX_REP='+rep[1],'-I'+str(root/'include')]
            if not run(label+'-helper-compile',cc+common+['-c',tests/'pgc1-foreign-callbacks.c','-o','helper.o'],work=work):continue
            if not run(label+'-client-compile',cc+common+['-c','driver.c','-o','driver.o'],work=work):continue
            if run(label+'-link',cxx+['driver.o','helper.o',root/'lib/libaxllib.a',root/'lib/libfoam.a','-lm','-o',work/'driver'],work=work):
                run(label+'-execute',[work/'driver'],work=work)

    # Compile and execute the actual user-facing migration example, rather
    # than maintaining a second example whose API could drift independently.
    if args.section in ('all','ffi'):
        example=(src/'doc/whats-new-1.6.md').read_text()
        example=re.search(r'```c\n(#include "foam_c.h".*?)\n```',example,re.S)[1]
        work=out/'ffi-documented-api';work.mkdir()
        (work/'example.c').write_text(example+"""
    #include <stdio.h>
    int main(void) {
            Cache a={0,0}, b={0,0};
            FiWord *object=(FiWord*)fi0AllocScalar(64);object[0]=42;
            if (!cacheReplace(&a,object) || !cacheReplace(&b,object)) return 1;
            fiStoForceGC();
            if (!stoIsPointer(a.object) || ((FiWord*)a.object)[0]!=42) return 2;
            cacheRelease(&a);fiStoForceGC();
            if (!stoIsPointer(b.object) || ((FiWord*)b.object)[0]!=42) return 3;
            cacheRelease(&b);
            if(a.retention || b.retention || a.object || b.object) return 4;
            puts("PGC1 FOREIGN PASS 4");return 0;
    }
    """)
        if run('ffi-documented-api-compile',cc+['-std=c99','-pedantic-errors','-O2','-DFOAM_BOX_REP='+rep[1],'-I'+str(root/'include'),'-c','example.c','-o','example.o'],work=work):
            if run('ffi-documented-api-link',cxx+['example.o',root/'lib/libfoam.a','-lm','-o',work/'example'],work=work):
                run('ffi-documented-api-execute',[work/'example'],work=work)

    # Private C caches are distinct from exported Aldor globals. A strict OS
    # map excludes incidental aliases, so only actual slot registrations can
    # retain these objects. Both ordinary and split C emission are exercised.
    for split in (() if args.section=='image-roots' else (0,1)):
        work=out/('private-globals-split'+str(split));work.mkdir()
        (work/'smoke.fm').write_bytes((tests/'pgc1-private-globals.fm').read_bytes())
        tag='private-globals-split'+str(split)
        if not run(tag+'-generate',[root/'bin/aldor','-Q0','-Qno-musttail','-Csmax='+str(split),'-Fc','smoke.fm'],work=work):continue
        text='\n'.join(p.read_text() for p in sorted(work.glob('smoke*')) if p.suffix in ('.c','.h'))
        bigint=re.search(r'FiBInt (GB\w+);',text)[1]
        fmt=re.search(r'FiPtr (GRRFmt\w+);',text)[1]
        boxed=re.search(r'(?:extern )?FiBox (G_\w+_boxed);',text)[1]
        closure=re.search(r'extern FiClos (G_\w+_smoke);',text)[1]
        for kind,name in [('BInt',bigint),('RRFmt',fmt)]:
            ok='stoRootRegion(&'+name+',' in text
            results[tag+'-'+kind+'-registration']=dict(passed=int(ok),failed=int(not ok),skipped=0)
        main=next(p for p in work.glob('smoke*.c') if re.search(r'(?m)^INIT__0_smoke\(void\)\n\{',p.read_text()))
        (work/'driver.c').write_text('#include "'+main.name+'"\nvoid privateGlobalsInit(void){fiInitialiseFpu();INIT__0_smoke();fiCall0(void,'+closure+');}\nvoid *privateGlobalsInteger(void){return '+bigint+';}\nvoid *privateGlobalsFormat(void){return '+fmt+';}\nFiBox privateGlobalsBox(void){return '+boxed+';}\n')
        objects=[];ok=True
        for source in [work/'driver.c']+[p for p in sorted(work.glob('smoke*.c')) if p!=main]:
            obj=source.with_suffix('.o');objects.append(obj)
            if not run(tag+'-'+source.stem+'-compile',cc+['-std=c99','-pedantic-errors','-O2','-DFOAM_BOX_REP='+rep[1],'-I'+str(root/'include'),'-c',source,'-o',obj],work=work):ok=False
        if not ok:continue
        if run(tag+'-link',cxx+['-std=c++20','-O2','-DFOAM_RTS','-DFOAM_BOX_REP='+rep[1],'-I'+str(src/'aldor/src'),tests/'pgc1-private-globals.cpp',*objects,root/'lib/libaxllib.a',root/'lib/libfoamlib.a',root/'lib/libfoam.a','-lm','-o',work/'test'],work=work):
            run(tag+'-execute',[work/'test'],work=work)

    totals={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped')}
    data=dict(results=results,totals=totals,commands=commands,artifact_dir=str(out),section=args.section,source_hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [src/'aldor/src/sto_btree.c0',tests/'foam-darwin-roots.cpp',tests/'foam-darwin-root-intervals.cpp',tests/'foam-stack-map.cpp',src/'aldor/src/os_macosx_vm.c0',tests/'foam-box-scanner.cpp',tests/'pgc1_observer.py',tests/'pgc1-shadow.inc',tests/'pgc1-stats.h',tests/'pgc1-storage.as',tests/'pgc1-storage.c',tests/'pgc1-foreign-callbacks.as',tests/'pgc1-foreign-callbacks.c',tests/'pgc1-private-globals.fm',tests/'pgc1-private-globals.cpp',src/'doc/whats-new-1.6.md',Path(__file__).resolve()]})
    encoded=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('DARWIN ROOTS PASS '+str(totals['passed'])+' FAIL '+str(totals['failed'])+' SKIP '+str(totals['skipped']))
    return int(bool(totals['failed']))


if __name__=='__main__':raise SystemExit(main())
