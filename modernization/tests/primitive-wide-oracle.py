#!/usr/bin/env python3
# primitive-wide-oracle.py: Compare portable and installed FOAM wide
# division against Python big integers.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Compare portable and installed FOAM wide division against Python big integers.

Usage: primitive-wide-oracle.py ALDORROOT [distro-source-root]
All nonzero divisors are valid; no one-word-quotient precondition is imposed.
"""
import argparse
import itertools
import json
import os
from pathlib import Path
import random
import shlex
import subprocess
import tempfile
import time

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("build_root", type=Path)
parser.add_argument("source_root", type=Path, nargs="?", default=Path(__file__).resolve().parents[2])
args = parser.parse_args()
root, src = args.build_root.resolve(), args.source_root.resolve()
(root/"testout").mkdir(exist_ok=True)
scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/"testout")
out = Path(tempfile.mkdtemp(prefix="primitive-wide-oracle-", dir=scratch))
cc = shlex.split(os.environ.get("HOST_CC", "cc"))
cxx = shlex.split(os.environ.get("HOST_CXX", "c++"))
commands = []
start = time.monotonic()


def run(label, argv, input_text=None):
    tick = time.monotonic()
    proc = subprocess.run(list(map(str, argv)), input=input_text, text=True,
                          capture_output=True, timeout=60)
    elapsed = time.monotonic()-tick
    commands.append(dict(label=label, argv=list(map(str,argv)), seconds=elapsed, status=proc.returncode))
    (out/(label+".out")).write_text(proc.stdout)
    (out/(label+".err")).write_text(proc.stderr)
    (out/"commands.json").write_text(json.dumps(commands,indent=2)+"\n")
    if proc.returncode:
        raise RuntimeError(f"{label}: exit {proc.returncode}; logs in {out}")
    return proc.stdout


try:
    driver = src/"modernization/tests/primitive-wide-oracle.c"
    obj = out/"portable.o"
    run("portable-driver", cc+["-std=c99", "-O2", "-DTEST_PORTABLE_DWORD", "-c", driver, "-o", obj])
    run("portable-link", cxx+["-std=c++20", "-O2", "-I"+str(root/"include"),
        "-I"+str(src/"aldor/src"), src/"aldor/src/dword.cpp", obj, "-o", out/"portable"])
    run("runtime-link", cc+["-std=c99", "-O2", "-I"+str(root/"include"), driver,
        root/"lib/libfoam.a", root/"lib/libfoamlib.a", "-lm", "-o", out/"runtime"])
    headers = [run(name+"-width", [out/name], input_text="").strip() for name in ("portable", "runtime")]
    assert headers[0] == headers[1] and headers[0].startswith("BITS "), headers
    bits = int(headers[0].split()[1])
    assert bits in (32,64), f"unsupported test word width {bits}"
    base = 1 << bits
    half = 1 << (bits//2)  # The implementation's BASE_ROOT.
    maximum = base-1
    edges = (0,1,2,half-1,half,half+1,maximum-1,maximum)
    divisors = (1,2,3,half-2,half-1,half,half+1,half+2,maximum-1,maximum)
    cases = list(itertools.product(edges,edges,divisors))
    seed = 362
    rng = random.Random(seed)
    # Uniform full-word triples, small-divisor triples, and BASE_ROOT boundaries.
    cases += [(rng.getrandbits(bits),rng.getrandbits(bits),rng.randrange(1,base)) for _ in range(10000)]
    cases += [(rng.getrandbits(bits),rng.getrandbits(bits),rng.randrange(1,half)) for _ in range(1000)]
    cases += [(rng.getrandbits(bits),rng.getrandbits(bits),half+rng.randrange(-2,3)) for _ in range(1000)]
    payload = "".join(f"{hi} {lo} {d}\n" for hi,lo,d in cases)
    (out/"cases.txt").write_text(payload)
    expected = [divmod(hi*base+lo,d) for hi,lo,d in cases]
    assert any(q//base and q%base for q,r in expected), "no cases with both quotient words nonzero"
    results = {}
    total_fail = 0
    for name in ("portable","runtime"):
        lines = run(name+"-run", [out/name], payload).splitlines()
        assert lines[0] == headers[0] and len(lines) == len(cases)+1, "missing or extra output rows"
        failures = []
        exact_pass = identity_pass = 0
        for index, ((hi,lo,d),(q,r),line) in enumerate(zip(cases,expected,lines[1:])):
            qhi,qlo,actual_r = map(int,line.split())
            actual_q = qhi*base+qlo
            exact = (qhi,qlo,actual_r) == (q//base,q%base,r)
            valid = (0 <= qhi < base and 0 <= qlo < base and
                     hi*base+lo == actual_q*d+actual_r and 0 <= actual_r < d)
            exact_pass += exact
            identity_pass += valid
            if not (exact and valid):
                if len(failures) < 20:
                    failures.append(dict(index=index, input=[hi,lo,d], got=[qhi,qlo,actual_r],
                                         expected=[q//base,q%base,r]))
        failed = len(cases)-exact_pass
        total_fail += failed + len(cases)-identity_pass
        results[name] = dict(cases=len(cases),exact_pass=exact_pass,identity_range_pass=identity_pass,
                             sample_failures=failures)
        print(f"{name}: cases={len(cases)} exact={exact_pass}/{len(cases)} identity/range={identity_pass}/{len(cases)}")
    report = dict(bits=bits,seed=seed,boundary_cases=640,random_cases=12000,
                  both_quotient_words_nonzero=sum(bool(q//base and q%base) for q,r in expected),
                  results=results,failed_assertions=total_fail,seconds=time.monotonic()-start)
    report["artifact_dir"] = str(out)
    (out/"results.json").write_text(json.dumps(report,indent=2)+"\n")
    if os.environ.get("ALDOR_PRIMITIVE_RESULT_FILE"):
        Path(os.environ["ALDOR_PRIMITIVE_RESULT_FILE"]).write_text(json.dumps(report,indent=2)+"\n")
    print(f"Artifacts: {out}; elapsed={report['seconds']:.3f}s")
    raise SystemExit(1 if total_fail else 0)
except (OSError,RuntimeError,ValueError,AssertionError,subprocess.TimeoutExpired) as exc:
    print(f"ERROR: {exc}; artifacts: {out}")
    raise SystemExit(2)
