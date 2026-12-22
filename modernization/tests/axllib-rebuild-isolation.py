#!/usr/bin/env python3
# axllib-rebuild-isolation.py: Exercise Axl's actual producer entry with
# empty and stale output archives.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exercise Axl's actual producer entry with empty and stale output archives."""
# Copyright (C) 2026 Stephen M. Watt.
# See legal/LICENSE in the Aldor distribution for licensing terms.
import os
from pathlib import Path
import subprocess
import sys
import tempfile


distro = Path(sys.argv[1]).resolve()
script = distro / 'lib/axllib/src/build.sh'
passed = 0


def check(name, okay):
    global passed
    if not okay:
        raise AssertionError(name)
    passed += 1


with tempfile.TemporaryDirectory(prefix='axllib-rebuild-isolation-') as temporary:
    work = Path(temporary)
    root = work / 'root'
    (root / 'toolbin').mkdir(parents=True)
    (root / 'lib').mkdir()
    calls = work / 'calls'
    archives = [root / 'lib/libaxllib.al', root / 'lib/libaxllib.a']
    # Keep the real producer's ordered module loop and cleanup/error handling.
    # Stub only compilation and archive tools: an early compile must never see
    # a later member of the preceding build.
    (root / 'toolbin/build-fns.sh').write_text('''
createEmptyArchive() {
    if [ "${FAIL_ARCHIVE:-}" = "${1##*.}" ]; then
        return 73
    fi
    printf '!<arch>\\n' > "$1"
}
cpCmd() { :; }
ranlibCmd() { :; }
compileAldorIntoLib() {
    local archive
    for archive in "$ALDORROOT/lib/libaxllib.al" "$ALDORROOT/lib/libaxllib.a"; do
        [ -f "$archive" ] || return 74
        if grep -q stale-later-member "$archive"; then
            return 75
        fi
        printf '%s\\n' "$1" >> "$archive"
    done
    printf '%s\\n' "$1" >> "$AXLLIB_TEST_CALLS"
}
doMain() { doBuild; }
''')
    environment = dict(os.environ, ALDORROOT=str(root), ALDOR_LIBEXT='a',
                       AXLLIB_TEST_CALLS=str(calls))

    def run(failure=''):
        calls.write_text('')
        return subprocess.run(['bash', str(script), 'build'], cwd=work,
                              env=dict(environment, FAIL_ARCHIVE=failure),
                              capture_output=True, text=True)

    # Empty archives and a completed root must take the same producer path.
    for archive in archives:
        archive.write_text('!<arch>\n')
    first = run()
    check('empty-root/success', first.returncode == 0)
    first_calls = calls.read_text()
    check('empty-root/actual-module-loop', first_calls.startswith('lang\nmachine\nbasic\n')
          and first_calls.endswith('debug\n'))
    expected = [archive.read_bytes() for archive in archives]
    check('empty-root/paired-archive-members', expected[0] == expected[1])
    for archive in archives:
        archive.write_text('!<arch>\nstale-later-member\n')
    second = run()
    check('stale-root/success', second.returncode == 0)
    check('stale-root/same-ordered-compiles', calls.read_text() == first_calls)
    check('stale-root/same-paired-outputs',
          [archive.read_bytes() for archive in archives] == expected)

    for failure in ('al', 'a'):
        for archive in archives:
            archive.write_text('!<arch>\nstale-later-member\n')
        result = run(failure)
        check(failure+'/cleanup-failure-propagated', result.returncode == 73)
        check(failure+'/no-compile-after-failure', calls.read_text() == '')
        check(failure+'/failed-archive-preserved',
              archives[0 if failure == 'al' else 1].read_text()
              == '!<arch>\nstale-later-member\n')

print(f'Axl rebuild isolation: {passed} PASS / 0 FAIL / 0 SKIP')
