#!/usr/bin/env python3
# c-musttail-stage4c1b.py: Mixed compiled/interpreted tail recursion over
# shared captured cells.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Mixed compiled/interpreted tail recursion over shared captured cells."""
import os
from pathlib import Path
from native_test_toolchain import DIRECT_BRANCH, DIRECT_CALL, INDIRECT_BRANCH, assembly_function
from native_test_toolchain import (archive_group, cc_command, cxx_command,
                                   has_thread_state_symbol, thread_state_definitions)
import re
import resource
import subprocess
import sys
import tempfile
import time
import platform


def main():
    root, distro = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="c-musttail-stage4c1b-", dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), LIBPATH=str(root / "lib"),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") + os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"

    def run(argv, **kwargs):
        return subprocess.run(list(map(str, argv)), cwd=out, env=env, text=True,
                              capture_output=True, timeout=600, **kwargs)

    for stem in ("compiled", "interpreted"):
        source = distro / ("modernization/tests/musttail-stage4c1b-" + stem + ".as")
        (out / (stem + ".as")).write_text(source.read_text())
        off = run([aldor, "-Qno-musttail", "-Ffm=" + stem + "-off.fm", stem + ".as"])
        on = run([aldor, "-Qmusttail", "-Ffm=" + stem + "-on.fm", stem + ".as"])
        assert off.returncode == on.returncode == 0, (off.stderr, on.stderr)
        assert (out / (stem + "-off.fm")).read_bytes() == (out / (stem + "-on.fm")).read_bytes()
    ao = run([aldor, "-Qmusttail", "-Fao", "interpreted.as"])
    cc = run([aldor, "-Qmusttail", "-Fc", "compiled.as"])
    assert ao.returncode == cc.returncode == 0, (ao.stderr, cc.stderr)
    ctext = (out / "compiled.c").read_text()
    module = re.search(r"(?m)^extern FiClos (G_[A-Za-z0-9_]+);", ctext)
    maker = re.search(r"(?m)^extern FiClos (G_[A-Za-z0-9_]+__makeCaptured[A-Za-z0-9_]*);", ctext)
    init = re.search(r"(?m)^INIT__0_[A-Za-z0-9_]+\(void\)", ctext)
    assert module and maker and init, "could not find generated bridge symbols"
    assert "FiEnvCell" not in ctext, "calling convention widened captured lexical fields"
    assert re.search(r"__attribute__\(\(musttail\)\) return fiCallUniform3", ctext), (
        "captured generic tail call lacks the mandatory transfer")

    host = (distro / "modernization/tests/musttail-stage4c1b-host.cpp").read_text()
    host = host.replace("COMPILED_MODULE_INIT", module.group(1))
    host = host.replace("COMPILED_MAKE_STEPS", maker.group(1))
    host = host.replace("INIT_NAME", init.group(0).split("(", 1)[0])
    (out / "host.cpp").write_text(host)
    ccompile = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2",
                    "-I" + str(root / "include"), "-c", "compiled.c", "-o", "compiled.o"])
    assert ccompile.returncode == 0, ccompile.stderr
    casm = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2", "-S",
                "-I" + str(root / "include"), "compiled.c", "-o", "compiled.s"])
    assert casm.returncode == 0, casm.stderr
    assembly = (out / "compiled.s").read_text()
    step_body = assembly_function(assembly, r"CFU\d+_capturedStep")
    assert step_body and re.search(INDIRECT_BRANCH, step_body.group(0)), (
        "optimized captured closure step lacks an indirect tail branch")
    assert not re.search(DIRECT_CALL + r"_?CFU[0-9]+_capturedStep\b", step_body.group(0)), (
        "captured closure step contains a recursive call")
    hcompile = run(cxx_command()+[ "-std=c++20", "-I" + str(root / "include"),
                    "-I" + str(distro / "aldor/src"), "-c", "host.cpp", "-o", "host.o"])
    assert hcompile.returncode == 0, hcompile.stderr
    link = run(cxx_command()+[ "host.o", "compiled.o", root / "lib/libascomp.a",
                *archive_group(root / "lib/libfoam.a", root / "lib/libaxllib.a"), "-lm", "-lz", "-o", "mixed-host"])
    assert link.returncode == 0, link.stderr

    def small_stack():
        resource.setrlimit(resource.RLIMIT_STACK, (256 * 1024, 256 * 1024))

    peak_rss_values = []
    for transfers in (100, 2000000, 4000000):
        usage0 = resource.getrusage(resource.RUSAGE_CHILDREN)
        started = time.perf_counter()
        native = run([out / "mixed-host", transfers], preexec_fn=small_stack)
        wall = time.perf_counter() - started
        usage1 = resource.getrusage(resource.RUSAGE_CHILDREN)
        rss_unit = "bytes" if platform.system() == "Darwin" else "KiB"
        cpu = (usage1.ru_utime - usage0.ru_utime) + (usage1.ru_stime - usage0.ru_stime)
        expected = f"captured-tail=1 outer=1 inner=1 maxrss="
        assert native.returncode == 0 and native.stdout.startswith(expected), (
            native.returncode, native.stdout, native.stderr, expected)
        rss_match = re.search(r"maxrss=(\d+)", native.stdout)
        assert rss_match, native.stdout
        peak_rss_values.append(int(rss_match.group(1)))
        print(f"native transfers={transfers}: wall={wall:.3f}s cpu={cpu:.3f}s "
              f"peak_rss={rss_match.group(1)} bytes; helper_peak_rss={usage1.ru_maxrss} {rss_unit}")

    assert max(peak_rss_values) - min(peak_rss_values) <= 48 * 1024 * 1024, (
        "captured tail chain RSS grew with transfer count: " + repr(peak_rss_values))

    print("Stage 4C.1B captured mixed-mode tail recursion: PASS")
    print("  two shared mutable cells across two escaped lexical levels; compiled/interpreted closure alternation")
    print("  forced collections every 500,000 transfers; 256 KiB stack; RSS stable across 100/2M/4M")
    print("  optimized compiled generic body has an indirect branch and no recursive call")
    print("  FOAM byte identity; artifacts: " + str(out))


if __name__ == "__main__":
    main()
