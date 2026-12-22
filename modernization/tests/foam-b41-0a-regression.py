#!/usr/bin/env python3
# foam-b41-0a-regression.py: B41.0a: explicit target-width metadata and
# current native Box/Word checks.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.0a: explicit target-width metadata and current native Box/Word checks.

Synthetic 16/32-bit metadata and Clang's wasm32 C front end are not Aldor ports.
"""
import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build_root',type=Path);p.add_argument('source_root',type=Path)
    a=p.parse_args();root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='B41.0a-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root));results={};commands=[]
    def check(name,ok,count=1,reason=''):
        results[name]=dict(passed=count if ok else 0,failed=int(ok is False),skipped=int(ok is None),reason=reason)
        if ok is not True:print(('SKIP ' if ok is None else 'FAIL ')+name,flush=True)
    def run(name,argv,work=out):
        argv=list(map(str,argv))
        try:
            r=subprocess.run(argv,cwd=work,env=env,capture_output=True,text=True,timeout=90)
            rc,so,se=r.returncode,r.stdout,r.stderr
        except (OSError,subprocess.TimeoutExpired) as e:rc,so,se=125,'',repr(e)
        (work/(name+'.out')).write_text(so);(work/(name+'.err')).write_text(se)
        commands.append(dict(name=name,argv=argv,cwd=str(work),returncode=rc))
        return rc,so,se
    cxx=shlex.split(os.getenv('HOST_CXX','/usr/bin/clang++'))
    rc,_,_=run('metadata-build',cxx+['-std=c++20','-I'+str(src/'aldor/src'),src/'modernization/tests/foam-b41-0a.cpp','-o',out/'metadata'])
    check('target-model/metadata-build',rc==0)
    if rc==0:
        rc,so,_=run('metadata',[out/'metadata'])
        check('target-model/unknown-16-32-64',rc==0 and so.strip().isdigit(),int(so) if so.strip().isdigit() else 1)
    compilers=[('Clang',shlex.split(os.getenv('HOST_CC','/usr/bin/clang'))),
               ('GCC14',['/opt/local/bin/gcc-mp-14'])]
    for name,cc in compilers:
        if not shutil.which(cc[0]):
            check(name+'/availability',None if name=='GCC14' else False,reason='C compiler unavailable');continue
        for rep in (1,2):
            label=f'{name}-rep{rep}';work=out/label;work.mkdir()
            args=cc+['-std=c99','-pedantic-errors','-Wall','-Wextra','-Werror',f'-DFOAM_BOX_REP={rep}',
                     '-I'+str(root/'include'),src/'modernization/tests/foam-b41-0a-native.c','-o',work/'native']
            rc,_,_=run('native-build',args,work);check(label+'/C99-build',rc==0)
            if rc==0:
                rc,so,_=run('native',[work/'native'],work)
                check(label+'/actual-native-representation',rc==0 and so.strip().isdigit(),int(so) if so.strip().isdigit() else 1)
        # Deliberately mismatched header: prove the new compile-time guard fires.
        # This is not a simulated executable 32-bit runtime.
        work=out/(name+'-mismatch');work.mkdir()
        text=(root/'include/foam_c.h').read_text()
        assert text.count('typedef FoamBoxWord FiBox;')==1
        (work/'foam_c.h').write_text(text.replace('typedef FoamBoxWord FiBox;','typedef uint32_t FiBox;'))
        (work/'mismatch.c').write_text('#include "foam_c.h"\nint main(void){return 0;}\n')
        rc,so,se=run('reject',cc+['-std=c99','-pedantic-errors','-I'+str(work),'-I'+str(root/'include'),'-fsyntax-only','mismatch.c'],work)
        check(name+'/reject-mismatched-Box-adapter',rc!=0 and 'FiBoxRequiresTargetWordStorage' in so+se)
    clang=shutil.which('clang')
    if clang:
        # No target SDK, linker, runtime or Aldor execution is involved here.
        rc,so,_=run('wasm32-macros',[clang,'--target=wasm32','-ffreestanding','-dM','-E','-x','c','/dev/null'])
        macros={line.split()[1]:line.split()[2] for line in so.splitlines() if line.startswith('#define ') and len(line.split())>=3}
        check('C-frontend-only/wasm32-pointer-and-long',rc==0 and macros.get('__SIZEOF_POINTER__')=='4' and macros.get('__SIZEOF_LONG__')=='4')
        (out/'wasm32.c').write_text('''typedef unsigned long WordCarrier;
typedef long BoolCarrier;
typedef char WordIs32[(sizeof(WordCarrier)==4)?1:-1];
typedef char BoolIsWord[(sizeof(BoolCarrier)==sizeof(WordCarrier))?1:-1];
typedef char PointerIs32[(sizeof(void*)==4)?1:-1];
''')
        rc,_,_=run('wasm32-C-syntax',[clang,'--target=wasm32','-ffreestanding','-std=c99','-pedantic-errors','-fsyntax-only','wasm32.c'])
        check('C-frontend-only/wasm32-typedefs',rc==0)
    else:check('C-frontend-only/wasm32',None,reason='Clang unavailable; no wasm32 claim')
    report=dict(step='B41.0a',results=results,commands=commands,artifact_dir=str(out),scope='metadata models and native adapter controls; no 16/32-bit Aldor port')
    encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.getenv('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={field:sum(r[key]for r in results.values())for field,key in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped')]}
    print('B41.0a '+str(totals));print('Artifacts: '+str(out));return int(bool(totals['FAIL']))


if __name__=='__main__':raise SystemExit(main())
