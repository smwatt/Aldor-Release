#!/usr/bin/env python3
# foam-box-native-regression.py: Focused native execution checks for D072B1
# Box operations.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Focused native execution checks for D072B1 Box operations."""
from native_test_toolchain import NM_DEFINED, box_representation
import argparse
from native_box_support import deferred_native_execution, REASON, contains_builtin
import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("build_root", type=Path)
    ap.add_argument("source_root", type=Path)
    ap.add_argument("--representation", choices=("LoBox", "NanBox"))
    args = ap.parse_args()
    root, src = args.build_root.resolve(), args.source_root.resolve()
    tests, results = src / "modernization/tests", {}
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="box-native-", dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root))
    aldor = root / "bin/aldor"
    host_cc = shlex.split(os.environ.get("HOST_CC", "cc"))
    host_cxx = shlex.split(os.environ.get("HOST_CXX", "c++"))

    def run(key, argv, cwd, expected=0, diagnostic=None):
        try:
            p = subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                               capture_output=True, text=True, timeout=180)
            ok = p.returncode == expected and (not diagnostic or diagnostic in p.stderr)
            detail = p.stderr[-2000:] or p.stdout[-2000:]
            safe = re.sub(r"[^A-Za-z0-9_.-]", "_", key)
            (cwd / (safe + ".out")).write_text(p.stdout)
            (cwd / (safe + ".err")).write_text(p.stderr)
            if deferred_native_execution(key, p):
                ok, detail = None, REASON
        except (OSError, subprocess.TimeoutExpired) as e:
            ok, detail = False, repr(e)
        results[key] = {"passed": int(ok is True), "failed": int(ok is False), "skipped": int(ok is None),
                        "reason": detail if ok is None else "", "detail": detail if not ok else ""}
        return ok

    # Refuse a silently mismatched test root before executing fixtures.
    symbols = subprocess.run([*NM_DEFINED, root / "lib/libfoam.a"],
                             capture_output=True, text=True, check=True).stdout
    detected = box_representation(symbols)
    if args.representation and args.representation != detected:
        raise ValueError("requested Box representation differs from libfoam.a")
    selected = detected
    chosen = "_LoBox" if selected == "LoBox" else "_NanBoxU48"
    other = "_NanBoxU48" if selected == "LoBox" else "_LoBox"
    results["runtime-representation"] = {
        "passed": int(chosen in symbols and other not in symbols),
        "failed": int(not (chosen in symbols and other not in symbols)),
        "skipped": 0, "detail": "" if chosen in symbols and other not in symbols
        else f"expected {chosen} runtime helpers without {other}"}
    wrong_suffix = "NanBoxU48" if selected == "LoBox" else "LoBox"
    mismatch = out / "configuration-mismatch"
    mismatch.mkdir()
    (mismatch / "mismatch.c").write_text(
        '#include "foam_c.h"\n'
        f'int main(void) {{ return fiBoxBits32_{wrong_suffix}(0) == 0; }}\n')
    if run("configuration-mismatch/compile", host_cc + ["-std=c99", "-pedantic-errors",
            "-I" + str(root / "include"), "-c", "mismatch.c", "-o", "mismatch.o"], mismatch):
        run("configuration-mismatch/rejected-at-link",
            host_cxx + ["mismatch.o", root / "lib/libfoam.a", root / "lib/libfoamlib.a",
                        root / "lib/libaxllib.a", "-lm", "-o", "mismatch"],
            mismatch, expected=1)

    if selected == "NanBox":
        # Old native clients refer to unversioned signed-48 symbols. Check
        # the link diagnostic, so an unrelated linker failure cannot pass.
        (mismatch / "old.c").write_text(
            '#include "foam_c.h"\n'
            'extern FiBox fiBoxBits32_NanBox(FiBits32);\n'
            'int main(void) { return fiBoxBits32_NanBox(0) == 0; }\n')
        if run("signed48/compile", host_cc + ["-std=c99", "-pedantic-errors",
                "-I" + str(root / "include"), "-c", "old.c"], mismatch):
            run("signed48/link", host_cxx + ["old.o", root / "lib/libfoam.a",
                "-lm", "-o", "old"], mismatch, expected=1, diagnostic="fiBoxBits32_NanBox")

    def driver(work, cfile, prefix, expected=0):
        code = cfile.read_text()
        closure = re.search(r"extern FiClos (G_\w+_smoke);", code)
        init = re.search(r"\b(INIT__0_smoke)\(void\)", code)
        if not closure or not init:
            return False
        (work / "driver.c").write_text(
            f'#include "{cfile.name}"\n'
            f'int main(void) {{ FiBool ok=0; FiWord exn=0; fiInitialiseFpu(); '
            f'{init[1]}(); fiVoidBlock(ok,exn,((void (*)(FiEnv))'
            f'{closure[1]}->prog->fun)({closure[1]}->env)); '
            'if(!ok) return exn ? 1 : 2; return 0; }\n')
        if not run(prefix + "/C99-compile", host_cc + ["-std=c99", "-pedantic-errors",
                   "-I" + str(root / "include"), "-c", "driver.c", "-o", "driver.o"], work):
            return False
        libs = [root / "lib/libfoam.a", root / "lib/libfoamlib.a",
                root / "lib/libaxllib.a", "-lm", "-o", "driver"]
        if not run(prefix + "/C99-link", host_cxx + ["driver.o"] + libs, work):
            return False
        return run(prefix + "/C99-execute", [work / "driver"], work, expected)

    for q in (0, 3):
        work = out / f"accept-q{q}"
        work.mkdir()
        shutil.copyfile(tests / "foam-box-native-regression.as", work / "smoke.as")
        if not run(f"Q{q}/source", [aldor, f"-Q{q}", "-Ffm=source.fm", "-Fao", "smoke.as"], work):
            continue
        fm = (work / "source.fm").read_text()
        required = ("BoxBits32", "BoxInt32", "BoxFlo32", "BoxBits128", "BoxRec",
                    "UnboxBits32", "UnboxInt32", "UnboxFlo32", "UnboxBits128",
                    "UnboxRec", "IsBoxBits32", "IsBoxInt32", "IsBoxFlo32",
                    "IsBoxBits128", "IsBoxRec", "StoForceGC")
        results[f"Q{q}/foam-operations"] = {
            "passed": int(all(contains_builtin(fm, op) for op in required)),
            "failed": int(not all(contains_builtin(fm, op) for op in required)),
            "skipped": 0, "detail": ""}
        run(f"Q{q}/ao29-read", [aldor, "-Q0", "-Ffm=roundtrip.fm", "smoke.ao"], work)
        if (work / "roundtrip.fm").exists():
            roundtrip = (work / "roundtrip.fm").read_text()
            results[f"Q{q}/ao29-preserves-box-calls"] = {
                "passed": int(all(contains_builtin(roundtrip, op) for op in required)),
                "failed": int(not all(contains_builtin(roundtrip, op) for op in required)),
                "skipped": 0, "detail": ""}
        run(f"Q{q}/interpreter", [aldor, f"-Q{q}", "-Ginterp", "-lfoamlib", "smoke.ao"], work)
        if run(f"Q{q}/C99-generate", [aldor, f"-Q{q}", "-Fc", "smoke.ao"], work):
            if selected == "NanBox" and q == 0:
                (work / "old-header.c").write_text(
                    '#define FOAM_BOX_REP 2\n#include "foam_c.h"\n'
                    '#undef FOAM_BOX_REP_ID\n#define FOAM_BOX_REP_ID 0x4e614e42U\n'
                    '#include "smoke.c"\n')
                run("signed48/header", host_cc + ["-std=c99", "-E",
                    "-I" + str(root / "include"), "old-header.c"], work,
                    expected=1, diagnostic="Generated NanBox pointer ABI mismatch")
            driver(work, work / "smoke.c", f"Q{q}")

    # Wrong-type unboxing must fail through the defined runtime diagnostic.
    bad = out / "wrong-unbox"
    bad.mkdir()
    shutil.copyfile(tests / "foam-box-wrong-unbox.as", bad / "smoke.as")
    if run("wrong-type/compile", [aldor, "-Fao", "smoke.as"], bad):
        run("wrong-type/interpreter-diagnostic",
            [aldor, "-Ginterp", "-lfoamlib", "smoke.ao"], bad, expected=1)
        if run("wrong-type/C99-generate", [aldor, "-Fc", "smoke.ao"], bad):
            driver(bad, bad / "smoke.c", "wrong-type", expected=1)

    data = {"results": results, "errors": []}
    result_path = os.environ.get("ALDOR_PRIMITIVE_RESULT_FILE")
    encoded = json.dumps(data, indent=2) + "\n"
    if result_path:
        Path(result_path).write_text(encoded)
    print(f"Box native {selected}: PASS="
          f"{sum(x['passed'] for x in results.values())} FAIL="
          f"{sum(x['failed'] for x in results.values())} SKIP={sum(x['skipped'] for x in results.values())}")
    print("Artifacts: " + str(out))
    return int(any(x["failed"] for x in results.values()))


if __name__ == "__main__":
    raise SystemExit(main())
