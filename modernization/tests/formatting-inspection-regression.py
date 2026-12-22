#!/usr/bin/env python3
# formatting-inspection-regression.py: Exercise the real compiler
# inspector's allocated messages and EOF handling.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exercise the real compiler inspector's allocated messages and EOF handling."""
import argparse,json,os,re,subprocess,tempfile
from pathlib import Path


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);a=ap.parse_args()
    root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='formatting-inspection-',dir=scratch))
    results={};commands=[]
    name='missing_'+('identifier_'*1000)
    (out/'bad.as').write_text(name+';\n')
    for label,data in [('large-message','getcomsg\nquit\n'),('trimmed-commands','  getcomsg  \n  quit  \n'),('end-of-input','')]:
        argv=[str(root/'bin/aldor'),'-Minspect','-Mno-human','-Fao','bad.as']
        try:p=subprocess.run(argv,cwd=out,input=data.encode(),env=dict(os.environ,ALDORROOT=str(root),ALDORARGS=''),capture_output=True,timeout=30)
        except subprocess.TimeoutExpired as e:p=subprocess.CompletedProcess(argv,124,e.stdout or b'',(e.stderr or b'')+b'\nTIMEOUT\n')
        (out/(label+'.out')).write_bytes(p.stdout);(out/(label+'.err')).write_bytes(p.stderr);commands.append(dict(argv=argv,stdin=data,exit=p.returncode))
        # This is a real expected compiler-error test. Its retained diagnostic
        # must be complete, and failure must not turn into a crash/hang.
        text=(p.stdout+p.stderr).decode(errors='replace')
        okay=p.returncode==1 and not re.search(r'runtime error:|AddressSanitizer|UndefinedBehaviorSanitizer|TIMEOUT',text)
        if label!='end-of-input':okay=okay and '(getcomsg ' in text and name in text
        results[label]=dict(passed=int(okay),failed=int(not okay),skipped=0,incomplete=0)
    counts={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped','incomplete')};payload=dict(results=results,counts=counts,commands=commands,artifact_dir=str(out));text=json.dumps(payload,indent=2)+'\n';(out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Formatting inspector: '+str(counts)+'; artifacts: '+str(out));return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
