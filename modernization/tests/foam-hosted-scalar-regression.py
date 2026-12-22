#!/usr/bin/env python3
# foam-hosted-scalar-regression.py: Execute live-registry scalar FOAM,
# separately measuring conformance and execution.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Execute live-registry scalar FOAM, separately measuring conformance and execution."""
import concurrent.futures
import threading
import argparse,hashlib,sys,collections,importlib.util,json,os,re,shlex,shutil,subprocess,tempfile,random
from scalar_annotations import REGISTRY_SIZE
from fractions import Fraction
from pathlib import Path
from native_test_toolchain import sbcl_path
from types import SimpleNamespace
from native_box_support import deferred_native_execution, REASON as BOX_DEFERRED
from hosted_runtime_inputs import verify as verify_hosted_runtime

def rational_diagnostic(value):
    """Bound diagnostic text without changing the exact arithmetic oracle."""
    def integer(n):
        magnitude=abs(n);bits=magnitude.bit_length()
        if bits<=128:return str(n)
        return ('-' if n<0 else '')+f'0x{magnitude>>(bits-64):016x}...{magnitude&((1<<64)-1):016x} ({bits} bits)'
    return integer(value.numerator)+'/'+integer(value.denominator)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);ap.add_argument('--jobs',type=int,default=None,help='independent fixture workers; each retains its own artifacts');ap.add_argument('--backend',choices=('SBCL','Guile','both','native'),default='both');ap.add_argument('--legacy-only',action='store_true',help='reviewed legacy profile instead of new selectors');ap.add_argument('--no-native',action='store_true',help='narrow hosted-only diagnostic run');ap.add_argument('--case',action='append',help='optional fixture stem for narrow reruns');ap.add_argument('--q-level',action='append',type=int,choices=(0,1,2,3),help='restrict selected fixtures to these optimizer levels');ap.add_argument('--selector-name',action='append',help='generate only these scalar operations; skips unrelated rejection profile');a=ap.parse_args()
    root=a.build_root.resolve();src=a.source_root.resolve();tests=src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='hosted-scalars-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root));results={};matrix=[];commands=[]
    print('Artifacts: '+str(out),flush=True)
    available={b:bool(shutil.which(c)) for b,c in [('SBCL','sbcl'),('Guile','guile')]}
    selected_hosts=[b for b in available if available[b] and a.backend in ('both',b)]
    host_backends=[] if a.backend=='native' else ['SBCL','Guile'] if a.backend=='both' else [a.backend]
    try: runtime_inputs=verify_hosted_runtime(root,src,selected_hosts)
    except ValueError as error: ap.error(str(error))
    def missing_backend(backend,key):
        if backend not in available or available[backend]:return False
        required=os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+('LISP' if backend=='SBCL' else 'SCHEME'))=='1'
        results[key]=dict(passed=0,failed=int(required),skipped=int(not required),reason='optional runtime unavailable: '+backend)
        return True
    compiler_hash=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest()
    def check(key,ok,count=1):results[key]=dict(passed=count if ok else 0,failed=0 if ok else 1,skipped=0)
    def run(label,args,work=out):
        if os.environ.get('ALDOR_TEST_VERBOSE') == '1':
            print(f'HOSTED START {work.name}/{label}',flush=True)
        try:p=subprocess.run(list(map(str,args)),cwd=work,env=env,capture_output=True,text=True,timeout=180);rc,stdout,stderr=p.returncode,p.stdout,p.stderr
        except (OSError,subprocess.TimeoutExpired) as e:rc,stdout,stderr=125,'',repr(e)
        if os.environ.get('ALDOR_TEST_VERBOSE') == '1':
            print(f'HOSTED DONE {work.name}/{label} exit={rc}',flush=True)
        (work/(label+'.out')).write_text(stdout);(work/(label+'.err')).write_text(stderr);commands.append(dict(argv=list(map(str,args)),cwd=str(work),returncode=rc));return rc,stdout,stderr
    def execute_c99(work,q):
        ran = False
        rc,so,se=run('C99-generate',[root/'bin/aldor',f'-Q{q}','-Fc','smoke.ao'],work);generated=rc==0
        if generated:
            code=(work/'smoke.c').read_text();closure=re.search(r'extern FiClos (G_\w+_smoke);',code);init=re.search(r'\b(INIT__0_\w+)\(void\)',code)
            generated=bool(closure and init)
        if generated:
            diagnosticCase=re.search(r'extern FiSInt (G_\w+_diagnosticCase);',code)
            diagnosticObserved=re.search(r'extern FiBits128 (G_\w+_diagnosticObserved);',code)
            diagnostic=''
            if diagnosticCase and diagnosticObserved:
                diagnostic=f'fprintf(stderr,"FOAM-DIAGNOSTIC case=%ld observed_hi=%llu observed_lo=%llu\\n",(long){diagnosticCase[1]},(unsigned long long){diagnosticObserved[1]}.hi,(unsigned long long){diagnosticObserved[1]}.lo);'
            (work/'driver.c').write_text(f'#include <stdio.h>\n#include "smoke.c"\nint main(void){{FiBool ok=0;FiWord exn=0;fiInitialiseFpu();{init[1]}();fiVoidBlock(ok,exn,((void (*)(FiEnv)){closure[1]}->prog->fun)({closure[1]}->env));if(!ok){{{diagnostic}fiUnhandledException(exn);return 1;}}return 0;}}\n')
            rc,so,se=run('C99-compile',shlex.split(os.environ.get('HOST_CC','cc'))+['-std=c99','-pedantic-errors','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'],work)
            if rc==0:rc,so,se=run('C99-link',shlex.split(os.environ.get('HOST_CXX','c++'))+['driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','driver'],work)
            if rc==0:
                ran = True
                rc,so,se=run('C99-execute',[work/'driver'],work)
        return generated,rc,so,se,ran
    driver=out/'registry';rc,so,se=run('build-registry',shlex.split(os.environ.get('HOST_CXX','c++'))+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),tests/'foam-primitive-registry.cpp',root/'lib/libascomp.a','-lm','-lz','-o',driver]);check('registry-build',rc==0)
    if rc:return 1
    rc,so,se=run('registry',[driver]);registry=[json.loads(l) for l in so.splitlines()]
    # The 290-entry historical checkpoint predates these intentional additions.
    # Keep the additions explicit so registry growth cannot silently mask a
    # duplicate or accidental registration.
    legacy_additions={
        'Box32Bits64','Box32Int64','Box32Nat64','Box32Flo64','Box32Bits128','Box64Bits128',
        'Pair_New','Pair_Car','Pair_Cdr','Pair_SetCar','Pair_SetCdr',
        'BoxPair','UnboxPair','IsBoxPair',
        'BoxArr','UnboxArr','IsBoxArr',
        'BoxHet','UnboxHet','IsBoxHet',
        'BoxGar','UnboxGar','IsBoxGar',
        'Host_Environment','Host_HasNativeIntegers','Host_HasGmpProvider','Host_UsesBdwGc',
        'TryBoxIData','UnboxIData','IsBoxIData',
        'RepCellLow','RepCellHigh','RepCellJoin','DataBufferPrepare',
        'DataBufferEnsure','DataBufferGet','DataBufferSet','DataBufferCapture','DataCall',
        'SFixBits','SFloBits',
    }
    legacy=[r for r in registry if r['namespace']=='legacy']
    legacy_names=[r['name'] for r in legacy]
    check('registry-counts',len(legacy)==290+len(legacy_additions) and
          len(legacy_names)==len(set(legacy_names)) and
          legacy_additions<=set(legacy_names) and
          sum(r['namespace']=='scalar' for r in registry)==REGISTRY_SIZE)
    spec=importlib.util.spec_from_file_location('scalar_corpus',tests/'foam-scalar-corpus.py');corpus=importlib.util.module_from_spec(spec);spec.loader.exec_module(corpus)
    selected_rows=registry if not a.selector_name else [r for r in registry if r['namespace']=='scalar' and r['name'] in a.selector_name]
    if a.selector_name and {r['name'] for r in selected_rows}!=set(a.selector_name):ap.error('unknown selector name')
    # Exact raw-word classification has a dedicated IEEE-pattern oracle below;
    # the generic arithmetic corpus assumes binary32/64 conversions above local 23.
    flo128_integer_names={f'{k}{w}ToFlo128' for k in ('Int','Nat') for w in (16,32,64,128)} | \
                         {f'Flo128To{k}{w}' for k in ('Int','Nat') for w in (16,32,64,128)}
    corpus_rows=[r for r in selected_rows if r['name'] not in flo128_integer_names and r['name'] not in
                 ({f'Flo{w}_{op}' for w in (32,64) for op in ('IsFinite','IsInf','IsNaN','SignBit')} |
                  {f'Flo{w}_{op}' for w in (16,32,64,128) for op in ('Min','Max','Classify')})]
    # Large scalar functions make Guile compilation disproportionately costly.
    # Keep the established scalar batches; batch simple legacy cases below.
    level=os.environ.get('ALDOR_TEST_LEVEL','full')
    fixtures=corpus.generate(corpus_rows,out/'corpus',registry);(out/'registry.json').write_text(json.dumps(registry,indent=2)+'\n')
    # Exercise representation identity with encodings that expose sign, range,
    # subnormal and NaN-payload handling. No floating arithmetic is involved.
    bitcast_patterns={16:[0,1,0x8000,0x03ff,0x0400,0x7bff,0x7c00,0xfc00,0x7e01,0x7d55],
                      32:[0,1,0x80000000,0x007fffff,0x00800000,0x7f7fffff,0x7f800000,0xff800000,0x7fc00001,0x7fa12345],
                      64:[0,1,0x8000000000000000,0x000fffffffffffff,0x0010000000000000,0x7fefffffffffffff,0x7ff0000000000000,0xfff0000000000000,0x7ff8000000000001,0x7ff123456789abcd],
                      128:[0,1,1<<127,(1<<112)-1,1<<112,0x7ffeffffffffffff<<64|((1<<64)-1),0x7fff<<112,0xffff<<112,0x7fff800000000000<<64|1,0x7fff000000000000<<64|0x123456789abcdef]}
    bitcast_rows={r['name']:r for r in registry if r['namespace']=='scalar' and r['family']==4 and r['name'] in
                  {f'{kind}{w}_Bitcast{dest}{w}' for w in (16,32,64,128) for kind,dest in (('Bits','Flo'),('Flo','Bits'))}}
    bitcast_body=[];bitcast_cases=[]
    if len(bitcast_rows)==8:
        for width,patterns in bitcast_patterns.items():
            for raw in patterns:
                bits=corpus.bits(width,raw)
                as_float=f'(Cast {"SFlo" if width==32 else "DFlo"} {bits})' if width in (32,64) else bits
                f2b=f'Flo{width}_BitcastBits{width}';b2f=f'Bits{width}_BitcastFlo{width}'
                expected=f'(ScalarOp Bits{width}_EQ (ScalarOp {f2b} (ScalarOp {b2f} {bits})) {bits})'
                label=len(bitcast_cases)+1
                bitcast_body.extend([f'(If (Cast Bool {expected}) {label})',f'(BCall Halt (SInt {139+len(bitcast_cases)}))',f'(Label {label})'])
                bitcast_cases.append(dict(id=f'float-bitcast/roundtrip/{width}/{raw:0{width//4}x}',selector=bitcast_rows[b2f]['selector'],
                  name=b2f,operands=f'0x{raw:0{width//4}x}',expected=f'0x{raw:0{width//4}x}',approximate=False))
                # Native Float32/64 casts seed the reverse conversion
                # independently. Flo16/Flo128 have no distinct FOAM tag, so
                # their carrier-preserving round trip is the direct contract.
                if width in (32,64):
                    direct=f'(ScalarOp Bits{width}_EQ (ScalarOp Flo{width}_BitcastBits{width} {as_float}) {bits})'
                    label=len(bitcast_cases)+1
                    bitcast_body.extend([f'(If (Cast Bool {direct}) {label})',f'(BCall Halt (SInt {139+len(bitcast_cases)}))',f'(Label {label})'])
                    bitcast_cases.append(dict(id=f'float-bitcast/direct/{width}/{raw:0{width//4}x}',selector=bitcast_rows[f2b]['selector'],
                      name=f2b,operands=f'0x{raw:0{width//4}x}',expected=f'0x{raw:0{width//4}x}',approximate=False))
        bitcast_assertions=len(bitcast_cases)
        # The composed 16/128-bit roundtrip physically executes both selectors.
        # Record the reverse operation too without counting another assertion.
        for case in list(bitcast_cases):
            if case['name'] not in ('Bits16_BitcastFlo16','Bits128_BitcastFlo128'):continue
            width=16 if case['name'].startswith('Bits16') else 128
            reverse=f'Flo{width}_BitcastBits{width}'
            bitcast_cases.append(dict(case,id=case['id'].replace('/roundtrip/','/roundtrip-reverse/'),
                                      selector=bitcast_rows[reverse]['selector'],name=reverse))
        (out/'corpus'/'float-bitcasts.fm').write_text(corpus.unit(bitcast_body))
        fixtures.append(dict(name='float-bitcasts',kind='calls',assertions=bitcast_assertions,cases=bitcast_cases))
    else:check('float-bitcast-inventory',False)
    constant_rows=[r for r in registry if r['namespace']=='scalar' and r['family'] in (2,3) and (r['selector']&63) in (29,30)]
    constant_body=[];constant_cases=[];label=0
    for row in constant_rows:
        width=row['width'];family=row['family'];operation=row['selector']&63
        signed=family==2;minimum=operation==29
        value=(1<<(width-1)) if signed and minimum else (1<<(width-1))-1 if signed else 0 if minimum else (1<<width)-1
        kind='Int' if signed else 'Nat';name=f'{kind}{width}_'+('MinVal' if minimum else 'MaxVal')
        label+=1
        constant_body.extend([f'(If (Cast Bool (ScalarOp {kind}{width}_EQ (ScalarOp {name}) {corpus.bits(width,value)})) {label})',
                              '(BCall Halt (SInt 139))',f'(Label {label})'])
        constant_cases.append(dict(id=f'integer-boundary/{name}',selector=row['selector'],name=name,operands='zero-argument typed constant',expected=f'0x{value:0{width//4 if width>=4 else 1}x}',approximate=False))
    if len(constant_rows)==32:
        (out/'corpus'/'integer-boundary-constants.fm').write_text(corpus.unit(constant_body))
        fixtures.append(dict(name='integer-boundary-constants',kind='calls',assertions=32,cases=constant_cases))
    else:
        check('integer-boundary-constant-inventory',False)
    small_constant_rows=[r for r in registry if r['namespace']=='scalar' and r['family'] in (2,3) and (r['selector']&63) in (31,32)]
    small_constant_body=[];small_constant_cases=[]
    for i,row in enumerate(small_constant_rows):
        width=row['width'];family=row['family'];one=(row['selector']&63)==32
        value=1 if one else 0;kind='Int' if family==2 else 'Nat';name=f'{kind}{width}_'+('One' if one else 'Zero');label=i+1
        small_constant_body.extend([f'(If (Cast Bool (ScalarOp {kind}{width}_EQ (ScalarOp {name}) {corpus.bits(width,value)})) {label})',
                                    '(BCall Halt (SInt 139))',f'(Label {label})'])
        small_constant_cases.append(dict(id=f'typed-constant/{name}',selector=row['selector'],name=name,
          operands='zero-argument typed constant',expected=f'0x{value:0{width//4}x}',approximate=False))
    if len(small_constant_rows)==16:
        (out/'corpus'/'integer-zero-one-constants.fm').write_text(corpus.unit(small_constant_body))
        fixtures.append(dict(name='integer-zero-one-constants',kind='calls',assertions=16,cases=small_constant_cases))
    else:
        check('integer-zero-one-constant-inventory',False)
    bits_constant_rows=[r for r in registry if r['namespace']=='scalar' and r['family']==1 and (r['selector']&63) in (29,30)]
    bits_constant_body=[];bits_constant_cases=[]
    for i,row in enumerate(bits_constant_rows):
        width=row['width'];ones=(row['selector']&63)==30;value=(1<<width)-1 if ones else 0
        name=f'Bits{width}_'+('Ones' if ones else 'Zero');label=i+1
        bits_constant_body.extend([f'(If (Cast Bool (ScalarOp Bits{width}_EQ (ScalarOp {name}) {corpus.bits(width,value)})) {label})',
                                   '(BCall Halt (SInt 139))',f'(Label {label})'])
        bits_constant_cases.append(dict(id=f'bits-constant/{name}',selector=row['selector'],name=name,
          operands='zero-argument typed constant',expected=f'0x{value:0{max(1,width//4)}x}',approximate=False))
    if len(bits_constant_rows)==16:
        (out/'corpus'/'bits-constants.fm').write_text(corpus.unit(bits_constant_body))
        fixtures.append(dict(name='bits-constants',kind='calls',assertions=16,cases=bits_constant_cases))
    else:
        check('bits-constant-inventory',False)
    flo128_rows=[r for r in registry if r['namespace']=='scalar' and r['family']==4 and r['width']==128 and 32<=(r['selector']&63)<=43]
    flo128_values={'Flo128_Zero':0,'Flo128_One':0x3fff000000000000<<64,
      'Flo128_NegZero':1<<127,'Flo128_NegOne':0xbfff000000000000<<64,
      'Flo128_MinVal':(0xfffeffffffffffff<<64)|((1<<64)-1),
      'Flo128_MaxVal':(0x7ffeffffffffffff<<64)|((1<<64)-1),
      'Flo128_Eps':0x3f8f000000000000<<64,'Flo128_MinNorm':1<<112,
      'Flo128_MinSub':1,'Flo128_PosInf':0x7fff000000000000<<64,
      'Flo128_NegInf':0xffff000000000000<<64,'Flo128_QNaN':0x7fff800000000000<<64}
    flo128_body=[];flo128_cases=[]
    for i,row in enumerate(flo128_rows):
        name=row['name'];value=flo128_values[name];label=i+1
        flo128_body.extend([f'(Set (Glo 1) (ScalarOp {name}))',
                            f'(If (Cast Bool (ScalarOp Bits128_EQ (Glo 1) {corpus.bits(128,value)})) {label})',
                            '(BCall Halt (SInt 139))',f'(Label {label})'])
        flo128_cases.append(dict(id=f'flo128-constant/{name}',selector=row['selector'],name=name,
          operands='zero-argument binary128 interchange constant',expected=f'0x{value:032x}',approximate=False))
    if len(flo128_rows)==12:
        flo128_program=corpus.unit(flo128_body)
        flo128_program=flo128_program.replace('(DDecl Globals (GDecl Clos "smoke" -1 4 0 Init))',
            '(DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl Bits128 "flo128Saved" -1 4 0 Foam))')
        flo128_program=flo128_program[:-2]+f' (Def (Glo 1) {corpus.bits(128,0)}))))'
        (out/'corpus'/'flo128-constants.fm').write_text(flo128_program)
        fixtures.append(dict(name='flo128-constants',kind='calls',assertions=12,cases=flo128_cases))
    else:check('flo128-constant-inventory',False)
    flo128_cmp_rows={r['name']:r for r in registry if r['namespace']=='scalar' and r['family']==4 and r['width']==128 and r['name'] in
                     ('Flo128_Cmp','Flo128_EQ','Flo128_NE','Flo128_LT','Flo128_LE','Flo128_GT','Flo128_GE')}
    if len(flo128_cmp_rows)==7:
        comparisons=[('Flo128_NegInf','Flo128_NegVal',-1),('Flo128_NegOne','Flo128_NegZero',-1),
                     ('Flo128_NegZero','Flo128_Zero',0),('Flo128_MinSub','Flo128_Zero',1),
                     ('Flo128_MaxVal','Flo128_PosInf',-1),('Flo128_QNaN','Flo128_One',0),
                     ('Flo128_SNaN','Flo128_PosInf',0),('Flo128_PosInf','Flo128_One',1)]
        values={'Flo128_NegInf':0xffff000000000000<<64,
                'Flo128_NegVal':(0xfffeffffffffffff<<64)|((1<<64)-1),
                'Flo128_NegOne':0xbfff000000000000<<64,'Flo128_NegZero':1<<127,
                'Flo128_Zero':0,'Flo128_MinSub':1,
                'Flo128_MaxVal':(0x7ffeffffffffffff<<64)|((1<<64)-1),
                'Flo128_PosInf':0x7fff000000000000<<64,'Flo128_QNaN':0x7fff800000000000<<64,
                'Flo128_SNaN':(0x7fff000000000000<<64)|1,'Flo128_One':0x3fff000000000000<<64}
        body=[];cases=[]
        for left,right,expected in comparisons:
            for op in ('Cmp','EQ','NE','LT','LE','GT','GE'):
                name='Flo128_'+op;row=flo128_cmp_rows[name];a128=corpus.bits(128,values[left]);b128=corpus.bits(128,values[right])
                unordered=left.endswith('NaN') or right.endswith('NaN')
                value=(expected if op=='Cmp' else int(
                       (op=='EQ' and not unordered and expected==0) or
                       (op=='NE' and (unordered or expected!=0)) or
                       (op=='LT' and not unordered and expected<0) or
                       (op=='LE' and not unordered and expected<=0) or
                       (op=='GT' and not unordered and expected>0) or
                       (op=='GE' and not unordered and expected>=0)))
                label=len(cases)+1
                if op=='Cmp': condition=f'(BCall SIntEQ (ScalarOp {name} {a128} {b128}) (SInt {value}))'
                else: condition=f'(BCall BoolEQ (Cast Bool (ScalarOp {name} {a128} {b128})) (Bool {value}))'
                body.extend([f'(If {condition} {label})',f'(BCall Halt (SInt {139+len(cases)}))',f'(Label {label})'])
                cases.append(dict(id=f'flo128-compare/{op}/{left}/{right}',selector=row['selector'],name=name,
                                  operands=f'{left}; {right}',expected=str(value),approximate=False))
        (out/'corpus'/'flo128-cmp.fm').write_text(corpus.unit(body))
        fixtures.append(dict(name='flo128-cmp',kind='calls',assertions=len(cases),cases=cases))
    else:check('flo128-comparison-inventory',False)
    flo128_class_rows={r['name']:r for r in registry if r['namespace']=='scalar' and r['family']==4 and r['width']==128 and r['name'] in
                       ('Flo128_IsZero','Flo128_IsNeg','Flo128_IsPos','Flo128_IsFinite','Flo128_IsInf','Flo128_IsNaN','Flo128_SignBit')}
    if len(flo128_class_rows)==7:
        patterns={
          'zero':(0,{'IsZero':1,'IsNeg':0,'IsPos':0,'IsFinite':1,'IsInf':0,'IsNaN':0,'SignBit':0}),
          'negzero':(1<<127,{'IsZero':1,'IsNeg':0,'IsPos':0,'IsFinite':1,'IsInf':0,'IsNaN':0,'SignBit':1}),
          'one':(0x3fff000000000000<<64,{'IsZero':0,'IsNeg':0,'IsPos':1,'IsFinite':1,'IsInf':0,'IsNaN':0,'SignBit':0}),
          'negone':(0xbfff000000000000<<64,{'IsZero':0,'IsNeg':1,'IsPos':0,'IsFinite':1,'IsInf':0,'IsNaN':0,'SignBit':1}),
          'minsub':(1,{'IsZero':0,'IsNeg':0,'IsPos':1,'IsFinite':1,'IsInf':0,'IsNaN':0,'SignBit':0}),
          'negsub':((1<<127)|1,{'IsZero':0,'IsNeg':1,'IsPos':0,'IsFinite':1,'IsInf':0,'IsNaN':0,'SignBit':1}),
          'max':((0x7ffeffffffffffff<<64)|((1<<64)-1),{'IsZero':0,'IsNeg':0,'IsPos':1,'IsFinite':1,'IsInf':0,'IsNaN':0,'SignBit':0}),
          'inf':(0x7fff000000000000<<64,{'IsZero':0,'IsNeg':0,'IsPos':1,'IsFinite':0,'IsInf':1,'IsNaN':0,'SignBit':0}),
          'neginf':(0xffff000000000000<<64,{'IsZero':0,'IsNeg':1,'IsPos':0,'IsFinite':0,'IsInf':1,'IsNaN':0,'SignBit':1}),
          'qnan':(0x7fff800000000000<<64,{'IsZero':0,'IsNeg':0,'IsPos':0,'IsFinite':0,'IsInf':0,'IsNaN':1,'SignBit':0}),
          'snan':((0xffff000000000000<<64)|1,{'IsZero':0,'IsNeg':0,'IsPos':0,'IsFinite':0,'IsInf':0,'IsNaN':1,'SignBit':1})}
        body=[];cases=[]
        for pattern,(bits,expected_by_op) in patterns.items():
            for op,expected in expected_by_op.items():
                name='Flo128_'+op;row=flo128_class_rows[name];label=len(cases)+1;value=corpus.bits(128,bits)
                condition=f'(BCall BoolEQ (Cast Bool (ScalarOp {name} {value})) (Bool {expected}))'
                body.extend([f'(If {condition} {label})',f'(BCall Halt (SInt {139+len(cases)}))',f'(Label {label})'])
                cases.append(dict(id=f'flo128-classification/{op}/{pattern}',selector=row['selector'],name=name,
                                  operands=pattern,expected=str(expected),approximate=False))
        (out/'corpus'/'flo128-classification.fm').write_text(corpus.unit(body))
        fixtures.append(dict(name='flo128-classification',kind='calls',assertions=len(cases),cases=cases))
    else:check('flo128-classification-inventory',False)
    native_float_class_rows={r['name']:r for r in registry if r['namespace']=='scalar' and r['family']==4 and r['width'] in (32,64) and (r['selector']&63) in (47,48,49,50)}
    native_float_class_names={f'Flo{w}_{op}' for w in (32,64) for op in ('IsFinite','IsInf','IsNaN','SignBit')}
    if native_float_class_names==set(native_float_class_rows):
        body=[];cases=[]
        patterns={32:(0,0x80000000,0x3f800000,0xbf800000,1,0x007fffff,0x7f7fffff,0x7f800000,0xff800000,0x7fc00001,0x7f812345,0xff812345),
                  64:(0,0x8000000000000000,0x3ff0000000000000,0xbff0000000000000,1,0x000fffffffffffff,0x7fefffffffffffff,0x7ff0000000000000,0xfff0000000000000,0x7ff8000000000001,0x7ff0123456789abc,0xfff0123456789abc)}
        for width,words in patterns.items():
            expbits=8 if width==32 else 11;fracbits=23 if width==32 else 52;expmax=(1<<expbits)-1
            for raw in words:
                exp=(raw>>fracbits)&expmax;frac=raw&((1<<fracbits)-1);sign=raw>>(width-1)
                expected={'IsFinite':int(exp!=expmax),'IsInf':int(exp==expmax and frac==0),
                          'IsNaN':int(exp==expmax and frac!=0),'SignBit':int(sign)}
                for op,value in expected.items():
                    name=f'Flo{width}_{op}';row=native_float_class_rows[name];label=len(cases)+1
                    bits=corpus.bits(width,raw);arg=f'(Cast {"SFlo" if width==32 else "DFlo"} {bits})'
                    condition=f'(BCall BoolEQ (Cast Bool (ScalarOp {name} {arg})) (Bool {value}))'
                    body.extend([f'(If {condition} {label})',f'(BCall Halt (SInt {139+len(cases)}))',f'(Label {label})'])
                    cases.append(dict(id=f'flo{width}-classification/{op}/{raw:0{width//4}x}',selector=row['selector'],name=name,
                                      operands=f'0x{raw:0{width//4}x}',expected=str(value),approximate=False))
        (out/'corpus'/'flo32-flo64-classification.fm').write_text(corpus.unit(body))
        fixtures.append(dict(name='flo32-flo64-classification',kind='calls',assertions=len(cases),cases=cases))
    else:check('flo32-flo64-classification-inventory',False)
    flo128_unary_rows={r['name']:r for r in registry if r['namespace']=='scalar' and r['family']==4 and r['width']==128 and r['name'] in ('Flo128_Neg','Flo128_Abs','Flo128_Next','Flo128_Prev')}
    if len(flo128_unary_rows)==4:
        unary_inputs={'zero':0,'negzero':1<<127,'one':0x3fff000000000000<<64,'negone':0xbfff000000000000<<64,
                      'minsub':1,'negsub':(1<<127)|1,'max':(0x7ffeffffffffffff<<64)|((1<<64)-1),
                      'inf':0x7fff000000000000<<64,'neginf':0xffff000000000000<<64,
                      'qnan':0x7fff800000000000<<64,'snan':(0xffff000000000000<<64)|1}
        body=[];cases=[]
        for pattern,bits in unary_inputs.items():
            for op in ('Neg','Abs','Next','Prev'):
                if op=='Neg': result=bits ^ (1<<127)
                elif op=='Abs': result=bits & ((1<<127)-1)
                elif ((bits>>112)&0x7fff)==0x7fff and bits&((1<<112)-1): result=bits
                elif op=='Next':
                    if bits==((0x7fff<<112)): result=bits
                    elif bits&((1<<127)-1)==0: result=1
                    elif bits>>127: result=bits-1
                    else: result=bits+1
                else:
                    if bits==((1<<127)|(0x7fff<<112)): result=bits
                    elif bits&((1<<127)-1)==0: result=(1<<127)|1
                    elif bits>>127: result=bits+1
                    else: result=bits-1
                name='Flo128_'+op;row=flo128_unary_rows[name];label=len(cases)+1;value=corpus.bits(128,bits);expected=corpus.bits(128,result)
                condition=f'(ScalarOp Bits128_EQ (Cast Bits128 (ScalarOp {name} {value})) {expected})'
                body.extend([f'(If {condition} {label})',f'(BCall Halt (SInt {139+len(cases)}))',f'(Label {label})'])
                cases.append(dict(id=f'flo128-unary/{op}/{pattern}',selector=row['selector'],name=name,operands=pattern,expected=f'{result:032x}',approximate=False))
        (out/'corpus'/'flo128-unary.fm').write_text(corpus.unit(body))
        fixtures.append(dict(name='flo128-unary',kind='calls',assertions=len(cases),cases=cases))
    else:check('flo128-unary-inventory',False)
    d061_names=('Flo128_Add','Flo128_Sub','Flo128_Neg','Flo128_Abs')
    d061_rows={r['name']:r for r in registry if r['namespace']=='scalar' and r['family']==4 and r['width']==128 and r['name'] in d061_names}
    d061_selectors={'Flo128_Add':0x2700,'Flo128_Sub':0x2701,'Flo128_Neg':0x2704,'Flo128_Abs':0x2705}
    d061_contract=(len(d061_rows)==4 and all(
        (row:=d061_rows[name])['selector']==selector and row['mode']==0 and
        len(row['arguments'])==(2 if name.endswith(('Add','Sub')) else 1) and len(row['results'])==1 and
        all(slot['carrier']=='Bits128' and slot['interpretation']=='Flo128' and slot['width']==128 for slot in row['arguments']+row['results']) and
        all(row['backends'][backend]=='implemented' for backend in ('interpreter','C99','SBCL','Guile'))
        for name,selector in d061_selectors.items()))
    check('flo128-d061-registry-contract',d061_contract,4)
    if len(d061_rows)==4:
        oracle_spec=importlib.util.spec_from_file_location('flo128_d061_oracle',tests/'flo128-addsub-oracle.py')
        oracle_module=importlib.util.module_from_spec(oracle_spec);oracle_spec.loader.exec_module(oracle_module)
        one=0x3fff000000000000<<64;half_ulp=0x3f8e000000000000<<64
        one_half_ulp=0x3f8f800000000000<<64;minnorm=1<<112
        maxfinite=(0x7ffeffffffffffff<<64)|((1<<64)-1)
        pairs=[(0,0),(1<<127,1<<127),(0,1<<127),(1<<127,0),(one,one),(one,one+1),
               (one,half_ulp),(one,one_half_ulp),(minnorm,1),(minnorm-1,1),
               (maxfinite,maxfinite),(maxfinite,(1<<127)|one),(1,(1<<127)|1),
               (one,1),(0x4000000000000000<<64,(1<<127)|one)]
        rng=random.Random(610128)
        for _ in range(64):
            x=rng.getrandbits(128);y=rng.getrandbits(128)
            if ((x>>112)&0x7fff)==0x7fff:x^=1<<112
            if ((y>>112)&0x7fff)==0x7fff:y^=1<<112
            pairs.append((x,y))
        binary=[]
        for x,y in pairs:
            binary.extend((('Add',x,y,oracle_module.oracle(x,y)),
                           ('Sub',x,y,oracle_module.oracle(x,y,True))))
        inf=0x7fff000000000000<<64;neginf=(1<<127)|inf;qnan=0x7fff800000000000<<64
        binary.extend((('Add',qnan,one,qnan),('Sub',qnan,one,qnan),
                       ('Add',inf,neginf,qnan),('Sub',inf,inf,qnan),
                       ('Add',inf,inf,inf),('Sub',neginf,one,neginf)))
        unary=(0,1<<127,one,(1<<127)|one,1,(1<<127)|1,(1<<112)-1,1<<112,
               maxfinite,(1<<127)|maxfinite,inf,neginf,qnan,qnan|1,
               (1<<127)|qnan|0x12345)
        body=[];cases=[]
        def d061_check(op,args,result):
            name='Flo128_'+op;row=d061_rows[name];label=len(cases)+1
            encoded=' '.join(corpus.bits(128,v) for v in args)
            call=f'(ScalarOp {name} {encoded})';expected=corpus.bits(128,result)
            condition=f'(ScalarOp Bits128_EQ (Cast Bits128 {call}) {expected})'
            body.extend([f'(If {condition} {label})',f'(BCall Halt (SInt {139+len(cases)}))',f'(Label {label})'])
            cases.append(dict(id=f'd061/{op}/{label}',selector=row['selector'],name=name,
                              operands='; '.join(f'{v:032x}' for v in args),expected=f'{result:032x}',approximate=False))
        for op,x,y,expected in binary:d061_check(op,(x,y),expected)
        for x in unary:
            d061_check('Neg',(x,),x^(1<<127))
            d061_check('Abs',(x,),x&((1<<127)-1))
        (out/'corpus'/'flo128-d061.fm').write_text(corpus.unit(body))
        fixtures.append(dict(name='flo128-d061',kind='calls',assertions=len(cases),cases=cases))
    else:check('flo128-d061-operation-inventory',False)
    flo128_addsub_rows={r['name']:r for r in registry if r['namespace']=='scalar' and r['family']==4 and r['width']==128 and r['name'] in ('Flo128_Add','Flo128_Sub','Flo128_Mul','Flo128_Div','Flo128_Sqrt')}
    if len(flo128_addsub_rows)==5:
        one=0x3fff000000000000<<64; two=0x4000000000000000<<64; tiny=1
        half_ulp=0x3f8e000000000000<<64
        one_and_half_ulp=(0x3f8f800000000000<<64)
        maxfinite=(0x7ffeffffffffffff<<64)|((1<<64)-1)
        samples=[('Add',one,one,two),('Sub',two,one,one),('Mul',one,one,one),
                 ('Mul',one,two,two),('Mul',0xbfff000000000000<<64,one,0xbfff000000000000<<64),
                 ('Mul',tiny,one,tiny),('Mul',maxfinite,two,0x7fff000000000000<<64),
                 ('Mul',0,0xffff000000000000<<64,0x7fff800000000000<<64),
                 ('Mul',1<<127,one,1<<127),('Add',one,tiny,one),
                 ('Div',one,one,one),('Div',one,two,0x3ffe000000000000<<64),
                 ('Div',tiny,one,tiny),('Div',one,tiny,0x7fff000000000000<<64),
                 ('Div',0,0,0x7fff800000000000<<64),('Div',one,0,0x7fff000000000000<<64),
                 ('Div',one,0xffff000000000000<<64,1<<127),
                 ('Sqrt',one,0,one),('Sqrt',two,0,0x3fff6a09e667f3bcc908b2fb1366ea95),
                 ('Sqrt',1<<127,0,1<<127),('Sqrt',0xffff000000000000<<64,0,0x7fff800000000000<<64),
                 ('Sqrt',0xbfff000000000000<<64,0,0x7fff800000000000<<64),
                 ('Sqrt',0x7fff000000000000<<64,0,0x7fff000000000000<<64),
                 ('Sub',one,one,0),('Add',0x7fff000000000000<<64,one,0x7fff000000000000<<64),
                 ('Add',0x7fff000000000000<<64,0xffff000000000000<<64,0x7fff800000000000<<64),
                 ('Sub',0,1,((1<<127)|1)),('Add',0,1,1),
                 ('Add',one,half_ulp,one),('Add',one,one_and_half_ulp,one+2),
                 ('Add',maxfinite,maxfinite,0x7fff000000000000<<64),('Sub',tiny,tiny,0)]
        oracle_spec=importlib.util.spec_from_file_location('flo128_oracle',tests/'flo128-addsub-oracle.py')
        oracle_module=importlib.util.module_from_spec(oracle_spec);oracle_spec.loader.exec_module(oracle_module)
        rng=random.Random(128050)
        for _ in range(64):
            bits=(rng.getrandbits(1)<<127)|(rng.randrange(0x7fff)<<112)|rng.getrandbits(112)
            samples.append(('Sqrt',bits,0,oracle_module.oracle_sqrt(bits)))
        body=[];cases=[]
        for op,left,right,expected in samples:
            name='Flo128_'+op;row=flo128_addsub_rows[name];label=len(cases)+1
            x=corpus.bits(128,left);y=corpus.bits(128,right);z=corpus.bits(128,expected)
            call=f'(ScalarOp {name} {x})' if op=='Sqrt' else f'(ScalarOp {name} {x} {y})'
            body.extend([f'(If (ScalarOp Bits128_EQ (Cast Bits128 {call}) {z}) {label})',
                         f'(BCall Halt (SInt {139+len(cases)}))',f'(Label {label})'])
            cases.append(dict(id=f'flo128-addsub/{op}/{label}',selector=row['selector'],name=name,
                              operands=f'{left:032x}; {right:032x}',expected=f'{expected:032x}',approximate=False))
        (out/'corpus'/'flo128-addsub.fm').write_text(corpus.unit(body))
        fixtures.append(dict(name='flo128-addsub',kind='calls',assertions=len(cases),cases=cases))
    else:check('flo128-addsub-inventory',False)
    # Flo16 is carried through FOAM as Bits16, but every operation retains its
    # binary16 interpretation in the live registry and backend lowering.
    flo16_names=('Flo16_Add','Flo16_Sub','Flo16_Mul','Flo16_Div','Flo16_Neg','Flo16_Abs','Flo16_Sqrt',
                 'Flo16_Next','Flo16_Prev','Flo16_Cmp','Flo16_EQ','Flo16_NE','Flo16_LT','Flo16_LE','Flo16_GT','Flo16_GE',
                 'Flo16_IsZero','Flo16_IsNeg','Flo16_IsPos','Flo16_IsFinite','Flo16_IsInf','Flo16_IsNaN','Flo16_SignBit',
                 'Flo16_Zero','Flo16_One','Flo16_NegZero','Flo16_NegOne','Flo16_MinVal','Flo16_MaxVal','Flo16_Eps','Flo16_MinNorm',
                 'Flo16ToFlo32')
    flo16_rows={r['name']:r for r in registry if r['namespace']=='scalar' and r['family']==4 and r['width']==16 and r['name'] in flo16_names}
    if len(flo16_rows)==len(flo16_names):
        f16spec=importlib.util.spec_from_file_location('flo16_exact_oracle',tests/'flo16-oracle.py')
        f16=importlib.util.module_from_spec(f16spec);f16spec.loader.exec_module(f16)
        edge=[(0,0),(1,0x03ff),(0x03ff,0x0400),(0x3c00,0x3c01),
              (0x7bff,0x4000),(0x7c00,0xfc00),(0,0x7c00),(0x7e00,0x3c00)]
        # The independent C oracle is exhaustive for unary inputs and includes
        # thousands of exact binary pairs. Hosted source and compiled checks
        # use edge witnesses at every Q level to keep rational execution bounded.
        body=[];cases=[]
        def f16_case(op,left,right,expected):
            row=flo16_rows['Flo16_'+op];label=len(cases)+1
            x=corpus.bits(16,left);y=corpus.bits(16,right) if right is not None else None
            if op in ('Add','Sub','Mul','Div','Neg','Abs','Sqrt'):
                call=f'(ScalarOp Flo16_{op} {x})' if op in ('Neg','Abs','Sqrt') else f'(ScalarOp Flo16_{op} {x} {y})'
                condition=f'(ScalarOp Bits16_EQ (Cast Bits16 {call}) {corpus.bits(16,expected)})'
            elif op in ('Next','Prev'):
                condition=f'(ScalarOp Bits16_EQ (Cast Bits16 (ScalarOp Flo16_{op} {x})) {corpus.bits(16,expected)})'
            elif op=='Cmp':condition=f'(BCall SIntEQ (ScalarOp Flo16_Cmp {x} {y}) (SInt {expected}))'
            elif op in ('EQ','NE','LT','LE','GT','GE'):
                condition=f'(BCall BoolEQ (Cast Bool (ScalarOp Flo16_{op} {x} {y})) (Bool {expected}))'
            elif op in ('IsZero','IsNeg','IsPos','IsFinite','IsInf','IsNaN','SignBit'):
                condition=f'(BCall BoolEQ (Cast Bool (ScalarOp Flo16_{op} {x})) (Bool {expected}))'
            else:condition=f'(ScalarOp Bits16_EQ (Cast Bits16 (ScalarOp Flo16_{op})) {corpus.bits(16,expected)})'
            body.extend([f'(If {condition} {label})',f'(BCall Halt (SInt {139+len(cases)}))',f'(Label {label})'])
            cases.append(dict(id=f'flo16/{op}/{label}',selector=row['selector'],name=row['name'],
                              operands=f'{left:04x}'+(f'; {right:04x}' if right is not None else ''),expected=f'{expected:04x}' if op not in ('Cmp','EQ','NE','LT','LE','GT','GE','IsZero','IsNeg','IsPos','IsFinite','IsInf','IsNaN','SignBit') else str(expected),approximate=False))
        for left,right in edge:
            for op,fn in (('Add',f16.add),('Sub',lambda x,y:f16.add(x,y^f16.SIGN)),('Mul',f16.mul),('Div',f16.div)):
                f16_case(op,left,right,fn(left,right))
            if f16.nan(left) or f16.nan(right):cmp=0
            else:cmp=(f16.value(left)>f16.value(right))-(f16.value(left)<f16.value(right))
            f16_case('Cmp',left,right,cmp)
            for op,val in (('EQ',int(not(f16.nan(left) or f16.nan(right)) and cmp==0)),
                           ('NE',int(f16.nan(left) or f16.nan(right) or cmp!=0)),
                           ('LT',int(not(f16.nan(left) or f16.nan(right)) and cmp<0)),
                           ('LE',int(not(f16.nan(left) or f16.nan(right)) and cmp<=0)),
                           ('GT',int(not(f16.nan(left) or f16.nan(right)) and cmp>0)),
                           ('GE',int(not(f16.nan(left) or f16.nan(right)) and cmp>=0))):f16_case(op,left,right,val)
            for op,val in (('Neg',left^f16.SIGN),('Abs',left&0x7fff),('Sqrt',f16.sqrt(left))):f16_case(op,left,right,val)
            for op,val in (('Next',f16.next_value(left)),('Prev',f16.prev_value(left))):f16_case(op,left,None,val)
            for op,val in zip(('IsZero','IsNeg','IsPos','IsFinite','IsInf','IsNaN','SignBit'),f16.classification(left)):
                f16_case(op,left,None,val)
        for op,val in zip(('Zero','One','NegZero','NegOne','MinVal','MaxVal','Eps','MinNorm'),
                          (0,0x3c00,0x8000,0xbc00,0xfbff,0x7bff,0x1400,0x0400)):
            f16_case(op,0,None,val)
        row=flo16_rows['Flo16ToFlo32']
        for half in (0x0000,0x8000,0x0001,0x03ff,0x0400,0x3c00,0x7bff,
                     0x7c00,0xfc00,0x7e00,0xfe00):
            sign=(half&0x8000)<<16;exponent=(half>>10)&31;fraction=half&1023
            if exponent==31:
                expected=sign|0x7f800000|(0 if fraction==0 else 0x00400000)
            elif exponent==0 and fraction==0:expected=sign
            elif exponent==0:
                lead=fraction.bit_length()-1
                expected=sign|((lead+103)<<23)|((fraction<<(23-lead))&0x7fffff)
            else:expected=sign|((exponent+112)<<23)|(fraction<<13)
            label=len(cases)+1;x=corpus.bits(16,half);y=corpus.bits(32,expected)
            condition=f'(ScalarOp Bits32_EQ (Cast Bits32 (ScalarOp Flo16ToFlo32 {x})) {y})'
            body.extend([f'(If {condition} {label})',f'(BCall Halt (SInt {139+len(cases)}))',f'(Label {label})'])
            cases.append(dict(id=f'flo16/to-flo32/{label}',selector=row['selector'],name=row['name'],
                              operands=f'{half:04x}',expected=f'{expected:08x}',approximate=False))
        (out/'corpus'/'flo16-core.fm').write_text(corpus.unit(body))
        fixtures.append(dict(name='flo16-core',kind='calls',assertions=len(cases),cases=cases))
    else:check('flo16-operation-inventory',False)

    # Cross-format conversions use exact interchange decoders and a rational
    # RN-even oracle. Float16/128 stay in their Bits carriers; Float32/64 are
    # converted to and from their raw interchange words at the fixture edge.
    conversion_pairs=((32,16),(64,16),(128,16),(128,32),(16,64),(128,64),(16,128),(32,128),(64,128))
    conversion_names={f'Flo{s}ToFlo{d}' for s,d in conversion_pairs}
    conversion_rows={r['name']:r for r in registry if r['namespace']=='scalar' and r['name'] in conversion_names}
    def decode_ieee(raw,width):
        p,eb={16:(11,5),32:(24,8),64:(53,11),128:(113,15)}[width]
        fb=p-1;ex=(raw>>fb)&((1<<eb)-1);fr=raw&((1<<fb)-1);sign=raw>>(width-1)
        if ex==((1<<eb)-1):return ('nan' if fr else 'inf',sign)
        if ex==0 and fr==0:return ('finite',sign,Fraction(0))
        sig=fr if ex==0 else (1<<fb)|fr
        power=(1-((1<<(eb-1))-1)-fb) if ex==0 else ex-((1<<(eb-1))-1)-fb
        value=Fraction(sig)*(Fraction(2)**power)
        return ('finite',sign,-value if sign else value)
    def convert_ieee(raw,source,destination):
        decoded=decode_ieee(raw,source);sign=decoded[1];p,eb={16:(11,5),32:(24,8),64:(53,11),128:(113,15)}[destination]
        if decoded[0]=='nan':return (sign<<(destination-1))|(((1<<eb)-1)<<(p-1))|(1<<(p-2))
        if decoded[0]=='inf':return (sign<<(destination-1))|(((1<<eb)-1)<<(p-1))
        result=corpus.ieee_bits(decoded[2],destination)
        return (sign<<(destination-1)) if decoded[2]==0 else result
    if len(conversion_rows)==len(conversion_pairs):
        rng=random.Random(39057)
        exact_values=(Fraction(0),Fraction(1),Fraction(-1),Fraction(1,2**25),
                      Fraction(3,2**25),Fraction(1)+Fraction(1,2**11),
                      Fraction(1)+Fraction(3,2**12),Fraction(65504),Fraction(65520),
                      Fraction(1,2**149),Fraction(1,2**1074))
        def conversion_samples(width):
            total=1<<width;mask=total-1
            samples={0,1,mask,1<<(width-1),(1<<(width-1))|1}
            p,eb={16:(11,5),32:(24,8),64:(53,11),128:(113,15)}[width]
            fb=p-1;emax=(1<<eb)-1
            samples.update((1,((1<<fb)-1),1<<fb, (1<<fb)-1,
                            ((emax-1)<<fb)|((1<<fb)-1),emax<<fb,
                            (1<<(width-1))|(emax<<fb),
                            (emax<<fb)|1,(1<<(width-1))|(emax<<fb)|1,
                            (emax<<fb)|(1<<(fb-1))|5))
            for value in exact_values:
                if value:
                    word=corpus.ieee_bits(value,width);samples.add(word)
                    samples.add(corpus.ieee_bits(-value,width))
            for _ in range(24):
                if width==128:
                    exp=rng.randrange(1,emax)
                    word=(rng.getrandbits(1)<<(width-1))|(exp<<fb)|rng.getrandbits(fb)
                else:word=rng.getrandbits(width)
                samples.add(word&mask)
            return sorted(samples)
        for source,destination in conversion_pairs:
            name=f'Flo{source}ToFlo{destination}';row=conversion_rows[name]
            conversion_body=[];conversion_cases=[]
            for raw in conversion_samples(source):
                if source==16:operand=corpus.bits(16,raw)
                elif source==32:operand=f'(Cast SFlo {corpus.bits(32,raw)})'
                elif source==64:operand=f'(Cast DFlo {corpus.bits(64,raw)})'
                else:operand=corpus.bits(128,raw)
                expected=convert_ieee(raw,source,destination);label=len(conversion_cases)+1
                result=f'(Cast Bits{destination} (ScalarOp {name} {operand}))'
                condition=f'(ScalarOp Bits{destination}_EQ {result} {corpus.bits(destination,expected)})'
                conversion_body.extend([f'(If {condition} {label})',
                                        f'(BCall Halt (SInt {139+len(conversion_cases)}))',
                                        f'(Label {label})'])
                conversion_cases.append(dict(id=f'float-format/{name}/{raw:0{source//4}x}',selector=row['selector'],
                    name=name,operands=f'{raw:0{source//4}x}',expected=f'{expected:0{destination//4}x}',approximate=False))
            fixture_name='flo-conversions-part-'+name
            (out/'corpus'/(fixture_name+'.fm')).write_text(corpus.unit(conversion_body))
            fixtures.append(dict(name=fixture_name,kind='calls',assertions=len(conversion_cases),cases=conversion_cases))
    else:check('flo-format-conversion-inventory',False)
    if not a.selector_name or set(a.selector_name)&flo128_integer_names:
        wanted=flo128_integer_names if not a.selector_name else set(a.selector_name)&flo128_integer_names
        conversion_rows={r['name']:r for r in registry if r['namespace']=='scalar' and r['name'] in wanted}
        body=[];cases=[]
        def conversion_case(name, expression, width, expected, operands):
            row=conversion_rows[name];label=len(cases)+1
            condition=f'(BCall Bits{width}_EQ {expression} {corpus.bits(width,expected)})'
            body.extend([f'(If {condition} {label})',f'(BCall Halt (SInt {139+len(cases)}))',f'(Label {label})'])
            cases.append(dict(id=f'flo128-integer-conversion/{name}/{label}',selector=row['selector'],name=name,
                              operands=operands,expected=f'{expected:0{max(1,width//4)}x}',approximate=False))
        for width in (16,32,64,128):
            for kind in ('Int','Nat'):
                name=f'{kind}{width}ToFlo128'
                if name not in wanted:continue
                signed=kind=='Int';mask=(1<<width)-1
                values={0,1,-(1<<(width-1)) if signed else (1<<width)-1}
                if signed:values.update((-1,(1<<(width-1))-1))
                if width==128:values.update(((1<<113),(1<<113)+1,(1<<113)+3))
                for value in sorted(values):
                    raw=value&mask;expected=corpus.ieee_bits(Fraction(value),128)
                    conversion_case(name,f'(BCall {name} {corpus.bits(width,raw)})',128,expected,
                                    f'{value} (raw {raw:0{width//4}x})')
        # Construct valid boundary and fractional inputs. Invalid/non-finite
        # cases are checked as explicit conversion-error statuses by the exact
        # portable-kernel oracle, not as successful FOAM result expressions.
        float_values={Fraction(0),Fraction(1),Fraction(-1),Fraction(1,2),Fraction(-1,2),
                      Fraction(-3,4),Fraction(-5,4),Fraction(1,1<<16382),Fraction(1,1<<16494)}
        for width in (16,32,64,128):
            for kind in ('Int','Nat'):
                name=f'Flo128To{kind}{width}'
                if name not in wanted:continue
                signed=kind=='Int'
                if signed:
                    low=-(1<<(width-1));high=(1<<(width-1))-1
                    float_values.update((Fraction(low),Fraction(low)-Fraction(3,4),
                                         Fraction(high),Fraction(high)+Fraction(3,4)))
                    if width==128:
                        float_values.update((Fraction((1<<127)-(1<<14)),Fraction(-(1<<127))))
                else:
                    high=(1<<width)-1
                    float_values.update((Fraction(0),Fraction(high),Fraction(high)+Fraction(3,4),Fraction(-3,4)))
                    if width==128:float_values.add(Fraction((1<<128)-(1<<15)))
                seen=set()
                for value in sorted(float_values):
                    raw=corpus.ieee_bits(value,128)
                    if raw in seen:continue
                    seen.add(raw)
                    actual=decode_ieee(raw,128)[2]
                    truncated=abs(actual.numerator)//actual.denominator
                    if actual<0:truncated=-truncated
                    low=-(1<<(width-1)) if signed else 0
                    high=(1<<(width-1))-1 if signed else (1<<width)-1
                    if low<=truncated<=high:
                        conversion_case(name,f'(BCall {name} {corpus.bits(128,raw)})',width,
                                        truncated&((1<<width)-1),f'{raw:032x} -> trunc({rational_diagnostic(actual)})')
        if len(conversion_rows)==len(wanted):
            (out/'corpus'/'flo128-integer-conversions.fm').write_text(corpus.unit(body))
            fixtures.append(dict(name='flo128-integer-conversions',kind='calls',assertions=len(cases),cases=cases))
        else:check('flo128-integer-conversion-inventory',False)
    # Numeric Cmp returns IntW on every family. Compare exact signed results,
    # including signed zero for floats, through all four executable backends.
    cmp_body=[];cmp_cases=[]
    def cmp_check(name,left,right,expected,selector):
        cmp_body.append(f'(If (BCall SIntEQ (ScalarOp {name} {left} {right}) (SInt {expected})) {len(cmp_cases)+1})')
        cmp_body.extend([f'(BCall Halt (SInt {139+len(cmp_cases)}))',f'(Label {len(cmp_cases)+1})'])
        cmp_cases.append(dict(id=f'cmp/{name}/{len(cmp_cases)}',selector=selector,name=name,operands=f'{left}; {right}',expected=str(expected),approximate=False))
    for row in registry:
        if row['namespace']!='scalar' or row['family'] not in (2,3) or (row['selector']&63)!=16:continue
        w=row['width'];kind='Int' if row['family']==2 else 'Nat';name=f'{kind}{w}_Cmp'
        if kind=='Int':
            low=(1<<(w-1));high=low-1
            cmp_check(name,corpus.bits(w,low),corpus.bits(w,0),-1,row['selector'])
            cmp_check(name,corpus.bits(w,0),corpus.bits(w,0),0,row['selector'])
            if w==1:cmp_check(name,corpus.bits(w,0),corpus.bits(w,low),1,row['selector'])
            else:cmp_check(name,corpus.bits(w,high),corpus.bits(w,0),1,row['selector'])
        else:
            high=(1<<w)-1
            cmp_check(name,corpus.bits(w,0),corpus.bits(w,high),-1,row['selector'])
            cmp_check(name,corpus.bits(w,high),corpus.bits(w,high),0,row['selector'])
            cmp_check(name,corpus.bits(w,high),corpus.bits(w,0),1,row['selector'])
    for width in (32,64):
        name=f'Flo{width}_Cmp'; row=next(r for r in registry if r['namespace']=='scalar' and r['name']==name)
        for left,right,expected in [('1.0','2.0',-1),('2.0','1.0',1),('-0.0','0.0',0),('1.0','1.0',0)]:
            tag='SFlo' if width==32 else 'DFlo'
            cmp_check(name,f'({tag} {left})',f'({tag} {right})',expected,row['selector'])
    if cmp_cases:
        (out/'corpus'/'numeric-cmp-intw.fm').write_text(corpus.unit(cmp_body))
        fixtures.append(dict(name='numeric-cmp-intw',kind='calls',assertions=len(cmp_cases),cases=cmp_cases))
    if not (a.case or a.selector_name) and a.backend in ('SBCL','both') and not missing_backend('SBCL','SBCL/availability'):
        oracle = f'(load {json.dumps(sbcl_path(root/"lib/foam_l.lsp"))})\n'
        oracle += '(assert (not (fboundp (find-symbol "FOAM-FMA-EXACT-FINITE" "FOAM"))))\n'
        oracle += f'(load {json.dumps(sbcl_path(root/"lib/foam_l_fma_exact_finite.lsp"))})\n(in-package "FOAM")\n'
        oracle += "(assert (= (|FoamFloat32Bits| (foam-fma-exact-finite 1.000244140640f0 1.000244140640f0 (scale-float 1.0f0 -60) 'single-float)) #x3f801001))\n"
        oracle += "(assert (= (|FoamFloat64Bits| (foam-fma-exact-finite (+ 1d0 (scale-float 1d0 -27)) (- 1d0 (scale-float 1d0 -27)) -1d0 'double-float)) #xbc90000000000000))\n"
        oracle += '''(assert (= (foam-fma-exact-finite 1f0 1f0 (scale-float 1f0 -24)
                                     'single-float) 1f0))
(assert (= (foam-fma-exact-finite -1d0 1d0 (scale-float -1d0 -53)
                                  'double-float) -1d0))
(assert (= (foam-fma-exact-finite 1f0 0f0 least-positive-single-float
                                  'single-float) least-positive-single-float))
(assert (= (foam-fma-exact-finite 1d0 0d0 least-positive-double-float
                                  'double-float) least-positive-double-float))
'''
        (out/'oracle.lsp').write_text(oracle)
        rc,so,se=run('optional-finite-oracle',['sbcl','--noinform','--no-userinit','--no-sysinit','--script','oracle.lsp'])
        check('SBCL/finite-oracle-default-off-and-witnesses',rc==0,7)
    # Exercise the actual typed calling convention, globals and native values too.
    calls=tests/'foamc-selector-calls.fm'
    shutil.copyfile(calls,out/'corpus'/'scalar-calls.fm')
    fixtures.append(dict(name='scalar-calls',kind='calls',assertions=4,cases=[dict(id='calling-convention/Int128-Nat128',selector=foam['selector'],name=foam['name'],operands='closures, parameters, globals and multiple results',expected='42 then quotient=8 remainder=2, effects=2',approximate=False) for foam in registry if foam['name']=='Int128_Add']))
    shutil.copyfile(tests/'foam-scalar-order.fm',out/'corpus'/'scalar-order.fm')
    fixtures.append(dict(name='scalar-order',kind='calls',assertions=2,cases=[dict(id='operand-order/Int32_Sub',selector=next(r['selector'] for r in registry if r['name']=='Int32_Sub'),name='Int32_Sub',operands='two stateful calls yielding 1 then 2',expected='0xffffffff and effects=2',approximate=False)]))
    shutil.copyfile(tests/'foam-scalar-multi-calls.fm',out/'corpus'/'scalar-multi-calls.fm')
    fixtures.append(dict(name='scalar-multi-calls',kind='calls',assertions=5,cases=[dict(id='calling-convention/Nat128_Div/stateful',selector=next(r['selector'] for r in registry if r['name']=='Nat128_Div'),name='Nat128_Div',operands='stateful operand calls and multiple-result return',expected='quotient=8 remainder=3, effects=4',approximate=False)]))
    shutil.copyfile(tests/'foam-scalar-float-calls.fm',out/'corpus'/'scalar-float-calls.fm')
    fixtures.append(dict(name='scalar-float-calls',kind='calls',assertions=13,cases=[dict(id='calling-convention/mixed-FP-Bits128-Flo128',selector=r['selector'],name=r['name'],operands='closures, globals, mixed results, and Flo128 carrier call/return',expected='42, 3.75, mixed tuple (1.75,5.0,42), Flo128 2.0',approximate=False) for r in registry if r['name'] in ('Flo32_Add','Flo64_Mul','Int128_Add','Flo128_Add')]))
    shutil.copyfile(tests/'foam-flo-minval.fm',out/'corpus'/'flo-minval.fm')
    fixtures.append(dict(name='flo-minval',kind='calls',assertions=2,cases=[
        dict(id='flo-minval/Flo32',selector=next(r['selector'] for r in registry if r['name']=='Flo32_MinVal'),name='Flo32_MinVal',operands='zero-argument binary32 constant, bitcast to Bits32',expected='0xff7fffff',approximate=False),
        dict(id='flo-minval/Flo64',selector=next(r['selector'] for r in registry if r['name']=='Flo64_MinVal'),name='Flo64_MinVal',operands='zero-argument binary64 constant, bitcast to Bits64',expected='0xffefffffffffffff',approximate=False)]))
    # D065: exact interchange-word oracle for minimumNumber/maximumNumber and
    # sign-independent classification across every mature float carrier.
    d065_rows={r['name']:r for r in registry if r['namespace']=='scalar' and r['family']==4 and r['name'] in
               {f'Flo{w}_{op}' for w in (16,32,64,128) for op in ('Min','Max','Classify')}}
    d065_selectors={f'Flo{w}_{op}':(0x2000+(w.bit_length()-1)*0x100+local)
                    for w in (16,32,64,128) for op,local in (('Min',10),('Max',11),('Classify',12))}
    def d065_typed_slots(name,row):
        width=row['width'];carrier={16:'Bits16',32:'SFlo',64:'DFlo',128:'Bits128'}[width]
        args=row['arguments'];results=row['results'];classify=name.endswith('_Classify')
        expected_args=1 if classify else 2
        valid=(len(args)==expected_args and len(results)==1 and
               all(slot['carrier']==carrier and slot['interpretation']==f'Flo{width}' and slot['width']==width for slot in args))
        if classify:return valid and results[0]['carrier']=='SInt'
        return valid and results[0]['carrier']==carrier and results[0]['interpretation']==f'Flo{width}' and results[0]['width']==width
    d065_contract=(len(d065_rows)==12 and all(
        row['selector']==d065_selectors[name] and row['mode']==0 and d065_typed_slots(name,row) and
        all(row['backends'][backend]=='implemented' for backend in ('interpreter','C99','SBCL','Guile'))
        for name,row in d065_rows.items()))
    check('flo-minmax-classify-registry-contract',d065_contract,12)
    if d065_contract:
        patterns={
          16:[0,0x8000,0x3c00,0xbc00,1,0x8001,0x7bff,0x7c00,0xfc00,0x7e11,0xfe22],
          32:[0,0x80000000,0x3f800000,0xbf800000,1,0x80000001,0x7f7fffff,0x7f800000,0xff800000,0x7fc12345,0xffc54321],
          64:[0,0x8000000000000000,0x3ff0000000000000,0xbff0000000000000,1,0x8000000000000001,0x7fefffffffffffff,0x7ff0000000000000,0xfff0000000000000,0x7ff8123456789abc,0xfff8abcdef012345],
          128:[0,1<<127,0x3fff000000000000<<64,0xbfff000000000000<<64,1,(1<<127)|1,
               (0x7ffeffffffffffff<<64)|((1<<64)-1),0x7fff000000000000<<64,0xffff000000000000<<64,
               (0x7fff800000000000<<64)|0x12345,(0xffff800000000000<<64)|0x54321]}
        def fclass(width,raw):
            eb,fb={16:(5,10),32:(8,23),64:(11,52),128:(15,112)}[width]
            exp=(raw>>fb)&((1<<eb)-1);frac=raw&((1<<fb)-1)
            return 0 if exp==0 and frac==0 else 1 if exp==0 else 2 if exp!=((1<<eb)-1) else 3 if frac==0 else 4
        def total_key(width,raw):
            mask=(1<<width)-1;sign=1<<(width-1)
            return (mask^raw) if raw&sign else (raw^sign)
        body=[];cases=[]
        def raw_arg(width,raw):
            bits=corpus.bits(width,raw)
            return f'(Cast {"SFlo" if width==32 else "DFlo"} {bits})' if width in (32,64) else bits
        def minmax_case(width,op,a,b,expected):
            name=f'Flo{width}_{op}';row=d065_rows[name];label=len(cases)+1
            call=f'(ScalarOp {name} {raw_arg(width,a)} {raw_arg(width,b)})'
            actual=f'(ScalarOp Flo{width}_BitcastBits{width} {call})' if width in (32,64) else f'(Cast Bits{width} {call})'
            condition=f'(ScalarOp Bits{width}_EQ {actual} {corpus.bits(width,expected)})'
            body.extend([f'(If {condition} {label})',f'(BCall Halt (SInt {139+len(cases)}))',f'(Label {label})'])
            cases.append(dict(id=f'd065/{width}/{op}/{label}',selector=row['selector'],name=name,
                              operands=f'{a:0{width//4}x}; {b:0{width//4}x}',expected=f'{expected:0{width//4}x}',approximate=False))
        for width,words in patterns.items():
            qnan={16:0x7e00,32:0x7fc00000,64:0x7ff8000000000000,128:0x7fff800000000000<<64}[width]
            pairs=[(words[2],words[3]),(words[3],words[2]),(words[0],words[1]),(words[1],words[0]),
                   (words[4],words[5]),(words[6],words[7]),(words[8],words[6]),
                   (words[9],words[2]),(words[2],words[9]),(words[10],words[3]),(words[9],words[10])]
            for a0,b0 in pairs:
                for op,maximum in (('Min',False),('Max',True)):
                    ca,cb=fclass(width,a0),fclass(width,b0)
                    if ca==4: expected=qnan if cb==4 else b0
                    elif cb==4: expected=a0
                    elif ca==0 and cb==0:
                        sign=1<<(width-1);expected=((a0&b0) if maximum else (a0|b0))&sign
                    else: expected=a0 if ((total_key(width,a0)>=total_key(width,b0)) if maximum else (total_key(width,a0)<=total_key(width,b0))) else b0
                    minmax_case(width,op,a0,b0,expected)
            for raw in words:
                name=f'Flo{width}_Classify';row=d065_rows[name];label=len(cases)+1;expected=fclass(width,raw)
                condition=f'(BCall SIntEQ (ScalarOp {name} {raw_arg(width,raw)}) (SInt {expected}))'
                body.extend([f'(If {condition} {label})',f'(BCall Halt (SInt {139+len(cases)}))',f'(Label {label})'])
                cases.append(dict(id=f'd065/{width}/Classify/{raw:0{width//4}x}',selector=row['selector'],name=name,
                                  operands=f'{raw:0{width//4}x}',expected=str(expected),approximate=False))
        (out/'corpus'/'flo-minmax-classify.fm').write_text(corpus.unit(body))
        fixtures.append(dict(name='flo-minmax-classify',kind='calls',assertions=len(cases),cases=cases))
    shutil.copyfile(tests/'foam-b41-7-het-size-only.fm',out/'corpus'/'b417-het-size-only.fm')
    fixtures.append(dict(name='b417-het-size-only',kind='calls',assertions=3,cases=[
        dict(id='b417/Het/size-only/Bits64',selector=next(r['selector'] for r in registry if r['name']=='Bits64_EQ'),name='Bits64_EQ',operands='size-only Values format with eight-byte Bits64 field',expected='42',approximate=False),
        dict(id='b417/Het/size-only/Bits128',selector=next(r['selector'] for r in registry if r['name']=='Bits128_EQ'),name='Bits128_EQ',operands='sixteen-byte Bits128 field; no inference from equal storage widths',expected='0x100f0e0d0c0b0a090807060504030201',approximate=False),
        dict(id='b417/Het/empty-Box-GC',namespace='legacy',selector=next(r['selector'] for r in registry if r['name']=='IsBoxHet'),name='IsBoxHet',operands='zero-field Het boxed, collected and unboxed using its distinct reference code',expected='true',approximate=False)]))
    shutil.copyfile(tests/'foam-raw-record.fm',out/'corpus'/'raw-record.fm')
    fixtures.append(dict(name='raw-record',kind='calls',assertions=2,cases=[
        dict(id='raw-record/RRFmt-RRNew-RRElt/SInt',selector=next(r['selector'] for r in registry if r['name']=='Int32_EQ'),name='Int32_EQ',operands='dynamic two-field RRFmt, RRNew, RRElt and typed scalar load/store',expected='42',approximate=False),
        dict(id='raw-record/RRFmt-RRNew-RRElt/Bits128',selector=next(r['selector'] for r in registry if r['name']=='Flo128_Cmp'),name='Flo128_Cmp',operands='dynamic 128-bit second field and typed load/store',expected='binary128 1.0',approximate=False)]))
    shutil.copyfile(tests/'foam-raw-record-reference-liveness.fm',out/'corpus'/'raw-record-reference-liveness.fm')
    fixtures.append(dict(name='raw-record-reference-liveness',kind='calls',assertions=3,cases=[
        dict(id='raw-record-reference-liveness/alias-mutation',selector=next(r['selector'] for r in registry if r['name']=='Int32_EQ'),name='Int32_EQ',operands='Rec mutation visible through typed RRec field alias before collection',expected='42 through both aliases',approximate=False),
        dict(id='raw-record-reference-liveness/pre-GC-retention',selector=next(r['selector'] for r in registry if r['name']=='Int32_EQ'),name='Int32_EQ',operands='raw field keeps Rec reachable after original local is cleared before GC',expected='42 in raw field',approximate=False),
        dict(id='raw-record-reference-liveness/post-GC-retention',selector=next(r['selector'] for r in registry if r['name']=='Int32_EQ'),name='Int32_EQ',operands='raw field keeps Rec reachable through StoForceGC and mutation',expected='43 through retrieved reference',approximate=False)]))
    shutil.copyfile(tests/'foam-b41-7b-idata.fm',out/'corpus'/'b417b-idata.fm')
    fixtures.append(dict(name='b417b-idata',kind='calls',assertions=4,cases=[
        dict(id='b417b-idata',namespace='legacy',selector=next(r['selector']for r in registry if r['name']=='TryBoxIData'),
             name='TryBoxIData',operands='signed Word bits, canonical Bool validity, multi-result AO transport',
             expected='-1 round trip; signed maximum refused',approximate=False)]))
    # B41.7b: exact type/access proof and conservative negative controls.
    for name in ['raw-typed-reference','raw-type-mismatch','raw-escape']:
        stem='b417b-'+name
        shutil.copyfile(tests/('foam-b41-7b-'+name+'.fm'),out/'corpus'/(stem+'.fm'))
        fixtures.append(dict(name=stem,kind='calls',assertions=1,cases=[
            dict(id=stem,namespace='legacy',selector=next(r['selector']for r in registry if r['name']=='Halt'),
                 name='Halt',operands='typed raw cells/access, escape or contiguous-layout control',
                 expected='no halt; exact value and reference identity preserved',approximate=False)]))
    shutil.copyfile(tests/'foam-raw-record-pointer-bits-control.fm',out/'corpus'/'raw-record-pointer-bits-control.fm')
    fixtures.append(dict(name='raw-record-pointer-bits-control',kind='calls',assertions=1,cases=[
        dict(id='raw-record-pointer-bits-control/numeric-bits',selector=next(r['selector'] for r in registry if r['name']=='Int32_EQ'),name='Int32_EQ',operands='word-sized signed integer with heap-like bits survives typed store/load and collection',expected='0x0000600000000000 unchanged',approximate=False)]))
    shutil.copyfile(tests/'foam-trailing-array.fm',out/'corpus'/'trailing-array.fm')
    fixtures.append(dict(name='trailing-array',kind='calls',assertions=2,cases=[
        dict(id='trailing-array/IRElt/header',selector=next(r['selector'] for r in registry if r['name']=='Int32_EQ'),name='Int32_EQ',operands='TRNew fixed header and IRElt read/write',expected='42',approximate=False),
        dict(id='trailing-array/TRElt/tail',selector=next(r['selector'] for r in registry if r['name']=='Int32_Add'),name='Int32_Add',operands='TRNew variable tail, TRElt offset and read/write',expected='17+25=42',approximate=False)]))
    shutil.copyfile(tests/'foam-trailing-array-reference.fm',out/'corpus'/'trailing-array-reference.fm')
    fixtures.append(dict(name='trailing-array-reference',kind='calls',assertions=2,cases=[
        dict(id='trailing-array-reference/alias-mutation',selector=next(r['selector'] for r in registry if r['name']=='Int32_EQ'),name='Int32_EQ',operands='record stored in tail slot and mutated through original alias',expected='42',approximate=False),
        dict(id='trailing-array-reference/recovery',selector=next(r['selector'] for r in registry if r['name']=='Int32_EQ'),name='Int32_EQ',operands='record reference recovered from tail slot',expected='42',approximate=False)]))
    shutil.copyfile(tests/'foam-trailing-array-call-reference.fm',out/'corpus'/'trailing-array-call-reference.fm')
    fixtures.append(dict(name='trailing-array-call-reference',kind='calls',assertions=2,cases=[
        dict(id='trailing-array-call-reference/argument-mutation',selector=next(r['selector'] for r in registry if r['name']=='Int32_EQ'),name='Int32_EQ',operands='callee mutates a managed record received through CCall',expected='42 through the caller alias',approximate=False),
        dict(id='trailing-array-call-reference/returned-root',selector=next(r['selector'] for r in registry if r['name']=='Int32_EQ'),name='Int32_EQ',operands='returned record remains live after original local is cleared and StoForceGC runs',expected='42 through returned reference',approximate=False)]))
    shutil.copyfile(tests/'foam-scalar-captured-branches.fm',out/'corpus'/'scalar-captured-branches.fm')
    fixtures.append(dict(name='scalar-captured-branches',kind='calls',assertions=3,cases=[dict(id='captured-environment/scalar-branches',selector=r['selector'],name=r['name'],operands='mutable PushEnv frame and Lex1 capture, scalar branch',expected='42 through each captured closure',approximate=False) for r in registry if r['name'] in ('Int32_Add','Bits32_EQ')]))
    shutil.copyfile(tests/'foam-scalar-wide.fm',out/'corpus'/'scalar-wide.fm')
    fixtures.append(dict(name='scalar-wide',kind='calls',assertions=4,cases=[dict(id='legacy-wide/scalar-mixed-tuple',selector=r['selector'],name=r['name'],operands='legacy WordDivideDouble(0,42,5) and Int32_Add(19,23)',expected='quotient high=0 low=8 remainder=2; scalar=42',approximate=False) for r in registry if r['name']=='Int32_Add']))
    shutil.copyfile(tests/'foam-build43-2-bool-roundtrip.fm',out/'corpus'/'emission-bool-roundtrip.fm')
    fixtures.append(dict(name='emission-bool-roundtrip',kind='calls',assertions=10,cases=[dict(id='emission-bool-roundtrip/'+str(i),selector=next(r['selector'] for r in registry if r['name']=='Flo64_LT'),name='Flo64_LT',operands='not-less comparison: finite, signed zero, NaN, infinity, effectful operands and evaluation order',expected='all ten explicit checks pass',approximate=False) for i in range(10)]))
    shutil.copyfile(tests/'foam-hosted-bool-word.fm',out/'corpus'/'hosted-bool-word.fm')
    bool_word_cases=('local-true','local-false','predicate-true','predicate-false','effectful-predicate','evaluation-once','global-true','global-false','record-true','record-false','definition-true','definition-false','logical-local-control')
    fixtures.append(dict(name='hosted-bool-word',kind='calls',assertions=len(bool_word_cases),cases=[dict(id='hosted-bool-word/'+name,namespace='legacy',selector=next(r['selector'] for r in registry if r['name']=='SIntEQ'),name='SIntEQ',operands='runtime flat Word transport: Boolean literals, predicates and effectful closure results stored as canonical 0/1 in local/global/record slots; ordinary Bool control retained',expected='all thirteen explicit checks pass',approximate=False) for name in bool_word_cases]))
    if a.legacy_only:
        spec=importlib.util.spec_from_file_location('legacy_corpus',tests/'foam-legacy-corpus.py')
        legacy=importlib.util.module_from_spec(spec);sys.modules[spec.name]=legacy;spec.loader.exec_module(legacy)
        fixtures=legacy.generate(registry,out/'corpus',batch_size=1 if a.case or level=='stress' else 24)
        if not a.case and level!='stress':
            # Compare every original operand/expected result and exclusion
            # before executing the batched programs. Fixture names may differ;
            # semantic cells and the total assertion count must not disappear.
            original=legacy.generate(registry,out/'original-corpus',batch_size=1)
            def cells(fs):
                return collections.Counter((c['id'],c['operands'],c['expected'],tuple(sorted(f.get('restrictions',{}).items()))) for f in fs for c in f['cases'])
            check('legacy-batching-preserves-semantic-cells',cells(original)==cells(fixtures))
            check('legacy-batching-preserves-assertions',sum(f['assertions'] for f in original)==sum(f['assertions'] for f in fixtures))
    def excluded(fixture,backend,q,work):
        reason=fixture.get('restrictions',{}).get(backend,'')
        if not reason:return False
        results[work.name+'/'+backend+'/profile-exclusion']=dict(passed=0,failed=0,skipped=fixture.get('assertions',len(fixture['cases'])),reason=reason)
        for c in fixture['cases']:
            matrix.append(dict(**c,backend=backend,optimization=q,mode='profile-exclusion',parsed=True,generated=False,executed=False,actual='not executed: '+reason,status='SKIP',conformance='blocked-semantic' if 'shared contract unresolved' in reason else 'unsupported',artifact=str(work)))
        return True
    for fixture in fixtures:
        for case in fixture['cases']:case.setdefault('namespace','scalar')
    if a.case:
        fixtures=[f for f in fixtures if any(f['name']==case or f['name'].startswith(case+'-part') for case in a.case)]
        if len(a.case)!=len(set(a.case)) or any(not any(f['name']==case or f['name'].startswith(case+'-part') for f in fixtures) for case in a.case):ap.error('unknown or duplicate case')
    def execute_fixture(fixture):
      default_q=((0,1,2,3) if a.case else (0,3)) if a.legacy_only else ((0,3) if level=='routine' else (0,1,2,3))
      q_levels=tuple(sorted(set(a.q_level))) if a.q_level else default_q
      for q in q_levels:
        work=out/(fixture['name']+f'-Q{q}');work.mkdir();shutil.copyfile(out/'corpus'/(fixture['name']+'.fm'),work/'smoke.fm')
        rc,_,_=run('ao-write',[root/'bin/aldor','-Fao','smoke.fm'],work);check(work.name+'/ao29',rc==0)
        if not a.no_native:
            for backend in ('interpreter','C99'):
                if excluded(fixture,backend,q,work):continue
                if backend=='interpreter':
                    rc,so,se=run('interpreter',[root/'bin/aldor',f'-Q{q}','-Ginterp','smoke.ao'],work)
                    executed=rc==0 and 'Unhandled Exception' not in so+se;generated=rc==0;ran=True
                else:
                    generated,rc,so,se,ran=execute_c99(work,q);executed=generated and rc==0
                deferred = ran and deferred_native_execution(backend+'-execute',
                    SimpleNamespace(returncode=rc,stdout=so,stderr=se))
                if deferred:
                    # AO29 generation already succeeded. Only an actual native
                    # execution reaching the exact capability boundary can be
                    # deferred; compile/link errors and caught faults still fail.
                    check(work.name+'/'+backend+'/generation',True)
                    results[work.name+'/'+backend+'/execution']=dict(passed=0,failed=0,
                        skipped=fixture.get('assertions',len(fixture['cases'])),reason=BOX_DEFERRED)
                    for c in fixture['cases']:
                        matrix.append(dict(c,backend=backend,optimization=q,mode='native',
                            parsed=True,generated=True,executed=False,actual=so+se,status='SKIP',
                            conformance='unsupported',reason=BOX_DEFERRED,artifact=str(work)))
                    continue
                check(work.name+'/'+backend+'/generation',generated)
                check(work.name+'/'+backend+'/execution',executed,fixture.get('assertions',len(fixture['cases'])))
                for c in fixture['cases']:
                    matrix.append(dict(**dict(c,approximate=False),backend=backend,optimization=q,mode='native',parsed=True,generated=generated,executed=executed,actual=c['expected'] if executed else so+se,status='PASS' if executed else 'FAIL',conformance='conformant' if executed else 'not-established',artifact=str(work)))
        for backend in host_backends:
            if missing_backend(backend,work.name+'/'+backend+'/availability'):continue
            if excluded(fixture,backend,q,work):continue
            backend_source=fixture.get('backend_sources',{}).get(backend)
            if backend_source:
                shutil.copyfile(out/'corpus'/backend_source,work/'smoke.fm')
                shutil.copyfile(work/'smoke.fm',work/(backend+'-smoke.fm'))
                rc,so,se=run(backend+'-ao-write',[root/'bin/aldor','-Fao','smoke.fm'],work)
                check(work.name+'/'+backend+'/ao29',rc==0)
                if rc:continue
            target='common' if backend=='SBCL' else 'scheme';ext='lsp' if backend=='SBCL' else 'scm';runtime=root/'lib'/('foam_l.lsp' if backend=='SBCL' else 'foam_s.scm')
            rc,so,se=run(backend+'-generate',[root/'bin/aldor',f'-Q{q}','-S'+target,'-Flsp=smoke.'+ext,'smoke.ao'],work);generated=rc==0;check(work.name+'/'+backend+'/generation',generated)
            # Routine covers every operand/selector on both hosts, through
            # unoptimized source and optimized compiled execution. The extra
            # mode-by-Q cross product remains full/stress coverage. Focused
            # selections use both modes in full/stress; explicit routine depth
            # retains source Q0 and compiled Q3, including its narrow fixtures.
            modes=('source','compiled') if level!='routine' else (('source',) if q==0 else ('compiled',))
            for mode in modes:
                if not generated:continue
                if backend=='SBCL':
                    text=f'(declaim (optimize (safety 3)))\n(load {json.dumps(sbcl_path(runtime))})\n'
                    text+= '(multiple-value-bind (f warnings failure) (compile-file "smoke.lsp") (declare (ignore warnings)) (when failure (error "compile failure")) (load f))\n' if mode=='compiled' else '(load "smoke.lsp")\n'
                    text+='(in-package "FOAM-USER")\n'
                    if fixture['kind']=='fma-counter' and any(c['approximate'] for c in fixture['cases']):
                        accessor='FoamFloat32Bits' if fixture['width']==32 else 'FoamFloat64Bits'
                        text+='(handler-case (progn (|CCall| |G-smoke|) (error "approximation witness unexpectedly changed")) (error (e) (unless (and (= |G-answer| 41) (search "Unknown halt condition 73" (princ-to-string e))) (error e))))\n'
                        text+=f'(format t "SCALAR EXECUTED INCOMPLETE actual=~D~%" (|{accessor}| |G-observed|))\n'
                    else:text+='(assert (null (multiple-value-list (|CCall| |G-smoke|))))\n(format t "SCALAR EXECUTED~%")\n'
                    if fixture.get('diagnostics'):
                        text=text.replace('(|CCall| |G-smoke|)', '(handler-case (|CCall| |G-smoke|) (error (e) (format t "FOAM-DIAGNOSTIC case=~D observed=~D~%" |G-diagnosticCase| |G-diagnosticObserved|) (error e)))')
                    (work/'driver.lsp').write_text(text);cmd=['sbcl','--dynamic-space-size','4096','--noinform','--no-userinit','--no-sysinit','--script','driver.lsp']
                else:
                    text=f'(use-modules (system base compile))\n(load {json.dumps(str(runtime))})\n'
                    text+='(load-compiled (compile-file "smoke.scm" #:env (current-module) #:output-file "smoke.go"))\n' if mode=='compiled' else '(load "smoke.scm")\n'
                    if fixture['kind']=='fma-counter' and any(c['approximate'] for c in fixture['cases']):
                        accessor='FoamFloat32Bits' if fixture['width']==32 else 'FoamFloat64Bits'
                        text+='(catch #t (lambda () (|CCall| |G-smoke|) (error "approximation witness unexpectedly changed")) (lambda (key . args) (if (not (and (= |G-answer| 41) (string-contains (format #f "~s" args) "FOAM Halt") (member 73 (apply append (filter list? args))))) (apply throw key args))))\n'
                        text+=f'(format #t "SCALAR EXECUTED INCOMPLETE actual=~a~%" (|{accessor}| |G-observed|))\n'
                    else:text+='(if (not (null? (call-with-values (lambda () (|CCall| |G-smoke|)) list))) (error "wrong value count"))\n(display "SCALAR EXECUTED\\n")\n'
                    if fixture.get('diagnostics'):
                        text=text.replace('(|CCall| |G-smoke|)', '(catch #t (lambda () (|CCall| |G-smoke|)) (lambda (key . args) (format #t "FOAM-DIAGNOSTIC case=~a observed=~a~%" |G-diagnosticCase| |G-diagnosticObserved|) (apply throw key args)))')
                    (work/'driver.scm').write_text(text);cmd=['guile','--no-auto-compile','-s','driver.scm']
                rc,so,se=run(backend+'-'+mode,cmd,work);executed=rc==0 and 'SCALAR EXECUTED' in so;conformant=[c for c in fixture['cases'] if not c['approximate']];approx=[c for c in fixture['cases'] if c['approximate']]
                check(work.name+'/'+backend+'/'+mode,executed,fixture.get('assertions',len(conformant)))
                if approx:results[work.name+'/'+backend+'/'+mode+'/approximate']=dict(passed=0,failed=0 if executed else 1,skipped=0,incomplete=len(approx))
                for c in fixture['cases']:
                    expected=fixture.get('backend_expected',{}).get(backend,c['expected'])
                    matrix.append(dict(**dict(c,expected=expected),backend=backend,optimization=q,mode=mode,parsed=True,generated=generated,executed=executed,actual=so.strip() if executed and fixture['kind']=='fma-counter' else expected if executed else so+se,status='INCOMPLETE' if executed and c['approximate'] else 'PASS' if executed else 'FAIL',conformance='approximate' if c['approximate'] else 'conformant' if executed else 'not-established',artifact=str(work)))
    if a.jobs is not None and a.jobs<1:ap.error('--jobs must be positive')
    workers=a.jobs if a.jobs is not None else (1 if a.legacy_only else 4)
    progress_lock=threading.Lock();completed=[]
    def execute_and_checkpoint(fixture):
        execute_fixture(fixture)
        with progress_lock:
            completed.append(fixture['name'])
            # This is partial evidence only, never a replacement acceptance report.
            snapshot=dict(results.copy())
            partial=dict(complete=False,workers=workers,completed_fixtures=list(completed),
                         compiler_sha256=compiler_hash,
                         totals={k:sum(r.get(v,0) for r in snapshot.values()) for k,v in
                                 [('PASS','passed'),('FAIL','failed'),('SKIP','skipped'),('INCOMPLETE','incomplete')]})
            temp=out/'progress.tmp';temp.write_text(json.dumps(partial,indent=2)+'\n')
            temp.replace(out/'progress.json')
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        # Each fixture owns all of its Q-level files. Results and command records
        # are appended only after child processes finish; no installation writes.
        for _ in pool.map(execute_and_checkpoint,fixtures):pass
    if a.legacy_only:
      for q in (0,3):
       for backend in (['interpreter','C99'] if not a.no_native else [])+host_backends:
        if missing_backend(backend,f'legacy-controls/{backend}/Q{q}/availability'):continue
        # Native Halt needs the ordinary exception bootstrap; hosted runtimes own it.
        work=out/f'legacy-halt-{backend}-Q{q}';work.mkdir()
        source=(tests/'foam-legacy-halt-negative.fm').read_text()
        if backend in ('interpreter','C99'):
            source=source.replace('(GDecl SInt "answer" -1 4 0 Foam))','(GDecl SInt "answer" -1 4 0 Foam) (GDecl Clos "rtexns" -1 4 1 Init))').replace('(BCall Halt (SInt 117))','(CCall NOp (Glo 2)) (BCall Halt (SInt 117))')
        (work/'smoke.fm').write_text(source)
        rc,so,se=run('ao-write',[root/'bin/aldor','-Fao','smoke.fm'],work);check(work.name+'/ao29',rc==0)
        if backend=='interpreter':
            rc,so,se=run('execute',[root/'bin/aldor',f'-Q{q}','-laxllib','-Ginterp','smoke.ao'],work)
        elif backend=='C99':generated,rc,so,se,_=execute_c99(work,q)
        else:
            ext='lsp' if backend=='SBCL' else 'scm';target='common' if backend=='SBCL' else 'scheme'
            rc,so,se=run('generate',[root/'bin/aldor',f'-Q{q}','-S'+target,'-Flsp=generated.'+ext,'smoke.ao'],work);check(work.name+'/generation',rc==0)
            text=f'(load {json.dumps(sbcl_path(root/"lib/foam_l.lsp") if backend=="SBCL" else str(root/"lib/foam_s.scm"))})\n(load "generated.{ext}")\n'
            text+='(in-package "FOAM-USER")\n(|CCall| |G-smoke|)\n' if backend=='SBCL' else '(|CCall| |G-smoke|)\n'
            (work/('driver.'+ext)).write_text(text)
            rc,so,se=run('execute',['sbcl','--noinform','--no-userinit','--no-sysinit','--script','driver.lsp'] if backend=='SBCL' else ['guile','--no-auto-compile','-s','driver.scm'],work)
        diagnostic=so+se
        expected='(Aldor error) Halt' if backend in ('interpreter','C99') else 'Unknown halt condition 117' if backend=='SBCL' else 'FOAM Halt'
        ok=(rc==0 if backend=='interpreter' else rc>0 and rc!=125) and expected in diagnostic
        check(work.name+'/intentional-failure-diagnostic',ok)
        row=next(r for r in registry if r['namespace']=='legacy' and r['name']=='Halt')
        matrix.append(dict(id='legacy/Halt/117',namespace='legacy',selector=row['selector'],name='Halt',backend=backend,optimization=q,mode='negative',operands=['117'],expected='legacy interpreter Halt diagnostic without reaching continuation' if backend=='interpreter' else 'nonzero termination with Halt diagnostic',actual=diagnostic,executed=True,status='PASS' if ok else 'FAIL',conformance='intentional-failure',artifact=str(work)))
        # ssaPhi is tested at the compiler boundary, never as arithmetic.
        work=out/f'legacy-ssaPhi-{backend}-Q{q}';work.mkdir()
        (work/'smoke.fm').write_text(corpus.unit(['(BCall ssaPhi)']))
        flags=['-Fc'] if backend=='C99' else ['-Ginterp'] if backend=='interpreter' else ['-S'+('common' if backend=='SBCL' else 'scheme'),'-Flsp=generated.lsp']
        rc,so,se=run('boundary',[root/'bin/aldor',f'-Q{q}','-Ffm=optimized.fm']+flags+['smoke.fm'],work)
        rejected=rc==1 and 'optimizer-only builtin ssaPhi' in so+se
        eliminated=rc==0 and (work/'optimized.fm').is_file() and 'ssaPhi' not in (work/'optimized.fm').read_text()
        ok=rejected or eliminated;check(work.name+'/optimizer-boundary',ok)
        row=next(r for r in registry if r['namespace']=='legacy' and r['name']=='ssaPhi')
        matrix.append(dict(id='legacy/ssaPhi/boundary',namespace='legacy',selector=row['selector'],name='ssaPhi',backend=backend,optimization=q,mode='compiler-boundary',operands=[],expected='elimination or explicit compiler-boundary rejection',actual=so+se,executed=False,status='PASS' if ok else 'FAIL',conformance='optimizer-only',artifact=str(work)))
    if a.legacy_only:
      # Box32Flo64 has no representable value in the established bounded-box
      # contract. Execute its required rejection; never invent a positive result.
      for q in (0,3):
       for backend in (['interpreter','C99'] if not a.no_native else [])+host_backends:
        if missing_backend(backend,f'legacy-controls/Box32Flo64/{backend}/Q{q}/availability'):continue
        work=out/f'legacy-box32flo64-{backend}-Q{q}';work.mkdir()
        source=corpus.unit(['(BCall Box32Flo64 (DFlo 0.0))'])
        if backend in ('interpreter','C99'):
            source=source.replace('(GDecl Clos "smoke" -1 4 0 Init))',
                '(GDecl Clos "smoke" -1 4 0 Init) (GDecl Clos "rtexns" -1 4 1 Init))')
            source=source.replace('(BCall Box32Flo64','(CCall NOp (Glo 1)) (BCall Box32Flo64')
        (work/'smoke.fm').write_text(source)
        rc,so,se=run('ao-write',[root/'bin/aldor','-Fao','smoke.fm'],work)
        check(work.name+'/ao29',rc==0)
        if backend=='interpreter':
            rc,so,se=run('execute',[root/'bin/aldor',f'-Q{q}','-laxllib','-Ginterp','smoke.ao'],work)
        elif backend=='C99':generated,rc,so,se,_=execute_c99(work,q)
        else:
            ext='lsp' if backend=='SBCL' else 'scm';target='common' if backend=='SBCL' else 'scheme'
            rc,so,se=run('generate',[root/'bin/aldor',f'-Q{q}','-S'+target,'-Flsp=generated.'+ext,'smoke.ao'],work)
            check(work.name+'/generation',rc==0)
            text=f'(load {json.dumps(sbcl_path(root/"lib/foam_l.lsp") if backend=="SBCL" else str(root/"lib/foam_s.scm"))})\n(load "generated.{ext}")\n'
            text+='(in-package "FOAM-USER")\n(|CCall| |G-smoke|)\n' if backend=='SBCL' else '(|CCall| |G-smoke|)\n'
            (work/('driver.'+ext)).write_text(text)
            rc,so,se=run('execute',['sbcl','--noinform','--no-userinit','--no-sysinit','--script','driver.lsp'] if backend=='SBCL' else ['guile','--no-auto-compile','-s','driver.scm'],work)
        diagnostic=so+se
        expected='(Aldor error) Halt' if backend in ('interpreter','C99') else 'Box bound exceeded'
        ok=(rc==0 if backend=='interpreter' else rc>0 and rc!=125) and expected in diagnostic
        check(work.name+'/required-bound-rejection',ok)
        row=next(r for r in registry if r['name']=='Box32Flo64')
        matrix.append(dict(id='legacy/Box32Flo64/bound',namespace='legacy',selector=row['selector'],name=row['name'],backend=backend,optimization=q,mode='negative',expected='explicit bounded-constructor rejection',actual=diagnostic,executed=True,status='PASS' if ok else 'FAIL',conformance='intentional-failure',artifact=str(work)))
    for row in ([] if (a.selector_name or a.case) else registry):
      if row['namespace']!='scalar' or a.legacy_only:continue
      for backend in (['interpreter','C99'] if not a.no_native else []) + host_backends:
        if row['backends'][backend]!='unsupported':continue
        work=out/f"reject-{row['selector']}-{backend}";work.mkdir()
        args=[corpus.float_literal(1.0,x['width']) if x['carrier'] in ('SFlo','DFlo') else corpus.bits(x['width'],1) for x in row['arguments']]
        (work/'smoke.fm').write_text(corpus.unit([f"(ScalarOp {row['name']} "+' '.join(args)+')']))
        rc,so,se=run('rejection',[root/'bin/aldor']+(['-Ginterp'] if backend=='interpreter' else ['-Fc'] if backend=='C99' else ['-S'+('common' if backend=='SBCL' else 'scheme'),'-Flsp=smoke.lsp'])+['smoke.fm'],work)
        rejected=rc==1 and 'unsupported scalar operation' in so+se and 'Program fault' not in so+se
        check(row['name']+'/'+backend+'/unsupported-rejection',rejected)
        matrix.append(dict(id=f"{row['selector']:04x}/rejection",selector=row['selector'],namespace='scalar',name=row['name'],backend=backend,expected='unsupported diagnostic',actual=so+se,status='PASS' if rejected else 'FAIL',conformance='unsupported',executed=False,artifact=str(work)))
    check('compiler-stable-during-execution',hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest()==compiler_hash)
    deferred=[]
    if level=='routine':deferred.append('full/stress: compiled Q0 and source Q3 cross-product; selected operands run as source Q0 and compiled Q3 in routine')
    if a.backend=='native':deferred.append('hosted execution in shared matrix world; native/interpreter controls executed here')
    scope=dict(level=level,backends=([] if a.no_native else ['interpreter','C99'])+host_backends,
               q_levels=sorted(set(a.q_level)) if a.q_level else [0,3] if a.legacy_only or level=='routine' else [0,1,2,3],
               focused=bool(a.case or a.selector_name))
    report=dict(results=results,matrix=matrix,registry=registry,runtime_availability=available,runtime_inputs=runtime_inputs,compiler_sha256=compiler_hash,commands=commands,artifact_dir=str(out),deferred=deferred,execution_scope=scope);encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={k:sum(r.get(v,0) for r in results.values()) for k,v in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped'),('INCOMPLETE','incomplete')]};print('Hosted scalar: '+' '.join(f'{k}={v}' for k,v in totals.items()));print('Artifacts: '+str(out));return int(bool(totals['FAIL'] or totals['INCOMPLETE']))
if __name__=='__main__':raise SystemExit(main())
