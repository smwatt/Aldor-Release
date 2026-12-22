#!/usr/bin/env python3
# foam-arr-regression.py: Focused FOAM Arr allocation, aliasing and Box
# acceptance.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Focused FOAM Arr allocation, aliasing and Box acceptance."""
import importlib.util, os, pathlib, re, shlex, shutil, subprocess, sys, tempfile, time
from native_test_toolchain import (archive_group, cc_command, cxx_command, source_calling_flag)
from native_box_support import deferred_native_execution, REASON
from musttail_support import probe
import native_root_cases

root, src = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
tests = src / "modernization/tests"
out = pathlib.Path(tempfile.mkdtemp(prefix="foam-arr-", dir=os.environ.get("ALDOR_GATE_SCRATCH")))
aldor = root / "bin/aldor"
env = dict(os.environ, ALDORROOT=str(root))
results = []
commands = []

def run(label, argv, cwd):
    start = time.monotonic()
    try:
        p = subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                           capture_output=True, text=True, timeout=180)
        key=re.sub(r'[^A-Za-z0-9_.-]','_',label)
        (cwd/(key+'.out')).write_text(p.stdout)
        (cwd/(key+'.err')).write_text(p.stderr)
        commands.append(dict(label=label, argv=list(map(str, argv)), cwd=str(cwd), exit=p.returncode))
        ok = p.returncode == 0 and not re.search(r"(?im)(?:warning:|\(Warning\))", p.stdout+p.stderr)
        detail = (p.stderr or p.stdout)[-2500:]
        if deferred_native_execution(label, p):
            ok, detail = None, REASON
    except Exception as e:
        ok, detail = False, repr(e)
    elapsed = time.monotonic() - start
    results.append((label, ok, elapsed, detail if not ok else ""))
    print(f"{label}: {'SKIP' if ok is None else 'PASS' if ok else 'FAIL'} ({elapsed:.2f}s)")
    if not ok:
        print(detail)
    return ok

spec = importlib.util.spec_from_file_location('arr_hosted_link', src/'hosted-link.py')
hl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hl)
linker = hl.HostedLinker(root, src, cache=os.environ.get('ALDOR_HOSTED_LINK_CACHE', root/'testout/hosted-link-cache'))

def hosted_controls(label, work, archives):
    try:
        plan = linker.resolve(work/'smoke.ao', archives=archives)
    except Exception as error:
        results.append((label+'/real-dependency-closure', False, 0, str(error)))
        print(label+'/real-dependency-closure: FAIL: '+str(error))
        return
    for host, exe in [('SBCL', shutil.which('sbcl')), ('Guile', shutil.which('guile'))]:
        for mode in ('source', 'compiled'):
            key = label+'/'+host+'-'+mode
            directory = work/(host+'-'+mode)
            directory.mkdir()
            start = time.monotonic()
            try:
                if not exe:
                    raise RuntimeError('required host unavailable')
                prepared = linker.prepare(plan, host, directory, execution=mode)
                driver = linker.driver(prepared, directory)
                output = linker.execute(prepared, driver)
                diagnostics = (directory/'execute.stderr').read_bytes()
                ok = output == b'HOSTED INIT PASS\n' and not diagnostics
                detail = diagnostics.decode('utf8', 'backslashreplace')
            except Exception as error:
                ok, detail = False, str(error)
            results.append((key, ok, time.monotonic()-start, detail if not ok else ''))
            print(key+': '+('PASS' if ok else 'FAIL'))
            if not ok:
                print(detail[-2500:])

