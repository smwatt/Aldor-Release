#!/usr/bin/env python3
# testaldor-library-shadow.py: Retained generated AO must not replace an
# execution's real library unit.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Retained generated AO must not replace an execution's real library unit."""
import argparse,hashlib,json,os,pathlib,subprocess,tempfile


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=pathlib.Path);ap.add_argument('source_root',type=pathlib.Path)
    a=ap.parse_args();root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=pathlib.Path(tempfile.mkdtemp(prefix='testaldor-library-shadow-',dir=scratch))
    tests=src/'lib/axllib/test';env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    commands=[];results={}
    def check(name,ok):results[name]=dict(passed=int(ok),failed=int(not ok),skipped=0,incomplete=0)
    def run(label,argv,cwd=tests):
        argv=list(map(str,argv));p=subprocess.run(argv,cwd=cwd,env=env,capture_output=True,timeout=120)
        (out/(label+'.out')).write_bytes(p.stdout);(out/(label+'.err')).write_bytes(p.stderr)
        commands.append(dict(argv=argv,cwd=str(cwd),exit=p.returncode));return p
    # This is the actual original basic.as compilation contract. Its AO is
    # valid generation evidence, not authorization to replace libfoamlib's
    # separately built basic runtime provider during another test.
    p=run('original-basic-generation',[root/'bin/aldor','-O','-laxllib','-Fao','-R',out,'basic.as'])
    check('original-basic-generation',not p.returncode and not p.stdout+p.stderr and (out/'basic.ao').is_file())
    if (out/'basic.ao').is_file():
        before=hashlib.sha256((out/'basic.ao').read_bytes()).hexdigest()
        p=run('AO29-read',[root/'bin/aldor','-Q0','-Ffm='+str(out/'audit.fm'),out/'basic.ao'])
        check('valid-independent-AO29',not p.returncode and not p.stdout+p.stderr and (out/'audit.fm').read_bytes().lstrip().startswith(b'(Unit'))
        for kind,subject in [('testint','bug1235'),('testrun','bug1237')]:
            p=run(kind,[root/'toolbin/testaldor','-keep','-only',kind,'-outdir',out,'-refdir',tests.parent/'testout',tests/(subject+'.as')])
            check(kind+'/real-driver',not p.returncode and not p.stderr and b' ERROR' not in p.stdout and b' DIFFERENT' not in p.stdout and b' OK' in p.stdout)
            actual=out/(subject+'.out');expected=tests.parent/'testout'/(subject+'.out')
            check(kind+'/exact-original-output',actual.is_file() and actual.read_bytes()==expected.read_bytes())
        check('unrelated-generation-evidence-preserved',hashlib.sha256((out/'basic.ao').read_bytes()).hexdigest()==before)
        check('separate-execution-products',len(list(out.glob('execution-*')))>=2)
    counts={k:sum(r[k] for r in results.values()) for k in ('passed','failed','skipped','incomplete')}
    text=json.dumps(dict(results=results,counts=counts,commands=commands,artifact_dir=str(out)),indent=2)+'\n'
    (out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):pathlib.Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Testaldor library/output isolation: '+str(counts)+'; artifacts: '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
