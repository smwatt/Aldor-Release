#!/usr/bin/env python3
# rep1-queries.py: REP1 pure parameter queries: inference, folding, AO and
# real execution.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""REP1 pure parameter queries: inference, folding, AO and real execution."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build_root", type=Path)
    parser.add_argument("source_root", type=Path)
    args = parser.parse_args()
    root, source = args.build_root.resolve(), args.source_root.resolve()
    tests = source / "modernization/tests"
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="rep1-queries-", dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root))
    cc = shlex.split(env.get("HOST_CC", "cc"))
    cxx = shlex.split(env.get("HOST_CXX", "c++"))
    aldor = root / "bin/aldor"
    results, commands, deferred = {}, [], []
    profile = (root / ".aldor-build-profile").read_text()
    if "boxing=1" in profile:
        expected = "61 50 61\n"
    elif "boxing=2" in profile:
        expected = "48 53 48\n"
    else:
        raise ValueError("A known private build profile is required")

    def check(name, ok, count=1, reason="", skip=False):
        results[name] = dict(passed=count if ok else 0, failed=int(not ok and not skip),
                             skipped=int(skip), reason=reason if not ok else "")
        if not ok:
            print(("SKIP " if skip else "FAIL ") + name + ": " + reason, flush=True)

    def run(name, argv, work=out):
        argv = list(map(str, argv))
        safe = re.sub(r"[^A-Za-z0-9_.-]", "-", name)
        try:
            process = subprocess.run(argv, cwd=work, env=env, capture_output=True,
                                     text=True, timeout=120)
            code, stdout, stderr = process.returncode, process.stdout, process.stderr
        except (OSError, subprocess.TimeoutExpired) as error:
            code, stdout, stderr = 125, "", str(error)
        (work / (safe + ".out")).write_text(stdout)
        (work / (safe + ".err")).write_text(stderr)
        commands.append(dict(name=name, argv=argv, cwd=str(work), exit=code))
        return code, stdout, stderr

    rc, _, stderr = run("semantics-build", cxx + ["-std=c++20", "-O2",
        "-I" + str(source / "aldor/src"), tests / "rep1-query-semantics.cpp",
        root / "lib/libascomp.a", "-lm", "-lz", "-o", out / "semantics"])
    check("semantics/build", rc == 0, reason=stderr[-3000:])
    if rc == 0:
        rc, stdout, stderr = run("semantics", [out / "semantics"])
        match = re.fullmatch(r"REP1 queries PASS=(\d+) FAIL=0 SKIP=0\n", stdout)
        check("semantics/explicit-target-and-refusals", rc == 0 and match is not None,
              int(match[1]) if match else 1, stderr[-3000:] or stdout)

    for fixture in ("bad-result", "bad-legacy-result", "bad-arity"):
        work = out / fixture; work.mkdir()
        shutil.copyfile(tests / ("rep1-query-" + fixture + ".as"), work / "smoke.as")
        rc, stdout, stderr = run(fixture, [aldor, "-Q0", "-Fao", "smoke.as"], work)
        check("reject/" + fixture, rc != 0 and "signature" in stdout + stderr,
              reason=stdout + stderr)

    hosted = env.get("ALDOR_TEST_SHARED_HOST", "1") == "1"
    linker = hl = None
    if hosted:
        spec = importlib.util.spec_from_file_location("rep1_hosted_link", source / "hosted-link.py")
        hl = importlib.util.module_from_spec(spec); spec.loader.exec_module(hl)
        linker = hl.HostedLinker(root, source, cache=env.get("ALDOR_HOSTED_LINK_CACHE", str(out / "hosted-cache")))
    else:
        deferred.append(dict(check="hosted-execution", reason="executes in the first routine world"))

    for q in (0, 3):
        prefix = "Q" + str(q)
        provider, client = out / (prefix + "-provider"), out / (prefix + "-client")
        provider.mkdir(); client.mkdir()
        shutil.copyfile(tests / "rep1-query-provider.as", provider / "parameters.as")
        rc, stdout, stderr = run(prefix + "/provider", [aldor, f"-Q{q}", "-Fao", "-Ffm", "-Fc", "parameters.as"], provider)
        check(prefix + "/provider", rc == 0, reason=stdout + stderr)
        if rc: continue
        foam = (provider / "parameters.fm").read_text()
        queries = [re.search(r"\(BCall\s+" + name + r"(?=\s|\))", foam)
                   for name in ("SFixBits", "SFloBits")]
        check(prefix + "/query-retention-or-folding", all(queries) if q == 0 else not any(queries))
        rc, _, stderr = run(prefix + "/AO-read", [aldor, "-Q0", "-Ffm=decoded.fm", "parameters.ao"], provider)
        check(prefix + "/AO-read", rc == 0, reason=stderr)
        baseline = env.get("ALDOR_REP1_BASELINE")
        if q == 0 and baseline:
            saved_root = env["ALDORROOT"]; env["ALDORROOT"] = baseline
            rc, stdout, stderr = run("old-reader", [Path(baseline) / "bin/aldor", "-Q0", "-Ffm=old.fm", "parameters.ao"], provider)
            env["ALDORROOT"] = saved_root
            check("AO/old-reader-rejects-new-query", rc != 0 and bool(re.search("unsupported|unknown|invalid|bad", stdout + stderr, re.I)), reason=stdout + stderr)
        elif q == 0:
            deferred.append(dict(check="old-AO-reader", reason="set ALDOR_REP1_BASELINE to execute the sealed-reader control"))
        shutil.copyfile(provider / "parameters.ao", client / "parameters.ao")
        shutil.copyfile(tests / "rep1-query-client.as", client / "smoke.as")
        check(prefix + "/AO-only-provider", not (client / "parameters.as").exists() and not (client / "parameters.c").exists())
        rc, stdout, stderr = run(prefix + "/client", [aldor, f"-Q{q}", "-Qno-inline", "-Fao", "smoke.as"], client)
        check(prefix + "/separate-client", rc == 0, reason=stdout + stderr)
        if rc: continue
        rc, stdout, stderr = run(prefix + "/interpreter", [aldor, "-Ginterp", "-laxllib", "smoke.ao"], client)
        check(prefix + "/interpreter", rc == 0 and stdout == expected, reason=stdout + stderr)
        rc, stdout, stderr = run(prefix + "/C-generate", [aldor, "-Q0", "-Fc", "smoke.ao"], client)
        check(prefix + "/C-generate", rc == 0, reason=stdout + stderr)
        if rc: continue
        ctext = (client / "smoke.c").read_text()
        closure = re.search(r"extern FiClos (G_\w+_smoke);", ctext)
        if not closure:
            check(prefix + "/C-driver", False, reason="missing generated initializer closure")
            continue
        (client / "driver.c").write_text('#include "smoke.c"\nint main(void) { INIT__0_smoke(); '
            f'((void (*)(FiEnv)){closure[1]}->prog->fun)({closure[1]}->env); return 0; }}\n')
        good = True
        for label, path, obj in (("provider", provider / "parameters.c", provider / "parameters.o"),
                                 ("client", client / "driver.c", client / "driver.o")):
            rc, _, stderr = run(prefix + "/C99-" + label, cc + ["-std=c99", "-pedantic-errors", "-O2",
                "-I" + str(root / "include"), "-c", path, "-o", obj], client)
            check(prefix + "/C99-" + label, rc == 0, reason=stderr[-3000:]); good &= rc == 0
        if good:
            rc, _, stderr = run(prefix + "/link", cxx + [client / "driver.o", provider / "parameters.o",
                root / "lib/libaxllib.a", root / "lib/libfoam.a", "-lm", "-o", client / "execute"], client)
            check(prefix + "/link", rc == 0, reason=stderr[-3000:])
            if rc == 0:
                rc, stdout, stderr = run(prefix + "/native", [client / "execute"], client)
                check(prefix + "/native", rc == 0 and stdout == expected, reason=stdout + stderr)
        if hosted:
            try:
                linker.run([root / "bin/uniar", "r", client / "provider.al", client / "parameters.ao"], client, "archive")
                plan = linker.resolve(client / "smoke.ao", archives=[root / "lib/libaxllib.al", client / "provider.al"])
                for host, binary, required in (("SBCL", "sbcl", "LISP"), ("Guile", "guile", "SCHEME")):
                    for mode in ("source", "compiled"):
                        name = prefix + "/" + host + "/" + mode
                        if not shutil.which(binary):
                            check(name, False, reason=binary + " unavailable", skip=env.get("ALDOR_PRIMITIVE_REQUIRE_" + required) != "1")
                            continue
                        directory = client / (host + "-" + mode)
                        try:
                            prepared = linker.prepare(plan, host, directory, execution=mode)
                            observed = linker.execute(prepared, linker.driver(prepared, directory))
                            check(name, observed == (expected + "HOSTED INIT PASS\n").encode("ascii"), reason="see actual hosted execution logs")
                        except (hl.LinkError, OSError, subprocess.SubprocessError) as error:
                            check(name, False, reason=str(error))
            except (hl.LinkError, OSError, subprocess.SubprocessError) as error:
                check(prefix + "/hosted-closure", False, reason=str(error))
    report = dict(results=results, errors=[], commands=commands + (linker.commands if linker else []), deferred=deferred, artifact_dir=str(out))
    (out / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    if env.get("ALDOR_PRIMITIVE_RESULT_FILE"):
        Path(env["ALDOR_PRIMITIVE_RESULT_FILE"]).write_text(json.dumps(report, indent=2) + "\n")
    totals = {k: sum(r[k] for r in results.values()) for k in ("passed", "failed", "skipped")}
    print(f"REP1 queries: PASS={totals['passed']} FAIL={totals['failed']} SKIP={totals['skipped']}")
    print("Artifacts: " + str(out))
    return int(totals["failed"] != 0)


if __name__ == "__main__":
    raise SystemExit(main())
