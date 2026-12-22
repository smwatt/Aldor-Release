#!/usr/bin/env python3
# foam-self-tail-regression.py: Opt-in FOAM self-tail pass: differential
# execution and stack instrumentation.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Opt-in FOAM self-tail pass: differential execution and stack instrumentation."""
import argparse,importlib.util,json,os,re,shutil,subprocess,tempfile,time
from pathlib import Path
from native_test_toolchain import sbcl_path

def main():
    ap=argparse.ArgumentParser();ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);a=ap.parse_args()
    root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='foam-self-tail-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH']);env.pop('ALDOR_FINT_TAIL_STATS',None)
    spec=importlib.util.spec_from_file_location('fixtures',src/'modernization/tests/foam-self-tail-fixtures.py');fx=importlib.util.module_from_spec(spec);spec.loader.exec_module(fx)
    results={};commands=[];measurements={};aldor=root/'bin/aldor'
    def run(w,name,argv):
        t=time.monotonic();p=subprocess.run(list(map(str,argv)),cwd=w,env=env,capture_output=True,text=True,timeout=120)
        (w/(name+'.out')).write_text(p.stdout);(w/(name+'.err')).write_text(p.stderr)
        commands.append(dict(argv=list(map(str,argv)),cwd=str(w),rc=p.returncode,seconds=time.monotonic()-t))
        clean=p.returncode==0 and not any(x in p.stdout+p.stderr for x in ('(Error)','(Fatal Error)','Program fault','warning:','error:'))
        return clean,p
    def record(name,ok):results[name]=None if ok is None else bool(ok);print(name+': '+('SKIP' if ok is None else 'PASS' if ok else 'FAIL'),flush=True)
    accepted=('direct','temp','branches','swap','effects','void','multi','closed','zero-arity','fluid-read','callee-fluid','cast','dfloat-rec-word','gb-rec-word','signed-widen','unsigned-widen','word-roundtrip')
    rejected=('lexical-closed','converted','fluid-bind','fluid-store','escape','protected','different-env','non-tail')
    for kind in accepted+rejected:
        for mode in ('off','on'):
            w=out/(kind+'-'+mode);w.mkdir();(w/'smoke.fm').write_text(fx.fixture(kind,1 if kind=='different-env' else 100))
            flags=['-Q0','-Qself-tail' if mode=='on' else '-Qno-self-tail']
            ok,p=run(w,'transform',[aldor,*flags,'-Ffm=changed.fm','smoke.fm'])
            transformed=(w/'changed.fm').read_text() if (w/'changed.fm').exists() else ''
            changed='selfTail' in transformed or (kind=='zero-arity' and '(Goto ' in transformed)
            record(kind+'/'+mode+'/selection',ok and not p.stderr and changed==(mode=='on' and kind in accepted))
            if not ok:continue
            shutil.copyfile(w/'changed.fm',w/'smoke.fm')
            ok,p=run(w,'interp',[aldor,'-Q0','-Ginterp','smoke.fm']);record(kind+'/'+mode+'/interpreter',ok and not p.stdout and not p.stderr)
            ok,p=run(w,'C',[aldor,'-Q0','-Fc','smoke.fm'])
            c=(w/'smoke.c').read_text() if (w/'smoke.c').exists() else ''
            clos=re.search(r'extern FiClos (G_\w+_smoke);',c);ans=re.search(r'extern FiSInt (G_\w+_answer);',c);init=re.search(r'\b(INIT__0_\w+)\(void\)',c)
            native=ok and not p.stderr and bool(clos and ans and init)
            if native:
                (w/'driver.c').write_text('#include "smoke.c"\n#include <stdio.h>\nint main(void) { '+init[1]+'(); ((void (*)(FiEnv))'+clos[1]+'->prog->fun)('+clos[1]+'->env); if ('+ans[1]+' != 42) return 1; puts("PASS"); return 0; }\n')
                native,p=run(w,'compile',['/usr/bin/clang','-std=c99','-pedantic-errors','-O0','-fno-optimize-sibling-calls','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'])
                if native:native,p=run(w,'link',['/usr/bin/clang++','driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','driver'])
                if native:native,p=run(w,'native',[w/'driver']);native=native and p.stdout=='PASS\n' and not p.stderr
            record(kind+'/'+mode+'/C99',native)
            if mode=='on' and kind in rejected:
                record(kind+'/unchanged-C',c==(out/(kind+'-off')/'smoke.c').read_text())
                record(kind+'/unchanged-native-object',native and (w/'driver.o').read_bytes()==(out/(kind+'-off')/'driver.o').read_bytes())
            if native:measurements[kind+'/'+mode]=dict(C_bytes=(w/'smoke.c').stat().st_size,executable_bytes=(w/'driver').stat().st_size)
    # Raw FOAM bypasses other optimizers: this isolates option precedence.
    selections=[(['-Q'+str(i)],i>0) for i in range(10)]+[
        (['-O'],True),(['-Q0','-Qself-tail'],True),(['-Qself-tail','-Q0'],True),
        (['-Qno-self-tail','-Q2'],False),(['-Q2','-Qno-self-tail'],False),
        (['-Qno-self-tail','-O'],False),(['-O','-Qno-self-tail'],False)]
    for i,(flags,enabled) in enumerate(selections):
        w=out/('options-'+str(i));w.mkdir();(w/'smoke.fm').write_text(fx.fixture('temp'))
        ok,p=run(w,'transform',[aldor,*flags,'-Ffm=changed.fm','smoke.fm'])
        text=(w/'changed.fm').read_text() if (w/'changed.fm').exists() else ''
        record('options/'+','.join(flags),ok and ('selfTail' in text)==enabled)
        if enabled and ok:
            shutil.copyfile(w/'changed.fm',w/'smoke.fm')
            ok,p=run(w,'repeat',[aldor,*flags,'-Ffm=again.fm','smoke.fm'])
            record('repeat/'+str(i),ok and (w/'again.fm').read_text()==text)
    # Invalid or unestablished implicit conversions must not become gotos.
    for kind,value in [('incompatible','(Clos (Env 1) (Const 1))'),('narrow-implicit','(HInt -32768)'),('wide-implicit','(Int128 1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0)')]:
        w=out/kind;w.mkdir();text=fx.fixture('temp').replace('(BCall SIntNext (Par 1))',value)
        (w/'smoke.fm').write_text(text)
        ok,p=run(w,'transform',[aldor,'-Q1','-Ffm=changed.fm','smoke.fm'])
        record(kind+'/rejected',ok and 'selfTail' not in (w/'changed.fm').read_text())
    # Isolate FOAM loop conversion from both N3V2 C lowering and C's own
    # sibling-call pass. The full-world profile still applies to the value
    # controls above/below; the independent musttail gates audit N3V2 branches.
    if os.uname().machine=="arm64" and Path("/usr/bin/otool").exists():
        for kind in ('temp','non-tail'):
            for mode in ('off','on'):
                original=out/(kind+'-'+mode)
                w=original/'legacy-assembly';w.mkdir()
                shutil.copyfile(original/'smoke.fm',w/'smoke.fm')
                shutil.copyfile(original/'driver.c',w/'driver.c')
                ok,p=run(w,'legacy-C',[aldor,'-Q0','-Qno-musttail','-Fc','smoke.fm'])
                ok=ok and 'CFU1_' not in (w/'smoke.c').read_text()
                if ok:ok,p=run(w,'optimized-compile',['/usr/bin/clang','-std=c99','-O2','-fno-inline','-fno-optimize-sibling-calls','-I'+str(root/'include'),'-c','driver.c','-o','optimized.o'])
                if ok:ok,p=run(w,'optimized-disassembly',['/usr/bin/otool','-tvV','optimized.o'])
                if ok:
                    body=re.search(r'_CF1_recur:\n(.*?)(?=^\w[^\n]*:\n|\Z)',p.stdout,re.M|re.S)
                    has_call=bool(body and re.search(r'\tbl\t_CF1_recur(?:\n|[ \t])',body[1]))
                    ok=bool(body) and has_call==(kind=='non-tail' or mode=='off')
                record(kind+'/'+mode+'/optimized-machine-code',ok)
            if kind=='non-tail':
                record('non-tail/unchanged-optimized-object',(out/(kind+'-off')/'legacy-assembly/optimized.o').read_bytes()==(out/(kind+'-on')/'legacy-assembly/optimized.o').read_bytes())
    else:record("optimized-arm64/availability",None)
    for stem,expected in (('tuple2',(src/'lib/axllib/testout/tuple2.out').read_text()),('foam-self-tail-library','-1.25\n'),('foam-tail-boundaries','42\n1\n2\n3\n42\n3\ninner-finally\nouter-finally\n17\n11,22\n'),('foam-tail-fluid-exn','1\n77\nfinally\n88\n')):
        for mode in ('off','on'):
            w=out/(stem+'-'+mode);w.mkdir();shutil.copyfile(src/'lib/axllib/test/tuple2.as' if stem=='tuple2' else src/'modernization/tests'/(stem+'.as'),w/'test.as')
            flags=['-Q3','-Qno-inline','-Qself-tail' if mode=='on' else '-Qno-self-tail']
            ok,p=run(w,'interp',[aldor,*flags,'-ginterp','test.as'])
            record(stem+'/'+mode+'/interpreter',ok and p.stdout==expected and not p.stderr)
            ok,p=run(w,'native-build',[aldor,*flags,'-Fx=test','-laldor' if stem=='foam-self-tail-library' else '-laxllib','test.as'])
            if ok:ok,p=run(w,'native',[w/'test'])
            record(stem+'/'+mode+'/C99',ok and p.stdout==expected and not p.stderr)
            if stem=='foam-tail-boundaries':
                # These activations own fluid restoration and must survive.
                # A promoted interpreted callee should use the interpreter's
                # direct path, not recurse through an unnecessary native bridge.
                # Keep both profiles at the original 1,000-deep workload.
                for profile, option in (('legacy','-Qno-musttail'),('n3v2','-Qmusttail')):
                    control=w/profile;control.mkdir()
                    shutil.copyfile(w/'test.as',control/'test.as')
                    env['ALDOR_FINT_TAIL_STATS']='1'
                    ok,p=run(control,profile+'-cleanup-depth',[aldor,*flags,option,'-ginterp','test.as'])
                    env.pop('ALDOR_FINT_TAIL_STATS')
                    stat=re.search(r'FINT tail transfers=(\d+) max-frames=(\d+) native-span=(\d+)',p.stderr)
                    record(stem+'/'+mode+'/'+profile+'-1000/interpreter',
                           ok and p.stdout==expected and stat is not None and int(stat[2])>=1000)
                    if stat:
                        measurements[stem+'/'+mode+'/'+profile]=dict(
                            transfers=int(stat[1]),frames=int(stat[2]),native_span=int(stat[3]))
    # Execute the very same on/off FOAM through the production Lisp runtimes.
    for kind in ('direct','temp','branches','swap','effects','multi','closed','dfloat-rec-word','gb-rec-word','signed-widen','unsigned-widen','word-roundtrip','lexical-closed'):
        for mode in ('off','on'):
            w=out/(kind+'-'+mode)
            for backend,option,suffix,runtime,binary in (('SBCL','-Scommon','lsp','foam_l.lsp','sbcl'),('Guile','-Sscheme','scm','foam_s.scm','guile')):
                if not shutil.which(binary):
                    record(kind+'/'+mode+'/'+backend,False if os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+('LISP' if backend=='SBCL' else 'SCHEME'))=='1' else None)
                    continue
                ok,p=run(w,backend+'-generate',[aldor,'-Q0',option,'-Flsp=smoke.'+suffix,'smoke.fm'])
                path=src/'aldor/lib/libfoam'/runtime
                filename = sbcl_path if backend == 'SBCL' else str
                text=f'(load {json.dumps(filename(path))})\n(load {json.dumps(filename(w/("smoke."+suffix)))})\n'
                if backend=='SBCL':
                    text+='(in-package "FOAM-USER")\n(|CCall| |G-smoke|)\n(assert (= |G-answer| 42))\n(format t "SELF-TAIL PASS~%")\n'
                    argv=[binary,'--noinform','--script','driver.'+suffix]
                else:
                    text+='(|CCall| |G-smoke|)\n(if (= |G-answer| 42) (display "SELF-TAIL PASS\\n") (error "wrong result"))\n'
                    argv=[binary,'--no-auto-compile','-s',w/('driver.'+suffix)]
                (w/('driver.'+suffix)).write_text(text)
                if ok:ok,p=run(w,backend+'-execute',argv)
                record(kind+'/'+mode+'/'+backend,ok and 'SELF-TAIL PASS' in p.stdout)
    # Deep controls are transformed first, then run by existing backends at Q0.
    # Interpreter frame counters and native entry hooks are diagnostics only.
    for n in (100,1000000):
        w=out/('deep-'+str(n));w.mkdir();(w/'smoke.fm').write_text(fx.fixture('temp',n))
        ok,p=run(w,'transform',[aldor,'-Q0','-Qself-tail','-Ffm=changed.fm','smoke.fm'])
        if ok:shutil.copyfile(w/'changed.fm',w/'smoke.fm')
        env['ALDOR_FINT_TAIL_STATS']='1'
        start=time.monotonic();ok,p=run(w,'interp',[aldor,'-Q0','-Ginterp','smoke.fm'])
        env.pop('ALDOR_FINT_TAIL_STATS')
        stats=re.search(r'FINT tail transfers=(\d+) max-frames=(\d+) native-span=(\d+)',p.stderr)
        record('deep/'+str(n)+'/interpreter',ok and not p.stdout and bool(stats) and int(stats[1])==0)
        measurements['interp/'+str(n)]=dict(seconds=time.monotonic()-start,transfers=int(stats[1]) if stats else None,frames=int(stats[2]) if stats else None,native_span=int(stats[3]) if stats else None)
        ok,p=run(w,'C',[aldor,'-Q0','-Fc','smoke.fm'])
        c=(w/'smoke.c').read_text();cl=re.search(r'extern FiClos (G_\w+_smoke);',c)[1];an=re.search(r'extern FiSInt (G_\w+_answer);',c)[1];ini=re.search(r'\b(INIT__0_\w+)\(void\)',c)[1]
        driver='''#include "smoke.c"
#include <stdio.h>
#include <stdint.h>
#include <time.h>
static unsigned depth, peak; static uintptr_t lo=UINTPTR_MAX,hi; static unsigned long entries;
__attribute__((no_instrument_function)) void __cyg_profile_func_enter(void *f,void *c) { volatile char marker; uintptr_t p=(uintptr_t)&marker; (void)f;(void)c; ++depth; ++entries; if(depth>peak)peak=depth; if(p<lo)lo=p;if(p>hi)hi=p; }
__attribute__((no_instrument_function)) void __cyg_profile_func_exit(void *f,void *c) {(void)f;(void)c;--depth;}
int main(void) { clock_t start; double cpu; INIT(); start=clock(); ((void (*)(FiEnv))CLOS->prog->fun)(CLOS->env); cpu=(double)(clock()-start)/CLOCKS_PER_SEC; if(ANSWER!=42)return 1; printf("%u %lu %lu %.9f\\n",peak,entries,(unsigned long)(hi-lo),cpu);return 0;}
'''.replace('INIT()',ini+'()').replace('CLOS',cl).replace('ANSWER',an)
        (w/'driver.c').write_text(driver)
        ok,p=run(w,'compile',['/usr/bin/clang','-std=c99','-pedantic-errors','-O0','-fno-optimize-sibling-calls','-finstrument-functions','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'])
        if ok:ok,p=run(w,'link',['/usr/bin/clang++','driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','driver'])
        if ok:
            start=time.monotonic();ok,p=run(w,'native',[w/'driver']);elapsed=time.monotonic()-start
            m=re.fullmatch(r'(\d+) (\d+) (\d+) ([0-9.]+)\n',p.stdout)
            if m:measurements['native/'+str(n)]=dict(depth=int(m[1]),entries=int(m[2]),span=int(m[3]),cpu_seconds=float(m[4]),seconds=elapsed,C_bytes=(w/'smoke.c').stat().st_size,executable_bytes=(w/'driver').stat().st_size)
            ok=ok and bool(m) and not p.stderr
        record('deep/'+str(n)+'/native',ok)
    record('deep/bounded-FOAM-stack',measurements['interp/100']['frames']==measurements['interp/1000000']['frames'])
    v=[measurements.get('native/'+str(n)) for n in (100,1000000)]
    record('deep/bounded-native-stack',all(v) and all(v[0][k]==v[1][k] for k in ('depth','entries')) and all(x['span']<4096 for x in v))
    report=dict(results=results,commands=commands,measurements=measurements,artifact_dir=str(out))
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(f'FOAM self-tail: PASS={sum(v is True for v in results.values())} FAIL={sum(v is False for v in results.values())} SKIP={sum(v is None for v in results.values())}');print('Artifacts: '+str(out))
    return int(any(v is False for v in results.values()))
if __name__=='__main__':raise SystemExit(main())
