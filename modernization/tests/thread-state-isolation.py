# thread-state-isolation.py: Concurrent isolation check for runtime-owned
# FiThreadState TLS.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Concurrent isolation check for runtime-owned FiThreadState TLS."""
import os
from pathlib import Path
from native_test_toolchain import cxx_command
import subprocess
import sys
import tempfile


def main():
    root, distro = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    out = Path(tempfile.mkdtemp(prefix="thread-state-isolation-",
                                dir=os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")))
    source = distro / "modernization/tests/thread-state-isolation.cpp"
    command = cxx_command()+[ "-std=c++20", "-pthread",
               "-I" + str(root / "include"),
               "-I" + str(distro / "aldor/src"), str(source),
               root / "lib/libascomp.a", root / "lib/libfoam.a",
               root / "lib/libaxllib.a", "-lm", "-lz", "-o", out / "tls-test"]
    result = subprocess.run(list(map(str, command)), text=True,
                            capture_output=True, timeout=120)
    assert result.returncode == 0, (result.stdout, result.stderr)
    result = subprocess.run([str(out / "tls-test")], text=True,
                            capture_output=True, timeout=30)
    assert result.returncode == 0, (result.stdout, result.stderr)
    print("three-native-thread FiThreadState isolation: PASS")
    print("  fluid chain, exception chain/handler and transfer word remain thread-local")
    print("  no Store allocation or GC performed; this does not certify Store concurrency")


if __name__ == "__main__":
    main()
