#!/usr/bin/env python3
# foam-build42-2-float-regression.py: Build42.2 public Float spacing: exact
# contract and unchanged numerical text.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build42.2 public Float spacing: exact contract and unchanged numerical text."""
import argparse,json,os,re,shutil,subprocess,tempfile
from pathlib import Path

def grouped(raw,spacing):
    if not spacing:return raw
    integer,fraction=raw.split('.',1);exponent=''
    if 'E' in fraction:
        fraction,exponent=fraction.split('E');exponent=' E '+exponent
    sign=''
    if integer.startswith('-'):sign,integer='-',integer[1:]
    groups=[]
    while len(integer)>spacing:groups.append(integer[-spacing:]);integer=integer[:-spacing]
    return sign+' '.join([integer,*groups[::-1]])+'.'+' '.join(fraction[i:i+spacing] for i in range(0,len(fraction),spacing))+exponent

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);a=ap.parse_args();root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='build42-2-float-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH']);results={};commands=[]
    def check(k,okay,n=1,why=''):results[k]=dict(passed=n if okay else 0,failed=int(not okay),skipped=0,reason=why)
    def run(label,argv,w):
        argv=list(map(str,argv));p=subprocess.run(argv,cwd=w,env=env,text=True,capture_output=True,timeout=180);(w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr);commands.append(dict(argv=argv,cwd=str(w),exit=p.returncode));return p
    convention='-Qno-musttail' if env.get('ALDOR_TOOLCHAIN')=='gcc' or env.get('ALDOR_CALLING_CONVENTION')=='legacy' else '-Qmusttail'
    observed={}
    for q in [0,3]:
        w=out/str(q);w.mkdir();shutil.copyfile(src/'modernization/tests/build42-2-float-spacing.as',w/'smoke.as')
        p=run('compile',[root/'bin/aldor','-Q'+str(q),convention,'-laxllib','-Fx=probe','smoke.as'],w);check(f'Q{q}/compile',p.returncode==0,(1),(p.stdout+p.stderr)[-1500:])
        if p.returncode:continue
        p=run('execute',[w/'probe'],w);check(f'Q{q}/execute',p.returncode==0,why=(p.stdout+p.stderr)[-1500:])
        if p.returncode:continue
        lines=p.stdout.splitlines();check(f'Q{q}/default-ten',bool(lines) and lines[0]=='DEFAULT|4 0000000000.0')
        values={}
        try:
            for line in lines[1:]:
                s,m,i,text=line.split('|',3);key=(int(s),int(m),int(i));assert key not in values;values[key]=text
            check(f'Q{q}/inventory',len(values)==840)
            for (s,m,i),text in values.items():check(f'Q{q}/mode{m}/spacing{s}/value{i}',text==grouped(values[0,m,i],s),why=text)
            observed[q]=p.stdout
        except (ValueError,AssertionError,KeyError) as ex:check(f'Q{q}/parse',False,why=str(ex))
        # Invalid group sizes must fail before allocation/index arithmetic.
        (w/'negative.as').write_text('#include "axllib"\nimport from Float, SingleInteger;\noutputSpacing(-1);\nprint << "UNEXPECTED-SPACING-RETURN" << newline;\n')
        p=run('negative-compile',[root/'bin/aldor','-Q'+str(q),convention,'-laxllib','-Fx=negative','negative.as'],w);check(f'Q{q}/negative-compile',p.returncode==0)
        if p.returncode==0:
            p=run('negative',[w/'negative'],w);check(f'Q{q}/negative-rejected','negative group size' in p.stdout+p.stderr and '(Aldor error) Halt' in p.stdout+p.stderr and 'UNEXPECTED-SPACING-RETURN' not in p.stdout+p.stderr)
    check('Q0-Q3/exact-output',set(observed)=={0,3} and observed.get(0)==observed.get(3))
    counts={k:sum(r[k] for r in results.values()) for k in ['passed','failed','skipped']};data=dict(step='Build42.2/B',counts=counts,results=results,commands=commands,artifact=str(out),scope='Focused public Float interface; full four-way rebuild not accepted here')
    encoded=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Build42.2 float',counts,'artifacts',out);return int(bool(counts['failed']))
if __name__=='__main__':raise SystemExit(main())
