#!/usr/bin/env python3
# response-file-driver.py: Response option regression must isolate its
# inputs and retain child failures.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Response option regression must isolate its inputs and retain child failures."""
import argparse,json,os,pathlib,subprocess,sys,tempfile


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=pathlib.Path);ap.add_argument('source_root',type=pathlib.Path)
    a=ap.parse_args();root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=pathlib.Path(tempfile.mkdtemp(prefix='response-file-driver-',dir=scratch))
    tests=src/'lib/axllib/test';results={};commands=[]
    def check(name,ok):results[name]=dict(passed=int(ok),failed=int(not ok),skipped=0,incomplete=0)
    def run(label,extra):
        work=out/label;work.mkdir()
        e=dict(os.environ,ALDORROOT=str(root),TMPDIR=str(work),PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH']);e.update(extra)
        argv=['sh',str(tests/'respfile.sh')]
        p=subprocess.run(argv,cwd=tests,env=e,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120)
        (work/'stdout-stderr.log').write_bytes(p.stdout);commands.append(dict(argv=argv,cwd=str(tests),exit=p.returncode,environment_overrides=extra,TMPDIR=str(work)))
        return p
    p=run('hostile-inherited-options',dict(ALDORARGS='-DROOT_OPTIONS_MUST_NOT_LEAK'))
    check('original-script-succeeds',p.returncode==0)
    check('exact-original-response-reference',p.stdout==(tests.parent/'testout/respfile.shR').read_bytes())
    shim=out/'fault-injection';shim.mkdir();wrapper=shim/'aldor'
    wrapper.write_text('#!'+sys.executable+'\n'+'''import os,subprocess,sys
p=subprocess.run([os.environ['REAL_RESPONSE_ALDOR'],*sys.argv[1:]])
sys.exit(23 if p.returncode==0 and '-Grun' in sys.argv else p.returncode)
''');wrapper.chmod(0o755)
    p=run('native-child-nonzero',dict(ALDORARGS='',REAL_RESPONSE_ALDOR=str(root/'bin/aldor'),PATH=str(shim)+os.pathsep+str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH']))
    check('real-native-child-nonzero-propagates',p.returncode==23)
    counts={k:sum(r[k] for r in results.values()) for k in ('passed','failed','skipped','incomplete')}
    text=json.dumps(dict(results=results,counts=counts,commands=commands,artifact_dir=str(out)),indent=2)+'\n';(out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):pathlib.Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Response file driver: '+str(counts)+'; artifacts: '+str(out));return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
