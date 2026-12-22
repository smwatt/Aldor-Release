#!/usr/bin/env python3
# c-musttail-stage4b1.py: Same-process generated-C invocation of a genuine
# interpreted FOAM closure.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Same-process generated-C invocation of a genuine interpreted FOAM closure."""
import os
from pathlib import Path
from native_test_toolchain import DIRECT_BRANCH, INDIRECT_BRANCH, assembly_function
from native_test_toolchain import (archive_group, cc_command, cxx_command,
                                   has_thread_state_symbol, thread_state_definitions)
import re
import subprocess
import sys
import tempfile


def main():
    root, distro = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="c-musttail-stage4b1-", dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), LIBPATH=str(root / "lib"),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") + os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"

    def run(argv, **kwargs):
        return subprocess.run(list(map(str, argv)), cwd=out, env=env, text=True,
                              capture_output=True, timeout=240, **kwargs)

    interp_src = distro / "modernization/tests/musttail-stage4b1-interpreted.as"
    compiled_src = distro / "modernization/tests/musttail-stage4b1-compiled.as"
    (out / "interpreted.as").write_text(interp_src.read_text())
    (out / "compiled.as").write_text(compiled_src.read_text())

    ao = run([aldor, "-Qmusttail", "-Fao", "interpreted.as"])
    assert ao.returncode == 0 and (out / "interpreted.ao").exists(), (ao.stdout, ao.stderr)

    for source, stem in (("interpreted.as", "interpreted"), ("compiled.as", "compiled")):
        off = run([aldor, "-Qno-musttail", "-Ffm=" + stem + "-off.fm", source])
        on = run([aldor, "-Qmusttail", "-Ffm=" + stem + "-on.fm", source])
        assert off.returncode == on.returncode == 0, (off.returncode, off.stdout, off.stderr,
                                                       on.returncode, on.stdout, on.stderr)
        assert (out / (stem + "-off.fm")).read_bytes() == (out / (stem + "-on.fm")).read_bytes(), (
            "-Qmusttail changed FOAM for " + stem)

    generated = run([aldor, "-Qmusttail", "-Fc", "compiled.as"])
    assert generated.returncode == 0, (generated.stdout, generated.stderr)
    ctext = (out / "compiled.c").read_text()
    assert "__attribute__((musttail)) return fiCallUniform3" in ctext, (
        "uniform indirect tail call to a closure is missing")
    assert "fcall != 0L" in ctext, "legacy closure guard is missing"

    # Resolve generated closure globals from the emitter, avoiding dependence
    # on Aldor's mangling hashes in the host fixture.
    globals_ = re.findall(r"extern FiClos (G_[A-Za-z0-9_]+);", ctext)
    module_init = next((g for g in globals_ if g.endswith("_compiled")), None)
    apply_name = next((g for g in globals_ if "applyInterpr" in g), None)
    twice_name = next((g for g in globals_ if "applyTwice" in g), None)
    cleanup_name = next((g for g in globals_ if "compiledClea" in g), None)
    assert module_init and apply_name and twice_name and cleanup_name, globals_
    init_name = re.search(r"(?m)^INIT__0_[A-Za-z0-9_]+\(void\)", ctext)
    assert init_name, "generated module initializer not found"
    host = (distro / "modernization/tests/musttail-stage4b1-host.cpp").read_text()
    host = host.replace("APPLY_MODULE_INIT", module_init)
    host = host.replace("APPLY_INTERPRETED", apply_name)
    host = host.replace("APPLY_TWICE", twice_name)
    host = host.replace("COMPILED_CLEANUP", cleanup_name)
    host = host.replace("INIT_NAME", init_name.group(0).split("(", 1)[0])
    (out / "host.cpp").write_text(host)

    clang = run(cc_command()+[ "--version"])
    assert clang.returncode == 0 and bool(clang.stdout.strip()), clang.stdout
    c_compile = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2", "-I" + str(root / "include"),
                     "-c", "compiled.c", "-o", "compiled.o"])
    assert c_compile.returncode == 0, c_compile.stderr
    asm = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2", "-S",
               "-I" + str(root / "include"), "compiled.c", "-o", "compiled.s"])
    assert asm.returncode == 0, asm.stderr
    assembly = (out / "compiled.s").read_text()
    body = assembly_function(assembly, r"CFU\d+_applyInterpreted")
    assert body and re.search(INDIRECT_BRANCH, body.group(0)), (
        "uniform closure tail edge did not compile to an indirect branch")

    host_obj = run(cxx_command()+[ "-std=c++20", "-I" + str(root / "include"),
                    "-I" + str(distro / "aldor/src"), "-c", "host.cpp", "-o", "host.o"])
    assert host_obj.returncode == 0, host_obj.stderr
    link = run(cxx_command()+[ "host.o", "compiled.o",
                root / "lib/libascomp.a", *archive_group(root / "lib/libfoam.a", root / "lib/libaxllib.a"),
                "-lm", "-lz", "-o", "mixed-host"])
    assert link.returncode == 0, link.stderr
    executed = run([out / "mixed-host", out / "interpreted.ao"])
    expected = ("compiled-cleanup-73\ninterpreted-cleanup-73\n"
                "interpreted-cleanup-throw\ncompiled-cleanup-73\n"
                "first=41\nnested=42\n")
    assert executed.returncode == 0 and executed.stdout == expected, (
        executed.returncode, executed.stdout, executed.stderr)
    benchmark = re.search(r"cleanup benchmark: (\d+) scope entries/exits ([0-9.]+)s; "
                          r"with uniform action ([0-9.]+)s", executed.stderr)
    assert benchmark, executed.stderr

    print("Stage 4B.1 same-process mixed invocation and executable cleanup: PASS")
    print("  actual interpreted FOAM closure: bridge .fun is null and .fcall is uniform")
    print("  compiled C invoked it twice; nested call returned and caller continued")
    print("  fluid and dynamic-scope baselines plus interpreter context restored; FOAM byte identity PASS")
    print("  nested compiled/interpreted cleanup closures ran LIFO exactly once, observed fluid 73,")
    print("  and propagated a cleanup exception while completing enclosing cleanup")
    print("  100,000 empty scope entry/exit pairs: " + benchmark.group(2) + "s; "
          "uniform no-op actions: " + benchmark.group(3) + "s")
    print("  Clang generated an indirect tail branch to the closure bridge")
    print("  " + clang.stdout.splitlines()[0])
    print("  artifacts: " + str(out))


if __name__ == "__main__":
    main()
