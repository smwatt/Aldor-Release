#!/usr/bin/env python3
# c-musttail-stage4c2.py: Mixed compiled/interpreted generic argument and
# result transfer.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Mixed compiled/interpreted generic argument and result transfer."""
import os
from pathlib import Path
from native_test_toolchain import DIRECT_BRANCH, INDIRECT_BRANCH, assembly_function
from native_test_toolchain import (archive_group, cc_command, cxx_command,
                                   has_thread_state_symbol, thread_state_definitions)
import re
import subprocess
import sys
import tempfile


def main():
    root, distro = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="c-musttail-stage4c2-", dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), LIBPATH=str(root / "lib"),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") + os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"
    transfers = 65536 if os.environ.get('ALDOR_TEST_LEVEL','full')=='routine' else 2000000

    def run(argv):
        return subprocess.run(list(map(str, argv)), cwd=out, env=env, text=True,
                              capture_output=True, timeout=240)

    interpreted = ['#pile', '#include "axllib.as"', 'macro SI == SingleInteger',
                   'import from SI',
                   'import { StoForceGC: () -> () } from Builtin']
    compiled = list(interpreted)
    for src in (interpreted, compiled):
        src.append('macro Unary == SI -> SI')
    for n in (0, 1, 2, 3, 4, 5, 103, 104, 150):
        names = [f'a{i}' for i in range(n)]
        args = ', '.join(f'{x}: SI' for x in names)
        typ = ', '.join('SI' for _ in names)
        actuals = ', '.join(names)
        macro = f'Wide{n}'
        signature = f'({typ})' if n else '()'
        for src in (interpreted, compiled):
            src.append(f'macro {macro} == {signature} -> ' + ('()' if n == 0 else '(SI, SI)'))
        if n:
            body = f'(a0, {names[-1]})'
            interpreted += [f'wideI{n}({args}): (SI, SI) == {body}',
                            f'applyI{n}(f: Wide{n}, {args}): (SI, SI) == f({actuals})']
            compiled += [f'wideC{n}({args}): (SI, SI) == {body}',
                         f'applyC{n}(f: Wide{n}, {args}): (SI, SI) == f({actuals})']
        else:
            interpreted += ['wideI0(): () == ()', 'applyI0(f: Wide0): () == f()']
            compiled += ['wideC0(): () == ()', 'applyC0(f: Wide0): () == f()']
    for src, suffix in ((interpreted, 'I'), (compiled, 'C')):
        src.append(f'gcCallback{suffix}(a0: SI, a1: SI, a2: SI, f: Unary): SI == {{ StoForceGC(); f(a0) }}')
        src.append(f'noResult{suffix}(): () == ()')
        src.append(f'result1{suffix}(seed: SI): SI == seed')
        src.append(f'noResultRef{suffix}: () -> () == noResult{suffix}')
        src.append(f'result1Ref{suffix}: SI -> SI == result1{suffix}')
        src.append(f'gcClosureResult{suffix}(seed: SI): (SI, Unary) == {{ StoForceGC(); (seed, result1Ref{suffix}) }}')
        src.append(f'consume0{suffix}(): SI == {{ noResult{suffix}(); 0 }}')
        src.append(f'consume1{suffix}(): SI == result1{suffix}(1)')
        consume_names = [f'consume0{suffix}()', f'consume1{suffix}()']
        for count in (2, 3, 4, 101, 102):
            types = ', '.join('SI' for _ in range(count))
            values = ', '.join('seed' for _ in range(count))
            src.append(f'result{count}{suffix}(seed: SI): ({types}) == ({values})')
            src.append(f'result{count}Ref{suffix}: SI -> ({types}) == result{count}{suffix}')
            names = [f'r{count}x{i}' for i in range(count)]
            src.append(f'consume{count}{suffix}(): SI == {{ ({", ".join(names)}) := result{count}{suffix}(1); {names[0]} }}')
            consume_names.append(f'consume{count}{suffix}()')
        src.append(f'main{suffix}(): SI == ' + ' + '.join(consume_names))
    tail_arity = 104
    tail_values = [f'x{i}' for i in range(tail_arity - 4)]
    tail_arg_types = ', '.join('SI' for _ in range(tail_arity))
    tail_type = f'macro TailCall == ({tail_arg_types}) -> (SI, SI)'
    step_type = f'macro TailStep == ({tail_arg_types}) -> (SI, SI)'
    tail5_type = 'macro Tail5Call == (SI, SI, SI, SI, SI) -> (SI, SI)'
    tail_args = 'other: SI, self: SI, n: SI, total: SI, ' + ', '.join(
        f'{name}: SI' for name in tail_values)
    tail_forward = ', '.join(tail_values)
    tail_mixed_forward = ', '.join(['last'] * len(tail_values))
    tail_last = tail_values[-1]
    tail_interp = f'(other pretend TailCall)(self, other, n, total, {tail_forward})'
    tail_comp = f'(other pretend TailCall)(self, other, n - 1, total, {tail_forward})'
    for src in (interpreted, compiled):
        src.append(tail_type)
        src.append(step_type)
        src.append(tail5_type)
        src.append('tailInterpretedRef: TailStep == tailInterpretedStep' if src is interpreted else 'tailCompiledRef: TailStep == tailCompiledStep')
    # The mixed exceptional chain forces one collection in each engine. The
    # collector's full-heap walk is expensive, so keep the number explicit.
    # Use an immediate-sized comparison: a large interpreted integer literal
    # materializes a fresh FOAM Char array on every transfer.
    gc_checks_i = 'if n = 1 then StoForceGC();'
    gc_checks_c = 'if n = 1 then StoForceGC();'
    interpreted.append(f'tailInterpretedStep({tail_args}): (SI, SI) == {{ {gc_checks_i} return {tail_interp} }}')
    compiled.append(f'tailCompiledStep({tail_args}): (SI, SI) == {{ if n = 0 then return (total, {tail_last}); {gc_checks_c} return {tail_comp} }}')
    interpreted.append(
        f'tailInterpretedOnlyA({tail_args}): (SI, SI) == {{ '
        f'if n = 0 then return (total, {tail_last}); '
        f'return (other pretend TailCall)(self, other, n - 1, total + 1, {tail_forward}) }}')
    interpreted.append(
        f'tailInterpretedOnlyB({tail_args}): (SI, SI) == {{ '
        f'if n = 0 then return (total, {tail_last}); '
        f'return (other pretend TailCall)(self, other, n - 1, total + 1, {tail_forward}) }}')
    interpreted.append(
        f'tailMixedArity5(other: TailStep, self: Tail5Call, n: SI, total: SI, last: SI): (SI, SI) == {{ '
        f'if n = 0 then return (total, last); '
        f'return (other pretend TailCall)(self pretend SI, other pretend SI, n - 1, total + 1, {tail_mixed_forward}) }}')
    compiled.append(
        f'tailCompiledMixedArity({tail_args}): (SI, SI) == {{ '
        f'if n = 0 then return (total, {tail_last}); {gc_checks_c} '
        f'return (other pretend Tail5Call)(self, other, n - 1, total + 1, {tail_last}) }}')
    (out / 'interpreted.as').write_text('\n'.join(interpreted) + '\n')
    (out / 'compiled.as').write_text('\n'.join(compiled) + '\n')
    for stem in ('interpreted', 'compiled'):
        result = run([aldor, '-Qmusttail', '-Ffm=' + stem + '.fm', stem + '.as'])
        assert result.returncode == 0, (stem, result.stdout, result.stderr)
        off = run([aldor, '-Qno-musttail', '-Ffm=' + stem + '-off.fm', stem + '.as'])
        assert off.returncode == 0, (stem, off.stdout, off.stderr)
        assert (out / (stem + '.fm')).read_bytes() == \
               (out / (stem + '-off.fm')).read_bytes(), \
               f'{stem}: Strategy C changed serialized FOAM'
    result = run([aldor, '-Qmusttail', '-Fao', 'interpreted.as'])
    assert result.returncode == 0, (result.stdout, result.stderr)
    result = run([aldor, '-Qmusttail', '-Fc', 'compiled.as'])
    assert result.returncode == 0, (result.stdout, result.stderr)
    ctext = (out / 'compiled.c').read_text()
    names = {}
    for n in (0, 1, 2, 3, 4, 5, 103, 104, 150):
        for key in ('applyC', 'wideC'):
            found = re.search(rf'(?m)^extern FiClos (G_[A-Za-z0-9_]*{key}{n}__[A-Za-z0-9_]*);', ctext)
            assert found, f'missing generated closure {key}{n}'
            names[key + str(n)] = found.group(1)
    for suffix in ('noResultC', 'result1C', 'result2C', 'result3C', 'result4C', 'result101C', 'result102C'):
        found = re.search(rf'(?m)^extern FiClos (G_[A-Za-z0-9_]*{suffix}[A-Za-z0-9_]*);', ctext)
        assert found, f'missing generated closure {suffix}'
        names[suffix] = found.group(1)
    for suffix in ('gcCallbackC',):
        found = re.search(rf'(?m)^extern FiClos (G_[A-Za-z0-9_]*{suffix}[A-Za-z0-9_]*);', ctext)
        assert found, f'missing generated closure {suffix}'
        names[suffix] = found.group(1)
    found = re.search(r'(?m)^extern FiClos (G_[A-Za-z0-9_]*__gcClosureRes[A-Za-z0-9_]*);', ctext)
    assert found, 'missing generated GC closure-result procedure'
    names['gcClosureResultC'] = found.group(1)
    for suffix in ('tailCompiledStep', 'tailCompiledMixedArity'):
        closure = re.search(
            rf'(?ms)^\s*(G_[A-Za-z0-9_]*_compiled__tailCompiled)\s*=\s*'
            rf'fiClosMake\(e0,\s*C\d+_{suffix}\);', ctext)
        assert closure, f'missing generated closure for {suffix}'
        names[suffix] = closure.group(1)
    init = re.search(r'(?m)^INIT__0_[A-Za-z0-9_]+\(void\)', ctext)
    assert init
    host = r'''#include "axltop.h"
#include "fint.h"
#include "foam_c.h"
#include "archive.h"
#include "store.h"
#include <cstdio>
#include <chrono>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
extern "C" int INIT_NAME(void);
extern String compRootDir;
#include <sys/resource.h>
NAMES
using Entry=FiWord(*)(FiEnv,FiWord,FiWord,FiWord);
static FiWord invoke(FiClos c, const std::vector<FiWord>& x, int results=2) {
  FiWord a[3]={0,0,0}; for (int i=0;i<(int)x.size() && i<3;i++) a[i]=x[i];
  if (x.size()>3) { unsigned n=x.size()-3; bool e=n>100;
    if(e) fiMustTailEnsureExceptionalBuffer(n);
    FiWord *b=e?fiThreadState.exceptionalBuffer:fiThreadState.argBuffer;
    for(unsigned i=0;i<n;i++) b[i]=x[i+3]; }
  FiWord r=((Entry)c->prog->fcall)(c->env,a[0],a[1],a[2]);
  if(results>1) { FiWord *b=results>101?fiThreadState.exceptionalBuffer:fiThreadState.argBuffer;
    if(results>101 && fiThreadState.exceptionalCapacity<(unsigned)(results-1)) return ~FiWord(0);
    return r*1000003u+b[0]; }
  return r;
}
static long long liveStoreBytes() {
  return (long long)stoBytesAlloc-(long long)stoBytesFree-(long long)stoBytesGc;
}
int main(int argc,char**argv) {
  struct rlimit lim={256*1024,256*1024}; if(setrlimit(RLIMIT_STACK,&lim)) return 6;
  osInit(); compRootDir=osGetEnv("ALDORROOT"); compInit(); std::string root=compRootDir;
  arAddLibraryFile(strCopy((root+"/lib/libaxllib.al").c_str()));
  arAddLibraryFile(strCopy((root+"/lib/libaldor.al").c_str()));
  fintBridgePrepare(); fintFile(FileName::parse("interpreted.ao")); fintBridgeSetActive(1);
  if(INIT_NAME()!=0) return 2; ((void(*)(FiEnv))COMPILED_MOD4->prog->fun)(COMPILED_MOD4->env);
  for(int n: {0,1,2,3,4,5,103,104,150}) {
    FiClos wi=fintBridgeMakeClosure((char*)(std::string("wideI")+std::to_string(n)).c_str());
    FiClos ai=fintBridgeMakeClosure((char*)(std::string("applyI")+std::to_string(n)).c_str());
    FiClos wc=WC(n); FiClos ac=AC(n); if(!wi||!ai||!wc||!ac) return 3;

    std::vector<FiWord> v(n,1); if(n) v.back()=7;
    int rc=n?2:0;
    FiWord directC=invoke(wc,v,rc);
    FiWord directI=invoke(wi,v,rc);
    FiWord got1=invoke(AC(n), [&]{std::vector<FiWord> z; z.push_back((FiWord)wi); z.insert(z.end(),v.begin(),v.end()); return z;}(),rc);
    FiWord got2=invoke(ai, [&]{std::vector<FiWord> z; z.push_back((FiWord)wc); z.insert(z.end(),v.begin(),v.end()); return z;}(),rc);
    FiWord expected=n==0 ? 0 : n==1 ? 7*1000003u+7 : 1*1000003u+7;
    if(got1 != expected || got2 != expected || directI != expected || directC != expected) { std::fprintf(stderr,"arity %d: %lu %lu %lu %lu\n",n,got1,got2,directI,directC); return 4; }
  }
  auto checkResults=[&](FiClos c,int count,FiWord expected){ FiWord r=((Entry)c->prog->fcall)(c->env,1,0,0); if(count<=1) return r==expected; FiWord *b=count>101?fiThreadState.exceptionalBuffer:fiThreadState.argBuffer; if(count>101 && fiThreadState.exceptionalCapacity<(unsigned)(count-1)) return false; FiWord sum=r; for(int i=1;i<count;i++) sum+=b[i-1]; return sum==expected; };
  for(int count: {0,1,2,3,4,101,102}) {
    std::string ni=count==0?"noResultI":count==1?"result1I":std::string("result")+std::to_string(count)+"I";
    std::string nc=count==0?"noResultC":count==1?"result1C":std::string("result")+std::to_string(count)+"C";
    FiClos ci=fintBridgeMakeClosure((char*)ni.c_str()), cc=RC(count); FiWord expected=count==0?0:(FiWord)count;
    bool okI=ci&&checkResults(ci,count,expected), okC=cc&&checkResults(cc,count,expected);
    if(!okI||!okC) { std::fprintf(stderr,"result count %d: closureI=%p interpreted=%d closureC=%p compiled=%d expected=%lu\\n",count,(void*)ci,okI,(void*)cc,okC,expected); return 5; }
  }
  FiClos gcI=fintBridgeMakeClosure((char*)"gcCallbackI");
  FiClos gcC=GCC(); FiClos callbackI=fintBridgeMakeClosure((char*)"result1I");
  FiClos callbackC=RC(1);
  if(!gcI||!gcC||!callbackI||!callbackC) return 13;
  for(FiClos callback: {callbackI,callbackC}) {
    std::vector<FiWord> gcargs={42,0,0,(FiWord)callback};
    if(invoke(gcI,gcargs,1)!=42||invoke(gcC,gcargs,1)!=42) return 14;
  }
  std::fprintf(stderr,"C2_GC_CLOSURE_OVERFLOW compiled/interpreted callbacks with 4th-arg closure PASS\\n");
  FiClos resultI=fintBridgeMakeClosure((char*)"gcClosureResultI");
  FiClos resultC=GC_RESULT_C();
  int producerIndex=0;
  for(FiClos producer: {resultI,resultC}) {
    std::fprintf(stderr,"C2_RESULT_PROBE producer=%d entry=%p\\n",producerIndex,(void*)producer->prog->fcall);
    FiWord first=((Entry)producer->prog->fcall)(producer->env,42,0,0);
    FiClos returned=(FiClos)fiThreadState.argBuffer[0];
    std::fprintf(stderr,"C2_RESULT_PROBE first=%lu closure=%p entry=%p\\n",first,(void*)returned,returned?(void*)returned->prog->fcall:NULL);
    if(first!=42||!returned||invoke(returned,{77},1)!=77) return 15;
    ++producerIndex;
  }
  std::fprintf(stderr,"C2_GC_CLOSURE_RESULT multi-result pointer in shared buffer PASS\\n");
  if(argc>1 && std::strcmp(argv[1],"result-probe")==0) return 0;
  FiClos ti=fintBridgeMakeClosure((char*)"tailInterpretedStep"); FiClos tc=TAIL_C(); if(!ti||!tc) { std::fprintf(stderr,"tail closures: %p %p\\n",(void*)ti,(void*)tc); return 7; }
  std::vector<FiWord> warm={(FiWord)ti,(FiWord)tc,10,10};
  for(int i=0;i<TAIL_EXTRA_COUNT;i++) warm.push_back(i==TAIL_LAST_INDEX?7:2);
  if(invoke(tc,warm)!=10*1000003u+7) return 16;
  std::vector<FiWord> workloads;
  if(argc>1) workloads.push_back((FiWord)std::strtoul(argv[1],NULL,10));
  else workloads={100UL,2000000UL};
  for(FiWord transfers: workloads) {
    std::vector<FiWord> a={(FiWord)ti,(FiWord)tc,transfers,transfers};
    for(int i=0;i<TAIL_EXTRA_COUNT;i++) a.push_back(i==TAIL_LAST_INDEX?7:2);
    struct rusage before{},after{}; getrusage(RUSAGE_SELF,&before);
    ULong alloc0=stoBytesAlloc, free0=stoBytesFree, gc0=stoBytesGc;
    long long live0=liveStoreBytes();
    auto started=std::chrono::steady_clock::now();
    FiWord got=invoke(tc,a); FiWord expected=transfers*1000003u+7;
    auto stopped=std::chrono::steady_clock::now(); getrusage(RUSAGE_SELF,&after);
    if(got!=expected) { std::fprintf(stderr,"mixed tail count %lu: got=%lu expected=%lu\\n",transfers,got,expected); return 8; }
    double wall=std::chrono::duration<double>(stopped-started).count();
    double cpu=(after.ru_utime.tv_sec-before.ru_utime.tv_sec)+
      (after.ru_utime.tv_usec-before.ru_utime.tv_usec)/1000000.0+
      (after.ru_stime.tv_sec-before.ru_stime.tv_sec)+
      (after.ru_stime.tv_usec-before.ru_stime.tv_usec)/1000000.0;
    std::fprintf(stderr,"C2_RUNTIME transfers=%lu wall=%.6f cpu=%.6f peak_rss=%ld\n",
      transfers,wall,cpu,after.ru_maxrss);
    std::fprintf(stderr,"C2_STORE transfers=%lu allocated_delta=%lu freed_delta=%lu gc_delta=%lu live_delta=%lld\n",
      transfers,(unsigned long)(stoBytesAlloc-alloc0),
      (unsigned long)(stoBytesFree-free0),(unsigned long)(stoBytesGc-gc0),
      liveStoreBytes()-live0);
  }
  if(argc>1) { fintBridgeSetActive(0); fintFini(); compFini(); return 0; }
  FiClos onlyA=fintBridgeMakeClosure((char*)"tailInterpretedOnlyA");
  FiClos onlyB=fintBridgeMakeClosure((char*)"tailInterpretedOnlyB");
  if(!onlyA||!onlyB) return 9;
  std::vector<FiWord> interpretedArgs={(FiWord)onlyB,(FiWord)onlyA,2000000,0};
  for(int i=0;i<TAIL_EXTRA_COUNT;i++) interpretedArgs.push_back(i==TAIL_LAST_INDEX?7:2);
  FiWord interpretedResult=invoke(onlyA,interpretedArgs);
  if(interpretedResult!=2000000UL*1000003u+7) {
    std::fprintf(stderr,"interpreted exceptional tail result=%lu\\n",interpretedResult); return 10;
  }
  std::fprintf(stderr,"C2_INTERPRETER_TAIL transfers=2000000 arity=104 PASS\\n");
  FiClos mixed5=fintBridgeMakeClosure((char*)"tailMixedArity5");
  FiClos mixed104=TAIL_MIXED_C();
  if(!mixed5||!mixed104) return 11;
  std::vector<FiWord> mixedArityArgs={(FiWord)mixed5,(FiWord)mixed104,2000000,0};
  for(int i=0;i<TAIL_EXTRA_COUNT;i++) mixedArityArgs.push_back(i==TAIL_LAST_INDEX?7:2);
  FiWord mixedArityResult=invoke(mixed104,mixedArityArgs);
  if(mixedArityResult!=2000000UL*1000003u+7) {
    std::fprintf(stderr,"mixed-arity result=%lu\\n",mixedArityResult); return 12;
  }
  std::fprintf(stderr,"C2_MIXED_ARITY transfers=2000000 arities=104/5 PASS\\n");
  fintBridgeSetActive(0); fintFini(); compFini(); std::puts("mixed argument/result arities PASS"); return 0;
}
'''
    cmod = re.search(r'(?m)^extern FiClos (G_[A-Za-z0-9_]*_compiled);', ctext)
    assert cmod, 'compiled module closure missing'
    host = host.replace('INIT_NAME', init.group(0).split('(', 1)[0])
    host = host.replace('COMPILED_MOD4', cmod.group(1))
    host = host.replace('TAIL_EXTRA_COUNT', str(tail_arity - 4))
    host = host.replace('TAIL_LAST_INDEX', str(tail_arity - 5))
    defs = '\n'.join(f'extern "C" FiClos {sym};' for sym in [cmod.group(1), *names.values()])
    host = host.replace('NAMES', defs)
    host = host.replace('TAIL_C()', names['tailCompiledStep'])
    host = host.replace('TAIL_MIXED_C()', names['tailCompiledMixedArity'])
    host = host.replace('GCC()', names['gcCallbackC'])
    host = host.replace('RC(1)', names['result1C'])
    host = host.replace('GC_RESULT_C()', names['gcClosureResultC'])
    host = host.replace('WC(n)', '([&](){ switch(n){' + ''.join(
        f'case {n}: return {names["wideC"+str(n)]};' for n in (0,1,2,3,4,5,103,104,150)) + 'default:return (FiClos)0;} }())')
    host = host.replace('AC(n)', '([&](){ switch(n){' + ''.join(
        f'case {n}: return {names["applyC"+str(n)]};' for n in (0,1,2,3,4,5,103,104,150)) + 'default:return (FiClos)0;} }())')
    host = host.replace('RC(count)', '([&](){ switch(count){' + ''.join(
        f'case {r}: return {names["noResultC" if r==0 else "result1C" if r==1 else "result"+str(r)+"C"]};' for r in (0,1,2,3,4,101,102)) + 'default:return (FiClos)0;} }())')
    # Remove the dummy expression while retaining an explicit read of both
    # result lanes in invoke().
    host = host.replace('if(r + b[0] != x.empty() ? 0 : 0) {} /* keep both result paths observable */', '')
    # Even minimum 16-byte frames would exceed the 256KiB stack. Routine
    # retains overflow detection and every arity/result/exception path; the
    # two-million-transfer endurance workload remains full/stress.
    host = host.replace('2000000', str(transfers))
    (out / 'host.cpp').write_text(host)
    for cmd in (
        cc_command()+[ '-std=c99', '-pedantic-errors', '-O2', '-I'+str(root/'include'), '-c', 'compiled.c', '-o', 'compiled.o'],
        cxx_command()+[ '-std=c++20', '-I'+str(root/'include'), '-I'+str(distro/'aldor/src'), '-c', 'host.cpp', '-o', 'host.o'],
        cxx_command()+[ 'host.o', 'compiled.o', root/'lib/libascomp.a', *archive_group(root/'lib/libfoam.a', root/'lib/libaxllib.a'), '-lm', '-lz', '-o', 'mixed-host']):
        result = run(cmd)
        assert result.returncode == 0, (cmd, result.stdout, result.stderr)
    asm = run(cc_command()+[ '-std=c99', '-pedantic-errors', '-O2', '-S',
               '-I'+str(root/'include'), 'compiled.c', '-o', 'compiled.s'])
    assert asm.returncode == 0, asm.stderr
    assembly = (out/'compiled.s').read_text()
    body = assembly_function(assembly, r"CFU\d+_tailCompiledStep")
    assert body and re.search(INDIRECT_BRANCH, body.group(0)), 'compiled mixed tail step lacks indirect tail branch'
    body_mixed = assembly_function(assembly, r"CFU\d+_tailCompiledMixedArity")
    assert body_mixed and re.search(INDIRECT_BRANCH, body_mixed.group(0)), \
        'different-arity compiled tail step lacks indirect tail branch'
    assert '__attribute__((musttail)) return fiCallUniform3' in ctext
    probe = run([out/'mixed-host', 'result-probe'])
    assert probe.returncode == 0, (probe.stdout, probe.stderr)
    result = run([out/'mixed-host'])
    assert result.returncode == 0, (result.stdout, result.stderr)
    print('Stage 4C.2 mixed ordinary argument/result transfer: PASS')
    print('  interpreted and compiled closures crossed at arities 0, 1, 2, 3, 4, 5, 103, 104, 150')
    print(f'  zero/one/multiple results including 101/102; {transfers:,} mixed tail transfers passed on 256 KiB stack')
    print('  mixed exceptional tail chain uses 104 logical arguments and two results')
    print(f'  interpreted-to-interpreted exceptional tail chain: {transfers:,} transfers on 256 KiB stack')
    print('  mixed compiled/interpreted tail chain with logical arities 104 and 5')
    print('  FOAM serialization byte-identical with -Qmusttail on/off')
    for line in result.stderr.splitlines():
        if line.startswith(('C2_RUNTIME ', 'C2_STORE ', 'C2_GC_CLOSURE_OVERFLOW ', 'C2_GC_CLOSURE_RESULT ', 'C2_INTERPRETER_TAIL ', 'C2_MIXED_ARITY ')):
            print('  ' + line.replace(chr(92) + 'n', ''))
    # The default run already executes 100 and 2,000,000 transfers plus both
    # exceptional chains. Retain its allocation assertions in every profile;
    # the extra performance/space scaling curve belongs to explicit stress.
    storage_records=re.findall(r'C2_STORE [^\r\n]+',result.stderr)
    assert len(storage_records)==2,storage_records
    for storage in storage_records:
        assert int(re.search(r'allocated_delta=(\d+)',storage)[1])==0,storage
        assert int(re.search(r'freed_delta=(\d+)',storage)[1])==0,storage
        assert abs(int(re.search(r'live_delta=(-?\d+)',storage)[1]))<=4096,storage
    scale_rss = []
    for transfers in ((1000000,2000000,4000000,8000000) if os.environ.get('ALDOR_TEST_LEVEL','full')=='stress' else ()):
        measured = run([out/'mixed-host', str(transfers)])
        assert measured.returncode == 0, (transfers, measured.stdout, measured.stderr)
        runtime = re.search(r'(C2_RUNTIME transfers=[^\r\n]+)', measured.stderr)
        storage = re.search(r'(C2_STORE transfers=[^\r\n]+)', measured.stderr)
        assert runtime and storage, (transfers, measured.stderr)
        allocated = re.search(r'allocated_delta=(\d+)', storage.group(1))
        freed = re.search(r'freed_delta=(\d+)', storage.group(1))
        live = re.search(r'live_delta=(-?\d+)', storage.group(1))
        peak = re.search(r'peak_rss=(\d+)', runtime.group(1))
        assert allocated and int(allocated.group(1)) == 0, (transfers, storage.group(1))
        assert freed and int(freed.group(1)) == 0, (transfers, storage.group(1))
        assert live and abs(int(live.group(1))) <= 4096, (transfers, storage.group(1))
        assert peak, runtime.group(1)
        scale_rss.append(int(peak.group(1)))
        print(f'  C2_SCALE transfers={transfers} {runtime.group(1)} {storage.group(1)}')
    if scale_rss:
        assert max(scale_rss) - min(scale_rss) <= 64 * 1024 * 1024, scale_rss
    print('  artifacts: ' + str(out))


if __name__ == '__main__':
    main()
