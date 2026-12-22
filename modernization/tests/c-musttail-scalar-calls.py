#!/usr/bin/env python3
# c-musttail-scalar-calls.py: Exercise scalar values through the opt-in
# uniform generic C ABI.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exercise scalar values through the opt-in uniform generic C ABI."""
import os
import csv
from pathlib import Path
from native_test_toolchain import DIRECT_BRANCH, INDIRECT_BRANCH, assembly_function
import re
import shlex
import shutil
import subprocess
import sys
import tempfile


def scalar_width_fixture(foam_type):
    """Build a tiny FOAM identity procedure with one exact-width carrier."""
    if foam_type.startswith("Bits"):
        width = int(foam_type[4:])
        signed = False
    else:
        width = int(foam_type[3:])
        signed = True

    def literal(tag, value):
        nbytes = (width + 7) // 8
        octets = " ".join(str((value >> (8 * i)) & 0xff) for i in range(nbytes))
        return f"({tag} {octets})"

    return f'''(Unit (DFmt
 (DDecl Globals (GDecl {foam_type} "result" -1 4 0 Foam))
 (DDecl Consts (Decl Prog "identity" -1 4))
 (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv) (DDecl Multis))
 (DDef
 (Def (Const 0) (Prog 0 0 {foam_type} 0 0 0 0 0
  (DDecl Params (Decl {foam_type} "x" -1 4)) (DDecl Locals) (DFluid) (DEnv 4)
  (Seq (Return (Par 0)))))
 (Def (Glo 0) {literal(foam_type, 0)})))
'''


