#!/usr/bin/env python3
# dirname-regression.py: The bundled dirname must accept options used by
# our build entry points.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""The bundled dirname must accept options used by our build entry points."""
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

src = Path(sys.argv[1]).resolve()
work = Path(tempfile.mkdtemp(prefix='aldor-dirname-'))
command = [*shlex.split(os.environ.get('HOST_CC', 'cc')), '-std=c99', '-pedantic-errors',
           '-Wall', '-Wextra', '-Werror', str(src/'aldor/tools/unix/dirname.c'),
           '-o', str(work/'dirname')]
p = subprocess.run(command, capture_output=True, text=True)
(work/'compile.err').write_text(p.stderr)
checks = [p.returncode == 0 and not p.stderr]
if checks[0]:
    for path, expected in [('', '.'), ('file', '.'), ('a/b', 'a'), ('a/b/', 'a'),
                           ('a//b///', 'a'), ('/', '/'), ('/a', '/'), ('/a/b', '/a'),
                           ('-a/b', '-a'), ('with space/file', 'with space')]:
        for prefix in ([], ['--']):
            p = subprocess.run([str(work/'dirname'), *prefix, path], capture_output=True, text=True)
            checks.append(p.returncode == 0 and not p.stderr and p.stdout == expected+'\n')
    for args in ([], ['--'], ['a', 'b']):
        p = subprocess.run([str(work/'dirname'), *args], capture_output=True, text=True)
        checks.append(p.returncode != 0)
print(f'Bundled dirname: {sum(checks)} PASS / {sum(not x for x in checks)} FAIL; artifacts: {work}')
raise SystemExit(int(not all(checks)))
