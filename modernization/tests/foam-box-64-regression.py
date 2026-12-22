#!/usr/bin/env python3
# foam-box-64-regression.py: Focused D072C/D072D Box source-to-FOAM and
# four-backend runner.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Focused D072C/D072D Box source-to-FOAM and four-backend runner."""
import os, pathlib, re, shlex, shutil, subprocess, sys, tempfile, time
from native_box_support import contains_builtin, deferred_native_execution, REASON
from hosted_runtime_inputs import execute_source_initializer, source_linker
root, src = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
tests = src / "modernization/tests"
scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
out = pathlib.Path(tempfile.mkdtemp(prefix="box64-", dir=scratch))
aldor = root / "bin/aldor"
env = dict(os.environ, ALDORROOT=str(root))
results=[]
def run(label, argv, cwd, expect=0):
    t=time.monotonic()
    try:
        p=subprocess.run(list(map(str,argv)),cwd=cwd,env=env,text=True,capture_output=True,timeout=180)
        ok=p.returncode==expect; detail=(p.stderr or p.stdout)[-1800:]
        if deferred_native_execution(label, p):
            ok, detail = None, REASON
    except Exception as e: ok=False; detail=repr(e)
    results.append((label,ok,time.monotonic()-t,detail if not ok else ""))
    print(f"{label}: {'SKIP' if ok is None else 'PASS' if ok else 'FAIL'} ({results[-1][2]:.2f}s)")
    if not ok: print(detail)
    return ok
linker = source_linker(root, src, out/"hosted-cache")

for rep in (1, 2):
    w=out/f"bounds-rep{rep}"; w.mkdir()
    cc=shlex.split(os.getenv("HOST_CC","cc"))
    san=["-fsanitize=undefined"] if "clang" in pathlib.Path(cc[0]).name.lower() else []
    if run(f"bounds/rep{rep}/compile",cc+["-std=c99","-Wall","-Wextra","-Werror"]+san+[
            f"-DFOAM_BOX_REP={rep}","-I"+str(src/"aldor/src"),
            str(tests/"foam-box-bounds.c"),"-o","bounds"],w):
        run(f"bounds/rep{rep}/execute",[w/"bounds"],w)

for fixture in ("foam-box-64-regression", "foam-box-bounded-regression", "foam-box-bound-reject", "foam-box-bound-reject-int", "foam-box-bound-reject-nat"):
  for q in (0,3):
    w=out/f"{fixture}-q{q}";w.mkdir()
    shutil.copyfile(tests/f"{fixture}.as",w/"smoke.as")
    label=f"{fixture}/Q{q}"
    runtime_expect=1 if fixture.startswith("foam-box-bound-reject") else 0
    if not run(f"{label}/source",[aldor,f"-Q{q}","-Fao","-Ffm=smoke.fm","smoke.as"],w): continue
    fm=(w/"smoke.fm").read_text()
    if fixture == "foam-box-64-regression":
        ops=[f"{a}{t}" for t in ("Bits64","Int64","Nat64","Flo64") for a in ("Box","Unbox","IsBox")]
    else:
        rejected_op={"foam-box-bound-reject":"Box32Bits64", "foam-box-bound-reject-int":"Box32Int64", "foam-box-bound-reject-nat":"Box32Nat64"}.get(fixture)
        ops=[rejected_op] if rejected_op else ["Box32Bits64","Box32Int64","Box32Nat64","Box32Bits128","Box64Bits128","UnboxBits128","IsBoxBits128"]
    missing=[x for x in ops if not contains_builtin(fm,x)]
    ok=not missing
    results.append((f"{label}/AO29-ops",ok,0,"" if ok else "missing Box operations: "+", ".join(missing)))
    print(f"{label}/AO29-ops: {'SKIP' if ok is None else 'PASS' if ok else 'FAIL'}")
    run(f"{label}/AO29-roundtrip",[aldor,"-Q0","-Ffm=roundtrip.fm","smoke.ao"],w)
    run(f"{label}/interpreter",[aldor,f"-Q{q}","-Ginterp","-lfoamlib","smoke.ao"],w,expect=runtime_expect)
    if run(f"{label}/C99-generation",[aldor,f"-Q{q}","-Fc","smoke.ao"],w):
        c=w/"smoke.c"; code=c.read_text(); cl=re.search(r"extern FiClos (G_\w+_smoke);",code); init=re.search(r"\b(INIT__0_smoke)\(void\)",code)
        if cl and init:
            (w/"driver.c").write_text(f'#include "smoke.c"\nint main(void){{FiBool ok=0;FiWord exn=0;fiInitialiseFpu();{init[1]}();fiVoidBlock(ok,exn,((void(*)(FiEnv)){cl[1]}->prog->fun)({cl[1]}->env));return ok?0:1;}}\n')
            cc=shlex.split(os.getenv("HOST_CC","cc")); cxx=shlex.split(os.getenv("HOST_CXX","c++"))
            if run(f"{label}/C99-compile",cc+["-std=c99","-I"+str(root/"include"),"-c","driver.c","-o","driver.o"],w):
                libs=[str(root/"lib/libfoam.a"),str(root/"lib/libfoamlib.a"),str(root/"lib/libaxllib.a"),"-lm","-o","driver"]
                if run(f"{label}/C99-link",cxx+["driver.o"]+libs,w): run(f"{label}/C99-execute",[w/"driver"],w,expect=runtime_expect)
        else: results.append((f"{label}/C99-driver",False,0,"generated initializer not found"))
    try:
        plan = linker.resolve(w/"smoke.ao", archives=[root/"lib/libfoamlib.al"])
    except RuntimeError as error:
        results.append((f"{label}/hosted-dependencies", False, 0, str(error)))
        print(f"{label}/hosted-dependencies: FAIL: {error}")
        continue
    for backend, flag, ext, exe in (("SBCL","-Scommon","lsp",shutil.which("sbcl")),("Guile","-Sscheme","scm",shutil.which("guile"))):
        if not exe: print(f"Q{q}/{backend}: SKIP (runtime missing)"); continue
        if not run(f"{label}/{backend}-generation",[aldor,flag,f"-Flsp=smoke.{ext}","smoke.ao"],w): continue
        for mode in ("source", "compiled"):
            okay, seconds, detail = execute_source_initializer(
                linker, plan, backend, mode, w/(backend+"-"+mode),
                expected_error="FOAM Box bound exceeded" if runtime_expect else None)
            results.append((f"{label}/{backend}-{mode}", okay, seconds, detail))
            print(f"{label}/{backend}-{mode}: {'PASS' if okay else 'FAIL'} ({seconds:.2f}s)")
            if not okay:
                print(detail)

print("Artifacts:",out)
print(f"PASS={sum(x[1] is True for x in results)} FAIL={sum(x[1] is False for x in results)} SKIP={sum(x[1] is None for x in results)} elapsed={sum(x[2] for x in results):.2f}s")
result_file = os.getenv("ALDOR_PRIMITIVE_RESULT_FILE")
if result_file:
    import json
    pathlib.Path(result_file).write_text(json.dumps({"results": {
        label: {"passed": int(ok is True), "failed": int(ok is False), "skipped": int(ok is None),
                "reason": detail}
        for label, ok, _, detail in results
    }}) + "\n")
sys.exit(any(x[1] is False for x in results))
