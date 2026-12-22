#!/usr/bin/env python3
# primitive-contracts-regression.py: Build 36.2 acceptance tests. Known
# semantic failures still cause exit 1.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build 36.2 acceptance tests. Known semantic failures still cause exit 1.

Usage: primitive-contracts-regression.py ALDORROOT [source-root]
source-root is the distro directory, as in other modernization regressions.
Only test artifacts are written. No compiler/runtime rebuilding or installation.
"""
import argparse
import collections
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("build_root", type=Path)
parser.add_argument("source_root", type=Path, nargs="?", default=Path(__file__).resolve().parents[2])
args = parser.parse_args()
ROOT = args.build_root.resolve()
SRC = args.source_root.resolve()
(ROOT / "testout").mkdir(parents=True, exist_ok=True)
TESTS = SRC / "modernization/tests"
scratch = os.environ.get('ALDOR_GATE_SCRATCH', ROOT / "testout")
OUT = Path(tempfile.mkdtemp(prefix="primitive-contracts-", dir=scratch))
ENV = dict(os.environ, ALDORROOT=str(ROOT),
           PATH=os.pathsep.join((str(ROOT / "bin"), str(ROOT / "toolbin"), os.environ.get("PATH", ""))))
ALDOR = str(ROOT / "bin/aldor")
RESULTS = []
VECTORS = [(13,5), (-13,5), (13,-5), (-13,-5), (10,5), (-10,5),
           (10,-5), (-10,-5), (0,5), (0,-5), (3,5), (-3,5), (3,-5), (-3,-5)]


def record(path, name, passed, detail="", known=False):
    status = "PASS" if passed else "FAIL"
    RESULTS.append(dict(path=path, name=name, status=status, detail=detail,
                        known_discrepancy=known and not passed))
    if not passed:
        print(f"{status} {path} {name}: {detail}")


def skip(path, detail):
    RESULTS.append(dict(path=path, name="availability", status="SKIP", detail=detail))
    print(f"SKIP {path}: {detail}")


def run(label, args, cwd=OUT):
    with (OUT / "commands.txt").open("a") as log:
        log.write(f"cwd={cwd}\n{shlex.join(map(str,args))}\n")
    try:
        proc = subprocess.run(list(map(str,args)), cwd=cwd, env=ENV,
                              capture_output=True, text=True, timeout=60)
        (OUT / f"{label}.out").write_text(proc.stdout)
        (OUT / f"{label}.err").write_text(proc.stderr)
        if proc.returncode:
            record(label, "execution", False, f"exit {proc.returncode}; see retained logs")
            return None
        return proc.stdout
    except (OSError, subprocess.TimeoutExpired) as exc:
        record(label, "execution", False, str(exc))
        return None


def signed(path, text):
    if text is None:
        return
    rows = {}
    for line in text.splitlines():
        if re.fullmatch(r"[SB]( -?\d+){7}", line):
            kind, *values = line.split()
            a,b,q,r,dq,dr,m = map(int,values)
            key = (kind,a,b)
            if key in rows:
                record(path, "duplicate-row", False, str(key))
            rows[key] = (q,r,dq,dr,m)
    record(path, "division-row-count", len(rows) == 28, f"got {len(rows)}, expected 28")
    for kind in ("S", "B"):
        for a,b in VECTORS:
            name = f"{kind}({a},{b})"
            if (kind,a,b) not in rows:
                record(path, name, False, "missing division row")
                continue
            q,r,dq,dr,m = rows[kind,a,b]
            eq = abs(a)//abs(b) * (-1 if (a < 0) != (b < 0) else 1)
            er = a-b*eq
            record(path, name+" quo", q == eq, f"got {q}, expected {eq}")
            record(path, name+" rem", r == er, f"got {r}, expected {er}")
            record(path, name+" div", (dq,dr) == (eq,er), f"got {(dq,dr)}, expected {(eq,er)}")
            record(path, name+" identity", a == b*q+r and a == b*dq+dr, "a != b*q+r")
            record(path, name+" mod", m == a % abs(b), f"got {m}, expected {a % abs(b)}", known=True)
            record(path, name+" mod-range", 0 <= m < abs(b), f"r={m}, |b|={abs(b)}", known=True)
            record(path, name+" mod-identity", (a-m) % b == 0, "no integer q with a=b*q+mod")


def wide(path, text):
    if text is None:
        return
    rows = [list(map(int,line.split()[1:])) for line in text.splitlines()
            if re.fullmatch(r"W( -?\d+){7}",line)]
    record(path, "wide-row-count", len(rows) == 10, f"got {len(rows)}, expected 10")
    for index, (bits,h,l,d,qh,ql,r) in enumerate(rows):
        base = 1 << bits
        h,l,d,qh,ql,r = (x % base for x in (h,l,d,qh,ql,r))
        q,rem = divmod(h*base+l,d)
        eqh,eql = divmod(q,base)
        detail = f"W={bits}, input={(h,l,d)}, got={(qh,ql,r)}, expected={(eqh,eql,rem)}"
        record(path, f"wide[{index}] quotient/remainder", (qh,ql,r)==(eqh,eql,rem), detail, known=True)
        record(path, f"wide[{index}] identity/range", h*base+l == d*(qh*base+ql)+r and 0 <= r < d,
               detail, known=True)
        if index == 2:
            record(path, "(1,0,2) quotient-high-bit", qh == 0 and ql == 1 << (bits-1) and r == 0, detail, known=True)


def floating(path, text):
    if text is None:
        return
    rows = dict(re.findall(r"^([FU] (?:single|double)) (true|false)$",text,re.M))
    for fmt in ("single", "double"):
        if f"SKIP {fmt}" in text:
            skip(path+"/"+fmt, next(line for line in text.splitlines() if line.startswith("SKIP "+fmt)))
            continue
        record(path, fmt+" fused TimesPlus", rows.get("F "+fmt)=="true",
               "expected exact residual after one rounding; got "+str(rows.get("F "+fmt)), known=True)
        record(path, fmt+" unfused control", rows.get("U "+fmt)=="true",
               "separately rounded product must cancel to zero")


outputs = {}
for stem, checker in (("primitive-division",signed), ("primitive-wide-divide",wide),
                      ("primitive-timesplus",floating)):
    work = OUT / stem
    work.mkdir()
    shutil.copyfile(TESTS / (stem+".as"), work / (stem+".as"))
    # Q0 retains direct builtin calls rather than constant-folding the oracle.
    # Select the wrapper whose pass-through syntax is used below. Native build
    # profiles may otherwise select GCC/Clang directly. This preserves the
    # intentionally disabled floating contraction in the unfused control.
    compiled = run(stem+"-compile", [ALDOR,"-q0","-Fx","-Fc","-Ffm",
                   "-Ccc=unicl","-Cargs=-Wopts=-ffp-contract=off","-laxllib",stem+".as"],work)
    if compiled is not None:
        out = run(stem+"-c", [work / stem], work)
        checker("C/"+stem,out)
        outputs["C/"+stem] = out
    out = run(stem+"-interp", [ALDOR,"-q0","-Ginterp","-laxllib",stem+".as"],work)
    checker("interpreter/"+stem,out)
    outputs["interpreter/"+stem] = out

# Compile unchanged portable implementation directly, independent of installed
# runtime target overrides. This is a test executable, never an installed product.
cc = shlex.split(os.environ.get("HOST_CC","cc"))
cxx = shlex.split(os.environ.get("HOST_CXX","c++"))
obj = OUT / "primitive-dword.o"
if run("dword-c-compile",cc+["-std=c99","-c",TESTS/"primitive-dword.c","-o",obj]) is not None:
    if run("dword-cxx-link",cxx+["-std=c++20","-I"+str(ROOT/"include"),
           "-I"+str(SRC/"aldor/src"),SRC/"aldor/src/dword.cpp",obj,"-o",OUT/"primitive-dword"]) is not None:
        wide("source-dword",run("dword-run",[OUT/"primitive-dword"]))

# A Lisp runtime is optional, never silently substituted with a Python model.
# These are focused production macros, not a full generated-Lisp/library run.
lisp = next((p for p in ("sbcl","clisp","ecl") if shutil.which(p)),None)
if lisp:
    source = str(ROOT/"lib/foam_l.lsp")
    def lisp_string(value):
        return '"'+value.replace('\\','\\\\').replace('"','\\"')+'"'
    bootstrap = OUT/"primitive-lisp-bootstrap.lsp"
    bootstrap.write_text('(defparameter *foam-source* '+lisp_string(source)+')\n(load '+
                         lisp_string(str(TESTS/"primitive-contracts.lsp"))+')\n')
    flags = {"sbcl":["--script"],"clisp":["-q"],"ecl":["-shell"]}[lisp]
    out = run("lisp-runtime",[lisp]+flags+[bootstrap])
    signed("Lisp-runtime",out)
    floating("Lisp-runtime",out)
    wide("Lisp-runtime/wide",out)
    outputs["Lisp/primitive-division"] = out
else:
    skip("Lisp-runtime","no sbcl, clisp or ecl executable on PATH; Lisp fixtures not executed")

# Compare observed results, independently of conformance to intended semantics.
for stem, prefix in (("primitive-division",("S ","B ")),
                     ("primitive-wide-divide",("W ",)),
                     ("primitive-timesplus",("F ",))):
    a,b = outputs.get("C/"+stem),outputs.get("interpreter/"+stem)
    if a is not None and b is not None:
        aa = [x for x in a.splitlines() if x.startswith(prefix)]
        bb = [x for x in b.splitlines() if x.startswith(prefix)]
        record("cross-path",stem+" C=interpreter", aa==bb,
               "observed values differ; see retained outputs",known=True)
if lisp and outputs.get("Lisp/primitive-division") is not None:
    for backend in ("C","interpreter"):
        text = outputs.get(backend+"/primitive-division")
        if text is not None:
            filt = lambda t: [x for x in t.splitlines() if x.startswith(("S ","B "))]
            record("cross-path",backend+"=Lisp division",filt(text)==filt(outputs["Lisp/primitive-division"]),
                   "backend division/modulus outputs differ",known=True)

counts = collections.Counter(r["status"] for r in RESULTS)
by_path = collections.defaultdict(collections.Counter)
for row in RESULTS:
    by_path[row["path"]][row["status"]] += 1
report = dict(build_root=str(ROOT),source_root=str(SRC),results=RESULTS,
              counts=dict(counts),by_path={k:dict(v) for k,v in by_path.items()})
report["artifact_dir"] = str(OUT)
(OUT/"results.json").write_text(json.dumps(report,indent=2)+"\n")
if os.environ.get("ALDOR_PRIMITIVE_RESULT_FILE"):
    Path(os.environ["ALDOR_PRIMITIVE_RESULT_FILE"]).write_text(json.dumps(report,indent=2)+"\n")
for path,c in by_path.items():
    print(path+": "+", ".join(f"{k}={c[k]}" for k in ("PASS","FAIL","SKIP") if c[k]))
print("TOTAL: "+", ".join(f"{k}={counts[k]}" for k in ("PASS","FAIL","SKIP")))
print("Artifacts and exact subcommands: "+str(OUT))
sys.exit(1 if counts["FAIL"] else 0)
