#!/usr/bin/env python3
# datatype-box.py: Internal typed Box carrier: separate transport, exact
# bits, Generic, Partial and GC.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Internal typed Box carrier: separate transport, exact bits, Generic, Partial and GC."""
# Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from native_test_toolchain import cc_command, cxx_command
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from process_runner import run_bounded


def main():
    root, src = (Path(x).resolve() for x in sys.argv[1:3])
    if sys.argv[3:]: raise ValueError('unexpected Box carrier arguments')
    fixtures = src/'modernization/tests/datatype-box'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='datatype-box-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='',
               PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    results, commands = {}, []

    def check(label, okay, count=1):
        if label in results: raise ValueError('duplicate result '+label)
        results[label] = dict(passed=count if okay else 0, failed=int(not okay), skipped=0, incomplete=0)
        if not okay: print('FAIL: '+label, flush=True)
        return okay

    def run(work, label, argv):
        argv = list(map(str, argv))
        try:
            p = run_bounded(argv, cwd=work, env=env, timeout=90)
        except subprocess.TimeoutExpired as error:
            p = subprocess.CompletedProcess(argv, 124, error.output or b'', error.stderr or b'timeout')
        except OSError as error:
            p = subprocess.CompletedProcess(argv, 125, b'', str(error).encode())
        (work/(label+'.out')).write_bytes(p.stdout)
        (work/(label+'.err')).write_bytes(p.stderr)
        commands.append(dict(cwd=str(work), argv=argv, exit=p.returncode))
        return p

    def quiet(p): return p.returncode == 0 and not p.stdout and not p.stderr

    def finish():
        totals={k:sum(r[f] for r in results.values()) for k,f in
                [('PASS','passed'),('FAIL','failed'),('SKIP','skipped'),('INCOMPLETE','incomplete')]}
        text=json.dumps(dict(results=results, totals=totals, commands=commands, artifact_dir=str(out),
            products={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in
                      ['bin/aldor','lib/libfoam.a','lib/libaxllib.al','lib/libaxllib.a','lib/libaldorstd.al','lib/libaldorstd.a']}), indent=2)+'\n'
        (out/'results.json').write_text(text)
        if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
            Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
        print('Box DataType: '+' '.join('%s=%d'%i for i in totals.items()))
        print('Artifacts: '+str(out))
        return int(totals['FAIL'] != 0 or totals['INCOMPLETE'] != 0)

    p=run(out,'profile',['nm','-g',root/'lib/libfoam.a'])
    profiles=set(re.findall(rb'\b_?fiBoxInt32_(LoBox|NanBoxU48)\b',p.stdout))
    if not check('runtime/profile',p.returncode==0 and len(profiles)==1): return finish()
    box='-DFOAM_BOX_REP='+('1' if profiles=={b'LoBox'} else '2')
    expected=b'BOX-CARRIER PASS 175 REF 45\n'
    for q in (0,3):
        work=out/('Q'+str(q)); work.mkdir()
        def compile_c(stem):
            p=run(work,stem+'-compile',cc_command()+['-std=c99','-pedantic-errors','-O'+str(0 if q==0 else 2),
                  box,'-DEXPECT_WRAPPER_ZERO='+str(int(q==3)),'-I'+str(root/'include'),'-c',stem+'.c'])
            return check('Q%d/%s/C99'%(q,stem),quiet(p))
        for stem in ('boxvalue','boxaccess','boxref','boxround','raw-call'):
            shutil.copyfile(fixtures/(stem+'.as'),work/(stem+'.as'))
            p=run(work,stem+'-generate',[root/'bin/aldor','-Q'+str(q),'-Qno-inline','-Wcheck','-Fao','-Ffm','-Fc',stem+'.as'])
            if not check('Q%d/%s/generate'%(q,stem),quiet(p)): return finish()
            if not compile_c(stem): return finish()
        code=(work/'boxround.c').read_text()
        names={}
        for name in ('roundBox','roundGeneric','roundPartial','boxAdapt','boxExtract'):
            found=re.findall(r'^extern FiClos (G_\w*boxround__'+name+r'\w*);',code,re.M)
            if not check('Q%d/%s/closure'%(q,name),len(found)==1): return finish()
            names[name]=found[0]
        modules=re.findall(r'^extern FiClos (G_\w+_boxround);',code,re.M)
        if not check('Q%d/initializer'%q,len(modules)==1): return finish()
        names['module']=modules[0]
        driver=(fixtures/'driver.c.in').read_text().replace('DECLS','\n'.join('extern FiClos '+s+';' for s in names.values()))
        for key,name in [('MODULE','module'),('ADAPT','boxAdapt'),('EXTRACT','boxExtract'),('ROUND','roundBox'),('GENERIC','roundGeneric'),('PARTIAL','roundPartial')]:
            driver=driver.replace(key,names[name])
        (work/'driver.c').write_text(driver)
        if not compile_c('driver'): return finish()
        p=run(work,'native-link',cxx_command()+[s+'.o' for s in ('boxvalue','boxaccess','boxround','driver')]+
              [root/'lib/libaldorstd.a',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','native'])
        if not check('Q%d/native/link'%q,quiet(p)): return finish()
        p=run(work,'native-values',[work/'native'])
        observed=re.fullmatch(rb'BOX-NATIVE PASS checks=(\d+) transport_bytes=(\d+) direct_bytes=0 partial_bytes=(\d+) gc_cycles=5\n',p.stdout)
        if not check('Q%d/native'%q,p.returncode==0 and observed is not None and not p.stderr): return finish()
        check('Q%d/native/assertions'%q,True,int(observed[1]))
        results['Q%d/native'%q].update(wrapper_bytes=int(observed[2]),direct_bytes=0,partial_bytes=int(observed[3]))
        consumer=work/'consumer'; consumer.mkdir()
        for stem in ('boxvalue','boxaccess','boxref'):
            for ext in ('ao','o'): shutil.copyfile(work/(stem+'.'+ext),consumer/(stem+'.'+ext))
        p=run(consumer,'AO-archive',[root/'bin/uniar','r','libboxprobe.al','boxvalue.ao','boxaccess.ao','boxref.ao'])
        if not check('Q%d/source/AO-archive'%q,quiet(p)): return finish()
        p=run(consumer,'native-archive',['ar','rcs','libboxprobe.a','boxvalue.o','boxaccess.o','boxref.o'])
        if not check('Q%d/source/native-archive'%q,quiet(p)): return finish()
        for stem,diagnostic in [('bad-ordinary','did not match any possible parameter type'),('bad-nominal','requires an expression of type')]:
            shutil.copyfile(fixtures/(stem+'.as'),consumer/(stem+'.as'))
            p=run(consumer,stem,[root/'bin/aldor','-Q'+str(q),'-Wcheck','-Fao',stem+'.as'])
            check('Q%d/%s/reject'%(q,stem),0<p.returncode<124 and diagnostic.encode() in p.stdout+p.stderr and b'Program fault' not in p.stdout+p.stderr)
        # Normal compiler executable setup supplies the real RuntimeError path.
        for forced in (False,True):
            text=(fixtures/'boxclient.as').read_text()
            if forced: text=text.replace('for n in -17..17 repeat {','verify(false);\nfor n in -17..17 repeat {')
            directory=consumer/('false' if forced else 'positive'); directory.mkdir()
            for pth in consumer.glob('*'):
                if pth.is_file() and pth.suffix in ('.ao','.al','.a'): shutil.copyfile(pth,directory/pth.name)
            (directory/'execution.as').write_text(text)
            for mode in ('native','interpreter'):
                label='Q%d/%s/%s'%(q,directory.name,mode)
                argv=[root/'bin/aldor','-Q'+str(q),'-Wcheck']
                if mode=='native':
                    p=run(directory,'compile-native',argv+['-Ccc='+cc_command()[0],'-Cargs='+__import__('shlex').join(cc_command()[1:]+['-std=c99','-pedantic-errors',box]),'-Fx=execute','-lboxprobe','-laldorstd','-laxllib','execution.as'])
                    if not check(label+'/compile',quiet(p)): return finish()
                    p=run(directory,'execute-native',[directory/'execute'])
                else:
                    (directory/'execution.ao').unlink(missing_ok=True)
                    p=run(directory,'execute-interpreter',argv+['-Ginterp','execution.as'])
                okay=(p.returncode==0 and p.stdout==expected and not p.stderr) if not forced else (
                    0<=p.returncode<124 and b'Box carrier value mismatch' in p.stdout+p.stderr and b'BOX-CARRIER PASS' not in p.stdout+p.stderr)
                check(label,okay)
                if okay and not forced: check(label+'/assertions',True,220)
    return finish()


if __name__=='__main__': raise SystemExit(main())
