#!/usr/bin/env python3
# hosted-statement-contexts.py: Statement/label boundary, including non-
# normalized atomic hosted input.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Statement/label boundary, including non-normalized atomic hosted input.

The normalized fixtures reuse the existing AO/C/interpreter/hosted drivers.
Standalone variable and numeric statements are additionally legal hosted input;
those supplemental cases are not a claim about the normalized C/interpreter
input profile. No runtime or driver semantic adapters are used.
"""
import argparse,json,os,re,shutil,subprocess,sys,tempfile
from pathlib import Path
from native_test_toolchain import sbcl_path, cc_command, cxx_command


def missing_runtime(host):
    required=os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+('LISP' if host=='SBCL' else 'SCHEME'))=='1'
    return dict(passed=0,failed=int(required),skipped=int(not required),reason='runtime unavailable: '+host)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path);ap.add_argument('source',type=Path);a=ap.parse_args()
    root,src=a.root.resolve(),a.source.resolve();tests=src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='hosted-statements-',dir=scratch))
    results,commands={},[]
    # A code-generation repair is exercised on both hosts in every world.
    env=dict(os.environ,ALDORROOT=str(root),ALDOR_TEST_SHARED_HOST='1')
    def check(name,ok,reason=''):
        results[name]=dict(passed=int(ok),failed=int(not ok),skipped=0,reason=reason)
    def run(name,argv,work):
        argv=list(map(str,argv))
        try:
            p=subprocess.run(argv,cwd=work,env=env,capture_output=True,text=True,timeout=180)
            rc,so,se=p.returncode,p.stdout,p.stderr
        except (OSError,subprocess.TimeoutExpired) as e:rc,so,se=125,'',str(e)
        (work/(name+'.out')).write_text(so);(work/(name+'.err')).write_text(se)
        commands.append(dict(argv=argv,cwd=str(work),returncode=rc));return rc,so,se
    rc, _, _ = run('late-driver-build', [*cxx_command(), '-std=c++20',
        '-I'+str(src/'aldor/src'), '-I'+str(root/'include'),
        tests/'foam-b41-3.cpp', root/'lib/libascomp.a', '-lm', '-lz',
        '-o', out/'late-driver'], out)
    check('late-expansion/driver-build', rc == 0)
    expanded = None
    for host,script in (('SBCL','sbcl-foam-regression.py'),('Guile','guile-foam-regression.py')):
        result_file=out/(host+'.json');env['ALDOR_PRIMITIVE_RESULT_FILE']=str(result_file)
        rc,_,_=run(host,[sys.executable,tests/script,root,src,'--case','sbcl-s2-statement-labels','--case','sbcl-s2-array-init'],out)
        runner_status = rc
        if result_file.is_file():
            data=json.loads(result_file.read_text())
            results.update({host+'/'+k:v for k,v in data['results'].items()})
            # AO/FM precede the late C expansion. Exercise the actual expanded
            # result explicitly on both hosts, retaining the ordinary controls.
            fm=Path(data['artifact_dir'])/'Q3/sbcl-s2-array-init/roundtrip.fm'
            if expanded is None and (out/'late-driver').is_file() and fm.is_file():
                expanded = out/'expanded-array'
                expanded.mkdir()
                rc, _, _ = run('late-expand', [out/'late-driver', 'late-new',
                    fm, expanded/'smoke.fm', '3'], expanded)
                text = (expanded/'smoke.fm').read_text() if rc == 0 else ''
                check('late-expansion/audited', rc == 0 and bool(text))
                check('late-expansion/factor-eight-array-body',
                      len(re.findall(r'\(Set\s+\(AElt', text)) >= 9)
        check(host+'/runner', runner_status == 0 and result_file.is_file())
    env.pop('ALDOR_PRIMITIVE_RESULT_FILE',None)
    check('late-expansion/available', expanded is not None and
          (expanded/'smoke.fm').is_file())
    if expanded is not None and (expanded/'smoke.fm').is_file():
        rc, _, _ = run('AO', [root/'bin/aldor', '-Q0', '-Fao=smoke.ao',
                              'smoke.fm'], expanded)
        check('late-expansion/AO', rc == 0)
        rc, _, _ = run('interpreter', [root/'bin/aldor', '-Q0', '-Ginterp',
                                     'smoke.ao'], expanded)
        check('late-expansion/interpreter', rc == 0)
        rc, _, _ = run('C99-generate', [root/'bin/aldor', '-Q0', '-Fc=smoke.c',
                                       'smoke.ao'], expanded)
        if rc == 0:
            code = (expanded/'smoke.c').read_text()
            closure = re.search(r'extern FiClos (G_\w+_smoke);', code)
            answer = re.search(r'extern FiSInt (G_\w+_answer);', code)
            init = re.search(r'\b(INIT__0_\w+)\(void\)', code)
            if closure and answer and init:
                (expanded/'driver.c').write_text('#include "smoke.c"\n'
                    'int main(void) { '+init[1]+'(); '
                    '((void (*)(FiEnv))'+closure[1]+'->prog->fun)('
                    +closure[1]+'->env); return '+answer[1]+' == 42 ? 0 : 1; }\n')
                rc, _, _ = run('C99-build', [*cc_command(), '-std=c99',
                    '-pedantic-errors', '-I'+str(root/'include'),
                    '-c', 'driver.c', '-o', 'driver.o'], expanded)
                if rc == 0:
                    rc, _, _ = run('C99-link', [*cxx_command(), 'driver.o',
                        root/'lib/libaxllib.a', root/'lib/libfoam.a',
                        root/'lib/libfoamlib.a', '-lm', '-o', 'driver'], expanded)
                if rc == 0:
                    rc, _, _ = run('C99-run', [expanded/'driver'], expanded)
            else:
                rc = 1
        check('late-expansion/C99', rc == 0)
        for host, target, extension, runtime, driver, modes in (
            ('SBCL', 'common', 'lsp', 'foam_l.lsp', 'sbcl-s2-driver.lsp', ('source', 'fasl')),
            ('Guile', 'scheme', 'scm', 'foam_s.scm', 'guile-s5-driver.scm', ('source', 'compiled'))):
            generated = expanded/('smoke.'+extension)
            rc, _, _ = run(host+'-generate', [root/'bin/aldor', '-Q0',
                '-S'+target, '-Flsp='+str(generated), 'smoke.ao'], expanded)
            check('late-expansion/'+host+'/generation', rc == 0)
            executable = shutil.which('sbcl' if host == 'SBCL' else 'guile')
            for mode in modes:
                if not executable:
                    results['late-expansion/'+host+'/'+mode] = missing_runtime(host)
                    continue
                argv = ([executable, '--noinform', '--no-userinit', '--no-sysinit', '--script']
                        if host == 'SBCL' else [executable, '--no-auto-compile', '-s'])
                filename = sbcl_path if host == 'SBCL' else str
                rc, stdout, _ = run(host+'-'+mode, [*argv, filename(tests/driver),
                    filename(root/'lib'/runtime), filename(generated), mode], expanded)
                check('late-expansion/'+host+'/'+mode, rc == 0 and
                      ('S2 PASS' if host == 'SBCL' else 'S5 PASS') in stdout)
    work=out/'atomic';work.mkdir()
    text=(tests/'sbcl-s2-statement-labels.fm').read_text()
    text=text.replace('(Seq (Label 4) (Nil) (NOp))',
        '(Seq (Label 4) (Nil) (Loc 1) (Loc 1) (SInt 7) (SInt 7) (NOp))')
    text=text.replace('(Seq (NOp) (Nil) (Label 0)',
        '(Seq (NOp) (Nil) (Par 0) (Par 0) (Label 0)')
    (work/'smoke.fm').write_text(text)
    rc,_,_=run('AO',[root/'bin/aldor','-Q0','-Fao=smoke.ao','smoke.fm'],work)
    check('atomic/AO-write',rc==0)
    for host,target,extension,runtime,driver,modes in (
        ('SBCL','common','lsp','foam_l.lsp','sbcl-s2-driver.lsp',('source','fasl')),
        ('Guile','scheme','scm','foam_s.scm','guile-s5-driver.scm',('source','compiled'))):
        code=work/('smoke.'+extension)
        rc,_,_=run(host+'-generate',[root/'bin/aldor','-Q0','-S'+target,'-Flsp='+str(code),'smoke.ao'],work)
        check('atomic/'+host+'/generation',rc==0)
        for mode in modes:
            exe=shutil.which('sbcl' if host=='SBCL' else 'guile')
            if not exe:
                results['atomic/'+host+'/'+mode]=missing_runtime(host)
                continue
            argv=([exe,'--noinform','--no-userinit','--no-sysinit','--script'] if host=='SBCL' else [exe,'--no-auto-compile','-s'])
            filename = sbcl_path if host == 'SBCL' else str
            rc,so,_=run(host+'-'+mode,argv+[filename(tests/driver),filename(root/'lib'/runtime),filename(code),mode],work)
            check('atomic/'+host+'/'+mode,rc==0 and ('S2 PASS' if host=='SBCL' else 'S5 PASS') in so)
    data=dict(results=results,commands=commands,artifact_dir=str(out))
    encoded=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    counts={k:sum(r[v] for r in results.values())for k,v in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped')]}
    print('Hosted statements: '+str(counts)+'; artifacts: '+str(out))
    return int(counts['FAIL']!=0)


if __name__=='__main__':raise SystemExit(main())
