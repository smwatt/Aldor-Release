#!/usr/bin/env python3
# primitive-gates-test.py: Exercise primitive gate status/count/diagnostic
# propagation with stub runners.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exercise primitive gate status/count/diagnostic propagation with stub runners."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import shlex
import subprocess
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

SRC=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('primitive_gates',SRC/'modernization/primitive-regressions.py')
gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)


class GateTests(unittest.TestCase):
    def test_reuse_requires_success_in_this_run(self):
        names = ('build43-2-target-emission', 'foam-chain-hints',
                 'foam-chain-recognition', 'hosted-scalars')
        suites = tuple(pair for pair in gate.SUITES if pair[0] in names)
        for failed in (False, True):
            with self.subTest(failed=failed), tempfile.TemporaryDirectory() as directory:
                calls = {}

                def runner(argv, **kwargs):
                    raw = Path(kwargs['env']['ALDOR_PRIMITIVE_RESULT_FILE'])
                    calls[raw.stem] = argv
                    checks = ['control']
                    if raw.stem == 'foam-chain-hints':
                        checks = ['nullable/native-assertions', 'nullable/portable-assertions',
                                  'unused-results/execute', 'unused-results/interpreter']
                    elif raw.stem == 'build43-2-target-emission':
                        checks = ['emission/four-backend-execution']
                    raw.write_text(json.dumps({'results': {
                        key: dict(passed=1, failed=0) for key in checks}}))
                    rc = int(failed and raw.stem in names[:2])
                    return subprocess.CompletedProcess(argv, rc, '', '')

                with patch.object(gate, 'SUITES', suites), \
                     patch.object(gate, 'run_bounded', side_effect=runner), \
                     patch.dict(os.environ, ALDOR_TEST_FIRST_BOX='1', ALDOR_TEST_FIRST_COMPILER='1'), \
                     contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(gate.run(Path(directory), SRC, level='routine'), int(failed))
                self.assertEqual('--shared-controls' in calls['foam-chain-recognition'], not failed)
                self.assertEqual('emission-bool-roundtrip' in calls['hosted-scalars'], failed)

    def test_private_gate_products(self):
        for keep, exit_code in (('0', 0), ('1', 0), ('0', 1)):
            with self.subTest(keep=keep, exit=exit_code), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                history = root/'testout/history'
                history.mkdir(parents=True)
                evidence = history/'driver'
                evidence.write_text('prior')
                products = []

                def runner(argv, **kwargs):
                    env = kwargs['env']
                    work = Path(env['ALDOR_GATE_SCRATCH'])
                    products.append(work/'driver')
                    products[-1].write_text('new')
                    (work/'link').symlink_to(history)
                    Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps(
                        {'results': {'control': dict(passed=1, failed=0)}}))
                    return subprocess.CompletedProcess(argv, exit_code, '', 'diagnostic')

                with patch.object(gate, 'SUITES', (('probe', 'probe.py'),)), \
                     patch.object(gate, 'run_bounded', side_effect=runner), \
                     patch.dict(os.environ, {'ALDOR_KEEP_TEST_ARTIFACTS': keep}), \
                     contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(gate.run(root, SRC), exit_code)
                self.assertEqual(evidence.read_text(), 'prior')
                self.assertEqual(products[0].exists(), keep == '1' or exit_code != 0)
                report = root/'modernization-validation/primitive-regressions/results.json'
                run = Path(json.loads(report.read_text())['artifact_dir'])
                self.assertEqual((run/'probe.err').read_text(), 'diagnostic')

    def test_registered_routine_obligations_reach_the_actual_runner(self):
        suites=tuple(pair for pair in gate.SUITES if pair[0] in gate.REGISTERED_SCOPES)
        self.assertTrue(suites)
        for compiler in ('gcc','clang'):
            for box in ('lobox','nanbox'):
                env=dict(ALDOR_TEST_SHARED_HOST=str(int(compiler=='gcc' and box=='lobox')),
                         ALDOR_TEST_FIRST_BOX=str(int(compiler=='gcc')),
                         ALDOR_TEST_FIRST_COMPILER=str(int(box=='lobox')))
                with self.subTest(compiler=compiler,box=box),tempfile.TemporaryDirectory() as directory:
                    calls={}
                    def runner(argv,**kwargs):
                        name=next(n for n,s in suites if Path(argv[1]).name==s and
                                  tuple(argv[4:])==gate.REGISTERED_ARGUMENTS.get(n,()))
                        calls[name]=kwargs['timeout']
                        Path(kwargs['env']['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps(
                            {'results':{'executed':dict(passed=1,failed=0,skipped=0)}}))
                        return subprocess.CompletedProcess(argv,0,'','')
                    with patch.object(gate,'SUITES',suites),patch.object(gate,'run_bounded',side_effect=runner),patch.dict(os.environ,env),contextlib.redirect_stdout(io.StringIO()):
                        self.assertEqual(gate.run(Path(directory),SRC,level='routine'),0)
                    # Independent truth table over declared scopes, never a second
                    # suite inventory or a call back into the planner under test.
                    scope_runs={'world':True,'boxing':compiler=='gcc',
                                'compiler':box=='lobox',
                                'session':compiler=='gcc' and box=='lobox'}
                    expected={n for n,s in suites if scope_runs[gate.REGISTERED_SCOPES[n]]}
                    self.assertEqual(set(calls),expected)
                    for n in expected:self.assertEqual(calls[n],gate.SUITE_TIMEOUTS.get(n,180))

    def test_timeout_is_incomplete_and_does_not_hide_later_components(self):
        with tempfile.TemporaryDirectory() as directory:
            calls=[]
            def runner(argv,**kwargs):
                calls.append(Path(argv[1]).name)
                if len(calls)==1:raise subprocess.TimeoutExpired(argv,kwargs['timeout'],output='component progress\n',stderr='still running\n')
                Path(kwargs['env']['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps({'results':{'later':dict(passed=1,failed=0,skipped=0)}}))
                return subprocess.CompletedProcess(argv,0,'','')
            with patch.object(gate,'SUITES',(('foamc-kernel','slow.py'),('typed-bit-carry','later.py'))),patch.object(gate,'run_bounded',side_effect=runner),contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(gate.run(Path(directory),SRC,selected=['foamc-kernel','typed-bit-carry']),1)
            data=json.loads((Path(directory)/'modernization-validation/primitive-regressions/focused-results.json').read_text())
            self.assertEqual(calls,['slow.py','later.py'])
            self.assertEqual(data['totals'],dict(PASS=1,FAIL=0,SKIP=0,INCOMPLETE=1))

    def test_statement_gate_preserves_optional_runtime_policy(self):
        spec=importlib.util.spec_from_file_location('statement_gate',SRC/'modernization/tests/hosted-statement-contexts.py')
        statements=importlib.util.module_from_spec(spec);spec.loader.exec_module(statements)
        for host,family in (('SBCL','LISP'),('Guile','SCHEME')):
            for required in (0,1):
                with patch.dict(os.environ,{'ALDOR_PRIMITIVE_REQUIRE_'+family:str(required)}):
                    row=statements.missing_runtime(host)
                    self.assertEqual((row['passed'],row['failed'],row['skipped']),(0,required,1-required))

    def test_hosted_link_preserves_complete_streams_and_reports_the_cause(self):
        spec=importlib.util.spec_from_file_location('diagnostic_linker',SRC/'hosted-link.py')
        hosted=importlib.util.module_from_spec(spec);spec.loader.exec_module(hosted)
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory);linker=object.__new__(hosted.HostedLinker)
            linker.root=work;linker.commands=[]
            program="import sys;print('prelude');sys.stderr.write('ERROR: letrec: duplicate bound variable\\n'+('x'*100000)+'\\ntail context\\n');sys.exit(7)"
            with self.assertRaises(hosted.LinkError) as caught:
                linker.run([sys.executable,'-c',program],work,'diagnostic')
            self.assertIn('duplicate bound variable',str(caught.exception))
            self.assertIn(str(work),str(caught.exception))
            self.assertLess(len(str(caught.exception)),4000)
            self.assertEqual((work/'diagnostic.stdout').read_text(),'prelude\n')
            self.assertGreater((work/'diagnostic.stderr').stat().st_size,100000)
            self.assertEqual(linker.commands[0]['exit'],7)

    def test_diagnostic_excerpt_keeps_cause_and_bounds_giant_lines(self):
        from process_runner import diagnostic_excerpt
        for message in ('The tag NIL appears more than once in a tagbody.',
                        'letrec: duplicate bound variable',
                        "TypeError: unsupported operand type(s) for &=: float and int"):
            value='ERROR: '+message+'\n'+('(generated '+('x '*1000000)+')\n')+'tail context\n'
            excerpt=diagnostic_excerpt(value)
            self.assertIn(message,excerpt);self.assertIn('tail context',excerpt)
            self.assertLessEqual(len(excerpt),3000)
            self.assertTrue(all(len(line)<=320 for line in excerpt.splitlines()))

    def test_checkpoint_messages_are_ordered_by_existing_dependency_lane(self):
        suites=(('build42-2-dead-expression-codegen','codegen.py'),
                ('native-box-gate','box.py'),('b41-7a-integer-providers','providers.py'),
                ('mixed-width-rec-carrier','rec.py'),('mixed-width-het-gar','het.py'),
                ('fortran-prototypes','fortran.py'),('hosted-domain-bootstrap','domain.py'),
                ('generated-output-references','references.py'),
                ('runtime-array-hosted-machine-new-typed','machine.py'))
        expected={
            'gcc-lobox':['build42-2-dead-expression-codegen complete',
                'starting b41-7a-integer-providers','b41-7a-integer-providers complete',
                'mixed-width-rec-carrier complete','fortran-prototypes complete',
                'starting hosted-domain-bootstrap','hosted-domain-bootstrap complete',
                'generated-output-references complete',
                'runtime-array-hosted-machine-new-typed complete','primitive-regressions complete'],
            'clang-lobox':[],
            'gcc-nanbox':['b41-7a-integer-providers complete','mixed-width-rec-carrier complete'],
            'clang-nanbox':['mixed-width-het-gar complete']}
        for world in expected:
            for delay in (0,0.003):
                with self.subTest(world=world,delay=delay),tempfile.TemporaryDirectory() as directory:
                    root=Path(directory);calls=[]
                    def runner(argv,**kwargs):
                        time.sleep(delay if Path(argv[1]).name=='box.py' else 0.001)
                        calls.append(argv)
                        Path(kwargs['env']['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps({'results':{'actual':{'passed':1,'failed':0,'skipped':0}}}))
                        return subprocess.CompletedProcess(argv,0,'successful fixture details\n','retained negative-test diagnostics\n')
                    env=dict(ALDOR_TEST_SHARED_HOST='1' if world=='gcc-lobox' else '0',
                             ALDOR_TEST_FIRST_COMPILER='1' if world.endswith('lobox') else '0',
                             ALDOR_TEST_FIRST_BOX='1' if world.startswith('gcc') else '0')
                    stream=io.StringIO()
                    with patch.object(gate,'SUITES',suites),patch.object(gate,'run_bounded',side_effect=runner),patch.dict(os.environ,env),contextlib.redirect_stdout(stream):
                        self.assertEqual(gate.run(root,SRC,level='routine'),0)
                    self.assertEqual(stream.getvalue().splitlines(),['Gate tests: '+x+'.' for x in expected[world]])
                    data=json.loads((root/'modernization-validation/primitive-regressions/routine-results.json').read_text())
                    self.assertEqual(data['totals'],dict(PASS=len(calls),FAIL=0,SKIP=0,INCOMPLETE=0))
                    for command in data['commands']:
                        out=Path(data['artifact_dir'])
                        self.assertEqual((out/(command['suite']+'.out')).read_text(),'successful fixture details\n')
                        self.assertEqual((out/(command['suite']+'.err')).read_text(),'retained negative-test diagnostics\n')

    def test_quiet_failures_and_full_stress_preserve_results_and_raw_streams(self):
        for level in ('routine','full','stress'):
            with self.subTest(level=level),tempfile.TemporaryDirectory() as directory:
                root=Path(directory)
                def runner(argv,**kwargs):
                    Path(kwargs['env']['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps({'results':{'actual':{'passed':3,'failed':0,'skipped':0}}}))
                    return subprocess.CompletedProcess(argv,7 if Path(argv[1]).name=='bad.py' else 0,'full fixture output\n','full fixture diagnostics\n')
                stream=io.StringIO()
                with patch.object(gate,'SUITES',(('build-flag-roles','good.py'),('pair-references','bad.py'))),patch.object(gate,'run_bounded',side_effect=runner),contextlib.redirect_stdout(stream):
                    self.assertEqual(gate.run(root,SRC,level=level),1)
                target=root/'modernization-validation/primitive-regressions'
                data=json.loads((target/('routine-results.json' if level=='routine' else 'results.json')).read_text())
                self.assertEqual(data['totals'],dict(PASS=6,FAIL=1,SKIP=0,INCOMPLETE=0))
                self.assertIn('pair-references:',stream.getvalue());self.assertIn('FAIL',stream.getvalue())
                self.assertNotIn('build-flag-roles:',stream.getvalue())
                self.assertIn('runner exit=7;',stream.getvalue())
                self.assertIn('out excerpt (',stream.getvalue())
                self.assertIn('err excerpt (',stream.getvalue())
                self.assertEqual(stream.getvalue().count('full fixture output'),1)
                self.assertEqual(stream.getvalue().count('full fixture diagnostics'),1)
                for name in ('build-flag-roles','pair-references'):
                    self.assertEqual((Path(data['artifact_dir'])/(name+'.out')).read_text(),'full fixture output\n')
                    self.assertEqual((Path(data['artifact_dir'])/(name+'.err')).read_text(),'full fixture diagnostics\n')

    def test_foreground_core_checkpoints_keep_success_details_in_logs(self):
        names=('generated-output-semantics','foam-tail-regression','calling-convention-data-layout',
               'c-musttail-stage3c','c-musttail-stage4c2','c-musttail-stage4c3')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);install=root/'installation';src=root/'source'
            (install/'bin').mkdir(parents=True);(install/'bin/aldor').write_text('fixture compiler identity\n')
            helper=src/'modernization/tests/musttail_support.py';helper.parent.mkdir(parents=True)
            helper.write_text('import os,sys\nos.execvp(sys.argv[4],sys.argv[4:])\n')
            (install/'bin/aldor').chmod(0o755)
            prefix=(SRC/'modernization/validate.sh').read_text().split('primitive_pid=\n',1)[0]
            for status in (0,7,77):
                calls=''.join('run_core_gate '+name+' bash -c '+shlex.quote('echo successful-fixture; exit '+str(status if name==names[-1] else 0))+'\n' for name in names)
                script=root/'probe.sh';script.write_text(prefix+calls+'exit "$core_gate_status"\n')
                proc=subprocess.run(['bash',str(script),str(install),str(src)],env=dict(os.environ,ALDOR_TEST_LEVEL='routine',ALDOR_TEST_FIRST_COMPILER='1',ALDOR_TEST_SHARED_HOST='0'),capture_output=True,text=True)
                self.assertEqual(proc.returncode,int(status==7),proc.stderr)
                messages=[x for x in proc.stdout.splitlines() if x.startswith('Gate tests:')]
                self.assertEqual(messages,['Gate tests: started.']+['Gate tests: '+name+' complete.' for name in (names[:-1] if status else names)])
                if status==7:self.assertIn('FAIL (status 7)',proc.stdout)
                else:self.assertNotIn('successful-fixture',proc.stdout)
                self.assertNotIn('diagnostics ',proc.stdout)
                out=install/'modernization-validation'
                for name in names:self.assertEqual((out/(name+'.out')).read_text(),'successful-fixture\n')
                self.assertIn('diagnostics ',(out/'validation.log').read_text())

    def test_routine_affinity_is_explicit_and_full_keeps_campaigns(self):
        with tempfile.TemporaryDirectory(prefix='routine-affinity-') as directory:
            root=Path(directory);calls=[]
            def runner(argv,**kwargs):
                calls.append(Path(argv[1]).name)
                Path(kwargs['env']['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps({'results':{'actual':{'passed':1,'failed':0,'skipped':0}}}))
                return subprocess.CompletedProcess(argv,0,'','')
            suites=tuple((name,name+'.py')for name in ('build-flag-roles','arr-hosted-allocation','memlay-diagnostic','response-file-driver','optimized-compiler-metadata'))
            env=dict(ALDOR_TEST_FIRST_BOX='0',ALDOR_TEST_FIRST_COMPILER='0',ALDOR_TEST_SHARED_HOST='0')
            with patch.object(gate,'SUITES',suites),patch.object(gate,'run_bounded',side_effect=runner),patch.dict(os.environ,env),contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(gate.run(root,SRC,level='routine'),0)
                self.assertEqual(calls,['build-flag-roles.py'])
                data=json.loads((root/'modernization-validation/primitive-regressions/routine-results.json').read_text())
                self.assertEqual(data['totals']['PASS'],1);self.assertEqual(len(data['deferred']),4)
                calls.clear();self.assertEqual(gate.run(root,SRC,level='full'),0)
                self.assertEqual(set(calls),{script for _,script in suites})

    def test_parallel_lanes_keep_failures_results_and_full_evidence_separate(self):
        with tempfile.TemporaryDirectory(prefix='parallel-gate-') as directory:
            root=Path(directory);target=root/'modernization-validation/primitive-regressions'
            target.mkdir(parents=True);(target/'results.json').write_text('preserved full evidence')
            barrier=threading.Barrier(2)
            def runner(argv,**kwargs):
                barrier.wait(timeout=3)
                good=Path(argv[1]).name=='wide.py'
                Path(kwargs['env']['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps({'results':{'actual':{'passed':3 if good else 0,'failed':0 if good else 1,'skipped':0}}}))
                return subprocess.CompletedProcess(argv,0 if good else 7,'','')
            with patch.object(gate,'SUITES',(('build-flag-roles','wide.py'),('pair-references','pair.py'))),patch.object(gate,'run_bounded',side_effect=runner),contextlib.redirect_stdout(io.StringIO()):
                rc=gate.run(root,SRC,level='routine')
            data=json.loads((target/'routine-results.json').read_text())
            self.assertEqual(rc,1);self.assertEqual(data['totals'],{'PASS':3,'FAIL':1,'SKIP':0,'INCOMPLETE':0})
            self.assertEqual([c['returncode'] for c in data['commands']],[0,7])
            self.assertEqual((target/'results.json').read_text(),'preserved full evidence')

    def test_configured_gmp_is_used_and_full_nanbox_repeats_idata(self):
        with tempfile.TemporaryDirectory(prefix='configured-provider-') as directory:
            root=Path(directory);(root/'.aldor-build-profile').write_text('boxing=2\n')
            calls=[]
            def runner(argv,**kwargs):
                calls.append((argv,kwargs['env']))
                Path(kwargs['env']['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps({'results':{'executed':{'passed':1,'failed':0,'skipped':0}}}))
                return subprocess.CompletedProcess(argv,0,'','')
            suites=(('b41-7a-integer-providers','provider.py'),('hosted-idata-representation','scalar.py'))
            with patch.object(gate,'SUITES',suites),patch.object(gate,'run_bounded',side_effect=runner),patch.dict(os.environ,ALDOR_TEST_SHARED_HOST='0',ALDOR_B41_GMP_PREFIX='',ALDOR_GMP_INCLUDE_DIR='/verified GMP/include',ALDOR_GMP_LIB_DIR='/verified GMP/lib'),contextlib.redirect_stdout(io.StringIO()):
                gate.run(root,SRC,level='full')
            self.assertEqual(calls[0][1]['ALDOR_B41_GMP_PREFIX'],'/verified GMP')
            self.assertIn('b417b-idata',calls[1][0]);self.assertIn('--no-native',calls[1][0])
            self.assertNotIn('--q-level',calls[1][0])

    def test_routine_deferrals_are_not_passes_and_native_sweeps_remain(self):
        with tempfile.TemporaryDirectory(prefix='routine-selection-') as directory:
            root=Path(directory);(root/'testout').mkdir()
            (root/'.aldor-build-profile').write_text('boxing=2\n')
            calls=[]
            def runner(argv,**kwargs):
                calls.append(argv)
                Path(kwargs['env']['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps({'results':{'executed':{'passed':1,'failed':0,'skipped':0}}}))
                return subprocess.CompletedProcess(argv,0,'','')
            suites=(('hosted-scalars','scalar.py'),('hosted-idata-representation','scalar.py'),('sbcl-runtime-load','runtime.py'),('optimized-compiler-metadata','optimized.py'))
            with patch.object(gate,'SUITES',suites),patch.object(gate,'run_bounded',side_effect=runner),patch.dict(os.environ,ALDOR_TEST_SHARED_HOST='0',ALDOR_PRIMITIVE_REQUIRE_LISP='0',ALDOR_PRIMITIVE_REQUIRE_SCHEME='0'),contextlib.redirect_stdout(io.StringIO()):
                rc=gate.run(root,SRC,level='routine')
            data=json.loads((root/'modernization-validation/primitive-regressions/routine-results.json').read_text())
            self.assertEqual(rc,0);self.assertEqual(data['totals'],{'PASS':2,'FAIL':0,'SKIP':0,'INCOMPLETE':0})
            self.assertIn('--backend',calls[0]);self.assertIn('native',calls[0])
            self.assertIn('b417b-idata',calls[1]);self.assertIn('--no-native',calls[1])
            self.assertEqual({r['suite'] for r in data['deferred']},{'sbcl-runtime-load','optimized-compiler-metadata'})

    def test_installed_performance_is_once_isolated_and_failures_propagate(self):
        with tempfile.TemporaryDirectory(prefix='installed timing spaces ') as directory:
            top=Path(directory);trace=top/'trace.jsonl';historical=top/'historical installation'
            current=[top/('current'+str(i)) for i in range(4)]
            program='''import json,os,pathlib,sys
root=pathlib.Path(os.environ['ALDORROOT']);work=pathlib.Path.cwd()
assert os.environ['INCPATH']==str(root/'include')
assert os.environ['LIBPATH']==str(root/'lib')
assert not os.environ.get('ALDORARGS') and not os.environ.get('CPATH')
assert not pathlib.Path(os.environ['ALDORTMP']).is_relative_to(root)
with open(os.environ['BENCH_TEST_TRACE'],'a') as f:f.write(json.dumps([root.name,sys.argv[1:]])+'\\n')
if '-V' in sys.argv:print('Aldor version 1.5.1');raise SystemExit(0)
if os.environ.get('BENCH_BROKEN')==root.name:raise SystemExit(19)
if any(a.startswith('-Fc') for a in sys.argv): (work/'benchmark.c').write_text('/* fixture */')
if any(a.startswith('-Fx') for a in sys.argv):
 p=work/'program';p.write_text('#!/bin/sh\\nprintf "OK\\\\n"\\n');p.chmod(0o755)
'''
            for root in [historical,*current]:
                for name in ('bin','toolbin','include','lib'):(root/name).mkdir(parents=True)
                for name in ('bin/unicl','bin/uniar','include/foam_c.h','lib/libfoam.a','lib/libaldor.al','lib/libaldor.a','lib/libalgebra.al','lib/libalgebra.a'):(root/name).touch()
                compiler=root/'bin/aldor';compiler.write_text('#!'+sys.executable+'\n'+program);compiler.chmod(0o755)
                (root/'.aldor-build-profile').write_text('cc=/usr/bin/clang\n')
            env=dict(os.environ,BENCH_TEST_TRACE=str(trace),BENCH_RUNS='2',BENCH_WARMUPS='0',BENCH_COMPILE_RUNS='1',ALDORARGS='must not leak',CPATH='must not leak')
            script=SRC/'modernization/benchmark/run-generated-code-benchmark.sh'
            before={str(p):p.read_bytes() for p in historical.rglob('*') if p.is_file()}
            out=top/'measurements';p=subprocess.run(['bash',str(script),str(historical),str(out),*map(str,current)],env=env,capture_output=True,text=True,timeout=30)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            data=json.loads((out/'results.json').read_text())
            self.assertEqual(len(data['rows']),5)
            calls=[json.loads(line) for line in trace.read_text().splitlines()]
            self.assertEqual(sum(name==historical.name and any(a.startswith('-Fc') for a in args) for name,args in calls),1)
            self.assertTrue(all(r['status']=='PASS' for r in data['rows']))
            self.assertEqual(before,{str(p):p.read_bytes() for p in historical.rglob('*') if p.is_file()})
            broken=dict(env,BENCH_BROKEN=current[0].name)
            p=subprocess.run(['bash',str(script),str(historical),str(top/'broken'),str(current[0])],env=broken,capture_output=True,text=True,timeout=30)
            self.assertNotEqual(p.returncode,0,p.stdout+p.stderr)
            p=subprocess.run(['bash',str(script),str(historical),str(top/'missing-current-output'),str(top/'missing-current')],env=env,capture_output=True,text=True,timeout=30)
            self.assertNotEqual(p.returncode,0,p.stdout+p.stderr)
            p=subprocess.run(['bash',str(script),str(top/'absent'),str(top/'unavailable'),str(current[0])],env=env,capture_output=True,text=True,timeout=30)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            self.assertIn('NOT RUN',p.stdout)

    def test_default_summary_omits_passing_rows_and_reports_exceptions(self):
        sample={'rows': [
            gate.row('sbcl-runtime-load', 'positive-finite', passed=1),
            gate.row('sbcl-runtime-load', 'NaN', passed=1),
            gate.row('guile-runtime-load', 'unsupported', passed=2, skipped=1,
                     reason='runtime unavailable'),
            gate.row('native-box-gate', 'incorrect', failed=1, reason='mismatch'),
            gate.row('hosted-scalars', 'timeout', incomplete=1,
                     reason='deadline')],
            'totals': {'PASS':4,'FAIL':1,'SKIP':1,'INCOMPLETE':1},
            'artifact_dir':'/evidence'}
        stream=io.StringIO()
        with contextlib.redirect_stdout(stream):
            gate.display(sample)
        output=stream.getvalue()
        self.assertIn('sbcl-runtime-load: PASS=2',output)
        self.assertIn('Exceptions (3):',output)
        self.assertIn('guile-runtime-load/unsupported',output)
        self.assertIn('native-box-gate/incorrect',output)
        self.assertIn('hosted-scalars/timeout',output)
        self.assertNotIn('sbcl-runtime-load/positive-finite',output)
        self.assertIn('SKIP=1 INCOMPLETE=1',output)
        self.assertIn('/evidence',output)
        stream=io.StringIO()
        with contextlib.redirect_stdout(stream):
            gate.display(sample,'quiet')
        self.assertNotIn('sbcl-runtime-load: PASS=2',stream.getvalue())
        self.assertIn('Exceptions (3):',stream.getvalue())
        stream=io.StringIO()
        with contextlib.redirect_stdout(stream):
            gate.display(sample,'verbose')
        self.assertIn('sbcl-runtime-load/positive-finite: PASS',stream.getvalue())
        self.assertNotIn('Exceptions (3):',stream.getvalue())

    def test_assertion_counts(self):
        data={'results':[dict(path='C',status=s,detail='reason') for s in ('PASS','FAIL','SKIP')]}
        r=gate.normalize('acceptance',data,1)[0]
        self.assertEqual((r['passed'],r['failed'],r['skipped'],r['status']),(1,1,1,'FAIL'))

    def test_exit_failure_cannot_be_hidden_by_pass_counts(self):
        r=gate.normalize('fused-timesplus',{'results':{'C':dict(passed=3,failed=0)}},7)
        self.assertTrue(any(x['failed'] and '7' in x['reason'] for x in r))

    def test_actual_wide_counts(self):
        r=gate.normalize('wide-division',{'results':{'portable':dict(cases=3,exact_pass=2,identity_range_pass=1)}},1)[0]
        self.assertEqual((r['passed'],r['failed']),(3,3))

    def test_optional_skip_is_not_a_pass(self):
        r=gate.normalize('euclidean-mod',{'results':{'GMP':dict(passed=0,failed=0,skipped=1,reason='not configured')}},0)[0]
        self.assertEqual((r['status'],r['passed'],r['skipped']),('SKIP',0,1))

    def test_incomplete_is_not_conformant(self):
        r=gate.normalize('hosted-scalars',{'results':{'FMA':dict(passed=0,failed=0,skipped=0,incomplete=2)}},0)[0]
        self.assertEqual((r['status'],r['passed'],r['failed'],r['incomplete']),('INCOMPLETE',0,0,2))

    def test_skip_cannot_hide_an_incomplete_check(self):
        r=gate.normalize('hosted-scalars',{'results':{'mixed':dict(passed=0,failed=0,skipped=1,incomplete=1)}},1)[0]
        self.assertEqual((r['status'],r['skipped'],r['incomplete']),('INCOMPLETE',1,1))

    def test_partial_passes_do_not_hide_incomplete(self):
        r=gate.normalize('hosted-scalars',{'results':{'partial':dict(passed=3,failed=0,incomplete=1)}},1)
        self.assertEqual(len(r),1)
        self.assertEqual((r[0]['status'],r[0]['passed'],r[0]['incomplete']),('INCOMPLETE',3,1))

    def test_no_checks_cannot_pass(self):
        r=gate.normalize('fused-timesplus',{'results':{}},0)
        self.assertTrue(any(x['failed'] for x in r))

    def test_timeout_is_incomplete_and_keeps_partial_output(self):
        with tempfile.TemporaryDirectory(prefix='primitive-timeout-test-') as directory:
            root=Path(directory)
            with patch.object(gate,'SUITES',(('hosted-scalars','unused.py'),)), \
                 patch.object(gate,'run_bounded',side_effect=subprocess.TimeoutExpired(['fixture'],1,output='partial progress',stderr='last operation')), \
                 patch.dict(os.environ,{'ALDOR_PRIMITIVE_REQUIRE_LISP':'0','ALDOR_PRIMITIVE_REQUIRE_SCHEME':'0'}), \
                 contextlib.redirect_stdout(io.StringIO()):
                rc=gate.run(root,root)
            data=json.loads((root/'modernization-validation/primitive-regressions/results.json').read_text())
            self.assertEqual((rc,data['totals']['FAIL'],data['totals']['INCOMPLETE']),(1,0,1))
            self.assertEqual(data['commands'][0]['status'],'INCOMPLETE')
            self.assertEqual((Path(data['artifact_dir'])/'hosted-scalars.out').read_text(),'partial progress')

    def test_invalid_worker_configuration_fails(self):
        with tempfile.TemporaryDirectory(prefix='primitive-invalid-jobs-') as directory:
            with patch.dict(os.environ,{'ALDOR_HOSTED_SCALAR_JOBS':'0'}):
                with self.assertRaisesRegex(ValueError,'positive integer'):
                    gate.run(Path(directory),Path(directory))

    def test_all_runners_continue_and_keep_diagnostics(self):
        with tempfile.TemporaryDirectory(prefix='primitive-gate-test-') as directory:
            root=Path(directory)/'root';src=Path(directory)/'src';tests=src/'modernization/tests'
            tests.mkdir(parents=True)
            for name,script in gate.SUITES:
                if name=='acceptance':data={'results':[dict(path='C',status='FAIL',detail='injected failure')]}
                elif name=='wide-division':data={'results':{'runtime':dict(cases=2,exact_pass=2,identity_range_pass=2)}}
                else:data={'results':{'C':dict(passed=2,failed=0)}}
                code='import json,os,pathlib,sys\n'
                code+='print("retained stdout")\nprint("retained stderr",file=sys.stderr)\n'
                code+='pathlib.Path(os.environ["ALDOR_PRIMITIVE_RESULT_FILE"]).write_text('+repr(json.dumps(data))+')\n'
                code+='raise SystemExit('+('1' if name=='acceptance' else '0')+')\n'
                (tests/script).write_text(code)
            with patch.dict(os.environ,{'ALDOR_TEST_SHARED_HOST':'1','ALDOR_PRIMITIVE_REQUIRE_LISP':'0','ALDOR_PRIMITIVE_REQUIRE_SCHEME':'0','ALDOR_HOSTED_SCALAR_JOBS':'2'}),contextlib.redirect_stdout(io.StringIO()):
                rc=gate.run(root,src)
            data=json.loads((root/'modernization-validation/primitive-regressions/results.json').read_text())
            self.assertEqual(rc,1)
            self.assertEqual(len(data['commands']),len(gate.SUITES)-3)
            self.assertEqual({r['suite'] for r in data['deferred']},{'hosted-idata-representation','b41-6b-runtime-acceptance','scalar-emission-unit'})
            for command in data['commands']:
                self.assertEqual('--jobs' in command['argv'],command['suite'] in ('hosted-scalars','legacy-builtins'))
                if '--jobs' in command['argv']:self.assertEqual(command['argv'][-2:],['--jobs','2'])
            self.assertTrue((Path(data['artifact_dir'])/'acceptance.err').read_text().startswith('retained stderr'))
            self.assertEqual(data['totals']['FAIL'],1)

    def test_child_failure_after_passing_output_is_not_hidden(self):
        with tempfile.TemporaryDirectory(prefix='primitive-child-exit-') as directory:
            root=Path(directory)/'root';(root/'testout').mkdir(parents=True)
            cc=Path(directory)/'fake-cc'
            child="#!/usr/bin/env python3\nfor i in range(30): print('F synthetic '+str(i)+' true')\nraise SystemExit(1)\n"
            cc.write_text("#!/usr/bin/env python3\nimport pathlib,sys\np=pathlib.Path(sys.argv[sys.argv.index('-o')+1])\np.write_text("+repr(child)+")\np.chmod(0o755)\n")
            cc.chmod(0o755)
            env=dict(os.environ,HOST_CC=shlex.quote(str(cc)))
            env.pop('ALDOR_PRIMITIVE_RESULT_FILE',None)
            env.pop('ALDOR_GATE_SCRATCH', None)
            proc=subprocess.run([sys.executable,str(SRC/'modernization/tests/primitive-timesplus-oracle.py'),str(root),str(SRC)],env=env,capture_output=True,text=True,timeout=30)
            self.assertEqual(proc.returncode,2)
            data=json.loads(next((root/'testout').glob('primitive-timesplus-oracle-*/results.json')).read_text())
            self.assertNotIn('C99-runtime',data['results'])
            self.assertIn('c99-run: exit 1',data['errors'][0])

    def test_missing_required_backends_fail(self):
        with tempfile.TemporaryDirectory(prefix='primitive-required-') as directory:
            with patch.object(gate,'SUITES',()),patch.object(gate.shutil,'which',return_value=None),patch.dict(os.environ,{'ALDOR_PRIMITIVE_REQUIRE_LISP':'1','ALDOR_PRIMITIVE_REQUIRE_SCHEME':'1'}),contextlib.redirect_stdout(io.StringIO()):
                rc=gate.run(Path(directory),Path(directory))
            self.assertEqual(rc,1)
            data=json.loads((Path(directory)/'modernization-validation/primitive-regressions/results.json').read_text())
            self.assertEqual(data['totals']['FAIL'],2)


if __name__=='__main__':
    result=unittest.TextTestRunner(stream=sys.stdout,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(GateTests))
    failed=len(result.failures)+len(result.errors)
    report={'results':{'gate-harness':dict(passed=result.testsRun-failed-len(result.skipped),failed=failed,skipped=len(result.skipped))}}
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps(report,indent=2)+'\n')
    raise SystemExit(0 if result.wasSuccessful() else 1)
