#!/usr/bin/env python3
# c-musttail-reference-gc.py: Reference carriers and BInt across the
# uniform C/interpreter ABI.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Reference carriers and BInt across the uniform C/interpreter ABI."""
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile


def run(argv, cwd, env, label, timeout=300):
    p = subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                       text=True, capture_output=True, timeout=timeout)
    if p.returncode:
        raise RuntimeError(f"{label} exit {p.returncode}\n{p.stdout}\n{p.stderr}")
    return p


def main():
    root, src = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    tests = src / "modernization/tests"
    out = Path(tempfile.mkdtemp(prefix="c-musttail-reference-gc-",
                                dir=os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")))
    env = dict(os.environ, ALDORROOT=str(root), LIBPATH=str(root / "lib"),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") +
               os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"
    source = (tests / "musttail-reference-calls.as").read_text()

    # Reference-valued argument endpoints on both sides of the fixed buffer
    # boundary and beyond the exceptional-buffer boundary.
    arities = (4, 103, 104, 150)
    for n in arities:
        names = [f"x{i}" for i in range(n)]
        args = ", ".join(f"{name}: " + ("Integer" if i == n - 1 else "SingleInteger")
                          for i, name in enumerate(names))
        types = ", ".join("Integer" if i == n - 1 else "SingleInteger"
                           for i in range(n))
        actuals = ", ".join(names)
        source += f"\nmacro RefWide{n} == ({types}) -> Integer\n"
        source += f"refWide{n}({args}): Integer == {{ StoForceGC(); {names[-1]} }}\n"
        source += f"refWideApply{n}(f: RefWide{n}, {args}): Integer == f({actuals})\n"

    # Return counts around the fixed and exceptional result boundary. These
    # tuples contain the same managed BInt reference in every logical slot.
    for count in (101, 102):
        types = ", ".join("Integer" for _ in range(count))
        values = ", ".join("x" for _ in range(count))
        source += f"\nrefResults{count}(x: Integer): ({types}) == ({values})\n"
    (out / "reference.as").write_text(source)
    consumer = '''#pile
#include "axllib.as"
import from Integer, SingleInteger
import { StoForceGC: () -> () } from Builtin
macro IntCall == Integer -> Integer
macro IntPair == Integer -> (Integer, Integer)
macro Arr == PrimitiveArray Integer
macro ArrCall == Arr -> Arr
macro Wide4 == (SingleInteger, SingleInteger, SingleInteger, Integer) -> Integer
macro Pair == Record(lo: SingleInteger, hi: SingleInteger)
macro PairCall == Pair -> Pair
macro PairResults == Pair -> (Pair, SingleInteger)
crossApply(f: IntCall, x: Integer): Integer == f(x)
crossPair(f: IntPair, x: Integer): (Integer, Integer) == f(x)
crossApply4(f: Wide4, a: SingleInteger, b: SingleInteger, c: SingleInteger,
            x: Integer): Integer == f(a, b, c, x)
crossArrApply(f: ArrCall, x: Arr): Arr == f(x)
crossRecordApply(f: PairCall, p: Pair): Pair == f(p)
crossRecordResults(f: PairResults, p: Pair): (Pair, SingleInteger) == {
        (r, n) := f(p);
        StoForceGC();
        (r, n)
}
consumerPairIdentity(p: Pair): Pair == p
consumerPairResults(p: Pair): (Pair, SingleInteger) == (p, p.hi)
consumerRecordRun(): SingleInteger == {
        p: Pair := [7, 11];
        q: Pair := crossRecordApply(consumerPairIdentity, p);
        (r, high) := crossRecordResults(consumerPairResults, p);
        if q.lo = 7 and q.hi = 11 and r.lo = 7 and r.hi = 11 and high = 11 then 0 else 1
}
consumerEntry(): SingleInteger == 0
'''
    (out / "consumer.as").write_text(consumer)

    for flag, output in (("-Qmusttail", "on.fm"), ("-Qno-musttail", "off.fm")):
        run([aldor, flag, "-Ffm=" + output, "reference.as"], out, env, output)
    assert (out / "on.fm").read_bytes() == (out / "off.fm").read_bytes(), \
        "-Qmusttail changed FOAM serialization"
    run([aldor, "-Qmusttail", "-Fao", "reference.as"], out, env, "FOAM archive")
    run([aldor, "-Qmusttail", "-Fc", "reference.as"], out, env, "generated C")
    for flag, output in (("-Qmusttail", "consumer-on.fm"),
                         ("-Qno-musttail", "consumer-off.fm")):
        run([aldor, flag, "-Ffm=" + output, "consumer.as"], out, env, output)
    assert (out / "consumer-on.fm").read_bytes() == \
        (out / "consumer-off.fm").read_bytes(), "consumer FOAM changed with the option"
    run([aldor, "-Qmusttail", "-Fao", "consumer.as"], out, env, "consumer FOAM archive")
    run([aldor, "-Qmusttail", "-Fc", "consumer.as"], out, env, "consumer generated C")
    ctext = (out / "reference.c").read_text()
    consumer_c = (out / "consumer.c").read_text()
    symbols = {}
    for global_name, proc_name in re.findall(
            r"\b(G_[A-Za-z0-9_]+)\s*=\s*fiClosMake\(e\d+,\s*C\d+_([A-Za-z0-9_]+)\)", ctext):
        symbols[proc_name] = global_name
    required = {"refIdentity", "refApply", "refCollect", "refTail", "refPair", "refReentrant",
                "arrIdentity", "arrApply", "arrCollect", "ptrIdentity", "ptrApply", "makeCaptured",
                "makePair", "pairIdentity", "pairApply", "pairTail", "pairObserve",
                "pairUpdate", "pairResults", "makePairReader",
                "recordRun",
                *(f"refWide{n}" for n in arities),
                *(f"refWideApply{n}" for n in arities),
                "refResults101", "refResults102"}
    missing = sorted(required - symbols.keys())
    if missing:
        raise AssertionError(f"generated C closure exports missing: {missing}")
    module = re.search(r"FiClos (G_[A-Za-z0-9_]+) = &tmpClos0_", ctext)
    init = re.search(r"(?m)^INIT__0_[A-Za-z0-9_]+\(void\)", ctext)
    if not module or not init:
        raise AssertionError("generated module initializer is missing")
    consumer_symbols = {}
    for global_name, proc_name in re.findall(
            r"\b(G_[A-Za-z0-9_]+)\s*=\s*fiClosMake\(e\d+,\s*C\d+_([A-Za-z0-9_]+)\)", consumer_c):
        consumer_symbols[proc_name] = global_name
    if not {"crossApply", "crossPair", "crossApply4", "crossArrApply",
            "crossRecordApply", "crossRecordResults"} <= consumer_symbols.keys():
        raise AssertionError("separately compiled consumer closures are missing")
    consumer_module = re.search(r"FiClos (G_[A-Za-z0-9_]+) = &tmpClos0_", consumer_c)
    consumer_init = re.search(r"(?m)^INIT__0_[A-Za-z0-9_]+\(void\)", consumer_c)
    if not consumer_module or not consumer_init:
        raise AssertionError("separate consumer initializer is missing")

    host = r'''#include "axltop.h"
#include "fint.h"
#include "foam_c.h"
#include "archive.h"
#include "store.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
extern "C" int INIT_NAME(void);
extern "C" int CONSUMER_INIT(void);
extern String compRootDir;
SYMBOL_DECLS
using Entry = FiGenericEntry;
static FiWord call(FiClos f, FiWord a0=0, FiWord a1=0, FiWord a2=0) {
  return ((Entry)f->prog->fcall)(f->env,a0,a1,a2);
}
static bool eq(FiBInt a, FiBInt b) { return fiBIntEQ(a,b); }
static FiWord pack(FiClos c, const std::vector<FiWord>& args, unsigned results=1) {
  FiWord a[3]={0,0,0};
  for (unsigned i=0;i<args.size() && i<3;i++) a[i]=args[i];
  if (args.size()>3) {
    unsigned n=(unsigned)args.size()-3; bool exceptional=n>100;
    if(exceptional) fiMustTailEnsureExceptionalBuffer(n);
    FiWord *b=exceptional?fiThreadState.exceptionalBuffer:fiThreadState.argBuffer;
    for(unsigned i=0;i<n;i++) b[i]=args[i+3];
  }
  FiWord first=call(c,a[0],a[1],a[2]);
  if(results>1) {
    FiWord *b=results>101?fiThreadState.exceptionalBuffer:fiThreadState.argBuffer;
    if(results>101 && fiThreadState.exceptionalCapacity<results-1) std::abort();
    for(unsigned i=1;i<results;i++) if(b[i-1]!=first) return ~FiWord(0);
  }
  return first;
}
int main() {
  osInit(); compRootDir=osGetEnv("ALDORROOT"); compInit();
  std::string root=compRootDir;
  arAddLibraryFile(strCopy((root+"/lib/libaxllib.al").c_str()));
  arAddLibraryFile(strCopy((root+"/lib/libaldor.al").c_str()));
  fintBridgePrepare(); fintFile(FileName::parse("reference.ao"));
  if(INIT_NAME()!=0) return 2;
  FiClos module=MODULE;
  ((void(*)(FiEnv))module->prog->fun)(module->env);
  auto I=[](const char*n){return fintBridgeMakeClosure((char*)n);};
  FiClos ic=I("refIdentity"), ia=I("refApply"), ig=I("refCollect"),
         ip=I("refPair"), ire=I("refReentrant"), itail=I("refTail"), iai=I("arrIdentity"), iac=I("arrCollect"),
         iap=I("arrApply"), ipi=I("ptrIdentity"), ipap=I("ptrApply"), imake=I("makeCaptured");
  if(!ic||!ia||!ig||!ip||!ire||!itail||!iai||!iac||!iap||!ipi||!ipap||!imake) return 3;
  std::vector<FiClos> interpretedWide, interpretedWideApply;
  for(int n:{ARITIES}) {
    interpretedWide.push_back(I((std::string("refWide")+std::to_string(n)).c_str()));
    interpretedWideApply.push_back(I((std::string("refWideApply")+std::to_string(n)).c_str()));
  }
  FiClos interpretedResults101=I("refResults101"), interpretedResults102=I("refResults102");
  FiClos interpretedRecordRun=I("recordRun");
  if(!interpretedResults101||!interpretedResults102||!interpretedRecordRun) return 30;
  fintFile(FileName::parse("consumer.ao"));
  if(CONSUMER_INIT()!=0) return 22;
  FiClos consumerModule=CONSUMER_MODULE;
  ((void(*)(FiEnv))consumerModule->prog->fun)(consumerModule->env);
  FiClos crossApplyI=I("crossApply"), crossPairI=I("crossPair"),
         crossApply4I=I("crossApply4"), crossArrApplyI=I("crossArrApply");
  fintBridgeSetActive(1);
  if(!crossApplyI||!crossPairI||!crossApply4I||!crossArrApplyI) return 23;
  if(call(RECORD_RUN)!=0 || call(CROSS_RECORD_RUN)!=0) return 31;
  if(!interpretedRecordRun) return 32;
  FiWord recordInterpResult=call(interpretedRecordRun);
  if(recordInterpResult!=0) { std::fprintf(stderr,"recordRun interpreter result=%lu\\n",(unsigned long)recordInterpResult); return 32; }
  const FiBIntS words[]={0x2345,0x6789,0xabcd,0x1234,0x0001};
  FiBInt pos=fiBIntFrPlacev(0,5,(FiBIntS*)words);
  FiBInt neg=fiBIntFrPlacev(1,5,(FiBIntS*)words);
  if(std::strcmp(fiBIntToString(pos),"19758606363874894661")!=0) return 4;
  if(std::strcmp(fiBIntToString(neg),"-19758606363874894661")!=0) return 5;
  FiBInt zero=fiBInt0();
  for(FiBInt x:{pos,neg,zero}) {
    FiWord w=(FiWord)x;
    if(!eq((FiBInt)call(REF_ID,w),x)) return 6;
    if(!eq((FiBInt)call(REF_COLLECT,w),x) || !eq((FiBInt)call(ig,w),x)) return 7;
    if(!eq((FiBInt)call(REF_APPLY,(FiWord)ic,w),x) ||
       !eq((FiBInt)call(ia,(FiWord)REF_ID,w),x) ||
       !eq((FiBInt)call(REF_APPLY,(FiWord)ig,w),x) ||
       !eq((FiBInt)call(ia,(FiWord)REF_COLLECT,w),x)) return 8;
    FiWord first=call(REF_PAIR,w);
    FiBInt second=(FiBInt)fiThreadState.argBuffer[0];
    if(!eq((FiBInt)first,x)||!eq(second,x)) return 9;
    first=call(ip,w); second=(FiBInt)fiThreadState.argBuffer[0];
    if(!eq((FiBInt)first,x)||!eq(second,x)) return 10;
    if(!eq((FiBInt)call(REF_REENTRANT,(FiWord)ip,w,(FiWord)neg),x) ||
       !eq((FiBInt)call(ire,(FiWord)REF_PAIR,w,(FiWord)neg),x)) return 19;
    if(!eq((FiBInt)call(REF_TAIL,(FiWord)ic,w),x) ||
       !eq((FiBInt)call(itail,(FiWord)REF_ID,w),x)) return 20;
  }
  if(!eq((FiBInt)call(CROSS_APPLY,(FiWord)ic,(FiWord)pos),pos) ||
     !eq((FiBInt)call(crossApplyI,(FiWord)REF_ID,(FiWord)pos),pos)) return 24;
  FiWord crossFirst=call(CROSS_PAIR,(FiWord)ip,(FiWord)pos);
  if(!eq((FiBInt)crossFirst,pos)||!eq((FiBInt)fiThreadState.argBuffer[0],pos)) return 25;
  crossFirst=call(crossPairI,(FiWord)REF_PAIR,(FiWord)pos);
  if(!eq((FiBInt)crossFirst,pos)||!eq((FiBInt)fiThreadState.argBuffer[0],pos)) return 26;
  std::vector<FiWord> crossWide={(FiWord)WIDE_C(4),1,2,3,(FiWord)pos};
  if(!eq((FiBInt)pack(CROSS_APPLY4,crossWide),pos)) return 27;
  crossWide[0]=(FiWord)REF_WIDE4;
  if(!eq((FiBInt)pack(crossApply4I,crossWide),pos)) return 28;
  FiClos capturedC=(FiClos)call(MAKE_CAPTURED,(FiWord)pos);
  FiClos capturedI=(FiClos)call(imake,(FiWord)pos);
  if(!capturedC||!capturedI || !eq((FiBInt)call(ia,(FiWord)capturedC,(FiWord)neg),pos) ||
     !eq((FiBInt)call(REF_APPLY,(FiWord)capturedI,(FiWord)neg),pos) ||
     !eq((FiBInt)call(CROSS_APPLY,(FiWord)capturedI,(FiWord)neg),pos) ||
     !eq((FiBInt)call(crossApplyI,(FiWord)capturedC,(FiWord)neg),pos)) return 21;
  unsigned wideIndex=0;
  for(int n:{ARITIES}) {
    FiClos cw=WIDE_C(n), ca=WIDE_APPLY_C(n);
    FiClos iw=interpretedWide[wideIndex], iaw=interpretedWideApply[wideIndex++];
    if(!cw||!ca||!iw||!iaw) return 11;
    std::vector<FiWord> args(n,1); args.back()=(FiWord)pos;
    FiWord cgot=pack(ca,[&]{std::vector<FiWord> v={(FiWord)iw};v.insert(v.end(),args.begin(),args.end());return v;}());
    FiWord igot=pack(iaw,[&]{std::vector<FiWord> v={(FiWord)cw};v.insert(v.end(),args.begin(),args.end());return v;}());
    if(!eq((FiBInt)cgot,pos)||!eq((FiBInt)igot,pos)) { std::fprintf(stderr,"BInt arity %d failed\n",n); return 12; }
  }
  for(unsigned count:{101u,102u}) {
    FiClos c=count==101?REF_RESULTS101:REF_RESULTS102;
    FiClos i=count==101?interpretedResults101:interpretedResults102;
    for(FiClos f:{c,i}) {
      FiWord first=call(f,(FiWord)pos);
      FiWord *b=count>101?fiThreadState.exceptionalBuffer:fiThreadState.argBuffer;
      if(!eq((FiBInt)first,pos)) return 13;
      for(unsigned j=1;j<count;j++) if(!eq((FiBInt)b[j-1],pos)) return 14;
    }
  }
  // A managed Arr holds the large BInt in a pointer-traced element. Both
  // generated C and interpreter callbacks collect while the array is live.
  FiBInt *array=fiArrNew_BInt(1); array[0]=pos;
  FiWord av=(FiWord)array;
  if(call(ARR_COLLECT,av)!=av || call(iac,av)!=av) return 15;
  if(call(ARR_APPLY,(FiWord)iai,av)!=av || call(iap,(FiWord)ARR_ID,av)!=av) return 16;
  if(call(CROSS_ARR_APPLY,(FiWord)iai,av)!=av ||
     call(crossArrApplyI,(FiWord)ARR_ID,av)!=av) return 29;
  if(!eq(array[0],pos)) return 17;
  // Raw Pointer preserves its bits but is not treated as a managed object.
  FiWord sentinel=UINT64_C(0x123456789abcdef0);
  if(call(PTR_ID,sentinel)!=sentinel || call(ipi,sentinel)!=sentinel ||
     call(PTR_APPLY,(FiWord)ipi,sentinel)!=sentinel ||
     call(ipap,(FiWord)PTR_ID,sentinel)!=sentinel) return 18;
  std::puts("reference/BInt/Record generic GC matrix PASS");
  fintBridgeSetActive(0); fintFini(); compFini(); return 0;
}
'''
    declarations = "\n".join(f'extern "C" FiClos {name};'
                               for name in sorted(set(symbols.values()) |
                                                  set(consumer_symbols.values()) |
                                                  {module.group(1), consumer_module.group(1)}))
    host = host.replace("SYMBOL_DECLS", declarations)
    host = host.replace("CONSUMER_INIT", consumer_init.group(0).split("(", 1)[0])
    host = host.replace("CONSUMER_MODULE", consumer_module.group(1))
    host = host.replace("INIT_NAME", init.group(0).split("(", 1)[0])
    host = host.replace("MODULE", module.group(1))
    for token, name in (("CROSS_APPLY4", "crossApply4"),
                        ("CROSS_RECORD_RUN", "consumerRecordRun"),
                        ("CROSS_ARR_APPLY", "crossArrApply"),
                        ("CROSS_APPLY", "crossApply"), ("CROSS_PAIR", "crossPair")):
        host = host.replace(token, consumer_symbols[name])
    host = host.replace("WIDE_C(4)", symbols["refWide4"])
    host = host.replace("REF_WIDE4", symbols["refWide4"])
    replacements = {
        "REF_ID": "refIdentity", "REF_APPLY": "refApply", "REF_COLLECT": "refCollect",
        "REF_PAIR": "refPair", "ARR_ID": "arrIdentity", "ARR_APPLY": "arrApply",
        "ARR_COLLECT": "arrCollect", "PTR_ID": "ptrIdentity", "PTR_APPLY": "ptrApply",
        "REF_REENTRANT": "refReentrant", "REF_TAIL": "refTail",
        "MAKE_CAPTURED": "makeCaptured",
        "REF_RESULTS101": "refResults101", "REF_RESULTS102": "refResults102",
        "MAKE_PAIR_READER": "makePairReader", "MAKE_PAIR": "makePair",
        "PAIR_IDENTITY": "pairIdentity",
        "PAIR_APPLY": "pairApply", "PAIR_TAIL": "pairTail",
        "PAIR_OBSERVE": "pairObserve", "PAIR_UPDATE": "pairUpdate",
        "PAIR_RESULTS": "pairResults", "RECORD_RUN": "recordRun",
    }
    for token, name in replacements.items():
        host = host.replace(token, symbols[name])
    for suffix, keys in (("WIDE_C", "refWide"), ("WIDE_APPLY_C", "refWideApply")):
        # Replace the call expression with a small switch helper.
        cases = " ".join(f"case {n}: return {symbols[keys+str(n)]};" for n in arities)
        host = host.replace(suffix + "(n)", "([&]()->FiClos{switch(n){" + cases + " default:return (FiClos)0;}})()")
    host = host.replace("{ARITIES}", "{" + ",".join(map(str, arities)) + "}")
    (out / "host.cpp").write_text(host)

    cc = shlex.split(os.environ.get("HOST_CC", "/usr/bin/clang"))
    cxx = shlex.split(os.environ.get("HOST_CXX", "/usr/bin/clang++"))
    run(cc + ["-std=c99", "-pedantic-errors", "-O2", "-I"+str(root/"include"),
              "-c", "reference.c", "-o", "reference.o"], out, env, "strict C99")
    run(cc + ["-std=c99", "-pedantic-errors", "-O2", "-I"+str(root/"include"),
              "-c", "consumer.c", "-o", "consumer.o"], out, env, "consumer strict C99")
    run(cc + ["-std=c99", "-O2", "-S", "-I"+str(root/"include"),
              "reference.c", "-o", "reference.s"], out, env, "optimized assembly")
    assembly = (out / "reference.s").read_text()
    tail_code = re.search(r"(?ms)^CFU\d+_refTail\(FiEnv.*?^\}", ctext)
    if not tail_code or "musttail" not in tail_code.group(0):
        raise AssertionError("BInt-valued closure tail path lacks mandatory-tail annotation")
    record_tail = re.search(r"(?ms)^CF\d+_pairTail\(FiEnv.*?^\}", ctext)
    if not record_tail or "musttail" in record_tail.group(0):
        raise AssertionError("typed Rec fallback unexpectedly claims generic musttail")
    if not re.search(r"(?m)^\s*(?:b(?:\.[a-z]+)?\s|br\s|jmp\s)", assembly):
        raise AssertionError("optimized C has no tail branch for the generic BInt closure path")
    run(cxx + ["-std=c++20", "-O2", "-I"+str(root/"include"),
               "-I"+str(src/"aldor/src"), "-c", "host.cpp", "-o", "host.o"],
        out, env, "host compile")
    run(cxx + ["host.o", "reference.o", "consumer.o", str(root/"lib/libascomp.a"),
               str(root/"lib/libfoam.a"), str(root/"lib/libaxllib.a"),
               "-lm", "-lz", "-o", "reference-gc"], out, env, "link")
    result = run([out/"reference-gc"], out, env, "mixed-mode execution")
    print("Reference-carrier/GC gate: PASS=1 FAIL=0")
    print(result.stdout.strip())
    print("Coverage: actual compiled C and interpreted FOAM; positive/negative >64-bit BInt; "
          "direct, fixed and exceptional arguments; fixed and exceptional multiple results; "
          "forced GC; separately compiled provider/consumer units; captured BInt closures; "
          "Arr, Clos callback, and raw Ptr carriers.")
    print("Artifacts: " + str(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
