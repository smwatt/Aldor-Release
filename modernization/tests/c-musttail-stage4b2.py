# c-musttail-stage4b2.py: Alternating compiled/interpreted generic tail
# calls through real closures.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Alternating compiled/interpreted generic tail calls through real closures."""
import os
from pathlib import Path
from native_test_toolchain import CYGWIN, DIRECT_BRANCH, INDIRECT_BRANCH, assembly_function
from native_test_toolchain import (archive_group, cc_command, cxx_command,
                                   has_thread_state_symbol, thread_state_definitions)
import re
import resource
import subprocess
import sys
import tempfile
import time


def main():
    root, distro = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="c-musttail-stage4b2-", dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), LIBPATH=str(root / "lib"),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") + os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"

    def run(argv, **kwargs):
        return subprocess.run(list(map(str, argv)), cwd=out, env=env, text=True,
                              capture_output=True, timeout=300, **kwargs)

    for stem in ("interpreted", "compiled"):
        source = distro / ("modernization/tests/musttail-stage4b2-" + stem + ".as")
        (out / (stem + ".as")).write_text(source.read_text())
        off = run([aldor, "-Qno-musttail", "-Ffm=" + stem + "-off.fm", stem + ".as"])
        on = run([aldor, "-Qmusttail", "-Ffm=" + stem + "-on.fm", stem + ".as"])
        assert off.returncode == on.returncode == 0, (off.stdout, off.stderr, on.stdout, on.stderr)
        assert (out / (stem + "-off.fm")).read_bytes() == (out / (stem + "-on.fm")).read_bytes(), (
            "-Qmusttail changed FOAM output for " + stem)

    off_control = run([aldor, "-Qno-musttail", "-ginterp", "-laxllib", "interpreted.as"])
    assert off_control.returncode == 0, (off_control.stdout, off_control.stderr)
    interpreted = run([aldor, "-Qmusttail", "-Fao", "interpreted.as"])
    assert interpreted.returncode == 0 and (out / "interpreted.ao").exists(), (
        interpreted.stdout, interpreted.stderr)

    generated = run([aldor, "-Qmusttail", "-Fc", "compiled.as"])
    assert generated.returncode == 0, (generated.stdout, generated.stderr)
    ctext = (out / "compiled.c").read_text()
    assert "__attribute__((musttail)) return fiCallUniform3" in ctext, (
        "compiled-to-interpreted closure tail call missing")
    globals_ = re.findall(r"extern FiClos (G_[A-Za-z0-9_]+);", ctext)
    module_init = next((g for g in globals_ if g.endswith("_compiled")), None)
    compiled_a = next((g for g in globals_ if "compiledARef" in g), None)
    ordinary = next((g for g in globals_ if "ordinaryMixe" in g), None)
    assert module_init and compiled_a and ordinary, globals_
    init_name = re.search(r"(?m)^INIT__0_[A-Za-z0-9_]+\(void\)", ctext)
    assert init_name, "module initializer missing"
    host = (distro / "modernization/tests/musttail-stage4b2-host.cpp").read_text()
    for key, value in (("COMPILED_MODULE_INIT", module_init),
                       ("COMPILED_A_REF", compiled_a), ("COMPILED_ORDINARY", ordinary),
                       ("INIT_NAME", init_name.group(0).split("(", 1)[0])):
        host = host.replace(key, value)
    (out / "host.cpp").write_text(host)

    clang = run(cc_command()+[ "--version"])
    assert clang.returncode == 0 and bool(clang.stdout.strip()), clang.stdout
    ccompile = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2",
                    "-I" + str(root / "include"), "-c", "compiled.c", "-o", "compiled.o"])
    assert ccompile.returncode == 0, ccompile.stderr
    assembly = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2", "-S",
                    "-I" + str(root / "include"), "compiled.c", "-o", "compiled.s"])
    assert assembly.returncode == 0, assembly.stderr
    asm = (out / "compiled.s").read_text()
    body = assembly_function(asm, r"CFU\d+_compiledA")
    assert body and re.search(INDIRECT_BRANCH, body.group(0)), (
        "compiled-to-interpreted musttail does not lower to an indirect branch")

    host_obj = run(cxx_command()+[ "-std=c++20", "-I" + str(root / "include"),
                    "-I" + str(distro / "aldor/src"), "-c", "host.cpp", "-o", "host.o"])
    assert host_obj.returncode == 0, host_obj.stderr
    link = run(cxx_command()+[ "host.o", "compiled.o",
                root / "lib/libascomp.a", *archive_group(root / "lib/libfoam.a", root / "lib/libaxllib.a"),
                "-lm", "-lz", "-o", "mixed-host"])
    assert link.returncode == 0, link.stderr

    def small_stack():
        resource.setrlimit(resource.RLIMIT_STACK, (256 * 1024, 256 * 1024))

    quick = run([out / "mixed-host", out / "interpreted.ao", 10])
    assert quick.returncode == 0 and quick.stdout == "alternating=42\nordinary=43\n", (
        quick.returncode, quick.stdout, quick.stderr)
    started = time.perf_counter()
    native = run([out / "mixed-host", out / "interpreted.ao"], preexec_fn=small_stack)
    elapsed = time.perf_counter() - started
    assert native.returncode == 0 and native.stdout == "alternating=42\nordinary=43\n", (
        native.returncode, native.stdout, native.stderr)

    # Compile the production bridge at optimization level, independent of
    # whether this root has an incremental compiler object cache.
    flags = ['-D_POSIX_C_SOURCE=200809L'] if CYGWIN else []
    bridge_assembly = run(cxx_command()+[ "-std=c++20", "-O2", "-DNDEBUG", *flags,
                           "-DTEST_ALL", "-DUNUSED_LABELS",
                           "-I" + str(root / "include"),
                           "-I" + str(distro / "aldor/src"), "-S",
                           distro / "aldor/src/fint.cpp", "-o", "fint-bridge.s"])
    assert bridge_assembly.returncode == 0, bridge_assembly.stderr
    bridge_text = (out / "fint-bridge.s").read_text()
    bridge_body = assembly_function(bridge_text, r"fintInterpreterEntry")
    assert bridge_body and re.search(INDIRECT_BRANCH, bridge_body.group(0)), (
        "optimized interpreter bridge lacks the mandatory indirect tail branch")

    print("Stage 4B.2 alternating compiled/interpreted tail calls: PASS")
    print("  2,000,000 alternating mandatory transfers (1,000,000 round trips), 256 KiB stack")
    print("  ordinary mixed call and interpreter context/fluid/exception-state restoration PASS")
    print("  compiled C and interpreter bridge assembly both contain indirect tail branches")
    print("  FOAM byte identity and option-off interpreter control PASS")
    print("  two-million-transfer runtime: %.3fs" % elapsed)
    print("  " + clang.stdout.splitlines()[0])
    print("  artifacts: " + str(out))


if __name__ == "__main__":
    main()