def main():
    root, src = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    tests = src / "modernization/tests"
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="musttail-scalars-", dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") +
               os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"
    cases = {
        "uniform": "foam-scalar-uniform-calls.fm",
        "float-control": "foam-scalar-float-calls.fm",
        "wide-typed": "foam-scalar-wide-calls.fm",
        "native-source": "c-musttail-scalar-calls.as",
    }
    passed = failed = 0

    with (tests / "c-musttail-scalar-coverage.csv").open(newline="") as matrix:
        rows = list(csv.DictReader(matrix))
    required_types = {"Bits1", "Bits2", "Bits4", "Bits8", "Bits16", "Bits32",
                      "Bits64", "Bits128", "Int8", "Int16", "Int32", "Int64",
                      "Int128", "SFlo", "DFlo", "Word", "BInt", "Ptr", "Clos", "Rec"}
    assert {row["foam_types"] for row in rows} >= required_types
    assert all(len(row) == 12 for row in rows), "carrier inventory CSV schema changed"
    passed += 1

    def run(label, argv, cwd, timeout=180):
        nonlocal passed, failed
        p = subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                           stdin=subprocess.DEVNULL, capture_output=True,
                           text=True, timeout=timeout)
        (cwd / (label + ".stdout")).write_text(p.stdout)
        (cwd / (label + ".stderr")).write_text(p.stderr)
        if p.returncode:
            failed += 1
            raise AssertionError(f"{label} exit {p.returncode}: {p.stdout}\n{p.stderr}")
        passed += 1
        return p

    for name, filename in cases.items():
        work = out / name
        work.mkdir()
        suffix = Path(filename).suffix
        shutil.copyfile(tests / filename, work / ("smoke" + suffix))
        source = "smoke" + suffix
        if suffix == ".fm":
            if name == "float-control":
                run("interpreter-on", [aldor, "-Qmusttail", "-Ginterp", source], work)
                run("interpreter-off", [aldor, "-Qno-musttail", "-Ginterp", source], work)
            if name == "wide-typed":
                run("interpreter-on", [aldor, "-Qmusttail", "-Ginterp", source], work)
                run("interpreter-off", [aldor, "-Qno-musttail", "-Ginterp", source], work)
            run("generate", [aldor, "-Qmusttail", "-Fc", source], work)
            code = (work / "smoke.c").read_text()
            closure = re.search(r'extern FiClos (G_\w+_smoke);', code)
            init = re.search(r'\b(INIT__0_\w+)\(void\)', code)
            assert closure and init, "generated FOAM driver entry points missing"
            (work / "driver.c").write_text(
                '#include "smoke.c"\nint main(void){FiBool ok=0;FiWord exn=0;'
                'fiInitialiseFpu();' + init[1] + '();fiVoidBlock(ok,exn,'
                '((void (*)(FiEnv))' + closure[1] + '->prog->fun)(' + closure[1]
                + '->env));if(!ok){fiUnhandledException(exn);return 1;}return 0;}\n')
            run("native-driver", shlex.split(os.environ.get("HOST_CC", "/usr/bin/clang")) +
                ["-std=c99", "-pedantic-errors", "-I" + str(root / "include"),
                 "driver.c", str(root / "lib/libaxllib.a"), str(root / "lib/libfoam.a"),
                 str(root / "lib/libfoamlib.a"), "-lm", "-o", "driver"], work)
            run("native-execution", [work / "driver"], work)
            if name == "float-control":
                # Preserve the typed ABI control while the same fixture tests
                # register/spill boundaries in the uniform entry above.
                legacy = work / "legacy"
                legacy.mkdir()
                shutil.copyfile(work / source, legacy / source)
                shutil.copyfile(work / "driver.c", legacy / "driver.c")
                run("generate", [aldor, "-Qno-musttail", "-Fc", source], legacy)
                run("native-driver", shlex.split(os.environ.get("HOST_CC", "/usr/bin/clang")) +
                    ["-std=c99", "-pedantic-errors", "-I" + str(root / "include"),
                     "driver.c", str(root / "lib/libaxllib.a"), str(root / "lib/libfoam.a"),
                     str(root / "lib/libfoamlib.a"), "-lm", "-o", "driver"], legacy)
                run("native-execution", [legacy / "driver"], legacy)
                run("foam-off", [aldor, "-Qno-musttail", "-Ffm=off.fm", source], work)
                run("foam-on", [aldor, "-Qmusttail", "-Ffm=on.fm", source], work)
                assert (work / "off.fm").read_bytes() == (work / "on.fm").read_bytes(), \
                    "mixed register/spill calling convention changed FOAM"
        else:
            run("native-on", [aldor, "-Qmusttail", "-Qno-self-tail", "-Fx", "-Fc",
                               "-laxllib", source], work, timeout=300)
            run("interpreter-on", [aldor, "-Qmusttail", "-ginterp", "-laxllib", source], work)
            run("interpreter-off", [aldor, "-Qno-musttail", "-ginterp", "-laxllib", source], work)
            run("foam-off", [aldor, "-Qno-musttail", "-Ffm=off.fm", source], work)
            run("foam-on", [aldor, "-Qmusttail", "-Ffm=on.fm", source], work)
            assert (work / "off.fm").read_bytes() == (work / "on.fm").read_bytes(), \
                "option changed FOAM output"

        code = (work / "smoke.c").read_text()
        if name not in ("float-control", "wide-typed"):
            assert "__attribute__((musttail))" in code, \
                f"missing guaranteed tail-call syntax in {name}"
        (work / "strict.o").unlink(missing_ok=True)
        run("strict-c99", shlex.split(os.environ.get("HOST_CC", "/usr/bin/clang")) +
            ["-std=c99", "-pedantic-errors", "-I" + str(root / "include"),
             "-c", "smoke.c", "-o", "strict.o"], work)
        run("optimized-assembly", shlex.split(os.environ.get("HOST_CC", "/usr/bin/clang")) +
            ["-std=c99", "-O2", "-S", "-I" + str(root / "include"),
             "smoke.c", "-o", "smoke.s"], work)
        assembly = (work / "smoke.s").read_text()
        assert re.search(r"(?m)^\s*(?:b(?:\.[a-z]+)?\s|br\s|jmp\s)", assembly), \
            "optimized C contains no tail branch/jump"
        if name == "native-source":
            m = re.search(r"(?ms)^CFU1_sfIdentity\([^\n]*\)\n\{(.*?)^\}", code)
            assert m and "fiThreadState." not in m.group(1), \
                "single-argument/single-result generic entry touched transfer storage"
            m = re.search(r"(?ms)^CFU6_applySF\([^\n]*\)\n\{(.*?)^\}", code)
            assert m and "fiThreadState." not in m.group(1), \
                "unary generic closure fast path touched transfer storage"
        if name == "wide-typed":
            assert "FiBits128" in code and "fiCallSpecial" in code, \
                "128-bit scalar calls did not retain their exact typed dispatcher"
            assert "__attribute__((musttail))" not in code, \
                "typed 128-bit scalar calls were incorrectly advertised as generic musttail"
            run("foam-off", [aldor, "-Qno-musttail", "-Ffm=off.fm", source], work)
            run("foam-on", [aldor, "-Qmusttail", "-Ffm=on.fm", source], work)
            assert (work / "off.fm").read_bytes() == (work / "on.fm").read_bytes(), \
                "option changed wide-scalar FOAM output"
            typed_macro = re.search(
                r"(?m)^#define (fiCallSpecial\d+)\(fn,a1\) "
                r"\(fiProtoCFun\(FiBits128,\(FiEnv,FiBits128\),fn\)", code)
            assert typed_macro, "missing exact FiBits128 typed closure prototype"
            macro = typed_macro.group(1)
            wide_driver = f'''#include "smoke.c"
static int same(FiBits128 a, FiBits128 b) {{ return a.lo == b.lo && a.hi == b.hi; }}
int main(void) {{
  FiBits128 v[] = {{
    {{0,0}}, {{UINT64_MAX,UINT64_MAX}},
    {{0,UINT64_C(0x8000000000000000)}},
    {{UINT64_MAX,UINT64_C(0x7fffffffffffffff)}},
    {{UINT64_C(0x0123456789abcdef),UINT64_C(0xfedcba9876543210)}}
  }};
  FiClos bits, integer; FiBits128 got; unsigned i;
  fiInitialiseFpu(); INIT__0_smoke();
  bits=fiClosMake(fiNil,C1_bitsIdentity);
  integer=fiClosMake(fiNil,C2_intIdentity);
  for (i=0;i<sizeof(v)/sizeof(v[0]);i++) {{
    got=CF1_bitsIdentity(fiNil,v[i]); if(!same(got,v[i])) return 1;
    got={macro}(bits,v[i]); if(!same(got,v[i])) return 2;
    got=CF2_intIdentity(fiNil,v[i]); if(!same(got,v[i])) return 3;
    got={macro}(integer,v[i]); if(!same(got,v[i])) return 4;
  }}
  return 0;
}}
'''
            (work / "wide-driver.c").write_text(wide_driver)
            run("wide-driver-c99", shlex.split(os.environ.get("HOST_CC", "/usr/bin/clang")) +
                ["-std=c99", "-pedantic-errors", "-I" + str(root / "include"),
                 "wide-driver.c", str(root / "lib/libaxllib.a"),
                 str(root / "lib/libfoam.a"), str(root / "lib/libfoamlib.a"),
                 "-lm", "-o", "wide-driver"], work)
            run("wide-exact-carriers", [work / "wide-driver"], work)

    # Exercise every width admitted by the one-word width conversion. The
    # FOAM IntN forms use high-bit and maximum-positive patterns; BitsN forms
    # exercise every meaningful bit at the width boundary.
    for foam_type in ("Bits1", "Bits2", "Bits4", "Bits8", "Bits16", "Bits32",
                      "Bits64", "Int8", "Int16", "Int32", "Int64"):
        width_work = out / ("width-" + foam_type.lower())
        width_work.mkdir()
        (width_work / "smoke.fm").write_text(scalar_width_fixture(foam_type))
        run("generate", [aldor, "-Qmusttail", "-Fc", "smoke.fm"], width_work)
        width_code = (width_work / "smoke.c").read_text()
        width_init = re.search(r"(?m)^INIT__0_[A-Za-z0-9_]+\(void\)", width_code)
        entry = re.search(r"(?m)^CFU\d+_identity\(FiEnv", width_code)
        assert width_init and entry, f"generated width entry points missing for {foam_type}"
        width = int(foam_type[4:] if foam_type.startswith("Bits") else foam_type[3:])
        signed = foam_type.startswith("Int")
        values = [(1 << width) - 1] if not signed else [1 << (width - 1),
                                                          (1 << (width - 1)) - 1]
        driver = '#include "smoke.c"\nint main(void){FiWord x,y;'
        for value in values:
            # Aldor's IntN carrier preserves the N-bit pattern; it is not a
            # sign-extended C integer in the uniform word ABI.
            carrier = value & ((1 << width) - 1)
            driver += f"x=(FiWord)UINT64_C({carrier});y={entry.group(0).split('(',1)[0]}(0,x,0,0);if(y!=x)return 1;"
        driver += "return 0;}\n"
        (width_work / "driver.c").write_text(driver)
        run("strict-link", shlex.split(os.environ.get("HOST_CC", "/usr/bin/clang")) +
            ["-std=c99", "-pedantic-errors", "-I" + str(root / "include"),
             "driver.c", str(root / "lib/libaxllib.a"), str(root / "lib/libfoam.a"),
             str(root / "lib/libfoamlib.a"), "-lm", "-o", "driver"], width_work)
        run("native", [width_work / "driver"], width_work)

    # Exercise the floating bit-carrier in both real cross-engine directions.
    # The FOAM unit is loaded by the production interpreter in the same
    # process as generated C; both call through FiProg.fcall.
    work = out / "scalar-bridge"
    work.mkdir()
    shutil.copyfile(tests / "musttail-scalar-interpreted.as", work / "interpreted.as")
    shutil.copyfile(tests / "musttail-scalar-compiled.as", work / "compiled.as")
    run("interpreted-foam", [aldor, "-Qmusttail", "-Fao", "interpreted.as"], work)
    for stem in ("interpreted", "compiled"):
        run(stem + "-foam-off", [aldor, "-Qno-musttail", "-Ffm=" + stem + "-off.fm", stem + ".as"], work)
        run(stem + "-foam-on", [aldor, "-Qmusttail", "-Ffm=" + stem + "-on.fm", stem + ".as"], work)
        assert (work / (stem + "-off.fm")).read_bytes() == \
               (work / (stem + "-on.fm")).read_bytes(), \
               f"-Qmusttail changed {stem} FOAM"
    run("compiled-generate", [aldor, "-Qmusttail", "-Fc", "compiled.as"], work)
    ctext = (work / "compiled.c").read_text()
    symbols = re.findall(r"extern FiClos (G_[A-Za-z0-9_]+);", ctext)
    # Aldor shortens duplicate exported identifiers and disambiguates them
    # with hashes. Source order is module, SFlo apply/identity, DFlo apply/id.
    module, apply, identity, apply_d, identity_d = symbols if len(symbols) == 5 else (None,) * 5
    init = re.search(r"(?m)^INIT__0_[A-Za-z0-9_]+\(void\)", ctext)
    assert module and apply and identity and apply_d and identity_d and init, symbols
    host = (tests / "musttail-scalar-bridge-host.cpp").read_text()
    for token, value in (("SCALAR_MODULE_INIT", init.group(0).split("(", 1)[0]),
                          ("SCALAR_MODULE", module),
                          ("SCALAR_APPLY_D", apply_d),
                          ("SCALAR_IDENTITY_D", identity_d),
                          ("SCALAR_APPLY", apply),
                          ("SCALAR_IDENTITY", identity)):
        host = host.replace(token, value)
    (work / "host.cpp").write_text(host)
    run("compiled-strict-c99", shlex.split(os.environ.get("HOST_CC", "/usr/bin/clang")) +
        ["-std=c99", "-pedantic-errors", "-O2", "-I" + str(root / "include"),
         "-c", "compiled.c", "-o", "compiled.o"], work)
    run("compiled-assembly", shlex.split(os.environ.get("HOST_CC", "/usr/bin/clang")) +
        ["-std=c99", "-O2", "-S", "-I" + str(root / "include"),
         "compiled.c", "-o", "compiled.s"], work)
    assembly = (work / "compiled.s").read_text()
    tail_body = assembly_function(assembly, r"CFU\d+_compiledApply")
    assert "__attribute__((musttail))" in ctext and tail_body and \
           re.search(INDIRECT_BRANCH, tail_body.group(0)), \
           "compiled SFlo closure transfer lacks a musttail branch"
    run("host-cxx", shlex.split(os.environ.get("HOST_CXX", "/usr/bin/clang++")) +
        ["-std=c++20", "-I" + str(root / "include"), "-I" + str(src / "aldor/src"),
         "-c", "host.cpp", "-o", "host.o"], work)
    run("host-link", shlex.split(os.environ.get("HOST_CXX", "/usr/bin/clang++")) +
        ["host.o", "compiled.o", str(root / "lib/libascomp.a"),
         str(root / "lib/libfoam.a"), str(root / "lib/libaxllib.a"),
         "-lm", "-lz", "-o", "scalar-bridge"], work)
    mixed = run("mixed-execution", [work / "scalar-bridge", work / "interpreted.ao"], work)
    assert mixed.stdout == "SFlo edge-patterns-preserved=5\nDFlo edge-patterns-preserved=5\n", \
        f"floating bridge did not preserve edge bit patterns: {mixed.stdout!r}"
    # Count every bit-pattern assertion (five samples x two directions x two
    # formats), plus the exact bridge output contract.
    passed += 21

    print(f"Scalar generic-call matrix: PASS={passed} FAIL={failed}")
    print("Coverage: Bits1-64 and Int8-64 uniform generated-entry round trips; "
          "Bits128/Int128 exact two-word typed direct/indirect C calls; SFlo/DFlo "
          "edge patterns in both mixed-mode directions, mixed results, "
          "interpreter controls, "
          "FOAM identity, and strict C99")
    print("Artifacts: " + str(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
