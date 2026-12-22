#!/usr/bin/env python3
# datatype-layout.py: Real lazy DataType layout publication and domain
# lifecycle controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Real lazy DataType layout publication and domain lifecycle controls."""
# Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import hashlib
from string import Template
import sys
import tempfile
import time
from native_test_toolchain import box_representation, cc_command, cxx_command, source_calling_flag
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from process_runner import run_bounded


def main():
    root, src = (Path(a).resolve() for a in sys.argv[1:3])
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='datatype-layout-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='')
    input_hashes = {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in
                    [Path(__file__), src/'modernization/tests/datatype-layout.as',
                     src/'modernization/tests/datatype-layout-forward.as',
                     src/'modernization/tests/datatype-covariant-layout.as',
                     src/'modernization/tests/datatype-layout-machine.as',
                     src/'lib/axllib/src/machine-new.as']}
    results = {}; commands = []; start = time.monotonic()
    def check(name, okay):
        results[name] = dict(passed=int(okay), failed=int(not okay), skipped=0, incomplete=0)
        if not okay: print('FAIL: '+name, flush=True)
        return okay
    def run(work, name, argv):
        argv = list(map(str, argv)); tick = time.monotonic()
        try: p = run_bounded(argv, cwd=work, env=env, timeout=90)
        except (OSError,subprocess.TimeoutExpired) as error:
            p=subprocess.CompletedProcess(argv,125,b'',str(error).encode())
        (work/(name+'.out')).write_bytes(p.stdout)
        (work/(name+'.err')).write_bytes(p.stderr)
        commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode, seconds=time.monotonic()-tick))
        return p
    symbols = run(out, 'symbols', ['nm', '-g', root/'lib/libfoam.a']).stdout.decode()
    def runtime(name):
        matches = re.findall(r'\b_?(G_\w+_'+name+r')$', symbols, re.M)
        if len(matches) != 1: raise ValueError('missing/ambiguous runtime '+name)
        return matches[0]
    common = {n: runtime(n) for n in ('domainWithLayout_BANG_', 'domainLayout',
                                     'domainMakeDummy', 'domainFill_BANG_', 'domainResolve_BANG_')}
    box = '2' if box_representation(symbols) == 'NanBox' else '1'
    for q in (0, 3):
        work = out/('Q'+str(q)); work.mkdir()
        shutil.copyfile(src/'modernization/tests/datatype-layout-forward.as', work/'forward.as')
        p = run(work, 'forward', [root/'bin/aldor', '-Q'+str(q), source_calling_flag(), '-Qno-inline',
                                 '-Wcheck', '-Fao', '-Fc', 'forward.as'])
        # Existing -Wcheck diagnoses a nonconstant Type-valued result. Retain
        # and verify that specific diagnostic rather than hiding all warnings.
        if not check('Q%d/forward-generation'%q, p.returncode == 0 and not p.stderr and
                     p.stdout.count(b'(Warning)')==1 and b'(Error)' not in p.stdout and
                     b'Function returns a domain that might not be constant' in p.stdout): continue
        p = run(work, 'forward-C99', cc_command()+['-std=c99','-pedantic-errors','-O2',
            '-DFOAM_BOX_REP='+box,'-I'+str(root/'include'),'-c','forward.c','-o','forward.o'])
        if not check('Q%d/forward-C99'%q, p.returncode == 0 and not p.stdout and not p.stderr): continue
        shutil.copyfile(src/'modernization/tests/datatype-layout.as', work/'layout.as')
        p = run(work, 'generate', [root/'bin/aldor', '-Q'+str(q), source_calling_flag(), '-Fao', '-Ffm', '-Fc', 'layout.as'])
        if not check('Q%d/generation'%q, p.returncode == 0 and not p.stdout and not p.stderr): continue
        code = (work/'layout.c').read_text()
        def symbol(name):
            matches = re.findall(r'^extern \w+ (G_\w+_'+name+r');', code, re.M)
            if len(matches) != 1: raise ValueError('missing/ambiguous generated '+name)
            return matches[0]
        names = dict(common, init=symbol('layout'), counter=symbol('layout__initialisatio\w*'),
                     ordinary=symbol('OrdinaryLayout'))
        names.update({n: symbol(n+r'\w*') for n in ('WideLayout', 'SmallLayout', 'GenericLayout', 'AliasLayout', 'ForwardFloat', 'AliasFloat', 'ForwardBox', 'AliasBox')})
        names['declarations'] = ','.join(common.values())
        (work/'driver.c').write_text(Template(r'''#include "layout.c"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern unsigned long stoBytesAlloc;
extern FiClos $declarations;
extern int INIT__0_forward(void);
static unsigned checks;
#define CHECK(x) do { ++checks; if(!(x)){fprintf(stderr,"FAIL %u: %s\n",checks,#x);return 1;} } while(0)
static FiWord c0(FiClos c) {return ((FiWord(*)(FiEnv))c->prog->fun)(c->env);}
static FiWord c1(FiClos c, FiWord x) {return ((FiWord(*)(FiEnv,FiWord))c->prog->fun)(c->env,x);}
static FiWord c2(FiClos c, FiWord x, FiWord y) {return ((FiWord(*)(FiEnv,FiWord,FiWord))c->prog->fun)(c->env,x,y);}
static FiWord failure(FiEnv e,FiWord message,FiWord unused) {
    (void)e;(void)unused; fprintf(stderr,"%s\n",(const char*)message); exit(2);
}
static struct _FiProg failureProg={(FiFun)failure,0,0,0};
static struct _FiClos failureClos={0,&failureProg};
/* Diagnostic-only prefix view; production accesses live in runtime.as. */
static FiWord reserved(FiWord d) {FiWord dv,code;memcpy(&dv,(void*)d,sizeof dv);memcpy(&code,(char*)dv+2*sizeof(FiWord),sizeof code);return code;}
int main(int argc,char **argv) {
    FiWord d,ordinary; unsigned long before;
    fiInitialiseFpu(); INIT__0_forward(); INIT__0_layout(); ((void(*)(FiEnv))$init->prog->fun)($init->env);
    CHECK(c0($counter)==0);
    CHECK(c1($domainLayout,$WideLayout)==1115);
    CHECK(c1($domainLayout,$SmallLayout)==1114);
    CHECK(c1($domainLayout,$GenericLayout)==1288);
    CHECK(c1($domainLayout,$AliasLayout)==1288);
    CHECK($GenericLayout!=$AliasLayout);
    CHECK($ForwardFloat==$AliasFloat);
    CHECK(c1($domainLayout,$ForwardFloat)==1031);
    CHECK(c1($domainLayout,$AliasFloat)==1031);
    CHECK($ForwardBox==$AliasBox && reserved($AliasBox)==1119);
    CHECK(c0($counter)==0);
    ordinary=$ordinary; CHECK(reserved(ordinary)==1288);
    CHECK(c1($domainLayout,ordinary)==1288);
    if(argc>1) {
        /* This C driver has no Aldor main to install the language handler. */
        fiThreadState.exceptionHandlers[0]=&failureClos;
        if(!strcmp(argv[1],"missing")) c1($domainLayout,c2($domainWithLayout_BANG_,c0($domainMakeDummy),(FiWord)(FiSInt)-1288));
        if(!strcmp(argv[1],"invalid")) c2($domainWithLayout_BANG_,ordinary,0);
        if(!strcmp(argv[1],"conflict")) c2($domainWithLayout_BANG_,$WideLayout,1114);
        if(!strcmp(argv[1],"Box")) c1($domainLayout,$AliasBox);
        return 9;
    }
    d=c0($domainMakeDummy);
    CHECK(c2($domainWithLayout_BANG_,d,(FiWord)(FiSInt)-1288)==d);
    CHECK(reserved(d)==0);
    CHECK(c2($domainWithLayout_BANG_,d,1115)==d);
    c2($domainResolve_BANG_,d,c0($domainMakeDummy)); CHECK(c1($domainLayout,d)==1115);
    c2($domainFill_BANG_,d,$WideLayout); CHECK(c1($domainLayout,d)==1115);
    CHECK(c0($counter)==0);
    before=stoBytesAlloc;
    for(int i=0;i<1000;++i) CHECK(c1($domainLayout,$WideLayout)==1115);
    CHECK(stoBytesAlloc==before);
    CHECK(c2($domainWithLayout_BANG_,$WideLayout,1115)==$WideLayout);
    CHECK(stoBytesAlloc==before);
    fiStoForceGC(); CHECK(c1($domainLayout,d)==1115);
    printf("LAYOUT PASS checks=%u steady=0\n",checks); return 0;
}
''').substitute(names))
        p = run(work, 'compile', cc_command()+['-std=c99', '-pedantic-errors', '-O2', '-DFOAM_BOX_REP='+box, '-I'+str(root/'include'), '-c', 'driver.c', '-o', 'driver.o'])
        if not check('Q%d/C99'%q, p.returncode == 0 and not p.stdout and not p.stderr): continue
        p = run(work, 'link', cxx_command()+['driver.o', 'forward.o', root/'lib/libaxllib.a', root/'lib/libfoam.a', root/'lib/libfoamlib.a', '-lm', '-o', 'program'])
        if not check('Q%d/link'%q, p.returncode == 0 and not p.stdout and not p.stderr): continue
        p = run(work, 'execute', [work/'program'])
        check('Q%d/native'%q, p.returncode == 0 and bool(re.fullmatch(rb'LAYOUT PASS checks=1023 steady=0\n', p.stdout)) and not p.stderr)
        for negative in ('missing', 'invalid', 'conflict', 'Box'):
            p = run(work, negative, [work/'program', negative])
            check('Q%d/reject-%s'%(q,negative), p.returncode == 2 and b'DataType scalar layout' in p.stderr and not p.stdout)
        covariance = out/('covariance-Q'+str(q)); covariance.mkdir()
        shutil.copyfile(src/'modernization/tests/datatype-covariant-layout.as', covariance/'covariance.as')
        p = run(covariance, 'generate', [root/'bin/aldor', '-Q'+str(q), source_calling_flag(), '-Qno-inline', '-Wcheck', '-Fao', '-Ffm', '-Fc', 'covariance.as'])
        if check('Q%d/covariance/generation'%q, p.returncode == 0 and not p.stdout and not p.stderr):
            interpreted = covariance/'interpreted'; interpreted.mkdir()
            shutil.copyfile(covariance/'covariance.as', interpreted/'covariance.as')
            p = run(interpreted, 'execute', [root/'bin/aldor', '-Q'+str(q), '-Qno-inline', '-Ginterp', 'covariance.as'])
            check('Q%d/covariance/interpreter'%q, p.returncode == 0 and p.stdout == b'COVARIANT LAYOUT PASS\n' and not p.stderr)
            native = covariance/'native'; native.mkdir()
            shutil.copyfile(covariance/'covariance.as', native/'covariance.as')
            p = run(native, 'build', [root/'bin/aldor', '-Q'+str(q), source_calling_flag(), '-Qno-inline',
                '-Ccc='+cc_command()[0], '-Cargs='+shlex.join(cc_command()[1:]+['-std=c99','-pedantic-errors','-DFOAM_BOX_REP='+box]),
                '-laxllib', '-Fx=program', 'covariance.as'])
            if check('Q%d/covariance/native-build'%q, p.returncode == 0 and not p.stdout and not p.stderr):
                p = run(native, 'execute', [native/'program'])
                check('Q%d/covariance/native'%q, p.returncode == 0 and p.stdout == b'COVARIANT LAYOUT PASS\n' and not p.stderr)
    # Installed old machine descriptors have no layout and cannot detect an
    # incorrect new Generic stamp. Generate the real bootstrap source afresh.
    fresh = out/'fresh-machine'; fresh.mkdir()
    p = run(fresh, 'extract', [root/'bin/uniar', 'x', root/'lib/libaxllib.al',
                              'basic.ao', 'lang.ao', 'machine.ao'])
    if check('fresh-machine/interface-extraction', p.returncode == 0 and not p.stdout and not p.stderr):
        shutil.copyfile(src/'lib/axllib/src/machine-new.as', fresh/'machine-new.as')
        shutil.copyfile(src/'modernization/tests/datatype-layout-machine.as', fresh/'client.as')
        p = run(fresh, 'generate', [root/'bin/aldor', '-Q3', '-Qinline-all', '-Wcheck',
                                   '-Fao', '-Ffm', '-Fc', '-laxllib', 'machine-new.as'])
        if check('fresh-machine/generation', p.returncode == 0 and not p.stdout and not p.stderr):
            p = run(fresh, 'client', [root/'bin/aldor', '-Q0', '-Qno-inline', '-Wcheck',
                                     '-Fao', '-Ffm', '-Fc', '-laxllib', 'client.as'])
            if check('fresh-machine/client', p.returncode == 0 and not p.stdout and not p.stderr):
                code = (fresh/'client.c').read_text()
                def generated(pattern):
                    matches = re.findall(pattern, code, re.M)
                    if len(matches) != 1: raise ValueError('missing/ambiguous fresh-machine symbol '+pattern)
                    return matches[0]
                names = dict(init=generated(r'^extern FiClos (G_\w+_client);'),
                             echo=generated(r'^extern FiClos (G_\w+_client__machineEcho\w*);'),
                             byte_echo=generated(r'^extern FiClos (G_\w+_client__machineByteE\w*);'),
                             runtime=generated(r'^static FiClos \*(pG_\w+_runtime);'))
                initializers = re.findall(r'^(INIT__0_\w+)\(void\)', (fresh/'machine-new.c').read_text(), re.M)
                if len(initializers) != 1: raise ValueError('ambiguous fresh-machine initializer')
                names['machine_init'] = initializers[0]
                (fresh/'driver.c').write_text(Template(r'''#include "client.c"
#include <stdio.h>
#include <stdlib.h>
extern int $machine_init(void);
static FiWord failure(FiEnv e,FiWord m,FiWord u) {
    (void)e;(void)u;fprintf(stderr,"%s\n",(const char*)m);exit(2);
}
static struct _FiProg failureProg={(FiFun)failure,0,0,0};
static struct _FiClos failureClos={0,&failureProg};
int main(void) {
    FiBits128 x={UINT64_C(81985529216486895),UINT64_C(18364758544493064720)}, y;
    fiInitialiseFpu(); $machine_init(); INIT__0_client();
    fiCall0(void,(*$runtime)); fiThreadState.exceptionHandlers[0]=&failureClos;
    ((void(*)(FiEnv))$init->prog->fun)($init->env);
    y=((FiBits128(*)(FiEnv,FiBits128))$echo->prog->fun)($echo->env,x);
    if(y.lo!=x.lo || y.hi!=x.hi) {fputs("wide machine value changed\n",stderr);return 1;}
    if(((FiBits8(*)(FiEnv,FiBits8))$byte_echo->prog->fun)($byte_echo->env,253)!=253) {
        fputs("narrow machine value changed\n",stderr);return 1;
    }
    puts("FRESH MACHINE VALUE PASS");return 0;
}
''').substitute(names))
                built = True
                for stem in ('machine-new', 'driver'):
                    p = run(fresh, stem+'-C99', cc_command()+['-std=c99','-pedantic-errors','-O2',
                        '-DFOAM_BOX_REP='+box,'-I'+str(root/'include'),'-c',stem+'.c','-o',stem+'.o'])
                    built = check('fresh-machine/'+stem+'-C99', p.returncode == 0 and not p.stdout and not p.stderr) and built
                if built:
                    p = run(fresh, 'link', cxx_command()+['machine-new.o','driver.o',root/'lib/libaxllib.a',
                        root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','program'])
                    if check('fresh-machine/link', p.returncode == 0 and not p.stdout and not p.stderr):
                        p = run(fresh, 'execute', [fresh/'program'])
                        check('fresh-machine/native', p.returncode == 0 and not p.stderr and
                              p.stdout == b'FRESH MACHINE PASS\nFRESH MACHINE VALUE PASS\n')
    totals = {k:sum(v[f] for v in results.values()) for k,f in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped'),('INCOMPLETE','incomplete')]}
    report=dict(results=results,totals=totals,commands=commands,input_sha256=input_hashes,seconds=time.monotonic()-start,artifact_dir=str(out),
                compiler_sha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest(),
                runtime_sha256=hashlib.sha256((root/'lib/libfoam.a').read_bytes()).hexdigest())
    text=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('DataType layout: '+' '.join('%s=%d'%x for x in totals.items())+'; evidence '+str(out))
    return int(bool(totals['FAIL'] or totals['INCOMPLETE']))


if __name__ == '__main__': sys.exit(main())