for q in (0, 3):
    work = out / f"q{q}"
    work.mkdir()
    shutil.copyfile(tests / "foam-arr-hosted-regression.as", work / "smoke.as")
    label = f"Q{q}"
    if not run(f"{label}/source-to-AO29", [aldor, f"-Q{q}", "-Fao", "-Ffm=smoke.fm", "smoke.as"], work):
        continue
    foam = (work / "smoke.fm").read_text()
    required = ("BoxArr", "UnboxArr", "IsBoxArr")
    ok = all(op in foam for op in required)
    results.append((f"{label}/FOAM-BCalls", ok, 0, "" if ok else "missing Arr/Box operations"))
    print(f"{label}/FOAM-BCalls: {'SKIP' if ok is None else 'PASS' if ok else 'FAIL'}")
    if not run(f"{label}/AO29-roundtrip", [aldor, "-Q0", "-Ffm=roundtrip.fm", "smoke.ao"], work):
        continue
    roundtrip = (work / "roundtrip.fm").read_text()
    ok = all(op in roundtrip for op in required)
    results.append((f"{label}/AO29-preserves-Arr", ok, 0, "" if ok else "Arr/Box operations lost"))
    print(f"{label}/AO29-preserves-Arr: {'SKIP' if ok is None else 'PASS' if ok else 'FAIL'}")
    interp = work/'interpreter'
    interp.mkdir()
    shutil.copy2(work/'smoke.ao', interp/'smoke.ao')
    run(f"{label}/interpreter", [aldor, f"-Q{q}", "-Ginterp", "-lfoamlib", "smoke.ao"], interp)
    native = work/'native'
    native.mkdir()
    shutil.copy2(work/'smoke.ao', native/'smoke.ao')
    if run(f"{label}/C99-generation", [aldor, f"-Q{q}", source_calling_flag(), "-Fc", "smoke.ao"], native):
        cfile = native / "smoke.c"
        code = cfile.read_text()
        closure = re.search(r"extern FiClos (G_\w+_smoke);", code)
        init = re.search(r"\b(INIT__0_smoke)\(void\)", code)
        if closure and init:
            (native / "driver.c").write_text(
                f'#include "smoke.c"\nint main(void){{FiBool ok=0;FiWord exn=0;'
                f'fiInitialiseFpu();{init[1]}();fiVoidBlock(ok,exn,((void(*)(FiEnv))'
                f'{closure[1]}->prog->fun)({closure[1]}->env));return ok?0:1;}}\n')
            cc = shlex.split(os.getenv("HOST_CC", "cc"))
            cxx = shlex.split(os.getenv("HOST_CXX", "c++"))
            if run(f"{label}/C99-compile", cc + ["-std=c99", "-I" + str(root / "include"),
                    "-c", "driver.c", "-o", "driver.o"], native):
                libs = [*archive_group(str(root / "lib/libfoam.a"), str(root / "lib/libfoamlib.a"),
                        str(root / "lib/libaxllib.a")), "-lm", "-o", "driver"]
                if run(f"{label}/C99-link", cxx + ["driver.o"] + libs, native):
                    run(f"{label}/C99-execute", [native / "driver"], native)
        else:
            results.append((f"{label}/C99-driver", False, 0, "generated initializer missing"))

    hosted_controls(label, work, [root/'lib/libfoamlib.al'])

# Direct FOAM regression for managed Rec elements. This bypasses the separate
# source-language lowering path and exercises typed Arr slots. Both paths
# execute with the production archive linker and initialization protocol.
for q in (0, 3):
    work = out / f"rec-reference-q{q}"
    work.mkdir()
    shutil.copyfile(tests / "foam-arr-rec-reference-liveness.fm", work / "smoke.fm")
    label = f"Q{q}/Rec-reference"
    if not run(f"{label}/AO29-generate", [aldor, f"-Q{q}", "-Fao=smoke.ao", "smoke.fm"], work):
        continue
    interp = work/'interpreter'
    interp.mkdir()
    shutil.copy2(work/'smoke.ao', interp/'smoke.ao')
    run(f"{label}/interpreter", [aldor, f"-Q{q}", "-Ginterp", "-lfoamlib", "smoke.ao"], interp)
    if run(f"{label}/AO29-text", [aldor, "-Q0", "-Ffm=roundtrip.fm", "smoke.ao"], work):
        if run(f"{label}/AO29-reencode", [aldor, "-Q0", "-Fao=roundtrip.ao", "roundtrip.fm"], work):
            run(f"{label}/AO29-redecode", [aldor, "-Q0", "-Ffm=roundtrip2.fm", "roundtrip.ao"], work)
            if (work / "roundtrip.fm").exists() and (work / "roundtrip2.fm").exists():
                same = (work / "roundtrip.fm").read_bytes() == (work / "roundtrip2.fm").read_bytes()
                results.append((f"{label}/AO29-canonical-text", same, 0, "" if same else "text differs"))
                print(f"{label}/AO29-canonical-text: {'PASS' if same else 'FAIL'}")

    native = work/'native'
    native.mkdir()
    shutil.copy2(work/'smoke.ao', native/'smoke.ao')
    if run(f"{label}/C99-generation", [aldor, f"-Q{q}", source_calling_flag(), "-Fc", "smoke.ao"], native):
        code = (native / "smoke.c").read_text()
        closure = re.search(r"extern FiClos (G_\w+_smoke);", code)
        init = re.search(r"\b(INIT__0_smoke)\(void\)", code)
        if closure and init:
            (native / "driver.c").write_text(
                f'#include "smoke.c"\nint main(void){{FiBool ok=0;FiWord exn=0;'
                f'fiInitialiseFpu();{init[1]}();fiVoidBlock(ok,exn,((void(*)(FiEnv))'
                f'{closure[1]}->prog->fun)({closure[1]}->env));return ok?0:1;}}\n')
            cc, cxx = cc_command(), cxx_command()
            if run(f"{label}/C99-compile", cc + ["-std=c99", "-pedantic-errors", "-I" + str(root / "include"),
                    "-c", "driver.c", "-o", "driver.o"], native):
                libs = [*archive_group(str(root / "lib/libfoam.a"), str(root / "lib/libfoamlib.a"),
                        str(root / "lib/libaxllib.a")), "-lm", "-o", "driver"]
                if run(f"{label}/C99-link", cxx + ["driver.o"] + libs, native):
                    run(f"{label}/C99-execute", [native / "driver"], native)
        else:
            results.append((f"{label}/C99-driver", False, 0, "generated entry point missing"))
            print(f"{label}/C99-driver: FAIL")

    hosted_controls(label, work, [])

