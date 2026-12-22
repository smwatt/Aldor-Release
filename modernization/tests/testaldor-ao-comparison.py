#!/usr/bin/env python3
# testaldor-ao-comparison.py: Original generation/compile directives and AO
# decoder failure propagation.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Original generation/compile directives and AO decoder failure propagation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
from generated_output_diagnostics import generation_diagnostics_match
from native_test_toolchain import cc_command


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    args=ap.parse_args();root,src=args.build_root.resolve(),args.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='testaldor-ao-comparison-',dir=scratch))
    tests=src/'lib/axllib/test';refs=tests.parent/'testout';results={};commands=[]
    env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',
        PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    def check(name,okay,reason=''):
        results[name]=dict(passed=int(okay),failed=int(not okay),skipped=0,incomplete=0,reason=reason)
    def run(label,argv,work,cwd=None,overrides=None):
        argv=list(map(str,argv));e=dict(env);e.update(overrides or {})
        p=subprocess.run(argv,cwd=cwd or work,env=e,capture_output=True,timeout=180)
        (work/(label+'.stdout')).write_bytes(p.stdout);(work/(label+'.stderr')).write_bytes(p.stderr)
        commands.append(dict(argv=argv,cwd=str(cwd or work),environment=overrides or {},exit=p.returncode));return p
    harness=out/'testaldor';tool=src/'aldor/subcmd/testaldor'
    p=run('build-harness',[*cc_command(),'-std=c99','-pedantic-errors','-I'+str(src/'aldor/src'),
        tool/'testaldor.c',tool/'util.c','-o',harness],out)
    check('current-harness/C99',not p.returncode and not p.stdout and not p.stderr)
    if p.returncode:
        data=dict(results=results,counts=dict(passed=0,failed=1,skipped=0,incomplete=0),
                  commands=commands,artifact_dir=str(out))
        text=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(text)
        if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
        print('Testaldor AO comparison: harness compilation FAIL; artifacts '+str(out))
        return 1
    subjects=('hilbert0','matops','t619','forn4','t934','t1024','t1142')
    for mode in ('modern','historical'):
        flags=['-Qscalar-emit','-Qcfold-new','-Qpeep-new'] if mode=='modern' else [
            '-Qno-scalar-emit','-Qno-cfold-new','-Qno-peep-new']
        work=out/mode;work.mkdir()
        for subject in ('hilbert0','t619','t1024','t934'):
            folder=work/subject;folder.mkdir()
            p=run('source',[root/'bin/aldor','-R',folder,*(['-O'] if subject=='t934' else []),*flags,
                subject+'.as'],folder,tests)
            check(mode+'/'+subject+'/original-compile',p.returncode==0 and
                  generation_diagnostics_match(subject+'.as',p.stdout,p.stderr))
            ref=refs/(subject+'.ao');hist=refs/'profiles/historical'/ref.name
            if mode=='historical' and hist.exists():ref=hist
            check(mode+'/'+subject+'/literal-AO-reference',(folder/(subject+'.ao')).read_bytes()==ref.read_bytes())
        p=run('original-directives',[harness,'-nodiff','-keep','-oldaldor',root/'bin/aldor',
            '-refdir',refs,'-outdir',work,*[s+'.as' for s in subjects]],work,tests,
            dict(ALDORARGS=' '.join(flags),ALDOR_TEST_OPTIMIZER_PROFILE=mode))
        rows=re.findall(r'^>> (.+?): \((.+?)\) (.+)$',p.stdout.decode(),re.M)
        check(mode+'/original-harness/complete-and-quiet',p.returncode==0 and not p.stderr and
              len(rows)==12 and b'(Warning)' not in p.stdout)
        for name,kind,status in rows:
            check(mode+'/original-harness/'+name+'/'+kind,status in ('OK','(not identical) OK'),status)

    # A real generated AO reference with a corrupted magic value reproduces
    # the old stale-FOAM false PASS; the actual compiler must reject it.
    bad=out/'bad-reference';bad.mkdir()
    content=bytearray((refs/'t934.ao').read_bytes());content[0]^=255
    (bad/'t934.ao').write_bytes(content)
    work=out/'old-decoder-failure';work.mkdir()
    p=run('reject',[harness,'-keep','-only','testcomp','-oldaldor',root/'bin/aldor',
        '-refdir',bad,'-outdir',work,'t934.as'],work,tests)
    check('old-decoder-failure/nonzero-and-error',p.returncode!=0 and b'ERROR' in p.stdout and
          b'invalid or incompatible .ao library' in p.stdout)
    check('old-decoder-failure/no-stale-copy',not (work/'std-t934.fm').exists() and
          (work/'new-t934.fm').exists() and not (work/'t934.fm').exists())
    check('old-decoder-failure/retained-log',(work/'t934.fm.decode-old.log').is_file())

    # Inject child-stage failure (or successful exit without a result) while
    # forwarding genuine source compilation to the real installed compiler.
    for kind in ('new-decoder-failure','new-decoder-no-result','source-no-result','new-copy-failure'):
        work=out/kind;work.mkdir();bin_dir=work/'bin';bin_dir.mkdir();wrapper=bin_dir/'aldor'
        wrapper.write_text('#!/usr/bin/env python3\nimport os,sys\n'
            'if '+repr(kind=='source-no-result')+':\n print("expected source result absent")\n sys.exit(0)\n'
            'if '+repr(kind!='new-copy-failure')+' and "-F" in sys.argv and "fm" in sys.argv:\n'
            ' print("expected decoder result absent")\n sys.exit('+('7' if kind=='new-decoder-failure' else '0')+')\n'
            'os.execv('+repr(str(root/'bin/aldor'))+',['+repr(str(root/'bin/aldor'))+']+sys.argv[1:])\n')
        wrapper.chmod(0o755)
        (work/'t934.fm').write_text('stale FOAM must never become a decoded reference\n')
        if kind=='source-no-result':(work/'t934.ao').write_bytes(b'stale AO')
        if kind=='new-copy-failure':(work/'new-t934.fm').mkdir()
        p=run('reject',[harness,'-keep','-only','testcomp','-oldaldor',root/'bin/aldor',
            '-refdir',bad,'-outdir',work,'t934.as'],work,tests,
            dict(PATH=str(bin_dir)+os.pathsep+env['PATH']))
        check(kind+'/nonzero-and-error',p.returncode!=0 and bool(re.search(rb'(?m)^>> .+ERROR$',p.stdout)))
        check(kind+'/no-stale-copy',not (work/'std-t934.fm').exists() and
              ((work/'new-t934.fm').is_dir() if kind=='new-copy-failure' else not (work/'new-t934.fm').exists()))

    # Re-execute all actual compiler self-test scripts with this source-built
    # reporter, independently of the installed historical testaldor binary.
    selftests=src/'aldor/test'
    text=(selftests/'build.sh').read_text()
    scripts=shlex.split(re.search(r'OK_FILES=\((.*?)\)',text,re.S)[1])
    work=out/'compiler-selftests';work.mkdir()
    p=run('selftests',[harness,'-nodiff','-keep','-refdir',selftests.parent/'testout','-outdir',work,*scripts],work,selftests)
    rows=re.findall(r'^>> (.+?): \((.+?)\) (.+)$',p.stdout.decode(),re.M)
    check('current-harness/compiler-selftests/exit-and-count',p.returncode==0 and not p.stderr and len(rows)==len(scripts))
    for name,kind,status in rows:check('current-harness/compiler-selftests/'+name,status=='OK',status)
    counts={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped','incomplete')}
    data=dict(results=results,counts=counts,commands=commands,artifact_dir=str(out),
        harness_sha256=hashlib.sha256(harness.read_bytes()).hexdigest(),
        harness_source_sha256=hashlib.sha256((tool/'testaldor.c').read_bytes()).hexdigest(),
        scope='Actual original12 directives per profile, four literal AO pairs, corrupt-reference/decoder/no-output failure controls and current-reporter compiler self-tests. Other legacy AO references are not reconciled by this focused suite.')
    text=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Testaldor AO comparison: '+str(counts)+' artifacts '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
