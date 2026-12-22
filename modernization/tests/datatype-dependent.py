#!/usr/bin/env python3
# datatype-dependent.py: Separately compiled scalar C/D bodies; no cross-AO
# inlining.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Separately compiled scalar C/D bodies; no cross-AO inlining."""
# Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import hashlib
from string import Template
import sys
import tempfile
import time
from native_test_toolchain import CYGWIN, box_representation, cc_command, cxx_command, source_calling_flag
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from process_runner import run_bounded

NEGATIVE = {
    'independent-typed-entry': ('bad(T:DataType,U:DataType,f:(T,U)->T,x:T,y:U):T == f(x,y);', 'independent runtime layouts'),
    'independent-captured-entry': ('bad(T:DataType,U:DataType):(T,U)->T == (x:T,y:U):T +-> x;', 'independent runtime layouts'),
    'foreign-call': ('bad(T:DataType,x:T):T == { import { ffi:T->T; } from Foreign C; ffi x; }', 'Runtime-dependent DataType foreign signatures'),
    'foreign-value': ('bad(T:DataType):T->T == { import { ffi:T->T; } from Foreign C; ffi; }', 'Runtime-dependent DataType foreign signatures'),
    'mutable-type-control': ('bad(T:DataType,U:DataType,x:T):T == { T:=U; x; }', 'must be constant'),
    'runtime-fluid': ('bad(T:DataType,x:T):T == { fluid y:T; y:=x; y; }', 'fluid payload wider than Word is unsupported'),
    'deferred-default': ('define DeferredDefaultData:Category == DataType with { id:%->%; default id(x:%):%==x; }', 'Runtime-dependent DataType default methods'),
    'semantic-result': ('bad(x:Int128):Alternate128 == identity(Int128,x);', 'requires an expression of type Alternate128'),
    'semantic-mapping': ('bad(x:Int128):Int128 == apply(Int128,(y:Alternate128):Alternate128 +-> y,x);', 'rejected because argument 2 did not match'),
    'erase-data-control': ('id(T:DataType,x:T):T==x; bad:(T:Type,x:T)->T == id;', 'context requires an expression of type'),
    'widen-ordinary-control': ('old(T:Type,x:T):T==x; bad:(T:DataType,x:T)->T == old;', 'context requires an expression of type'),
    'erase-control-argument': ('use(f:(T:Type,x:T)->T):()==(); bad():()==use(identity);', 'Argument 1 of'),
    'erase-control-result': ('bad():(T:Type,x:T)->T == identity;', 'context requires an expression of type'),
    'type-object-forward': ('f(T:Type):Boolean==true; bad:DataType->Boolean==f;', 'context requires an expression of type'),
    'type-object-reverse': ('f(T:DataType):Boolean==true; bad:Type->Boolean==f;', 'context requires an expression of type'),
    'category-domain-forward': ('define B:Category==with{sample:()->%;} define R:Category==B with{next:%->%;} f(T:B,x:T):T==x; bad:(U:R,y:U)->U==f;', 'context requires an expression of type'),
    'category-domain-reverse': ('define B:Category==with{sample:()->%;} define R:Category==B with{next:%->%;} f(T:R,x:T):T==x; bad:(U:B,y:U)->U==f;', 'context requires an expression of type'),
    'nondependent-domain-forward': ('define B:Category==with{sample:()->%;} define R:Category==B with{next:%->%;} f(T:B):Boolean==true; bad:R->Boolean==f;', 'context requires an expression of type'),
    'nondependent-domain-reverse': ('define B:Category==with{sample:()->%;} define R:Category==B with{next:%->%;} f(T:R):Boolean==true; bad:B->Boolean==f;', 'context requires an expression of type'),
    'second-domain-component': ('define B:Category==with{sample:()->%;} define R:Category==B with{next:%->%;} f(T:Type,U:B):Boolean==true; bad:(T:Type,U:R)->Boolean==f;', 'context requires an expression of type'),
    'dependent-binding-order': ('f(T:DataType,U:DataType,x:T,y:U):T==x; bad:(A:DataType,B:DataType,x:B,y:A)->A==f;', 'context requires an expression of type'),
    'dependent-argument-only': ('f(T:DataType,x:T):Boolean==true; bad:(U:Type,y:U)->Boolean==f;', 'context requires an expression of type'),
    'dependent-result-only': ('f(T:DataType):T==error "unreachable"; bad:(U:Type)->U==f;', 'context requires an expression of type'),
    'intrinsic-not-Type': ('use(T:Type):()==(); bad():()==use(Int128);', 'Argument 1 of'),
    'covariance-reverse': ('f():DataType==Int128; bad:()->Type==f;', 'context requires an expression of type'),
    'category-kind-forward': ('define O:Category==with{id:%->%;} define D:Category==DataType with{id:%->%;} f(T:O,x:T):T==x; bad:(U:D,y:U)->U==f;', 'context requires an expression of type'),
    'category-kind-reverse': ('define O:Category==with{id:%->%;} define D:Category==DataType with{id:%->%;} f(T:D,x:T):T==x; bad:(U:O,y:U)->U==f;', 'context requires an expression of type'),
}
NATIVE_OUTPUT = re.compile(rb'DEPENDENT PASS checks=(144159) setup=([1-9][0-9]*) steady=0 modules=([0-9]+) first_closures=([0-9]+) transfer_words=([0-9]+) first_large_results=([0-9]+)\n')