# B46-P3: actual repeated GCD failure, with a small test-only modular C bridge.
# Keep benchmark timing infrastructure and long campaigns out of this gate.
work = out / "gcd-array-root"
work.mkdir()
shutil.copyfile(tests / "foam-arr-gcd-root.as", work / "smoke.as")
if run("GCD-root/source-to-C", [aldor, "-Q3", source_calling_flag(), "-laxllib", "-Fc", "-Fao", "-Ffm", "smoke.as"], work):
    code = (work / "smoke.c").read_text()
    closure = re.search(r"extern FiClos (G_\w+_smoke);", code)
    init = re.search(r"\b(INIT__0_smoke)\(void\)", code)
    rooted = (bool(re.search(r"volatile FiWord gcRootL\d+ = 0L", code))
              and bool(re.search(r"gcRootL\d+ = T\d+ =", code))
              and bool(re.search(r"\(void \) gcRootL\d+", code))
              and not re.search(r"(?:volatile FiWord|FiWord volatile) [^;]*\bT\d+", code))
    results.append(("GCD-root/true-base-retained", rooted, 0, "" if rooted else "separate root or unqualified access carrier missing"))
    print("GCD-root/true-base-retained: " + ("PASS" if rooted else "FAIL"))
    if closure and init:
        (work / "driver.c").write_text(
            f'#include "smoke.c"\nint main(void){{FiBool ok=0;FiWord exn=0;'
            f'fiInitialiseFpu();{init[1]}();fiVoidBlock(ok,exn,((void(*)(FiEnv))'
            f'{closure[1]}->prog->fun)({closure[1]}->env));return ok?0:1;}}\n')
        cc, cxx = cc_command(), cxx_command()
        if run("GCD-root/bridge-C99", cc + ["-std=c99", "-pedantic-errors", "-O2", "-I"+str(root/"include"), "-c", tests/"foam-arr-gcd-modular.c", "-o", "modular.o"], work):
            for level in (1, 2):
                tag = f"GCD-root/native-O{level}"
                if level == 2:
                    # Decode the same optimized AO without reoptimizing it.
                    roundtrip = work / "roundtrip"
                    roundtrip.mkdir()
                    shutil.copy2(work/"smoke.ao", roundtrip/"smoke.ao")
                    if not run("GCD-root/AO-to-C", [aldor, "-Q0", source_calling_flag(), "-Fc", "smoke.ao"], roundtrip):
                        continue
                    driver = (work/"driver.c").read_text().replace('"smoke.c"', '"roundtrip/smoke.c"')
                    (work/"driver.c").write_text(driver)
                if run(tag+"/C99", cc + ["-std=c99", "-pedantic-errors", f"-O{level}", "-I"+str(root/"include"), "-c", "driver.c", "-o", "driver.o"], work):
                    if run(tag+"/link", cxx + ["driver.o", "modular.o", root/"lib/libaxllib.a", root/"lib/libfoam.a", "-lm", "-o", "driver"], work):
                        if run(tag+"/execute", [work/"driver"], work):
                            observed = (work / re.sub(r'[^A-Za-z0-9_.-]', '_', tag+"/execute")).with_suffix('.out').read_text()
                            ok = observed == "GCD array root PASS\n"
                            results.append((tag+"/exact-result", ok, 0, "" if ok else observed[-2500:]))
                            print(tag+"/exact-result: "+("PASS" if ok else "FAIL"))
    else:
        results.append(("GCD-root/driver", False, 0, "generated initializer missing"))

# B46-P3.2: production reference assignment and transfer boundaries. Collection
# is explicit inside the fixture; a sentinel prevents runtime halt(0) passing.
capability = probe(out / "root-musttail-capability", cc_command())
commands.extend(capability["commands"])
status = capability["status"]
results.append(("Root-transfer/musttail-capability", True if status == "PASS" else
                None if status == "SKIP" else False, 0, capability["reason"]))
