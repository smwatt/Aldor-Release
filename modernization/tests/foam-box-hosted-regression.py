#!/usr/bin/env python3
# foam-box-hosted-regression.py: Focused hosted SBCL/Guile Box tests over
# compiled FOAM from D072B1 sources.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Focused hosted SBCL/Guile Box tests over compiled FOAM from D072B1 sources."""
import argparse
from native_box_support import deferred_native_execution, REASON, contains_builtin
import json
import os
from pathlib import Path
from native_test_toolchain import sbcl_path
import shutil
import subprocess
import tempfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("build_root", type=Path)
    ap.add_argument("source_root", type=Path)
    args = ap.parse_args()
    root, src = args.build_root.resolve(), args.source_root.resolve()
    tests = src / "modernization/tests"
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="box-hosted-", dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root))
    aldor = root / "bin/aldor"
    results = {}

    def run(key, argv, cwd, expected=0):
        try:
            p = subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                               capture_output=True, text=True, timeout=120)
            ok = p.returncode == expected
            detail = p.stderr[-3000:] or p.stdout[-3000:]
            if deferred_native_execution(key, p):
                ok, detail = None, REASON
        except (OSError, subprocess.TimeoutExpired) as e:
            ok, detail = False, repr(e)
        results[key] = {"passed": int(ok is True), "failed": int(ok is False),
                        "skipped": int(ok is None), "reason": detail if ok is None else "", "detail": detail if not ok else ""}
        print(key + (": SKIP" if ok is None else ": PASS" if ok else ": FAIL"))
        return ok

    for q in (0, 3):
        work = out / f"q{q}"
        work.mkdir()
        shutil.copyfile(tests / "foam-box-hosted-regression.as", work / "smoke.as")
        if not run(f"Q{q}/source-to-FOAM", [aldor, f"-Q{q}", "-Ffm=smoke.fm", "-Fao", "smoke.as"], work):
            continue
        fm = (work / "smoke.fm").read_text()
        ops = ("BoxBits32", "BoxInt32", "BoxFlo32", "BoxBits128", "BoxRec",
               "UnboxBits32", "UnboxInt32", "UnboxFlo32", "UnboxBits128",
               "UnboxRec", "IsBoxBits32", "IsBoxInt32", "IsBoxFlo32",
               "IsBoxBits128", "IsBoxRec", "StoForceGC")
        results[f"Q{q}/all-box-BCalls"] = {
            "passed": int(all(contains_builtin(fm, op) for op in ops)),
            "failed": int(not all(contains_builtin(fm, op) for op in ops)),
            "skipped": 0, "detail": ""}
        if not run(f"Q{q}/AO29-binary-to-text", [aldor, "-Q0", "-Ffm=roundtrip.fm", "smoke.ao"], work):
            continue
        roundtrip = (work / "roundtrip.fm").read_text()
        results[f"Q{q}/AO29-preserves-Box-BCalls"] = {
            "passed": int(all(contains_builtin(roundtrip, op) for op in ops)),
            "failed": int(not all(contains_builtin(roundtrip, op) for op in ops)),
            "skipped": 0, "detail": ""}
        if run(f"Q{q}/AO29-text-to-binary", [aldor, "-Fao=from-text.ao", "smoke.fm"], work):
            if run(f"Q{q}/AO29-binary-to-text-again", [aldor, "-Ffm=from-text.fm", "from-text.ao"], work):
                text_again = (work / "from-text.fm").read_text()
                results[f"Q{q}/AO29-text-binary-text-preserves-Box-BCalls"] = {
                    "passed": int(all(contains_builtin(text_again, op) for op in ops)),
                    "failed": int(not all(contains_builtin(text_again, op) for op in ops)),
                    "skipped": 0, "detail": ""}
        run(f"Q{q}/interpreter-control", [aldor, f"-Q{q}", "-Ginterp", "-lfoamlib", "smoke.ao"], work)

        lisp_ok = run(f"Q{q}/SBCL-generation", [aldor, "-Scommon", "-Flsp=smoke.lsp", "smoke.ao"], work)
        if lisp_ok:
            sbcl = shutil.which("sbcl")
            if not sbcl:
                results[f"Q{q}/SBCL-source"] = {"passed": 0, "failed": 1, "skipped": 0, "detail": "SBCL unavailable"}
                results[f"Q{q}/SBCL-compiled"] = {"passed": 0, "failed": 1, "skipped": 0, "detail": "SBCL unavailable"}
            else:
                for mode in ("source", "compiled"):
                    run(f"Q{q}/SBCL-{mode}", [sbcl, "--noinform", "--no-userinit", "--no-sysinit",
                        "--script", sbcl_path(tests / "foam-box-hosted-driver.lsp"),
                        sbcl_path(src / "aldor/lib/libfoam/foam_l.lsp"), sbcl_path(work / "smoke.lsp"), mode], work)

        if q == 0:
            run("SBCL-Flo32-bit-patterns", [shutil.which("sbcl"), "--noinform", "--no-userinit", "--no-sysinit",
                "--non-interactive", "--load", sbcl_path(src / "aldor/lib/libfoam/foam_l.lsp"),
                "--load", sbcl_path(tests / "foam-box-hosted-flo32.lsp")], work)
            run("Guile-Flo32-bit-patterns", [shutil.which("guile"), "--no-auto-compile", "-s",
                tests / "foam-box-hosted-flo32.scm", src / "aldor/lib/libfoam/foam_s.scm"], work)

        scheme_ok = run(f"Q{q}/Guile-generation", [aldor, "-Sscheme", "-Flsp=smoke.scm", "smoke.ao"], work)
        if scheme_ok:
            guile = shutil.which("guile")
            if not guile:
                results[f"Q{q}/Guile-source"] = {"passed": 0, "failed": 1, "skipped": 0, "detail": "Guile unavailable"}
                results[f"Q{q}/Guile-compiled"] = {"passed": 0, "failed": 1, "skipped": 0, "detail": "Guile unavailable"}
            else:
                for mode in ("source", "compiled"):
                    run(f"Q{q}/Guile-{mode}", [guile, "--no-auto-compile", "-s",
                        tests / "foam-box-hosted-driver.scm",
                        src / "aldor/lib/libfoam/foam_s.scm", work / "smoke.scm", mode], work)

    # Wrong-type BCall must raise an error on each host; use a dedicated AO so
    # a silent reinterpretation would return normally and fail this check.
    wrong = out / "wrong-type"
    wrong.mkdir()
    shutil.copyfile(tests / "foam-box-wrong-unbox.as", wrong / "smoke.as")
    if run("wrong-type/source-to-FOAM", [aldor, "-Fao", "-Ffm=smoke.fm", "smoke.as"], wrong):
        for kind, argv in (("SBCL", [shutil.which("sbcl"), "--noinform", "--no-userinit", "--no-sysinit",
                                    "--script", sbcl_path(tests / "foam-box-hosted-driver.lsp"),
                                    sbcl_path(src / "aldor/lib/libfoam/foam_l.lsp"), sbcl_path(wrong / "smoke.lsp"), "source"]),
                           ("Guile", [shutil.which("guile"), "--no-auto-compile", "-s",
                                     tests / "foam-box-hosted-driver.scm",
                                     src / "aldor/lib/libfoam/foam_s.scm", wrong / "smoke.scm", "source"])):
            if argv[0]:
                # Generate this AO as hosted code once per backend.
                command = [aldor, "-Scommon" if kind == "SBCL" else "-Sscheme",
                           "-Flsp=smoke.lsp" if kind == "SBCL" else "-Flsp=smoke.scm", "smoke.ao"]
                if run(f"wrong-type/{kind}-generation", command, wrong):
                    run(f"wrong-type/{kind}-rejected", argv, wrong, expected=1)
            else:
                results[f"wrong-type/{kind}-rejected"] = {"passed": 0, "failed": 1, "skipped": 0, "detail": f"{kind} unavailable"}

    data = {"results": results, "artifact_dir": str(out)}
    encoded = json.dumps(data, indent=2) + "\n"
    target = os.environ.get("ALDOR_PRIMITIVE_RESULT_FILE")
    if target:
        Path(target).write_text(encoded)
    counts = {name: sum(row[key] for row in results.values()) for name, key in (("PASS", "passed"), ("FAIL", "failed"), ("SKIP", "skipped"))}
    print(f"Hosted Box: PASS={counts['PASS']} FAIL={counts['FAIL']} SKIP={counts['SKIP']}")
    print("Artifacts: " + str(out))
    return int(counts["FAIL"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
