#!/usr/bin/env python3
# check-report.py: Synthetic report regression: compiler columns and
# censored-ratio safety.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Synthetic report regression: compiler columns and censored-ratio safety.

This contains no arithmetic measurements. Its outputs must never be merged
with measured samples.
"""
from pathlib import Path
import argparse, json, subprocess, sys

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--renderer',type=Path,default=Path(__file__).with_name('report-results.py'))
a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
source=out/'synthetic';source.mkdir(exist_ok=True)
(source/'load-qualification.json').write_text(json.dumps(dict(series='SYNTHETIC REPORT TEST; not performance data',quiet=True,limit=6)))
for name in ['complete','incomplete','censored']:
    w=source/'quick'/name;w.mkdir(parents=True,exist_ok=True)
    for provider,ns in [('historical',1000),('standard',100),('standard-1.5.4',80),('gmp-fresh',50)]:
        for i in range(4 if name=='incomplete'and provider=='standard-1.5.4'else 5):
            timeout=name=='censored'and provider=='historical'
            record=dict(name=name,provider=provider,family='public',op=0,bits=8,yBits=8,native64Digits=1,old16Digits=1,iterations=1,argv=['a']*7+['4'],exit=124 if timeout else 0,timingQualified=True,loadBefore=[0,0,0],loadAfter=[0,0,0])
            f=w/(provider+'-r'+str(i)+'.json');f.write_text(json.dumps(record))
            f.with_suffix('.out').write_text(''if timeout else'SAMPLE 0 1 '+str(ns)+' 0 0 0 0 0 0 -1\n')
subprocess.run([sys.executable,a.renderer,source,'--output',out/'report'],check=True)
text=(out/'report/compiler-curves.md').read_text()
complete=next(x for x in text.splitlines()if x.startswith('| complete |'))
incomplete=next(x for x in text.splitlines()if x.startswith('| incomplete |'))
censored=next(x for x in text.splitlines()if x.startswith('| censored |'))
assert '80.00 ns'in complete and'12.50× | 0.80× | 1.60×'in complete
assert'incomplete (4)'in incomplete and incomplete.endswith('| — | — | — |')
assert'>4 s batch (budget)'in censored and'| — | 0.80× | 1.60× |'in censored
(out/'results.json').write_text(json.dumps(dict(passCount=3,failCount=0,kind='synthetic report checks; no timed arithmetic'),indent=2)+'\n')
print('PASS 3 compiler report / incomplete / censoring controls')