profiles = [("legacy", "-Qno-musttail")]
if status == "PASS":
    profiles.append(("n3v2", "-Qmusttail"))
for profile, flag in profiles:
    work = out / ("root-transfer-" + profile)
    work.mkdir()
    shutil.copyfile(tests / "foam-native-root-assignments.fm", work / "smoke.fm")
    label = "Root-transfer/" + profile
    if not run(label + "/generate", [aldor, "-Q0", flag, "-Fc", "smoke.fm"], work):
        continue
    code = (work / "smoke.c").read_text()
    closure = re.search(r"extern FiClos (G_\w+_smoke);", code)
    rooted = ("gcRootL" in code and "gcRootP100" in code and "gcRootV" in code
              and not re.search(r"(?:volatile FiWord|FiWord volatile)\s+[TP]\d+\b", code)
              and (profile != "n3v2" or "__attribute__((musttail))" in code))
    results.append((label + "/separate-roots", bool(rooted and closure), 0, ""))
    if not closure:
        continue
    (work / "driver.c").write_text(
        '#include <stdio.h>\n#include "smoke.c"\nint main(void){FiBool ok=0;FiWord exn=0;'
        'fiInitialiseFpu();INIT__0_smoke();fiVoidBlock(ok,exn,((void(*)(FiEnv))'
        + closure[1] + '->prog->fun)(' + closure[1] + '->env));'
        'if(!ok)return 1;puts("Native root transfers PASS");return 0;}\n')
    if run(label + "/C99", cc_command() + ["-std=c99", "-pedantic-errors", "-O2",
           "-I" + str(root/"include"), "-c", "driver.c", "-o", "driver.o"], work):
        if run(label + "/link", cxx_command() + ["driver.o", root/"lib/libaxllib.a",
               root/"lib/libfoam.a", "-lm", "-o", "driver"], work):
            if run(label + "/execute", [work/"driver"], work):
                observed = (work/(re.sub(r'[^A-Za-z0-9_.-]', '_', label+"/execute")+'.out')).read_text()
                results.append((label + "/exact-result", observed == "Native root transfers PASS\n", 0, observed))

# Paired no-collection cases share the production Arr gate and musttail probe.
# The structural oracle also covers implicit boxing and exceptional TLS buffers.
for profile, flag in profiles:
    work = out / ("root-collection-" + profile)
    work.mkdir()
    (work / "smoke.fm").write_text(native_root_cases.fixture()[0])
    label = "Root-collection/" + profile
    if not run(label + "/generate", [aldor, "-Q0", flag, "-Fc", "smoke.fm"], work):
        continue
    checks = native_root_cases.policy_checks((work / "smoke.c").read_text(), profile == "n3v2")
    for name, ok in checks.items():
        results.append((label + "/" + name, ok, 0, "" if ok else "root policy differs"))
        print(label + "/" + name + ": " + ("PASS" if ok else "FAIL"))
    (work / "driver.c").write_text(native_root_cases.driver())
    if run(label + "/C99", cc_command() + ["-std=c99", "-pedantic-errors", "-O2",
           "-I" + str(root/"include"), "-c", "driver.c", "-o", "driver.o"], work):
        if run(label + "/link", cxx_command() + ["driver.o", root/"lib/libaxllib.a",
               root/"lib/libfoam.a", "-lm", "-o", "driver"], work):
            if run(label + "/execute", [work/"driver"], work):
                observed = (work/(re.sub(r'[^A-Za-z0-9_.-]', '_', label+"/execute")+'.out')).read_text()
                results.append((label + "/exact-result", observed == "Native no-collection roots PASS\n", 0, observed))

print("Artifacts:", out)
print(f"PASS={sum(x[1] is True for x in results)} FAIL={sum(x[1] is False for x in results)} "
      f"SKIP={sum(x[1] is None for x in results)} elapsed={sum(x[2] for x in results):.2f}s")
import json
report = {"results": {
    label: {"passed": int(ok is True), "failed": int(ok is False), "skipped": int(ok is None), "incomplete": 0, "reason": detail}
    for label, ok, _, detail in results
}, "commands": commands + linker.commands, "artifact_dir": str(out)}
encoded = json.dumps(report, indent=2)+'\n'
(out/'results.json').write_text(encoded)
result_file = os.getenv("ALDOR_PRIMITIVE_RESULT_FILE")
if result_file:
    pathlib.Path(result_file).write_text(encoded)
sys.exit(any(x[1] is False for x in results))
