#!/usr/bin/env python3
# incremental-source-identity.py: The real incremental entry accepts
# directory aliases, rejects other sources.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""The real incremental entry accepts directory aliases, rejects other sources."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


src = Path(sys.argv[1]).resolve()
work = Path(tempfile.mkdtemp(prefix='incremental-source-identity-'))
source = work/'source'
(source/'aldor/src').mkdir(parents=True)
shutil.copy2(src/'compiler-incremental.sh', source/'compiler-incremental.sh')
(source/'build-fns.sh').write_text("""GLOBAL_CXXFLAGS=-std=c++20
GLOBAL_CFLAGS=-std=c99
aldor_require_build_profile() {
    [ "$1" = build ] || return 1
    echo PROFILE-CHECKED
}
""")
(source/'aldor/src/OkFiles.sh').write_text('TopCpp=fixture.cpp\n')
(source/'compiler-incremental.py').write_text('print("BUILDER-ENTERED")\n')
alias = work/'alias'
alias.symlink_to(source, target_is_directory=True)
root = work/'root'
root.mkdir()
other = work/'other'
other.mkdir()
checks = []
for name, recorded, accepted in [('exact', source, True), ('alias', alias, True), ('different', other, False)]:
    (root/'.aldor-distro-source').write_text(str(recorded)+'\n')
    p = subprocess.run(['bash', str(source/'compiler-incremental.sh')],
                       env=dict(os.environ, ALDORROOT=str(root)), capture_output=True, text=True)
    (work/(name+'.out')).write_text(p.stdout)
    (work/(name+'.err')).write_text(p.stderr)
    if accepted:
        checks.append(p.returncode == 0 and
                      p.stdout.splitlines() == ['PROFILE-CHECKED', 'BUILDER-ENTERED'])
    else:
        checks.append(p.returncode != 0 and 'PROFILE-CHECKED' not in p.stdout and
                      'BUILDER-ENTERED' not in p.stdout)
print(f'Incremental source identity: {sum(checks)} PASS / {sum(not x for x in checks)} FAIL; artifacts: {work}')
raise SystemExit(int(not all(checks)))
