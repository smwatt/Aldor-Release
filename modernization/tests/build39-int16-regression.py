#!/usr/bin/env python3
# build39-int16-regression.py: Build 39: execute the Int16/Nat16 slice and
# its independent C99 oracle.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build 39: execute the Int16/Nat16 slice and its independent C99 oracle."""
import argparse,json,os,re,shlex,shutil,subprocess,tempfile
from pathlib import Path
from native_test_toolchain import CYGWIN, sbcl_path

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    a=ap.parse_args();root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='build39-int16-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root));results={};commands=[]
    def check(name,ok,count=1,reason=''):
        results[name]=dict(passed=count if ok else 0,failed=int(not ok),skipped=0,reason=reason)
    def run(name,args):
        args=list(map(str,args))
        try:
            p=subprocess.run(args,cwd=out,env=env,text=True,capture_output=True,timeout=600)
            rc,so,se=p.returncode,p.stdout,p.stderr
        except (OSError,subprocess.TimeoutExpired) as exc:rc,so,se=125,'',str(exc)
        (out/(name+'.out')).write_text(so);(out/(name+'.err')).write_text(se)
        commands.append(dict(argv=args,cwd=str(out),returncode=rc));return rc,so,se
    compilers=[('host',shlex.split(env.get('HOST_CC','cc')))]
    gcc=('gcc',) if CYGWIN else ('gcc-14','gcc-mp-14','/opt/local/bin/gcc')
    for name,candidates in [('gcc',gcc),('clang',('clang','/usr/bin/clang'))]:
        binary=next((shutil.which(c) for c in candidates if shutil.which(c)),None)
        if binary:compilers.append((name,[binary]))
        else:results[name+'/availability']=dict(passed=0,failed=0,skipped=1,reason='compiler unavailable')
    sanitize=['-fsanitize=undefined','-fno-sanitize-recover=undefined']
    if CYGWIN:
        # Retain the checks without requiring a standalone UBSan DLL.
        sanitize.append('-fsanitize-trap=undefined')
    for name,cc in compilers:
        rc,so,se=run(name+'-compile',cc+['-std=c99','-O2','-pedantic-errors',*sanitize,'-I'+str(root/'include'),'-c',src/'modernization/tests/build39-int16-kernel.c','-o',name+'.o'])
        check(name+'/C99-compile',rc==0)
        if rc:continue
        # GCC's sanitizer runtime is not installed on every supported host;
        # generated objects share the configured C++ linker's UBSan runtime.
        link_flags=[] if CYGWIN else ['-fsanitize=undefined']
        rc,so,se=run(name+'-link',shlex.split(env.get('HOST_CXX','c++'))+[*link_flags,name+'.o',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o',name])
        check(name+'/link',rc==0)
        if rc:continue
        rc,so,se=run(name+'-oracle',[out/name]);match=re.search(r'INT16_ORACLE PASS=(\d+) FAIL=0 SKIP=0',so)
        check(name+'/independent-integer-oracle',rc==0 and bool(match),int(match[1]) if match else 1)
        rc,so,se=run(name+'-assembly',cc+['-std=c99','-O3','-I'+str(root/'include'),'-S',src/'modernization/tests/build39-int16-kernel.c','-o',name+'.s'])
        check(name+'/assembly-emitted',rc==0)
    # Domain rejection is checked separately from positive arithmetic credit.
    for label,op,x,y in [('zero','Int16_Quo',1,0),('overflow','Int16_Quo',32768,65535),('nat-zero','Nat16_Quo',1,0)]:
        work=out/label;work.mkdir()
        bits=lambda v:'(Bits16 '+str(v&255)+' '+str(v>>8)+')'
        text=(src/'modernization/tests/backend-smoke-arithmetic.fm').read_text()
        text=text.replace('(BCall SIntTimes (SInt 6) (SInt 7))','(Cast SInt (BCall '+op+' '+bits(x)+' '+bits(y)+'))')
        (work/'smoke.fm').write_text(text)
        # Absolute paths keep every generated file in this case's scratch dir.
        for backend,flags,ext in [('interpreter',['-Ginterp'],'ao'),('C99',['-Fc='+str(work/'smoke.c')],'c'),('SBCL',['-Scommon','-Flsp='+str(work/'smoke.lsp')],'lsp'),('Guile',['-Sscheme','-Flsp='+str(work/'smoke.scm')],'scm')]:
            if backend in ('SBCL','Guile') and not shutil.which('sbcl' if backend=='SBCL' else 'guile'):
                required=env.get('ALDOR_PRIMITIVE_REQUIRE_'+('LISP' if backend=='SBCL' else 'SCHEME'))=='1'
                results[label+'/'+backend+'/availability']=dict(passed=0,failed=int(required),skipped=int(not required),reason='runtime unavailable');continue
            rc,so,se=run(label+'-'+backend+'-generate',[root/'bin/aldor']+flags+[work/'smoke.fm'])
            if backend=='interpreter':
                marker='FOAM-DIVISION-OVERFLOW' if label=='overflow' else 'FOAM-DIVISION-BY-ZERO'
                check(label+'/'+backend+'/domain-rejection',rc==1 and marker in so+se);continue
            check(label+'/'+backend+'/generate',rc==0)
            if rc:continue
            if backend=='C99':
                code=(work/'smoke.c').read_text();closure=re.search(r'extern FiClos (G_\w+_smoke);',code);init=re.search(r'\b(INIT__0_\w+)\(void\)',code)
                if not(closure and init):check(label+'/C99/symbols',False);continue
                (work/'driver.c').write_text('#include "smoke.c"\nint main(void){FiBool ok=0;FiWord exn=0;fiInitialiseFpu();'+init[1]+'();fiVoidBlock(ok,exn,((void (*)(FiEnv))'+closure[1]+'->prog->fun)('+closure[1]+'->env));if(!ok){fiUnhandledException(exn);return 1;}return 0;}\n')
                rc,so,se=run(label+'-C99-build',shlex.split(env.get('HOST_CC','cc'))+['-std=c99','-I'+str(root/'include'),'-c',work/'driver.c','-o',work/'driver.o'])
                if rc==0:rc,so,se=run(label+'-C99-link',shlex.split(env.get('HOST_CXX','c++'))+[work/'driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o',work/'driver'])
                check(label+'/C99/build',rc==0)
                if rc:continue
                command=[work/'driver']
            else:
                runtime=root/'lib'/('foam_l.lsp' if backend=='SBCL' else 'foam_s.scm')
                filename = sbcl_path if backend == 'SBCL' else str
                driver=f'(load {json.dumps(filename(runtime))})\n(load {json.dumps(filename(work/("smoke."+ext)))})\n'
                driver+=('(in-package "FOAM-USER")\n' if backend=='SBCL' else '')+'(|CCall| |G-smoke|)\n'
                target=work/('driver.'+ext);target.write_text(driver)
                command=['sbcl','--noinform','--no-userinit','--no-sysinit','--script',sbcl_path(target)] if backend=='SBCL' else ['guile','--no-auto-compile','-s',target]
            rc,so,se=run(label+'-'+backend+'-reject',command)
            marker='FOAM-DIVISION-OVERFLOW' if label=='overflow' else 'FOAM-DIVISION-BY-ZERO'
            check(label+'/'+backend+'/domain-rejection',rc not in (0,125) and marker in so+se)
    # Positive .ao29/Q0..Q3/source/compiled execution belongs to the normal
    # hosted-scalars gate, whose live-registry corpus now includes Int16/Nat16.
    # Do not execute that expensive corpus a second time inside this suite.
    encoded=json.dumps(dict(results=results,commands=commands,artifact_dir=str(out)),indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    target=os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE')
    if target:Path(target).write_text(encoded)
    counts={k:sum(r.get(v,0) for r in results.values()) for k,v in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped'),('INCOMPLETE','incomplete')]}
    print('Build39 Int16: '+' '.join(f'{k}={v}' for k,v in counts.items()));print('Artifacts: '+str(out))
    return int(counts['FAIL']!=0)
if __name__=='__main__':raise SystemExit(main())
