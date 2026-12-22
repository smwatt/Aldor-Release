#!/usr/bin/env python3
# foam-build42-2-regression.py: Build42.2 dead values: metadata, pass
# structure and real AxlLib C diagnostics.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build42.2 dead values: metadata, pass structure and real AxlLib C diagnostics."""
import argparse,importlib.util,json,os,re,shlex,shutil,subprocess,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('build_root',type=Path);p.add_argument('source_root',type=Path);a=p.parse_args();root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='build42-2-dead-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',PYTHONDONTWRITEBYTECODE='1',PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH']);results={};commands=[]
    def check(k,ok,n=1,why=''):results[k]=dict(passed=n if ok else 0,failed=int(not ok),skipped=0,reason=why)
    def run(label,argv,w):
        argv=list(map(str,argv));r=subprocess.run(argv,cwd=w,env=env,text=True,capture_output=True,timeout=180);(w/(label+'.out')).write_text(r.stdout);(w/(label+'.err')).write_text(r.stderr);commands.append(dict(argv=argv,cwd=str(w),exit=r.returncode));return r
    ccxx=shlex.split(env.get('HOST_CXX','/usr/bin/clang++'));tests=src/'modernization/tests'
    r=run('build-driver',ccxx+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),tests/'foam-build42-2-effects.cpp',root/'lib/libascomp.a','-lm','-lz','-o',out/'effects'],out);check('driver-build',r.returncode==0,why=r.stderr[-1200:])
    if not r.returncode:
        r=run('metadata',[out/'effects'],out);m=re.search(r'CHECKS (\d+)',r.stdout);check('metadata',r.returncode==0 and bool(m),int(m[1]) if m else 1,why=r.stderr[-1200:])
        w=out/'passes';w.mkdir();r=run('passes',[out/'effects','passes',tests/'foam-build42-2-dead-values.fm',w],out);check('production-passes',r.returncode==0,why=(r.stdout+r.stderr)[-1200:])
        if r.returncode==0:
            text=(w/'final.fm').read_text();check('unused-load-eliminated','(AElt ' not in text);check('unused-arithmetic-eliminated','Nat64_Add' not in text and 'Nat64_Sub' not in text);check('integer-trap-preserved','Nat64_Quo' in text);check('strict-floating-preserved','Flo64_Div' in text)
    # The actual live primitive must stay an expression, even before FOAM
    # optimization: its casts must not manufacture C assignment side effects.
    def load(name,file):
        spec=importlib.util.spec_from_file_location(name,tests/file);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module
    helper=load('b42_common','foam-b41-0-regression.py');fixture=load('b42_dead','foam-build42-2-dead-cases.py')
    fm,_=fixture.backend_fixture(helper)
    for backend,flag in [('Clang','-Qmusttail'),('GCC','-Qno-musttail')]:
        w=out/('live-'+backend);w.mkdir();(w/'smoke.fm').write_text(fm)
        r=run('generate',[root/'bin/aldor','-Q0',flag,'-Fc=generated.c','smoke.fm'],w);check(backend+'/live-generate',r.returncode==0)
        if not r.returncode:
            code=(w/'generated.c').read_text()
            bodies=re.findall(r'CF(?:U)?2_echo2\([^)]*\)\s*\{([^}]+)\}',code)
            arithmetic=[body for body in bodies if 'uint64_t' in body]
            check(backend+'/pure-arithmetic-no-assignment',bool(arithmetic) and all(not re.search(r'\bT\d+\s*=',body) for body in arithmetic))
    # Real source clients, with their include fixtures, and both actual C compilers.
    gcc = ['/opt/local/bin/gcc-mp-14']
    if sys.platform == 'darwin':
        from native_test_toolchain import native_c_compilers
        for command, label, is_gcc in native_c_compilers(optional_gcc=True):
            if is_gcc and command:
                gcc = command
    names=['builtin0','emerge0','gbtest1','inline4','inline5','pack1','pack2','pack3','rawrec1','t1149']
    for name in names:
        for backend,cc,flag in [('Clang',['/usr/bin/clang'],'-Qmusttail'),('GCC',gcc,'-Qno-musttail')]:
            if not shutil.which(cc[0]):results[f'{name}/{backend}/availability']=dict(passed=0,failed=0,skipped=1,reason='optional C compiler absent');continue
            w=out/(name+'-'+backend);w.mkdir();shutil.copyfile(src/'lib/axllib/test'/(name+'.as'),w/(name+'.as'))
            for helper in ['packdefs.as']:
                shutil.copyfile(src/'lib/axllib/test'/helper,w/helper)
            r=run('generate',[root/'bin/aldor','-Q3',flag,'-I'+str(src/'lib/axllib/test'),'-laxllib','-Ffm','-Fc',name+'.as'],w);check(f'{name}/{backend}/generate',r.returncode==0,why=(r.stdout+r.stderr)[-1200:])
            if r.returncode:continue
            r=run('strict-unused',cc+['-std=c99','-Werror=unused-value','-fsyntax-only','-I'+str(root/'include'),name+'.c'],w);check(f'{name}/{backend}/no-unused-value',r.returncode==0,why=(r.stdout+r.stderr)[-1500:])
    # Foreign C volatile accesses cannot disappear with their unused sum.
    for q in [0,3]:
        w=out/('volatile-Q'+str(q));w.mkdir();shutil.copyfile(tests/'build42-2-volatile.as',w/'smoke.as')
        cc=shlex.split(env.get('HOST_CC','/usr/bin/clang'))
        r=run('foreign-build',cc+['-std=c99','-O2','-I'+str(root/'include'),'-c',tests/'build42-2-volatile.c','-o','foreign.o'],w);check(f'volatile/Q{q}/C-build',r.returncode==0,why=r.stderr[-1000:])
        if r.returncode:continue
        convention='-Qno-musttail' if env.get('ALDOR_TOOLCHAIN')=='gcc' or env.get('ALDOR_CALLING_CONVENTION')=='legacy' else '-Qmusttail'
        r=run('generate',[root/'bin/aldor','-Q'+str(q),convention,'-laxllib','-Ffm','-Fc','-Fx=volatile','smoke.as','foreign.o'],w);check(f'volatile/Q{q}/compile',r.returncode==0,why=(r.stdout+r.stderr)[-1400:])
        if r.returncode:continue
        r=run('execute',[w/'volatile'],w);check(f'volatile/Q{q}/ordered-observations',r.returncode==0 and r.stdout=='VOLATILE PASS\n' and not r.stderr,why=(r.stdout+r.stderr)[-1000:])
        if q==3:check('volatile/Q3/dead-sum-eliminated','Nat64_Add' not in (w/'smoke.fm').read_text())
    counts={k:sum(r[k] for r in results.values()) for k in ['passed','failed','skipped']};data=dict(step='Build42.2/A',counts=counts,results=results,commands=commands,artifact=str(out),scope='Focused code generation and production passes, not full world acceptance')
    encoded=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Build42.2 dead expressions',counts,'artifacts',out);return int(bool(counts['failed']))
if __name__=='__main__':raise SystemExit(main())