def main():
    root,src=(Path(a).resolve() for a in sys.argv[1:3])
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='datatype-dependent-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='')
    commands=[]; results={}; allocations={}; start=time.monotonic()
    inputs=[Path(__file__),*[src/'modernization/tests'/name for name in (
        'datatype-int128.as','datatype-dependent.as','datatype-dependent-client.as','datatype-dependent-execution.as',
        'datatype-dependent-bridge.as','datatype-dependent-bridge.cpp','datatype-capture.c')]]
    input_hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    def check(name,okay):
        results[name]=dict(passed=int(okay),failed=int(not okay),skipped=0,incomplete=0)
        if not okay: print('FAIL: '+name,flush=True)
        return okay
    def run(work,name,argv):
        argv=list(map(str,argv));tick=time.monotonic()
        try: p=run_bounded(argv,cwd=work,env=env,timeout=90)
        except (OSError,subprocess.TimeoutExpired) as error:
            p=subprocess.CompletedProcess(argv,125,b'',str(error).encode())
        (work/(name+'.out')).write_bytes(p.stdout);(work/(name+'.err')).write_bytes(p.stderr)
        commands.append(dict(argv=argv,cwd=str(work),exit=p.returncode,seconds=time.monotonic()-tick))
        match=NATIVE_OUTPUT.fullmatch(p.stdout) if name=='native' else None
        if match:
            allocations[str(work.relative_to(out))]=dict(zip(('assertions','setup_bytes','module_bytes','first_closure_setup_bytes','transfer_capacity_words','first_large_results_setup_bytes'),map(int,match.groups())),steady_managed_bytes=0)
        return p
    symbols=run(out,'runtime-symbols',['nm','-g',root/'lib/libfoam.a']).stdout
    box='2' if box_representation(symbols.decode()) == 'NanBox' else '1'
    # Exercise the header entry capture directly: register-only reception,
    # mode-zero overflow, all small buffered extents and the general fallback.
    capture=run(out,'capture-compile',cc_command()+['-std=c99','-pedantic-errors','-O2',
        '-DFOAM_BOX_REP='+box,'-I'+str(root/'include'),'-c',
        src/'modernization/tests/datatype-capture.c','-o','capture.o'])
    if check('capture/C99',capture.returncode==0 and not capture.stdout and not capture.stderr):
        capture=run(out,'capture-link',cxx_command()+['capture.o',root/'lib/libfoam.a',
            root/'lib/libfoamlib.a','-lm','-o','capture-program'])
        if check('capture/link',capture.returncode==0 and not capture.stdout and not capture.stderr):
            capture=run(out,'capture-native',[out/'capture-program'])
            check('capture/native',capture.returncode==0 and
                  re.fullmatch(rb'DATATYPE-CAPTURE PASS checks=[1-9][0-9]*\n',capture.stdout) is not None and not capture.stderr)
            for count,mode in [(2,1),(2,5),(3,3),(-1,0)]:
                capture=run(out,'capture-reject-%d-%d'%(count,mode),[out/'capture-program',count,mode])
                check('capture/reject/%d/%d'%(count,mode),capture.returncode!=0 and
                      b'invalid DataType incoming transfer extent' in capture.stderr)
    for q in (0,3):
        work=out/('Q'+str(q));work.mkdir();okay=True
        for stem,fixture in [('provider','datatype-int128.as'),('dependent','datatype-dependent.as'),('client','datatype-dependent-client.as')]:
            shutil.copyfile(src/'modernization/tests'/fixture,work/(stem+'.as'))
            if stem=='dependent':
                # One real body crosses the fixed/expandable-area boundary
                # with wide values, while its narrow instantiation stays fixed.
                with (work/'dependent.as').open('a') as f:
                    f.write('\nlastValue(T:DataType,'+','.join('x%d:T'%i for i in range(51))+'):T == x50;\n')
                    f.write('\nmakeGetter(T:DataType,f:()->T):()->T == ():T +-> f();\n')
                    f.write('\nordinaryWrapper(T:Type,x:T):T == identity(T,x);\n')
                    f.write('\nrepeatResults(T:DataType,x:T):('+','.join(['T']*51)+') == ('+','.join(['x']*51)+');\n')
            if stem=='client':
                with (work/'client.as').open('a') as f:
                    f.write('\ngrowWide(x:Int128):Int128 == lastValue(Int128,'+','.join(['x']*51)+');\n')
                    f.write('\ngrowNarrow(x:Named64):Named64 == lastValue(Named64,'+','.join(['x']*51)+');\n')
                    f.write('\nmaxMaker():Int128 == fromRaw(Int128__MaxVal())$Int128;\nmakeZeroArgument():()->Int128 == makeGetter(Int128,maxMaker);\n')
                    f.write('\nwrappedOrdinary(x:SingleInteger):SingleInteger == ordinaryWrapper(SingleInteger,x);\n')
                    for name,kind in [('resultsWide','Int128'),('resultsSmall','Named64')]:
                        f.write('\n'+name+'(x:'+kind+'):('+','.join([kind]*51)+') == repeatResults('+kind+',x);\n')
            p=run(work,stem+'-generate',[root/'bin/aldor','-Q'+str(q),source_calling_flag(),'-Qno-inline','-Wcheck','-Fao','-Ffm','-Fc',stem+'.as'])
            okay=check('Q%d/%s-generation'%(q,stem),p.returncode==0 and not p.stdout and not p.stderr)
            if not okay: break
            check('Q%d/%s/AO-version'%(q,stem),int.from_bytes((work/(stem+'.ao')).read_bytes()[12:14],'little')==(1 if stem=='provider' else 3))
            # The subsequent unit sees only AO, never the provider source.
            (work/(stem+'.as')).rename(work/(stem+'.as.retained'))
        if not okay: continue
        shutil.copyfile(src/'modernization/tests/datatype-dependent-execution.as',work/'execution.as')
        code=(work/'execution.as').read_text().replace('print << "DATATYPE-DEPENDENT PASS" << newline;',
            'zeroArg: ()->Int128 == makeZeroArgument();\nassert(zeroArg() = hi);\nassert(wrappedOrdinary(-17) = -17);\nprint << "DATATYPE-DEPENDENT PASS" << newline;')
        result_checks=''
        for prefix,kind,value in [('wideR','Int128','hi'),('wordR','SingleInteger','-17')]:
            variables=[prefix+str(i) for i in range(51)]
            result_checks+='('+','.join(variables)+') := repeatResults('+kind+','+value+');\n'
            result_checks+='\n'.join('assert('+v+' = '+value+');' for v in variables)+'\n'
        code=code.replace('print << "DATATYPE-DEPENDENT PASS" << newline;',result_checks+'print << "DATATYPE-DEPENDENT PASS" << newline;')
        (work/'execution.as').write_text(code)
        p=run(work,'interpreter',[root/'bin/aldor','-Q'+str(q),'-Qno-inline','-Ginterp','execution.as'])
        check('Q%d/interpreter'%q,p.returncode==0 and p.stdout==b'DATATYPE-DEPENDENT PASS\n' and not p.stderr)
        code=(work/'client.c').read_text()
        def symbol(stem,name,exact=False):
            text=(work/(stem+'.c')).read_text()
            found=re.findall(r'^extern FiClos (G_\w+_'+name+('' if exact else r'\w*')+r');',text,re.M)
            if len(found)!=1: raise ValueError('missing/ambiguous '+stem+'/'+name)
            return found[0]
        names={n:symbol('client','client__'+(n+r'(?:__\w*)?' if len(n)<=12 else n[:12]+r'\w*'),True) for n in ('wide','narrow','ordinary','wrappedOrdinary','pairWide','selectWide','applyWide','composeWide','wideCallee','makeWide','makeConstantWide','makeZeroArgument','categoryWide','categoryNarrow','ordinaryResultWide','wideResultCall','fromWord','mixedCall','integerValue','consumeWide','growWide','growNarrow','resultsWide','resultsSmall','tailWide','twiceWide','floatCall','doubleCall','byteCall','divideCall','selectedApply','lateCall','interleavedCall','orderWide','tripleCall','applyNarrow')}
        names.update({n+'Init':symbol(n,n,True) for n in ('provider','dependent','client')})
        for name in ('alphaIdentity','storedValue','identity','alphaPair','pair','alphaCategory','categoryId','alphaType','typeIdentity','resultView','resultSource'):
            names[name]=symbol('dependent','dependent__'+name[:8]+r'\w*',True)
        names['declarations']=','.join(names.values())
        names['tailDepth']='100000' if source_calling_flag()=='-Qmusttail' else '128'
        names.update(wideResultTypes=','.join(['FiBits128*']*51),wordResultTypes=','.join(['FiBits64*']*51),
                     wideResultArgs=','.join('&broad[%d]'%i for i in range(51)),wordResultArgs=','.join('&smalls[%d]'%i for i in range(51)))
        (work/'driver.c').write_text(Template(r'''#include "foam_c.h"
#include <stdio.h>
#include <string.h>
extern unsigned long stoBytesAlloc;
extern int INIT__0_provider(void),INIT__0_dependent(void),INIT__0_client(void);
extern FiClos $declarations;
static unsigned checks;
/* These C-owned references persist across forced collections. */
static struct { FiClos captured,constant,getter; FiWord integer; } roots;
static int interruptAllocation;
static int measuredLargeResults;
static unsigned long firstLargeResults;
#define CHECK(x) do {++checks;if(!(x)){fprintf(stderr,"FAIL %u: %s\n",checks,#x);return 1;}}while(0)
static int equal(FiBits128 a,FiBits128 b){return a.lo==b.lo && a.hi==b.hi;}
static FiBits128 wide(FiBits128 x){return ((FiBits128(*)(FiEnv,FiBits128))$wide->prog->fun)($wide->env,x);}
/* Test-only substitution at the generated allocation boundary. Collector
 * callbacks can reenter Aldor here in production. No allocator is replaced. */
double *datatypeTestAlloc(unsigned long bytes,int census){
    if(interruptAllocation){
        interruptAllocation=0;
        (void)wide((FiBits128){111,222});
        fiStoForceGC();
    }
    return fi0Alloc(bytes,census);
}
static int test(void){
    FiBits128 x={UINT64_C(81985529216486895),UINT64_C(18364758544493064720)},y={~x.lo,x.hi+1},z={0,0};FiBits64 small=UINT64_C(0xfedcba9876543210),s=0;
    FiBits128 broad[51];FiBits64 smalls[51];
    /* Narrow results stay in the fixed area; the same unspecialized body
     * requires expandable result storage for its 51 full-width results. */
    ((void(*)(FiEnv,FiBits64,$wordResultTypes))$resultsSmall->prog->fun)($resultsSmall->env,small,$wordResultArgs);
    unsigned long beforeResults=stoBytesAlloc,capacityBefore=fiThreadState.exceptionalCapacity;
    ((void(*)(FiEnv,FiBits128,$wideResultTypes))$resultsWide->prog->fun)($resultsWide->env,x,$wideResultArgs);
    if(!measuredLargeResults){
        firstLargeResults=stoBytesAlloc-beforeResults;measuredLargeResults=1;
        CHECK(capacityBefore==0);CHECK(fiThreadState.exceptionalCapacity>=102);
    }
    for(int i=0;i<51;++i){CHECK(equal(broad[i],x));CHECK(smalls[i]==small);}
    CHECK(equal(wide(x),x));
    CHECK(equal(((FiBits128(*)(FiEnv,FiBits128,FiBits128))$orderWide->prog->fun)($orderWide->env,x,y),x));
    CHECK(((FiBits64(*)(FiEnv,FiBits128,FiBits64))$lateCall->prog->fun)($lateCall->env,x,small)==small);
    ((void(*)(FiEnv,FiBits128,FiBits64,FiBits128*,FiBits64*))$interleavedCall->prog->fun)($interleavedCall->env,x,small,&z,&s);
    CHECK(equal(z,x)); CHECK(s==small);
    /* Independent Python-derived full-width result for 2*x+y. */
    z=((FiBits128(*)(FiEnv,FiBits128,FiBits128))$twiceWide->prog->fun)($twiceWide->env,x,y);
    CHECK(z.lo==UINT64_C(81985529216486894) && z.hi==UINT64_C(18200787486060090930));
    CHECK(((FiBits8(*)(FiEnv,FiBits8))$byteCall->prog->fun)($byteCall->env,UINT8_C(253))==UINT8_C(253));
    static const uint32_t fbits[]={UINT32_C(0x80000000),UINT32_C(1),UINT32_C(0x7f800000),UINT32_C(0x7fc12345)};
    static const uint64_t dbits[]={UINT64_C(0x8000000000000000),UINT64_C(1),UINT64_C(0x7ff0000000000000),UINT64_C(0x7ff8123456789abc)};
    for(unsigned i=0;i<4;++i){
        FiSFlo f,g;FiDFlo d,e;uint32_t fb;uint64_t db;
        memcpy(&f,&fbits[i],sizeof f);g=((FiSFlo(*)(FiEnv,FiSFlo))$floatCall->prog->fun)($floatCall->env,f);memcpy(&fb,&g,sizeof fb);CHECK(fb==fbits[i]);
        memcpy(&d,&dbits[i],sizeof d);e=((FiDFlo(*)(FiEnv,FiDFlo))$doubleCall->prog->fun)($doubleCall->env,d);memcpy(&db,&e,sizeof db);CHECK(db==dbits[i]);
    }
    z=((FiBits128(*)(FiEnv,FiClos,FiBits128))$applyWide->prog->fun)($applyWide->env,$wideCallee,x); CHECK(equal(z,x));
    z=((FiBits128(*)(FiEnv,FiClos,FiClos,FiBits128))$composeWide->prog->fun)($composeWide->env,$wideCallee,$wideCallee,x); CHECK(equal(z,x));
    z=((FiBits128(*)(FiEnv,FiClos,FiBits128))$applyWide->prog->fun)($applyWide->env,roots.captured,x); CHECK(equal(z,x));
    z=((FiBits128(*)(FiEnv,FiBits128))roots.constant->prog->fun)(roots.constant->env,y); CHECK(equal(z,x));
    z=((FiBits128(*)(FiEnv,FiClos,FiBits128))$applyWide->prog->fun)($applyWide->env,$growWide,x); CHECK(equal(z,x));
    CHECK(((FiBits64(*)(FiEnv,FiBits64))$growNarrow->prog->fun)($growNarrow->env,small)==small);
    CHECK(((FiWord(*)(FiEnv,FiBits128,FiWord))$ordinaryResultWide->prog->fun)($ordinaryResultWide->env,x,(FiWord)-17)==(FiWord)-17);
    z=((FiBits128(*)(FiEnv,FiClos,FiWord))$wideResultCall->prog->fun)($wideResultCall->env,$fromWord,9); CHECK(z.lo==UINT64_MAX && z.hi==UINT64_C(0x7fffffffffffffff));
    z=((FiBits128(*)(FiEnv))roots.getter->prog->fun)(roots.getter->env);CHECK(z.lo==UINT64_MAX && z.hi==UINT64_C(0x7fffffffffffffff));
    FiBits128 quotient={0,0},remainder={0,0};
    ((void(*)(FiEnv,FiBits128,FiBits128,FiBits128*,FiBits128*))$divideCall->prog->fun)($divideCall->env,x,y,&quotient,&remainder);
    CHECK(quotient.lo==UINT64_C(1) && quotient.hi==UINT64_C(0));
    CHECK(remainder.lo==UINT64_C(163971058432973791) && remainder.hi==UINT64_C(18446744073709551614));
    z=((FiBits128(*)(FiEnv,FiWord,FiClos,FiClos,FiBits128))$selectedApply->prog->fun)($selectedApply->env,1,roots.captured,roots.constant,y);CHECK(equal(z,y));
    z=((FiBits128(*)(FiEnv,FiWord,FiClos,FiClos,FiBits128))$selectedApply->prog->fun)($selectedApply->env,0,roots.captured,roots.constant,y);CHECK(equal(z,x));
    FiWord outn=0,outb=9;
    ((void(*)(FiEnv,FiBits128,FiWord,FiBits64,FiBits128*,FiWord*,FiBits64*))$tripleCall->prog->fun)($tripleCall->env,x,(FiWord)-17,small,&z,&outn,&s);
    CHECK(equal(z,x));CHECK(outn==(FiWord)-17);CHECK(s==small);
    CHECK(((FiBits64(*)(FiEnv,FiBits64))$applyNarrow->prog->fun)($applyNarrow->env,small)==small);
    ((void(*)(FiEnv,FiBits128,FiBits64,FiWord,FiWord,FiBits128*,FiBits64*,FiWord*,FiWord*))$mixedCall->prog->fun)($mixedCall->env,x,small,roots.integer,0,&z,&s,&outn,&outb);
    CHECK(equal(z,x));CHECK(s==small);CHECK(outn==roots.integer);CHECK(outb==0);
    ((void(*)(FiEnv,FiBits128))$consumeWide->prog->fun)($consumeWide->env,x);
    CHECK(((FiBits64(*)(FiEnv,FiBits64))$narrow->prog->fun)($narrow->env,small)==small);
    CHECK(((FiWord(*)(FiEnv,FiWord))$ordinary->prog->fun)($ordinary->env,(FiWord)-17)==(FiWord)-17);
    CHECK(((FiWord(*)(FiEnv,FiWord))$wrappedOrdinary->prog->fun)($wrappedOrdinary->env,(FiWord)-17)==(FiWord)-17);
    ((void(*)(FiEnv,FiBits128,FiBits64,FiBits128*,FiBits64*))$pairWide->prog->fun)($pairWide->env,x,small,&z,&s);
    CHECK(equal(z,x));CHECK(s==small);
    z=((FiBits128(*)(FiEnv,FiBits128,FiBits128,FiWord))$selectWide->prog->fun)($selectWide->env,x,y,0); CHECK(equal(z,x));
    return 0;
}
int main(void){
    unsigned long start=stoBytesAlloc,setup,before,modules,closures,area;
    stoRootRegion(&roots, &roots + 1);
    fiInitialiseFpu();INIT__0_provider();INIT__0_dependent();INIT__0_client();
    ((void(*)(FiEnv))$providerInit->prog->fun)($providerInit->env);
    ((void(*)(FiEnv))$dependentInit->prog->fun)($dependentInit->env);
    ((void(*)(FiEnv))$clientInit->prog->fun)($clientInit->env);
    CHECK($alphaIdentity==$identity);
    CHECK(((FiClos(*)(FiEnv))$storedValue->prog->fun)($storedValue->env)==$identity);
    CHECK($alphaPair==$pair);
    CHECK($alphaCategory==$categoryId);
    CHECK($alphaType==$typeIdentity);
    CHECK($resultView==$resultSource);
    modules=stoBytesAlloc-start;
    roots.integer=((FiWord(*)(FiEnv))$integerValue->prog->fun)($integerValue->env);
    before=stoBytesAlloc;
    roots.captured=((FiClos(*)(FiEnv))$makeWide->prog->fun)($makeWide->env);
    roots.constant=((FiClos(*)(FiEnv,FiBits128))$makeConstantWide->prog->fun)($makeConstantWide->env,(FiBits128){UINT64_C(81985529216486895),UINT64_C(18364758544493064720)});
    roots.getter=((FiClos(*)(FiEnv))$makeZeroArgument->prog->fun)($makeZeroArgument->env);
    closures=stoBytesAlloc-before;
    fiStoForceGC();
    FiBits128 cat={17,UINT64_C(18364758544493064720)};
    CHECK(equal(((FiBits128(*)(FiEnv,FiBits128))$categoryWide->prog->fun)($categoryWide->env,cat),cat));
    CHECK(((FiBits64(*)(FiEnv,FiBits64))$categoryNarrow->prog->fun)($categoryNarrow->env,UINT64_C(0xfedcba9876543210))==UINT64_C(0xfedcba9876543210));
    CHECK(equal(((FiBits128(*)(FiEnv,FiBits128,FiWord))$tailWide->prog->fun)($tailWide->env,cat,$tailDepth),cat));
    interruptAllocation=1;
    FiClos reentrant=((FiClos(*)(FiEnv,FiBits128))$makeConstantWide->prog->fun)($makeConstantWide->env,cat);
    CHECK(interruptAllocation==0);
    CHECK(equal(((FiBits128(*)(FiEnv,FiBits128))reentrant->prog->fun)(reentrant->env,(FiBits128){7,9}),cat));
    if(test())return 1;setup=stoBytesAlloc-start;before=stoBytesAlloc;area=fiThreadState.exceptionalCapacity;
    for(int i=0;i<1000;++i)if(test())return 1;
    CHECK(stoBytesAlloc==before);
    CHECK(fiThreadState.exceptionalCapacity==area);
    stoRemoveRootRegion(&roots, &roots + 1);
    printf("DEPENDENT PASS checks=%u setup=%lu steady=0 modules=%lu first_closures=%lu transfer_words=%lu first_large_results=%lu\n",checks,setup,modules,closures,area,firstLargeResults);return 0;
}
''').substitute(names))
        for stem in ('provider','dependent','client','driver'):
            p=run(work,stem+'-compile',cc_command()+['-std=c99','-pedantic-errors','-O'+str(0 if q==0 else 2),'-DFOAM_BOX_REP='+box,'-I'+str(root/'include')]+([] if stem=='driver' else ['-Dfi0Alloc=datatypeTestAlloc'])+['-c',stem+'.c','-o',stem+'.o'])
            if not check('Q%d/%s-C99'%(q,stem),p.returncode==0 and not p.stdout and not p.stderr):okay=False
        if not okay:continue
        p=run(work,'link',cxx_command()+[x+'.o' for x in ('provider','dependent','client','driver')]+[root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','program'])
        if check('Q%d/link'%q,p.returncode==0 and not p.stdout and not p.stderr):
            p=run(work,'native',[work/'program'])
            check('Q%d/native'%q,p.returncode==0 and NATIVE_OUTPUT.fullmatch(p.stdout) is not None and not p.stderr)
        shutil.copyfile(src/'modernization/tests/datatype-dependent-bridge.as',work/'bridge.as')
        p=run(work,'bridge-generate',[root/'bin/aldor','-Q'+str(q),source_calling_flag(),'-Qno-inline','-Wcheck','-Fao','-Ffm','bridge.as'])
        bridge_ok=check('Q%d/bridge/generation'%q,p.returncode==0 and not p.stdout and not p.stderr)
        overlay=out/'fint-injected.o'
        if q==0:
            flags=['-D_POSIX_C_SOURCE=200809L'] if CYGWIN else []
            p=run(out,'bridge-interpreter',cxx_command()+['-std=c++20',*flags,'-O2','-DNDEBUG',
                '-DTEST_ALL','-DUNUSED_LABELS','-D__stoAlloc=datatypeTestInterpreterAlloc','-DFOAM_BOX_REP='+box,
                '-I'+str(root/'include'),'-I'+str(src/'aldor/src'),'-c',src/'aldor/src/fint.cpp','-o',overlay])
            check('bridge/interpreter-overlay',p.returncode==0 and not p.stdout and not p.stderr)
        if bridge_ok and overlay.exists():
            domains=re.findall(r'^extern FiWord (G_\w+_provider__Int128__\w+);',(work/'provider.c').read_text(),re.M)
            if len(domains)!=1:raise ValueError('missing/ambiguous Int128 domain')
            definitions=dict(DOMAIN=domains[0],IDENTITY=symbol('dependent','dependent__identity__4',True),
                             WIDE=names['wide'],PROVIDER_INIT=names['providerInit'],DEPENDENT_INIT=names['dependentInit'],CLIENT_INIT=names['clientInit'])
            p=run(work,'bridge-link',cxx_command()+['-std=c++20','-DFOAM_BOX_REP='+box,
                *['-DDATATYPE_BRIDGE_'+k+'='+v for k,v in definitions.items()],'-I'+str(root/'include'),'-I'+str(src/'aldor/src'),
                src/'modernization/tests/datatype-dependent-bridge.cpp',*[(work/(s+'.o')) for s in ('provider','dependent','client')],overlay,
                root/'lib/libascomp.a',root/'lib/libfoam.a',root/'lib/libaxllib.a','-lm','-lz','-o','bridge-program'])
            if check('Q%d/bridge/link'%q,p.returncode==0 and not p.stdout and not p.stderr):
                for case in ('cold','forward','nested','native-caller','growth'):
                    p=run(work,'bridge-'+case,[work/'bridge-program',case])
                    check('Q%d/bridge/%s'%(q,case),p.returncode==0 and p.stdout==b'DATATYPE-BRIDGE PASS\n' and not p.stderr)
                for case,diagnostic in [('short-payload',b'invalid DataType incoming transfer extent'),('wrong-mode',b'Bad use of a dependent type'),('word-mode',b'Bad use of a dependent type')]:
                    p=run(work,'bridge-'+case,[work/'bridge-program',case])
                    # compInit's signal reporter converts the deliberate
                    # header abort to exit 1. Layout disagreement uses the
                    # host's real exception callback and must exit exactly 2.
                    status=(p.returncode==-6 or (p.returncode==1 and b'Program fault (abort process)' in p.stdout)) if case=='short-payload' else p.returncode==2
                    check('Q%d/bridge/reject/%s'%(q,case),status and diagnostic in p.stderr and b'segmentation' not in p.stdout+p.stderr)
        for name,(source,diagnostic) in NEGATIVE.items():
            rejected=work/name;rejected.mkdir()
            for stem in ('provider','dependent'):shutil.copyfile(work/(stem+'.ao'),rejected/(stem+'.ao'))
            (rejected/'negative.as').write_text('#include "axllib"\n#library Provider "provider.ao"\n#library Dependent "dependent.ao"\nimport from Provider,Dependent;\n'+source+'\n')
            p=run(rejected,'generate',[root/'bin/aldor','-Q'+str(q),'-Fao','-Fc','negative.as'])
            check('Q%d/reject/%s'%(q,name),0<p.returncode<124 and diagnostic.encode() in p.stdout+p.stderr and b'Program fault' not in p.stdout+p.stderr)
        if q==3:
            inline=work/'inline';inline.mkdir()
            for stem in ('provider','dependent'):shutil.copyfile(work/(stem+'.ao'),inline/(stem+'.ao'))
            shutil.copyfile(work/'client.as.retained',inline/'client.as')
            p=run(inline,'generate',[root/'bin/aldor','-Q3',source_calling_flag(),'-Qinline-all','-Wcheck','-Fao','-Ffm','-Fc','client.as'])
            if check('Q3/inline/generation',p.returncode==0 and not p.stdout and not p.stderr):
                p=run(inline,'compile',cc_command()+['-std=c99','-pedantic-errors','-O2','-DFOAM_BOX_REP='+box,'-Dfi0Alloc=datatypeTestAlloc','-I'+str(root/'include'),'-c','client.c','-o','client.o'])
                if check('Q3/inline/C99',p.returncode==0 and not p.stdout and not p.stderr):
                    p=run(inline,'link',cxx_command()+[work/(s+'.o') for s in ('provider','dependent','driver')]+['client.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','program'])
                    if check('Q3/inline/link',p.returncode==0 and not p.stdout and not p.stderr):
                        p=run(inline,'native',[inline/'program'])
                        check('Q3/inline/native',p.returncode==0 and NATIVE_OUTPUT.fullmatch(p.stdout) is not None and not p.stderr)
                shutil.copyfile(work/'execution.as',inline/'execution.as')
                p=run(inline,'interpreter',[root/'bin/aldor','-Q3','-Ginterp','execution.as'])
                check('Q3/inline/interpreter',p.returncode==0 and p.stdout==b'DATATYPE-DEPENDENT PASS\n' and not p.stderr)
    totals={k:sum(r[f] for r in results.values()) for k,f in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped'),('INCOMPLETE','incomplete')]}
    report=dict(results=results,totals=totals,commands=commands,allocations=allocations,input_sha256=input_hashes,seconds=time.monotonic()-start,artifact_dir=str(out),
                compiler_sha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest(),
                runtime_sha256=hashlib.sha256((root/'lib/libfoam.a').read_bytes()).hexdigest(),calling=source_calling_flag())
    text=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('DataType dependent: '+' '.join('%s=%d'%x for x in totals.items())+'; evidence '+str(out))
    return int(bool(totals['FAIL'] or totals['INCOMPLETE']))


if __name__=='__main__':sys.exit(main())
