# check.py: Short installed-AldorStd acceptance; exact output and failure
# propagation.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Short installed-AldorStd acceptance; exact output and failure propagation."""
from pathlib import Path
import argparse,json,os,re,shutil,subprocess,time
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--comprehensive',action='store_true');a=p.parse_args()
base=Path(__file__).resolve().parent.parent;root=a.root.resolve()
out=Path(os.environ.get('ALDOR_TEST_OUTPUT_ROOT',root/'testout'))/'lib/aldorstd';out.mkdir(parents=True,exist_ok=True)
for previous in ['results.json','results.tsv','BLOCKED']:
    (out/previous).unlink(missing_ok=True)
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'],PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(out/'tmp'))
Path(env['TMPDIR']).mkdir(exist_ok=True);commands=[];rows=[];checks=0
cc=os.environ.get('HOST_CC',os.environ.get('CC','cc'))
def run(w,label,args,extra=None):
    # Each sum driver forces collections before and after every case.
    # Allow two installed profiles or one decoded profile plus setup.
    timeout = 120
    if os.sys.platform in ('darwin', 'cygwin') and os.uname().machine == 'x86_64':
        if label == 'foundation' and os.sys.platform == 'cygwin':
            timeout = 600
        elif label == 'sum-regression':
            timeout = 2700
        elif label == 'sum-poison':
            timeout = 2100
    r = subprocess.run(list(map(str, args)), cwd=w, env=dict(env, **(extra or {})),
                       text=True, capture_output=True, timeout=timeout)
    (w/(label+'.out')).write_text(r.stdout);(w/(label+'.err')).write_text(r.stderr)
    commands.append(dict(cwd=str(w),argv=list(map(str,args)),exit=r.returncode))
    (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    if r.returncode:raise RuntimeError(label+': '+r.stdout+r.stderr)
    return r
try:
    assert(root/'lib/libaldorstd.al').is_file()
    for registration in json.loads((base/'test/registrations.json').read_text()):
        q=int(registration['variant'][1:])
        start=time.monotonic();w=out/('Q'+str(q));w.mkdir(exist_ok=True)
        # Exact original AS1 cold-initialization referral, in a fresh process.
        shutil.copyfile(base/'test/cold-integer.as',w/'cold-integer.as')
        run(w,'cold-compile',[root/'bin/aldor','-laldorstd','-laxllib','-Q'+str(q),'-Fao','-Fc','-Ffm','-Fx=cold-integer','cold-integer.as'])
        cold=run(w,'cold-execute',[w/'cold-integer'])
        assert cold.stdout==str(123456789012345678901234567890**2)+'\n' and not cold.stderr,(q,cold.stdout,cold.stderr)
        cold_sums=0
        for domain in ['integer','natural']:
            binary='cold-sum-'+domain
            cold_work=w/(binary+'-work');cold_work.mkdir(exist_ok=True)
            shutil.copyfile(base/'test/cold-sum.as',cold_work/'cold-sum.as')
            run(cold_work,binary+'-compile',[root/'bin/aldor','-laldorstd','-laxllib',
                '-Q'+str(q),*(['-DARITH_NATURAL']if domain=='natural'else[]),
                '-Fao','-Fc','-Fx='+binary,'cold-sum.as'])
            observed=run(cold_work,binary+'-execute',[cold_work/binary])
            word=(1<<64)-1
            assert observed.stdout==f'{2*word}\n{3*word}\n{word}\n{word}\n' and not observed.stderr,(q,domain,observed.stdout,observed.stderr)
            cold_sums+=1
        cold_quotients=0
        for domain in ['integer','natural']:
            binary='cold-quotient-'+domain
            cold_work=w/(binary+'-work');cold_work.mkdir(exist_ok=True)
            shutil.copyfile(base/'test/cold-quotient.as',cold_work/'cold-quotient.as')
            run(cold_work,binary+'-compile',[root/'bin/aldor','-laldorstd','-laxllib',
                '-Q'+str(q),*(['-DARITH_NATURAL']if domain=='natural'else[]),
                '-Fao','-Fc','-Fx='+binary,'cold-quotient.as'])
            observed=run(cold_work,binary+'-execute',[cold_work/binary])
            word=(1<<64)-1
            assert observed.stdout==f'{word//7}\n{word%7}\n{word}\n7\n' and not observed.stderr,(q,domain,observed.stdout,observed.stderr)
            cold_quotients+=1
        shutil.copyfile(base/'test/installed.as',w/'installed.as')
        run(w,'control',[cc,'-std=c99','-O2','-I'+str(root/'include'),'-c',base/'test/installed-control.c','-o','control.o'])
        run(w,'compile',[root/'bin/aldor','-laldorstd','-laxllib','-Q'+str(q),'-Fao','-Fc','-Ffm','-Fx=installed','installed.as','control.o'])
        total=1+cold_sums+cold_quotients
        for seed in [3,17]:
            r=run(w,'value-'+str(seed),[w/'installed'],dict(AS1_MODE='0',AS1_SEED=str(seed)))
            m=re.fullmatch(r'VALUE ([0-9]+)\nPASS AldorStd installed ([0-9]+)\n',r.stdout)
            assert m and not r.stderr,(q,r.stdout,r.stderr)
            assert int(m[1])==seed*seed+seed+1;total+=int(m[2])+1
        errors=['Integer: division by zero','Natural: negative conversion','Invalid radix base','Invalid radix digit','Integer: bit count exceeds native width','NewArray: capacity too large','Integer: even root of negative value','Integer: inverse does not exist']
        for mode,msg in enumerate(errors,1):
            r=run(w,'error-'+str(mode),[w/'installed'],dict(AS1_MODE=str(mode)))
            # RuntimeError is deliberately uncaught in these subprocesses.
            assert r.stdout.splitlines()==[msg,'Unhandled Exception: RuntimeError(??)','(Aldor error) Halt'] and not r.stderr,(mode,msg,r.stdout,r.stderr)
            total+=1
        shutil.copyfile(base/'test/native-width.as',w/'native-width.as')
        run(w,'native-width-compile',[root/'bin/aldor','-laldorstd','-laxllib',
            '-Q'+str(q),'-Fao','-Fc','-Fx=native-width','native-width.as'])
        native=run(w,'native-width-execute',[w/'native-width'])
        observed=re.fullmatch(r'REP1 NATIVE-WIDTH PASS ([0-9]+)\n',native.stdout)
        assert observed and not native.stderr,(native.stdout,native.stderr)
        total+=int(observed[1])
        for generic_case in ['generic-entry','generic-public']:
            shutil.copyfile(base/'test'/(generic_case+'.as'),w/(generic_case+'.as'))
            run(w,generic_case+'-compile',[root/'bin/aldor','-laldorstd','-laxllib',
                '-Q'+str(q),'-Qno-del-assert','-Fao','-Fc','-Fx='+generic_case,generic_case+'.as'])
            generic=run(w,generic_case+'-native',[w/generic_case])
            generic_count=re.fullmatch(r'GENERIC-(?:ENTRY|PUBLIC) PASS ([0-9]+)\n',generic.stdout)
            assert generic_count and not generic.stderr,(generic.stdout,generic.stderr)
            generic_work=w/(generic_case+'-interpreter');generic_work.mkdir(exist_ok=True)
            shutil.copyfile(w/(generic_case+'.ao'),generic_work/(generic_case+'.ao'))
            generic_interp=run(generic_work,'execute',[root/'bin/aldor',
                '-Ginterp','-laldorstd','-laxllib',generic_case+'.ao'])
            assert generic_interp.stdout==generic.stdout and not generic_interp.stderr,(generic_interp.stdout,generic_interp.stderr)
            total+=2*int(generic_count[1])
        interpreter=w/'native-width-interpreter';interpreter.mkdir(exist_ok=True)
        shutil.copyfile(w/'native-width.ao',interpreter/'native-width.ao')
        interpreted=run(interpreter,'execute',[root/'bin/aldor','-Ginterp',
            '-laldorstd','-laxllib','native-width.ao'])
        assert interpreted.stdout==native.stdout and not interpreted.stderr,(interpreted.stdout,interpreted.stderr)
        total+=int(observed[1])
        for kind in ['signed','unsigned','digit','extent']:
            fixture='native-width-bad-'+kind+'.as'
            shutil.copyfile(base/'test'/fixture,w/fixture)
            rejected=subprocess.run([str(root/'bin/aldor'),'-laldorstd','-laxllib',
                '-Q'+str(q),'-Fao',fixture],cwd=w,env=env,text=True,capture_output=True,timeout=120)
            (w/('native-width-bad-'+kind+'.out')).write_text(rejected.stdout)
            (w/('native-width-bad-'+kind+'.err')).write_text(rejected.stderr)
            commands.append(dict(cwd=str(w),argv=rejected.args,exit=rejected.returncode))
            assert rejected.returncode and '(Error)' in rejected.stdout+rejected.stderr,(kind,rejected.stdout,rejected.stderr)
            assert 'No meaning' not in rejected.stdout+rejected.stderr,(kind,'missing interface is not nominal rejection')
            total+=1
        if q==3:
            # These real provider compilations caught eleven diagnostics that
            # installed-client tests alone cannot observe.
            for module in ['modular','ntt-field','reciprocal-division']:
                r=run(w,'provider-'+module,[root/'bin/aldor','-Mno-mactext','-M2',
                    '-laldorstd','-laxllib','-Q3','-Fao',base/'src/arithmetic'/(module+'.as')])
                assert not r.stdout and not r.stderr,(module,r.stdout,r.stderr)
                total+=1
            run(w,'distribution-orchestration',[os.sys.executable,base/'test/distribution.py','--output',out/'orchestration'])
            total+=json.loads((out/'orchestration/results.json').read_text())['passCount']
            run(w,'foundation',[os.sys.executable,base/'test/foundation.py','--root',root,'--output',out/'foundation','--cc',cc,'--variants','Q3','--quick'])
            total+=json.loads((out/'foundation/results.json').read_text())['passCount']
        rows.append(dict(case='installed-public',configuration='Q'+str(q),seconds=time.monotonic()-start,status='OK',checks=total));checks+=total
        print('PASS AldorStd installed Q'+str(q),total,'checks',flush=True)
    run(out,'private-build-guards',[os.sys.executable,base/'test/private-build-guards.py',
        '--root',root,'--output',out/'private-build-guards'])
    guards=json.loads((out/'private-build-guards/results.json').read_text())
    if guards['failCount'] or guards['skipCount']:
        raise RuntimeError('Private-library output guards failed')
    rows.append(dict(case='private-build-guards',configuration='installed',seconds=0,
                     status='OK',checks=guards['passCount']))
    checks+=guards['passCount']
    run(out,'sum-regression',[os.sys.executable,base/'test/sum-regression.py',
        '--root',root,'--output',out/'sums','--cc',cc,'--runtime-allocation'])
    sums=json.loads((out/'sums/results.json').read_text())
    if sums['failCount'] or sums['skipCount']:
        raise RuntimeError('Required sum regression did not complete successfully')
    rows.append(dict(case='sum-regression',configuration='Q0/Q3',seconds=0,
                     status='OK',checks=sums['passCount']))
    checks+=sums['passCount']
    run(out,'sum-poison',[os.sys.executable,base/'test/sum-regression.py',
        '--root',root,'--output',out/'sum-poison','--cc',cc,
        '--variants','Q3','--poison-scalar','0xa5','--collect-scalar'])
    poison=json.loads((out/'sum-poison/results.json').read_text())
    if poison['failCount'] or poison['skipCount']:
        raise RuntimeError('Required scalar-poison regression did not complete successfully')
    rows.append(dict(case='sum-poison',configuration='Q3 decoded installed Core, poison + allocation GC',seconds=0,
                     status='OK',checks=poison['passCount']))
    checks+=poison['passCount']
    run(out,'prepared-division',[os.sys.executable,base/'test/installed-division.py',
        '--root',root,'--output',out/'prepared-division','--cc',cc,'--variants','Q3'])
    division=json.loads((out/'prepared-division/results.json').read_text())
    if division['failCount'] or division['skipCount']:
        raise RuntimeError('Required prepared division did not complete successfully')
    rows.append(dict(case='prepared-division',configuration='Q3 installed, generic/local, poison + GC',seconds=0,
                     status='OK',checks=division['passCount']))
    checks+=division['passCount']
    run(out,'lib1-foundations',[os.sys.executable,base/'test/lib1-foundations.py',
        '--root',root,'--output',out/'lib1-foundations'])
    lib1=json.loads((out/'lib1-foundations/results.json').read_text())
    if lib1['failCount'] or lib1['skipCount']:
        raise RuntimeError('Required LIB1 foundations did not complete successfully')
    rows.append(dict(case='lib1-foundations',configuration='Q0/Q3',seconds=0,
                     status='OK',checks=lib1['passCount']))
    checks+=lib1['passCount']
    run(out,'closed-ranges',[os.sys.executable,base/'test/closed-ranges.py',
        '--root',root,'--output',out/'closed-ranges'])
    ranges=json.loads((out/'closed-ranges/results.json').read_text())
    if ranges['failCount'] or ranges['skipCount']:
        raise RuntimeError('Required installed ClosedRange checks failed')
    rows.append(dict(case='closed-ranges',configuration='Q0/Q3',seconds=0,
                     status='OK',checks=ranges['passCount']))
    checks+=ranges['passCount']
    (out/'results.json').write_text(json.dumps(dict(passCount=checks,failCount=0,skipCount=0,rows=rows,commands=commands),indent=2)+'\n')
    (out/'results.tsv').write_text('suite\tvariant\ttest\tstatus\treference\tactual\n'+''.join(f"aldorstd\t{r['configuration']}\t{r['case']}\t{r['status']}\t-\tresults.json\n"for r in rows))
    print(f'AldorStd: PASS={checks} FAIL=0 SKIP=0; installed archive, Q0/Q3, errors and GC retention')
    if a.comprehensive:
        subprocess.run([os.sys.executable,base/'test/foundation.py','--root',root,'--output',out/'foundation-comprehensive','--cc',cc,'--capabilities'],env=env,check=True)
        subprocess.run([os.sys.executable,base/'test/comprehensive.py','--root',root],env=env,check=True)
        subprocess.run([os.sys.executable,base/'test/installed-algorithms.py','--root',root,'--output',out/'prepared'],env=env,check=True)
        subprocess.run([os.sys.executable,base/'test/installed-clients.py','--root',root,'--output',out/'clients','--poison-scalar','0xa5'],env=env,check=True)
except Exception as ex:
    rows.append(dict(case='acceptance',configuration='installed',seconds=0,status='ERROR',checks=0))
    (out/'results.json').write_text(json.dumps(dict(passCount=checks,failCount=1,skipCount=0,rows=rows,error=str(ex),commands=commands),indent=2)+'\n')
    (out/'results.tsv').write_text('suite\tvariant\ttest\tstatus\treference\tactual\n'+''.join(f"aldorstd\t{r['configuration']}\t{r['case']}\t{r['status']}\t-\tcommands.json\n"for r in rows))
    print('FAIL AldorStd:',ex);raise SystemExit(1)
