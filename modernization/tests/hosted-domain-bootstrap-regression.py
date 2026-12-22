#!/usr/bin/env python3
# hosted-domain-bootstrap-regression.py: Execute original domain-bootstrap
# subjects and accepted hosted controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Execute original domain-bootstrap subjects and accepted hosted controls."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


SUBJECTS = ('domain1', 'l00p', 'loop0', 'loop1', 'mandel_t', 'mandel', 'where0')
CONTROLS = ('triv3', 'triv3ai', 'triv5', 'flow0', 'tuple2')
MINIMAL = 'build43-4a-generator'


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    ap.add_argument('--case', action='append', choices=SUBJECTS + CONTROLS + (MINIMAL,))
    args = ap.parse_args()
    root, src = args.build_root.resolve(), args.source_root.resolve()
    tests = src/'lib/axllib/test'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='hosted-domain-bootstrap-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='', PYTHONDONTWRITEBYTECODE='1')
    spec = importlib.util.spec_from_file_location('hosted_link', src/'hosted-link.py')
    hl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hl)
    linker = hl.HostedLinker(root, src, cache=os.environ.get('ALDOR_HOSTED_LINK_CACHE', out/'cache'))
    contract = json.loads((src/'modernization/tests/build43-4-output-contract.json').read_text())['cases']
    commands, results, matrix = [], {}, []

    def check(name, okay, reason=''):
        results[name] = dict(passed=int(okay), failed=int(not okay), skipped=0, incomplete=0, reason=reason)

    def run(label, argv, work, cwd=None):
        argv = list(map(str, argv))
        p = subprocess.run(argv, cwd=cwd or work, env=env, capture_output=True, timeout=180)
        (work/(label+'.stdout')).write_bytes(p.stdout)
        (work/(label+'.stderr')).write_bytes(p.stderr)
        commands.append(dict(argv=argv, cwd=str(cwd or work), exit=p.returncode))
        return p

    for subject in args.case or SUBJECTS + CONTROLS + (MINIMAL,):
        case = (dict(source=str(src/'modernization/tests'/(MINIMAL+'.as')), options=[])
                if subject == MINIMAL else next(c for c in contract if c['output'] == subject+'.lsp'))
        expected_file = tests.parent/'testout'/(subject+'.out')
        # Only the old runtime transcript's CRLF convention is translated.
        # Generated Lisp references are checked separately with exact bytes.
        expected = expected_file.read_bytes().replace(b'\r\n', b'\n') if expected_file.exists() else b''
        if subject == MINIMAL:
            expected = b'3\n'
        for profile in ('modern', 'historical'):
            work = out/subject/profile
            work.mkdir(parents=True)
            flags = ['-Qscalar-emit', '-Qcfold-new', '-Qpeep-new'] if profile == 'modern' else [
                '-Qno-scalar-emit', '-Qno-cfold-new', '-Qno-peep-new']
            label = subject+'/'+profile
            lisp = work/(subject+'.lsp')
            argv = [root/'bin/aldor', *case['options'], *flags, '-Qno-musttail',
                    '-Fao', '-Flsp='+str(lisp), '-R', work, case['source']]
            p = run('generate', argv, work, tests)
            generated = p.returncode == 0 and not p.stdout and not p.stderr
            check(label+'/generation', generated)
            ao = work/(subject+'.ao')
            if not generated:
                continue
            p = run('native-build', [root/'bin/aldor', '-Q0', *flags, '-Qno-musttail',
                    '-Ccc='+os.environ.get('HOST_CC', 'cc'), '-Cargs=-std=c99',
                    '-laxllib', '-Fx=program', ao], work)
            check(label+'/native-link', p.returncode == 0 and not p.stderr)
            if not p.returncode:
                p = run('native-execute', [work/'program'], work)
                check(label+'/native-output', p.returncode == 0 and p.stdout == expected and not p.stderr)
            plan = linker.resolve(ao)
            for host, binary in [('SBCL', 'sbcl'), ('Guile', 'guile')]:
                for execution in ('source', 'compiled'):
                    name = label+'/'+host+'/'+execution
                    record = dict(subject=subject, profile=profile, host=host, execution=execution,
                                  original_options=case['options'], ao_sha256=hl.digest(ao),
                                  expected_sha256=hashlib.sha256(expected).hexdigest())
                    if not shutil.which(binary):
                        required = os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+('LISP' if host == 'SBCL' else 'SCHEME')) == '1'
                        results[name] = dict(passed=0, failed=int(required), skipped=int(not required), incomplete=0,
                                             reason=binary+' unavailable')
                        record['status'] = 'FAIL' if required else 'SKIP'
                    else:
                        directory = work/(host+'-'+execution)
                        record['artifact_dir'] = str(directory)
                        try:
                            prepared = linker.prepare(plan, host, directory, execution=execution, optimizer_profile=profile)
                            if prepared['optimizer_flags'] != flags:
                                raise hl.LinkError('Requested optimizer flags were not retained in AO lowering')
                            record['lowering_optimizer_profile'] = prepared['optimizer_profile']
                            if host == 'SBCL':
                                # Execute exactly the Lisp artifact selected by
                                # the original directive, not a fresh Q0 client.
                                client = next(m for m in prepared['modules'] if m['id'] == plan['client'])
                                client['source'] = str(lisp)
                                client['source_sha256'] = hl.digest(lisp)
                            # Retain both the AO-lowering preparation and the
                            # exact original-directive client actually loaded.
                            hl.write_json(directory/'executed-manifest.json', prepared)
                            client = next(m for m in prepared['modules'] if m['id'] == plan['client'])
                            record['client_source_sha256'] = client['source_sha256']
                            postlude = ''
                            if subject == MINIMAL:
                                # A real unresolved domain must still fail.
                                # Keep the exact expected error out of stdout.
                                # HostedLinker.execute runs in the driver's directory.
                                log = json.dumps('expected-domain-error.txt')
                                if host == 'SBCL':
                                    postlude = '''(assert (handler-case
 (progn (|CCall| |G-domainHash!| (|CCall| |G-domainMakeDummy|)) nil)
 (error (condition)
  (with-open-file (out LOG :direction :output :if-exists :supersede :if-does-not-exist :create)
   (format out "~a~%" condition))
  (search "hash value read on incomplete domain" (princ-to-string condition)))))'''.replace('LOG', log)
                                else:
                                    postlude = '''(unless (catch #t
 (lambda () (|CCall| |G-domainHash!| (|CCall| |G-domainMakeDummy|)) #f)
 (lambda (key . arguments)
  (call-with-output-file LOG (lambda (out) (write (cons key arguments) out) (newline out)))
  (string-contains (format #f "~s" arguments) "hash value read on incomplete domain")))
 (error "incomplete domain hash guard was weakened"))'''.replace('LOG', log)
                            driver = linker.driver(prepared, directory, postlude)
                            if host == 'SBCL':
                                # Keep a cyclic domain value from overwhelming
                                # the original error when a regression fails.
                                driver.write_text('(setf *print-circle* t *print-level* 5 *print-length* 8)\n'+driver.read_text())
                            output = linker.execute(prepared, driver)
                            okay = output == expected+b'HOSTED INIT PASS\n'
                            check(name, okay, '' if okay else 'Actual program output differs; see execute.stdout')
                            record.update(status='PASS' if okay else 'FAIL',
                                          stdout_sha256=hashlib.sha256(output).hexdigest(),
                                          selected_members=[Path(m['ao']).name for m in plan['discovered'] if m['id'] in plan['selected']])
                        except (hl.LinkError, OSError, subprocess.SubprocessError) as error:
                            check(name, False, str(error))
                            record.update(status='FAIL', reason=str(error))
                    matrix.append(record)
                    (out/'matrix.json').write_text(json.dumps(matrix, indent=2)+'\n')
            (out/'commands.json').write_text(json.dumps(commands+linker.commands, indent=2)+'\n')
            if os.environ.get('ALDOR_TEST_VERBOSE') == '1':
                print(label+': '+str({s: sum(r['status'] == s for r in matrix if r['subject'] == subject and r['profile'] == profile)
                                     for s in ('PASS', 'FAIL', 'SKIP')}), flush=True)
    counts = {k: sum(v[k] for v in results.values()) for k in ('passed', 'failed', 'skipped', 'incomplete')}
    data = dict(results=results, counts=counts, matrix=matrix, commands=commands+linker.commands,
                compiler_sha256=hl.digest(root/'bin/aldor'), artifact_dir=str(out), cache_dir=str(linker.cache))
    data['selected_subjects']=args.case or list(SUBJECTS+CONTROLS+(MINIMAL,))
    data['deferred']=['full/stress hosted subject: '+s for s in SUBJECTS+CONTROLS+(MINIMAL,) if s not in data['selected_subjects']]
    text = json.dumps(data, indent=2)+'\n'
    (out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Hosted domain bootstrap: '+str(counts)+' artifacts '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__ == '__main__':
    raise SystemExit(main())
