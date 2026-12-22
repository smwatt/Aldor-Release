#!/usr/bin/env python3
# c-musttail-fluid-aware.py: Validate fluid lookup/cell semantics around
# generic mandatory tail calls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Validate fluid lookup/cell semantics around generic mandatory tail calls."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def run(argv, cwd, env):
    p = subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                       text=True, capture_output=True, timeout=90)
    if p.returncode:
        raise RuntimeError(f"command failed ({p.returncode}): {argv}\n"
                           f"stdout:\n{p.stdout}\nstderr:\n{p.stderr}")
    if p.stderr:
        raise RuntimeError(f"unexpected diagnostics from {argv}:\n{p.stderr}")
    return p.stdout


def main():
    root = Path(sys.argv[1]).resolve()
    distro = Path(sys.argv[2]).resolve()
    aldor = root / "bin/aldor"
    env = dict(os.environ, ALDORROOT=str(root))
    env["PATH"] = os.pathsep.join((str(root / "bin"), str(root / "toolbin"),
                                   env.get("PATH", "")))
    out = Path(tempfile.mkdtemp(prefix="c-musttail-fluid-aware-",
                                dir=os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")))
    src = distro / "modernization/tests/musttail-fluid-aware.as"
    expected = "10\n11\n11\n"

    # The interpreter and both generated-C option settings must preserve the
    # captured cell identity and its mutation across forced collection.
    work = out / "captured-cell"
    work.mkdir()
    shutil.copyfile(src, work / "test.as")
    assert run([aldor, "-ginterp", "test.as"], work, env) == expected
    run([aldor, "-Qno-musttail", "-Qno-self-tail", "-Ffm", "test.as"], work, env)
    off_foam = (work / "test.fm").read_bytes()
    (work / "test.fm").unlink()
    run([aldor, "-Qmusttail", "-Qno-self-tail", "-Ffm", "test.as"], work, env)
    assert (work / "test.fm").read_bytes() == off_foam, "musttail changed FOAM"
    run([aldor, "-Qmusttail", "-Qno-self-tail", "-Fc", "test.as"], work, env)
    c = (work / "test.c").read_text()
    assert "__attribute__((musttail)) return CFU2_probeReader" in c, \
        "fluid-reading, binding-free captured closure lacks mandatory tail call"
    tail_body = re.search(r"FiWord\s+CFU3_probeTail\(.*?\n}", c, re.S)
    assert tail_body and "fiGlobalFluidStack = localStack" not in tail_body.group(), \
        "tail transfer restores the dynamic fluid chain before entering its callee"
    (work / "test.c").unlink()
    run([aldor, "-Qmusttail", "-Qno-self-tail", "-Fx=tail",
         "-laxllib", "test.as"], work, env)
    assert run([work / "tail"], work, env) == expected

    # A scope that introduces its own dynamic binding still retains its
    # activation for normal/exceptional fluid restoration. This cross-unit
    # control also verifies that an imported callee sees the caller binding.
    fluid = out / "cross-unit"
    fluid.mkdir()
    fixtures = distro / "modernization/tests"
    shutil.copyfile(fixtures / "foam-fluid-provider.as", fluid / "provider.as")
    shutil.copyfile(fixtures / "foam-fluid-client.as", fluid / "client.as")
    run([aldor, "-Fao", "-Fo", "provider.as"], fluid, env)
    run(["ar", "cr", "libprovider.a", "provider.o"], fluid, env)
    run([aldor, "-Fx=client", "-laxllib", "-Clib=provider",
         "-Y.", "client.as"], fluid, env)
    assert run([fluid / "client"], fluid, env) == "42\n"
    run([aldor, "-Qmusttail", "-Qno-self-tail", "-Fc", "client.as"], fluid, env)
    generated = (fluid / "client.c").read_text()
    body = generated[generated.find("CFU0_rebound("):]
    assert "__attribute__((musttail))" not in body, \
        "activation that owns a fluid binding must retain cleanup"

    # A binding-free caller can tail into an independently compiled callee
    # that owns a nested fluid binding. The callee restores to the caller's
    # still-live outer binding before returning directly to its caller.
    binding = out / "callee-binding"
    binding.mkdir()
    shutil.copyfile(fixtures / "musttail-fluid-binding-provider.as",
                    binding / "provider.as")
    shutil.copyfile(fixtures / "musttail-fluid-binding-client.as",
                    binding / "client.as")
    run([aldor, "-Fao", "-Fo", "provider.as"], binding, env)
    run([aldor, "-Qmusttail", "-Qno-self-tail", "-Fc", "provider.as"],
        binding, env)
    provider_c = (binding / "provider.c").read_text()
    assert ("fiDynamicScopeEnter(FI_DYN_FLUID)" in provider_c and
            "fiDynamicScopeLeave(fiDynamicScope)" in provider_c), \
        "DFluid activation did not use the ordered dynamic-scope protocol"
    (binding / "provider.c").unlink()
    run(["ar", "cr", "libprovider.a", "provider.o"], binding, env)
    assert run([aldor, "-ginterp", "client.as"], binding, env) == "3040\n"
    run([aldor, "-Qmusttail", "-Qno-self-tail", "-Fc", "client.as"],
        binding, env)
    client_c = (binding / "client.c").read_text()
    assert ("CFU1_tailIntoBinding(" in client_c and
            "__attribute__((musttail)) return fiCallUniform3" in client_c), \
        "binding-free cross-unit caller did not tail into binding-owning callee"
    run([aldor, "-Qmusttail", "-Qno-self-tail", "-Fx=client", "-laxllib",
         "-Clib=provider", "-Y.", "client.as"], binding, env)
    assert run([binding / "client"], binding, env) == "3040\n"

    print("C musttail fluid-aware: 8 PASS / 0 FAIL / 0 SKIP")
    print("  interpreted and generated-C captured-cell mutation after GC,")
    print("  byte-identical FOAM, mandatory tail return with no premature restore,")
    print("  separately compiled dynamic-fluid caller retains its binding scope")
    print("  artifacts: " + str(out))


if __name__ == "__main__":
    main()
