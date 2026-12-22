#!/usr/bin/env python3
# compiler-selftest-invocation.py: Exercise the real compiler self-test
# dispatcher and build-fns argument parser.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exercise the real compiler self-test dispatcher and build-fns argument parser."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def main():
    src = Path(sys.argv[1]).resolve()
    work = Path(tempfile.mkdtemp(prefix="compiler-selftest-invocation-"))
    root = work / "root"
    (root / "toolbin").mkdir(parents=True)
    shutil.copyfile(src / "build-fns.sh", root / "toolbin/build-fns.sh")
    stub = root / "toolbin/testaldor"
    stub.write_text('#!'+sys.executable+'\n'+'''import json, os, pathlib, sys
args = sys.argv[1:]
with open(os.environ['SELFTEST_CALLS'], 'a') as log:
    log.write(json.dumps(args) + '\\n')
files = []
while args:
    arg = args.pop(0)
    if arg in ('-outdir', '-refdir'): args.pop(0)
    elif arg in ('-keep', '-nodiff'): pass
    else: files.append(pathlib.Path(arg))
if os.getenv('SELFTEST_OMIT_ROWS'):
    sys.exit(0)
if os.getenv('SELFTEST_DUPLICATE_ROW') and files:
    files[-1] = files[0]
bad = False
for path in files:
    ok = path.is_file() and not os.getenv('SELFTEST_FAIL')
    print('>> ' + str(path) + ': (script) ' + ('OK' if ok else 'ERROR'))
    bad |= not ok
sys.exit(int(os.getenv('SELFTEST_EXIT', str(int(bad)))))
''')
    stub.chmod(0o755)
    driver = src / "aldor/test/build.sh"
    calls = work / "calls.jsonl"
    doc_calls = work / "documentation-calls.jsonl"
    documents = ['documentation.py', 'documentation-conversion.py',
                 'documentation-language.py', 'documentation-format.py',
                 'documentation-object.py']
    # This is a dispatcher fixture, not an installed compiler. Model its
    # documentary children too, while delegating unrelated Python commands.
    document_paths = {str((src / "modernization/tests" / name).resolve()): name
                      for name in documents}
    python = root / "toolbin/python3"
    python.write_text('#!' + sys.executable + '\n' +
        'import json, os, pathlib, sys\n' +
        'script = str(pathlib.Path(sys.argv[1]).resolve()) if len(sys.argv) > 1 else ""\n' +
        'name = ' + repr(document_paths) + '.get(script)\n' +
        'if name:\n' +
        '    with open(os.environ["SELFTEST_DOC_CALLS"], "a") as log:\n' +
        '        log.write(json.dumps(sys.argv[1:]) + "\\n")\n' +
        '    sys.exit(int(name == os.getenv("SELFTEST_DOC_FAIL")))\n' +
        'os.execv(sys.executable, [sys.executable, *sys.argv[1:]])\n')
    python.chmod(0o755)
    checks = []
    def check(name, condition):
        if not condition:
            raise AssertionError(name + '; artifacts: ' + str(work))
        checks.append(name)
    env = dict(os.environ, ALDORROOT=str(root), ALDORTMP=str(work),
               SELFTEST_CALLS=str(calls), SELFTEST_DOC_CALLS=str(doc_calls))

    def run(name, script, fail=False, **extra):
        calls.write_text("")
        doc_calls.write_text("")
        current = dict(env)
        current.update(extra)
        if fail:
            current['SELFTEST_FAIL'] = '1'
        proc = subprocess.run(['bash', str(script), 'test'],
                              cwd=driver.parent, env=current, capture_output=True, text=True)
        (work / (name + '.out')).write_text(proc.stdout)
        (work / (name + '.err')).write_text(proc.stderr)
        return proc, [json.loads(line) for line in calls.read_text().splitlines()]

    proc, argv = run('current', driver)
    check('successful dispatcher', proc.returncode == 0 and not proc.stderr)
    check('two groups', len(argv) == 2)
    documentary = [json.loads(line) for line in doc_calls.read_text().splitlines()]
    check('five documentary children once in order',
          [Path(args[0]).name for args in documentary] == documents)
    inputs = [Path(arg) for arg in argv[0] if arg.endswith('-t.sh')]
    check('29 real inputs', len(inputs) == 29 and all(path.is_file() for path in inputs))
    check('diff policy', '-nodiff' not in argv[0] and '-nodiff' in argv[1])
    check('no spurious input', not any(Path(arg).name == '-diff' for group in argv for arg in group))

    # Demonstrate the original defect through the same real parser: -diff is
    # converted to an input pathname, and the driver's error must propagate.
    broken = work / 'obsolete-driver.sh'
    broken.write_text(driver.read_text().replace(
        'doTestAldor "${OK_FILES[@]}"', 'doTestAldor -diff "${OK_FILES[@]}"'))
    assert broken.read_text() != driver.read_text()
    proc, argv = run('obsolete-option', broken)
    check('obsolete option fails', proc.returncode != 0 and '/-diff: (script) ERROR' in proc.stdout)
    proc, _ = run('failed-selftest', driver, fail=True)
    check('self-test failure propagates', proc.returncode != 0 and '(script) ERROR' in proc.stdout)
    proc, _ = run('failed-process-with-OK-rows', driver, SELFTEST_EXIT='7')
    check('nonzero process with matching rows fails', proc.returncode != 0)
    proc, _ = run('missing-result-rows', driver, SELFTEST_OMIT_ROWS='1')
    check('empty successful process fails census', proc.returncode != 0)
    proc, _ = run('duplicate-hides-missing', driver, SELFTEST_DUPLICATE_ROW='1')
    check('duplicate cannot hide missing self-test', proc.returncode != 0)
    for document in documents:
        proc, _ = run('failed-' + document, driver, SELFTEST_DOC_FAIL=document)
        children = [json.loads(line) for line in doc_calls.read_text().splitlines()]
        check(document + ' failure propagates with all children',
              proc.returncode != 0 and [Path(args[0]).name for args in children] == documents)
    logger = root/'toolbin/tee'
    logger.write_text('#!/bin/sh\nexec /usr/bin/tee "$@"\n')
    logger.chmod(0o755)
    logger.write_text('#!/bin/sh\n/usr/bin/tee "$@"\nexit 9\n')
    proc, _ = run('failed-log-writer', driver)
    check('complete rows with failed logger fail', proc.returncode != 0)
    (work / 'results.json').write_text(json.dumps(dict(passed=len(checks), failed=0, checks=checks), indent=2) + '\n')
    print(f'Compiler self-test invocation: {len(checks)} PASS / 0 FAIL; artifacts: ' + str(work))


if __name__ == '__main__':
    main()
