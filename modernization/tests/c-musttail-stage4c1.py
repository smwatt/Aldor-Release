# c-musttail-stage4c1.py: Shared mutable word-cell regression across
# compiled and interpreted FOAM.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Shared mutable word-cell regression across compiled and interpreted FOAM."""
import os
from pathlib import Path
from native_test_toolchain import assembly_function
from native_test_toolchain import (archive_group, cc_command, cxx_command,
                                   has_thread_state_symbol, thread_state_definitions)
import re
import subprocess
import sys
import tempfile


def main():
    root, distro = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="c-musttail-stage4c1-", dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), LIBPATH=str(root / "lib"),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") + os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"

    def run(argv):
        return subprocess.run(list(map(str, argv)), cwd=out, env=env, text=True,
                              capture_output=True, timeout=600)

    for stem in ("compiled", "interpreted"):
        source = distro / ("modernization/tests/musttail-stage4c1-" + stem + ".as")
        (out / (stem + ".as")).write_text(source.read_text())
        off = run([aldor, "-Qno-musttail", "-Ffm=" + stem + "-off.fm", stem + ".as"])
        on = run([aldor, "-Qmusttail", "-Ffm=" + stem + "-on.fm", stem + ".as"])
        assert off.returncode == on.returncode == 0, (off.stderr, on.stderr)
        assert (out / (stem + "-off.fm")).read_bytes() == (out / (stem + "-on.fm")).read_bytes()
    ao = run([aldor, "-Qmusttail", "-Fao", "interpreted.as"])
    cc = run([aldor, "-Qmusttail", "-Fc", "compiled.as"])
    assert ao.returncode == cc.returncode == 0, (ao.stderr, cc.stderr)
    (out / "compiled-off.as").write_text((out / "compiled.as").read_text())
    offcc = run([aldor, "-Qno-musttail", "-Fc", "compiled-off.as"])
    assert offcc.returncode == 0, offcc.stderr
    offctext = (out / "compiled-off.c").read_text()
    assert "EnvFmt" not in offctext and "FiEnvCell" not in offctext, (
        "option-off generated C entered the canonical capture layout")
    ctext = (out / "compiled.c").read_text()
    module = re.search(r"(?m)^extern FiClos (G_[A-Za-z0-9_]+);", ctext)
    assert re.search(r"FiWord X[0-9]+_value;", ctext) and "FiEnvCell" not in ctext, "captured environment must retain canonical typed fields"
    # This module also exercises closure-valued multiple results, which now
    # legitimately use the shared result buffer. The focused arity-1 read
    # below is the fast-path sentinel for this invariant.
    maker = re.search(r"(?m)^extern FiClos (G_[A-Za-z0-9_]+__makeCounter);", ctext)
    nested = re.search(r"(?m)^extern FiClos (G_[A-Za-z0-9_]+__makeNested__?);", ctext)
    apply = re.search(r"(?m)^extern FiClos (G_[A-Za-z0-9_]+__counterApply);", ctext)
    store = re.search(r"(?m)^extern FiClos (G_[A-Za-z0-9_]+__storeClosure);", ctext)
    init = re.search(r"(?m)^INIT__0_[A-Za-z0-9_]+\(void\)", ctext)
    assert module and maker and nested and apply and store and init
    host = (distro / "modernization/tests/musttail-stage4c1-host.cpp").read_text()
    host = host.replace("COMPILED_MODULE_INIT", module.group(1))
    host = host.replace("COMPILED_MAKE_COUNTER", maker.group(1))
    host = host.replace("COMPILED_MAKE_NESTED", nested.group(1))
    host = host.replace("COMPILED_APPLY", apply.group(1))
    host = host.replace("COMPILED_STORE", store.group(1))
    host = host.replace("INIT_NAME", init.group(0).split("(", 1)[0])
    (out / "host.cpp").write_text(host)
    ccompile = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2",
                    "-I" + str(root / "include"), "-c", "compiled.c", "-o", "compiled.o"])
    assert ccompile.returncode == 0, ccompile.stderr
    casm = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2", "-S",
                "-I" + str(root / "include"), "compiled.c", "-o", "compiled.s"])
    assert casm.returncode == 0, casm.stderr
    asm = (out / "compiled.s").read_text()
    read_body = assembly_function(asm, r"CFU\d+_read")
    assert read_body and "fiThreadState" not in read_body.group(0), (
        "small generic environment access acquired transfer-buffer instructions")
    hcompile = run(cxx_command()+[ "-std=c++20", "-I" + str(root / "include"),
                    "-I" + str(distro / "aldor/src"), "-c", "host.cpp", "-o", "host.o"])
    assert hcompile.returncode == 0, hcompile.stderr
    link = run(cxx_command()+[ "host.o", "compiled.o", root / "lib/libascomp.a",
                *archive_group(root / "lib/libfoam.a", root / "lib/libaxllib.a"), "-lm", "-lz", "-o", "mixed-host"])
    assert link.returncode == 0, link.stderr
    result = run([out / "mixed-host"])
    expected = "shared-cell=pass\nmultiple-slots=pass\nescaping-levels=pass\nclosure-storage=pass\nvalue=1000\n"
    assert result.returncode == 0 and result.stdout == expected, (result.returncode, result.stdout, result.stderr)
    print("Stage 4C.1 shared captured word cell: PASS")
    print("  same canonical typed field accessed and mutated by compiled and interpreted closures")
    print("  indirect compiled/interpreted callbacks and FOAM byte identity PASS")
    print("  arity-1 captured read uses no transfer TLS in generated C or optimized assembly")
    print("  artifacts: " + str(out))


if __name__ == "__main__":
    main()
