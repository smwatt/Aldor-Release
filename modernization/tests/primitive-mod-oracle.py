#!/usr/bin/env python3
# primitive-mod-oracle.py: Build 36.2b: D010 Mod and preservation of
# truncating division, Python oracle.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build 36.2b: D010 Mod and preservation of truncating division, Python oracle.
Usage: primitive-mod-oracle.py ALDORROOT [distro-source-root]
Nonzero divisors only. Signed MIN/-1 is deliberately excluded (unresolved).
"""
import argparse
import ctypes
import json
import os
from pathlib import Path
import random
import re
import shlex
import subprocess
import tempfile
import time
from native_test_toolchain import cxx_command

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('build_root',type=Path)
p.add_argument('source_root',type=Path,nargs='?',default=Path(__file__).resolve().parents[2])
a = p.parse_args()
root,src = a.build_root.resolve(),a.source_root.resolve()
scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
out = Path(tempfile.mkdtemp(prefix='primitive-mod-oracle-',dir=scratch))
env = dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
start=time.monotonic(); commands=[]; results={}; errors=[]

def run(label,argv):
    tick=time.monotonic()
    r=subprocess.run(list(map(str,argv)),cwd=out,env=env,text=True,capture_output=True,timeout=60)
    commands.append(dict(label=label,argv=list(map(str,argv)),cwd=str(out),status=r.returncode,seconds=time.monotonic()-tick))
    (out/(label+'.out')).write_text(r.stdout);(out/(label+'.err')).write_text(r.stderr)
    (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    if r.returncode:raise RuntimeError(f'{label}: exit {r.returncode}; see {out}')
    return r.stdout

bits=ctypes.sizeof(ctypes.c_long)*8
minimum=-(1<<(bits-1));maximum=(1<<(bits-1))-1
edges=[minimum,minimum+1,-13,-5,-1,0,1,5,13,maximum]
sints=[(x,y) for x in edges for y in edges if y and (x,y)!=(minimum,-1)]
rng=random.Random(3621)
sints += [(rng.randint(minimum,maximum),rng.choice((-1,1))*rng.randint(1,maximum)) for _ in range(128)]
bigints=[(x,y) for x in (-(2**200+13),-(2**127+1),-13,0,13,2**127+1,2**200+13)
         for y in (-(2**130+5),-5,-1,1,5,2**130+5)]
bigints += [(rng.choice((-1,1))*rng.getrandbits(256),rng.choice((-1,1))*(rng.getrandbits(160)+1)) for _ in range(64)]
(out/'cases.json').write_text(json.dumps(dict(bits=bits,seed=3621,S=sints,B=bigints),indent=2)+'\n')
header='''#include "axllib"
macro SI == SingleInteger;
macro BI == Integer;
macro S == SInt$Machine;
macro B == BInt$Machine;
import from SI,BI;
import {
 SIntMin: () -> S; SIntMax: () -> S; SInt0: () -> S; SInt1: () -> S;
 SIntPlus: (S,S) -> S; SIntTimes: (S,S) -> S;
 SIntNegate: S -> S; SIntMinus: (S,S) -> S;
 SIntMod: (S,S) -> S; SIntQuo: (S,S) -> S; SIntRem: (S,S) -> S;
 SIntDivide: (S,S) -> (S,S);
 BIntEQ: (B,B) -> Bool$Machine;
 BIntMod: (B,B) -> B; BIntQuo: (B,B) -> B; BIntRem: (B,B) -> B;
 BIntDivide: (B,B) -> (B,B);
} from Builtin;
show(x:S):SI == x pretend SI;
show(x:B):BI == x pretend BI;
'''
functions='''
checkS(i:SI,x:S,y:S):() == {
 (dq,dr) := SIntDivide(x,y);
 print << "S " << i << " " << show(SIntMod(x,y)) << " " << show(SIntQuo(x,y))
       << " " << show(SIntRem(x,y)) << " " << show(dq) << " " << show(dr) << newline;
}
checkB(i:SI,x:B,y:B):() == {
 (dq,dr) := BIntDivide(x,y);
 print << "B " << i << " " << show(BIntMod(x,y)) << " " << show(BIntQuo(x,y))
       << " " << show(BIntRem(x,y)) << " " << show(dq) << " " << show(dr) << newline;
}
print << "WIDTH " << show(SIntMin()) << " " << show(SIntMax()) << newline;
'''
def sval(n):
    return 'SIntMin()' if n==minimum else f'(({n})@SI) pretend S'
text=header+functions
for i,(x,y) in enumerate(sints):text+=f'checkS({i},{sval(x)},{sval(y)});\n'
for i,(x,y) in enumerate(bigints):text+=f'checkB({i},(({x})@BI) pretend B,(({y})@BI) pretend B);\n'
(out/'mod.as').write_text(text)
# Literal builtin arguments exercise constant folding rather than a runtime-only helper.
fold=header
fold_cases=[(-13,5),(-13,-5),(13,-5),(13,5),
            (minimum,5),(minimum,-5),(-1,minimum),(1,minimum),(minimum,minimum)]
# Construct MIN only through representable constant operands; no signed literal
# parsing overflow and no negation of MIN are required to exercise the folder.
min_constant=f'SIntMinus(SIntNegate({sval(maximum)}),{sval(1)})'
def fold_value(n):
    return min_constant if n==minimum else sval(n)
for i,(x,y) in enumerate(fold_cases):
    fold+=f'print << "F {i} " << show(SIntMod({fold_value(x)},{fold_value(y)})) << newline;\n'
# Keep source casts as well as builtin-only constants. Milestone 1 restores
# the literal-only peephole rule: redundant grouping around casted immutable
# literals disappears; grouping around nonliteral producers remains required.
(out/'protected-fold.as').write_text(fold)
nonliteral = header + '''protectedMod(x:S,y:S):S ==
    SIntMod((x pretend SI) pretend S,(y pretend SI) pretend S);
'''
for i,(x,y) in enumerate(fold_cases):
    nonliteral += f'print << "F {i} " << show(protectedMod({fold_value(x)},{fold_value(y)})) << newline;\n'
(out/'protected-nonliteral.as').write_text(nonliteral)
(out/'protected-interpreted.as').write_text(nonliteral)
# Build the same constants without source casts/groups. These nullary builtins
# and exact integer operations must still fold, including construction of MIN.
def literal(n):
    if n == minimum:
        return f'SIntMinus(SIntNegate({literal(maximum)}),SInt1())'
    if n < 0:
        return f'SIntNegate({literal(-n)})'
    value = 'SInt0()'
    for digit in bin(n)[2:]:
        value = f'SIntTimes({value},SIntPlus(SInt1(),SInt1()))'
        if digit == '1':
            value = f'SIntPlus({value},SInt1())'
    return value
fold = header
for i,(x,y) in enumerate(fold_cases):
    fold += f'print << "F {i} " << show(SIntMod({literal(x)},{literal(y)})) << newline;\n'
(out/'fold.as').write_text(fold)

def check(label,text):
    lines=[line for line in text.splitlines() if line.startswith(('WIDTH ','S ','B '))];assert lines[0]==f'WIDTH {minimum} {maximum}','host/target width mismatch'
    rows={};fail=[];passed=0
    for line in lines[1:]:
        kind,index,m,q,r,dq,dr=line.split();key=(kind,int(index));assert key not in rows
        rows[key]=list(map(int,(m,q,r,dq,dr)))
    assert len(rows)==len(sints)+len(bigints),'missing rows'
    for kind,cases in [('S',sints),('B',bigints)]:
        for i,(x,y) in enumerate(cases):
            m,q,r,dq,dr=rows[kind,i]
            eq=abs(x)//abs(y)*(-1 if (x<0)!=(y<0) else 1);er=x-y*eq
            checks=[m==x%abs(y),0<=m<abs(y),(x-m)%y==0,
                    q==eq,r==er,(dq,dr)==(eq,er),x==y*q+r and x==y*dq+dr]
            passed+=sum(checks)
            if not all(checks) and len(fail)<12:fail.append(dict(kind=kind,index=i,input=[x,y],got=[m,q,r,dq,dr]))
    total=7*(len(sints)+len(bigints))
    results[label]=dict(rows=len(rows),passed=passed,failed=total-passed,sample_failures=fail)
    print(f'{label}: rows={len(rows)} PASS={passed} FAIL={total-passed}')

try:
    aldor=root/'bin/aldor'
    for opt in (0,3):
        run(f'c-q{opt}-compile',[aldor,f'-q{opt}','-Fx','-Fc','-Ffm','-laxllib','mod.as'])
        check(f'C-q{opt}',run(f'c-q{opt}',[out/'mod']))
        check(f'interpreter-q{opt}',run(f'interpreter-q{opt}',[aldor,f'-q{opt}','-Ginterp','-laxllib','mod.as']))
    expected=[f'F {i} {x%abs(y)}' for i,(x,y) in enumerate(fold_cases)]
    run('protected-fold-control',[aldor,'-q0','-Ffm=protected-control.fm','-laxllib','protected-fold.as'])
    control=(out/'protected-control.fm').read_text()
    control_ok = control.count('SIntMod') == len(fold_cases) and 'NonAssoc' in control
    results['protected-unfolded-control']=dict(passed=int(control_ok),failed=int(not control_ok))
    run('protected-fold-compile',[aldor,'-q3','-Fx','-Fc','-Ffm','-laxllib','protected-fold.as'])
    protected = (out/'protected-fold.fm').read_text()
    protected_ok = (run('protected-fold-run',[out/'protected-fold']).splitlines() == expected
                    and 'SIntMod' not in protected)
    results['protected-source-casts']=dict(passed=int(protected_ok),failed=int(not protected_ok))
    print('protected-source-casts:', 'PASS' if protected_ok else 'FAIL')
    # Retain the original barrier requirement where it matters: opaque
    # procedure parameters, with inlining disabled so literals at the callers
    # cannot turn this into another constant-only fixture.
    run('protected-nonliteral-compile',[aldor,'-q3','-Qno-inline','-Fx','-Fc','-Ffm','-laxllib','protected-nonliteral.as'])
    nonliteral=(out/'protected-nonliteral.fm').read_text()
    barriers = bool(re.search(
        r'\(BCall\s+SIntMod\s+'
        r'\(Cast SInt \(NonAssoc \(Cast Word \(Par 0 x\)\)\)\)\s+'
        r'\(Cast SInt \(NonAssoc \(Cast Word \(Par 1 y\)\)\)\)\)', nonliteral))
    nonliteral_ok = (run('protected-nonliteral-run',[out/'protected-nonliteral']).splitlines() == expected
                    and nonliteral.count('SIntMod') == 1 and barriers)
    results['protected-nonliteral-casts']=dict(passed=int(nonliteral_ok),failed=int(not nonliteral_ok))
    interpreted_ok = run('protected-nonliteral-interpreter',
        [aldor,'-q3','-Qno-inline','-Ginterp','-laxllib','protected-interpreted.as']).splitlines() == expected
    results['protected-nonliteral-interpreter']=dict(passed=int(interpreted_ok),failed=int(not interpreted_ok))
    run('fold-control',[aldor,'-q0','-Ffm=fold-control.fm','-laxllib','fold.as'])
    control_ok = (out/'fold-control.fm').read_text().count('SIntMod') == len(fold_cases)
    results['unfolded-control']=dict(passed=int(control_ok),failed=int(not control_ok))
    # Exercise the actual generated parser across collection at every heap
    # stack growth. Only this private object adds the diagnostic collection.
    allocation = '# define YYMALLOC(n) ((void *)stoAlloc(OB_Other, (n)))'
    for name in ('axl.y', 'axl_y.yt', 'axl_y.c'):
        assert (src/'aldor/src'/name).read_text().count(allocation) == 1
    parser = (src/'aldor/src/axl_y.c').read_text().replace(allocation,
        'unsigned parserGcGrowths;\n'
        'static void *parserGcAlloc(size_t n) { ++parserGcGrowths; stoGc(); return (void *)stoAlloc(OB_Other, n); }\n'
        '# define YYMALLOC(n) parserGcAlloc(n)')
    (out/'parser-gc.cpp').write_text(parser)
    (out/'parser-gc-main.cpp').write_text('#include "axl.h"\n#include "axlgen.h"\n'
        'extern unsigned parserGcGrowths;\n'
        'int main(int argc,MutString *argv){osFixCmdLine(&argc,&argv);'
        'int rc=compCmd(argc,argv);printf("PARSER GC %lu GROWTH %u\\n",stoBytesGc,parserGcGrowths);return rc;}\n')
    boxing = re.search(r'^boxing=([12])$', (root/'.aldor-build-profile').read_text(), re.M)[1]
    # Two slots (initial state plus one shift) force repeated private growth;
    # the installed parser keeps its normal initial capacity.
    options = ['-std=c++20', '-DNDEBUG', '-DTEST_ALL', '-DYYINITDEPTH=2', '-DFOAM_BOX_REP='+boxing,
               '-I'+str(src/'aldor/src'), '-I'+str(root/'include')]
    run('parser-gc-build', cxx_command()+options+['parser-gc-main.cpp', 'parser-gc.cpp',
        root/'lib/libascomp.a', '-lm', '-lz', '-o', 'parser-gc'])
    observed = run('parser-gc-control', [out/'parser-gc', '-q0',
        '-Ffm=parser-gc-control.fm', '-laxllib', 'fold.as'])
    collected = re.search(r'PARSER GC (\d+) GROWTH (\d+)', observed)
    # A second growth collects while the previous heap stack remains live.
    parser_ok = bool(collected and int(collected[1]) > 0 and int(collected[2]) >= 2) and \
        (out/'parser-gc-control.fm').read_bytes() == (out/'fold-control.fm').read_bytes()
    results['parser-stack-actual-collection']=dict(passed=int(parser_ok),failed=int(not parser_ok),
        gc_bytes=int(collected[1]) if collected else None,stack_grows=int(collected[2]) if collected else None)
    run('fold-compile',[aldor,'-q3','-Fx','-Fc','-Ffm','-laxllib','fold.as'])
    folded=run('fold-run',[out/'fold']).splitlines()
    expected=[f'F {i} {x%abs(y)}' for i,(x,y) in enumerate(fold_cases)]
    fold_ok=folded==expected and 'SIntMod' not in (out/'fold.fm').read_text()
    results['constant-folding']=dict(passed=int(fold_ok),failed=int(not fold_ok))
    print('constant-folding:', 'PASS' if fold_ok else 'FAIL')
    gmp_mode=os.environ.get('ALDOR_PRIMITIVE_GMP','auto')
    if gmp_mode not in ('auto','required','off'):
        raise ValueError('ALDOR_PRIMITIVE_GMP must be auto, required or off')
    gmp_configured=(root/'lib/libfoam-gmp.a').is_file() or bool(os.environ.get('ALDOR_GMP_LIB_DIR'))
    if gmp_mode=='off' or (gmp_mode=='auto' and not gmp_configured):
        reason='explicitly disabled' if gmp_mode=='off' else 'GMP runtime not configured'
        results['GMP-Mod']=dict(passed=0,failed=0,skipped=1,reason=reason)
        print('GMP-Mod: SKIP '+reason)
    else:
        # Isolate Mod in the alternate runtime. Its historical mixed-sign Quo/Rem
        # fast paths have unrelated defects; do not change or execute them here.
        # Compare in the backend to isolate Mod from integer-formatting services.
        gmp=header+'\ncheckG(i:SI,x:B,y:B,e:B):() == {\n print << "G " << i << " " << (BIntEQ(BIntMod(x,y),e) pretend Boolean) << newline;\n}\n'
        for i,(x,y) in enumerate(bigints):
            gmp+=f'checkG({i},(({x})@BI) pretend B,(({y})@BI) pretend B,(({x%abs(y)})@BI) pretend B);\n'
        (out/'gmpmod.as').write_text(gmp)
        try:
            run('gmp-compile',[aldor,'-q0','-Fx','-laxllib','-cruntime=foam-gmp,gmp','gmpmod.as'])
        except RuntimeError as exc:
            diagnostic=(out/'gmp-compile.err').read_text() if (out/'gmp-compile.err').is_file() else ''
            if "library 'gmp' not found" in diagnostic and gmp_mode=='auto':
                results['GMP-Mod']=dict(passed=0,failed=0,skipped=1,reason='GMP linker library unavailable')
                print('GMP-Mod: SKIP GMP linker library unavailable')
            else:
                raise
        if 'GMP-Mod' in results and results['GMP-Mod'].get('skipped'):
            rows=[]
        else:
            rows=run('gmp-run',[out/'gmpmod']).splitlines()
        if rows:
            assert len(rows)==len(bigints),'missing GMP rows'
            passed=0
            for i,(line,(x,y)) in enumerate(zip(rows,bigints)):
                tag,index,equal=line.split()
                assert tag=='G' and int(index)==i,'invalid GMP row'
                passed+=int(equal=='true')
            results['GMP-Mod']=dict(rows=len(rows),passed=passed,failed=len(rows)-passed)
            print(f'GMP-Mod: PASS={passed} FAIL={len(rows)-passed}')
except (OSError,RuntimeError,ValueError,AssertionError,subprocess.TimeoutExpired) as exc:
    errors.append(str(exc));print('ERROR:',exc)
report=dict(bits=bits,seed=3621,SInt_cases=len(sints),BInt_cases=len(bigints),results=results,
            errors=errors,seconds=time.monotonic()-start)
report["artifact_dir"] = str(out)
(out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
if os.environ.get("ALDOR_PRIMITIVE_RESULT_FILE"):
    Path(os.environ["ALDOR_PRIMITIVE_RESULT_FILE"]).write_text(json.dumps(report,indent=2)+"\n")
print(f'Artifacts: {out}; elapsed={report["seconds"]:.3f}s')
raise SystemExit(2 if errors else 1 if any(r['failed'] for r in results.values()) else 0)
