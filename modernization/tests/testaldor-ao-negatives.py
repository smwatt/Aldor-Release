#!/usr/bin/env python3
# testaldor-ao-negatives.py: Real comparator controls: binary bytes,
# metadata, decoding and stale results.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Real comparator controls: binary bytes, metadata, decoding and stale results."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from axllib_ao_contracts import digest, metadata_variant, PROFILES
from native_test_toolchain import cc_command


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='testaldor-ao-negatives-', dir=scratch))
    source = out/'source'
    source.mkdir()
    original = '--> testcomp\n#include "axllib.as"\nexport answer: () -> SingleInteger;\nanswer(): SingleInteger == 42;\n'
    (source/'smoke.as').write_text(original)
    results, commands = {}, []
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='',
               PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])

    def check(name, okay, reason=''):
        results[name] = dict(passed=int(okay), failed=int(not okay), skipped=0, incomplete=0, reason=reason)

    def run(name, argv, work, cwd=source, changes=None):
        argv = list(map(str, argv))
        p = subprocess.run(argv, cwd=cwd, env=dict(env, **(changes or {})),
                           capture_output=True, timeout=90)
        (work/(name+'.stdout')).write_bytes(p.stdout)
        (work/(name+'.stderr')).write_bytes(p.stderr)
        commands.append(dict(argv=argv, cwd=str(cwd), environment=changes or {}, exit=p.returncode))
        return p

    tool = src/'aldor/subcmd/testaldor'
    harness = out/'testaldor'
    p = run('build', [*cc_command(), '-std=c99', '-pedantic-errors', '-I'+str(src/'aldor/src'),
                      tool/'testaldor.c', tool/'util.c', '-o', harness], out)
    check('harness/strict-C99', not p.returncode and not p.stderr)
    refgen = out/'reference-generation'
    refgen.mkdir()
    p = run('generate', [root/'bin/aldor', '-R', refgen, 'smoke.as'], refgen)
    check('real-reference/generation', not p.returncode and not p.stdout and not p.stderr)
    reference = (refgen/'smoke.ao').read_bytes()

    for kind in ('exact', 'different-program', 'metadata-only', 'CR-byte', 'corrupt',
                 'obsolete', 'missing-reference', 'source-failure', 'source-no-result',
                 'exact-decode-failure', 'exact-decode-no-result', 'old-decode-failure',
                 'exact-decode-malformed', 'old-decode-malformed',
                 'retained-copy-failure', 'missing-source'):
        work = out/kind
        work.mkdir()
        refs = work/'refs'
        refs.mkdir()
        (source/'smoke.as').write_text(original.replace('42;', '43;') if kind == 'different-program' else original)
        content = reference
        if kind == 'metadata-only':
            content = metadata_variant(content, b'smoke', b'xmoke')
        elif kind == 'CR-byte':
            content += b'\r'
        elif kind == 'corrupt':
            content = b'X'+content[1:]
        elif kind == 'obsolete':
            # Exact original b50a66cb::axllib/testout/1test.ao, independently
            # decoded/audited by the retained 1.5.0 compiler with its v1 frame.
            content = (src/'modernization/tests/testaldor-legacy-ao28.ao').read_bytes()
        if kind != 'missing-reference':
            (refs/'smoke.ao').write_bytes(content)
        (work/'smoke.fm').write_text('stale intermediate must not be reused\n')
        (work/'std-smoke.fm').write_text('stale retained reference must not be reused\n')
        (work/'new-smoke.fm').write_text('stale retained new result must not be reused\n')
        overrides = {}
        old_decoder = root/'bin/aldor'
        if kind in ('source-failure','source-no-result','exact-decode-failure','exact-decode-no-result','old-decode-failure','exact-decode-malformed','old-decode-malformed'):
            wrapper_dir = work/'bin'
            wrapper_dir.mkdir()
            wrapper = wrapper_dir/'aldor'
            wrapper.write_text('#!/usr/bin/env python3\nimport os,sys\nfrom pathlib import Path\n'
                'kind='+repr(kind)+'\n'
                'decode=any(x.startswith("-Ffm") for x in sys.argv) or ("-F" in sys.argv and "fm" in sys.argv)\n'
                'if (kind.startswith("old-decode-") or kind.startswith("exact-decode-")) and decode and kind.endswith("malformed"):\n'
                ' (Path(sys.argv[sys.argv.index("-R")+1])/"smoke.fm").write_text("(Set (SInt 1) (SInt 2))\\n")\n'
                ' sys.exit(0)\n'
                'if kind=="old-decode-failure" or (kind.startswith("source-") and not decode) or (kind.startswith("exact-decode-") and decode):\n'
                ' print("EXPECTED child-stage rejection or absent result")\n'
                ' sys.exit(0 if kind.endswith("no-result") else 7)\n'
                'os.execv('+repr(str(root/'bin/aldor'))+',['+repr(str(root/'bin/aldor'))+']+sys.argv[1:])\n')
            wrapper.chmod(0o755)
            if kind.startswith('old-decode-'):
                old_decoder = wrapper
                (refs/'smoke.ao').write_bytes(metadata_variant(reference,b'smoke',b'xmoke'))
            else:
                overrides['PATH'] = str(wrapper_dir)+os.pathsep+env['PATH']
            (work/'smoke.ao').write_bytes(reference)
        if kind == 'retained-copy-failure':
            (work/'new-smoke.fm').unlink()
            (work/'new-smoke.fm').mkdir()
            (refs/'smoke.ao').write_bytes(metadata_variant(reference,b'smoke',b'xmoke'))
        requested = 'missing.as' if kind == 'missing-source' else 'smoke.as'
        p = run('compare', [harness, '-only', 'testcomp', '-keep', '-nodiff', '-oldaldor', old_decoder,
                 '-refdir', refs, '-outdir', work, requested], work, changes=overrides)
        statuses = re.findall(rb'^>> .*?\) (.*)$', p.stdout, re.M)
        if kind == 'exact':
            okay = p.returncode == 0 and statuses == [b'OK']
        elif kind in ('different-program','metadata-only','CR-byte'):
            okay = p.returncode != 0 and statuses == [b'(not identical) DIFFERENT']
        else:
            okay = p.returncode != 0 and len(statuses)==1 and b'ERROR' in statuses[0]
        check(kind+'/status-and-exit', okay, p.stdout.decode('utf8','replace') if not okay else '')
        if kind in ('old-decode-failure','old-decode-malformed','corrupt','obsolete','missing-reference'):
            check(kind+'/no-stale-reference', not (work/'std-smoke.fm').exists())
        if kind in ('source-failure','source-no-result'):
            check(kind+'/no-stale-AO', not (work/'smoke.ao').exists())
        if kind in ('exact-decode-failure','exact-decode-no-result'):
            check(kind+'/no-stale-FOAM', not (work/'smoke.fm').exists())
        if kind == 'metadata-only':
            check(kind+'/identical-FOAM-still-differs', (work/'std-smoke.fm').read_bytes()==(work/'new-smoke.fm').read_bytes())

    tests = src/'lib/axllib/test'
    for mode, flags, expected in [('historical',PROFILES['modern'],b'DIFFERENT'), ('invalid-profile',PROFILES['modern'],b'Unknown optimizer reference profile')]:
        work = out/mode
        work.mkdir()
        p = run('compare', [harness,'-only','testcomp','-nodiff','-keep','-refdir',tests.parent/'testout',
                           '-outdir',work,'t1024.as'], work, cwd=tests,
                changes=dict(ALDORARGS=' '.join(flags),ALDOR_TEST_OPTIMIZER_PROFILE=mode))
        check(mode+'/cannot-pass', p.returncode!=0 and expected in p.stdout+p.stderr)
    data = dict(results=results, commands=commands, artifact_dir=str(out),
                harness_sha256=digest(harness), source_sha256=digest(tool/'testaldor.c'))
    data['counts'] = {k:sum(r[k] for r in results.values()) for k in ('passed','failed','skipped','incomplete')}
    encoded = json.dumps(data,indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('AO comparator controls: '+str(data['counts'])+' artifacts '+str(out))
    return int(bool(data['counts']['failed']))


if __name__ == '__main__':
    raise SystemExit(main())
