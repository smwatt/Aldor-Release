#!/usr/bin/env python3
# build42-3a-musttail-regression.py: Build42.3a capability, ordinary
# fallback and gate outcome regression.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build42.3a capability, ordinary fallback and gate outcome regression."""
import argparse,contextlib,io,json,os,re,shlex,subprocess,sys,tempfile
from pathlib import Path
from unittest.mock import patch
import musttail_support as support
from native_test_toolchain import (assembly_function, DIRECT_BRANCH, DIRECT_CALL,
                                   INDIRECT_BRANCH, has_native_float_arithmetic)
from native_test_toolchain import cc_command,has_thread_state_symbol,thread_state_definitions

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);a=ap.parse_args();root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='build42-3a-musttail-',dir=scratch))
    results={};commands=[]
    env=dict(os.environ,ALDORROOT=str(root),PYTHONDONTWRITEBYTECODE='1',ALDORARGS='',PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    def check(name,ok):results[name]=dict(passed=int(ok),failed=int(not ok),skipped=0,incomplete=0)
    def run(name,argv,**kw):
        p=subprocess.run(list(map(str,argv)),env=env,cwd=out,text=True,capture_output=True,timeout=40,**kw);(out/(name+'.out')).write_text(p.stdout);(out/(name+'.err')).write_text(p.stderr);commands.append(dict(argv=list(map(str,argv)),exit=p.returncode));return p
    capability=support.probe(out/'capability');state=capability['status']
    results['mandatory-tail-capability']=dict(passed=int(state=='PASS'),failed=int(state=='FAIL'),skipped=int(state=='SKIP'),incomplete=int(state=='INCOMPLETE'),reason=capability['reason'])
    # Always execute ordinary ABI fallback, including on an unsupported compiler.
    (out/'fallback.as').write_text('#include "axllib"\nimport from SingleInteger;\nf(x:SingleInteger):SingleInteger == x+1;\nprint << f(41) << newline;\n')
    p=run('fallback-build',[root/'bin/aldor','-Q3','-Qno-musttail','-Qno-self-tail','-Ccc='+cc_command()[0],'-laxllib','-Fc','-Fx=fallback','fallback.as']);check('fallback/build',p.returncode==0)
    if p.returncode==0:
        p=run('fallback-run',[out/'fallback']);check('fallback/value',p.returncode==0 and p.stdout=='42\n' and not p.stderr);c=(out/'fallback.c').read_text();check('fallback/no-mandatory-or-uniform-entry','__attribute__((musttail))' not in c and 'fiMustTailAbiN3V2' not in c)
    # Capability is a required positive test on capable compilers, an explicit
    # unsupported test on older ones, and never a successful ordinary call.
    for label,status,expected in [('passing','PASS',7),('unsupported','SKIP',77),('inconclusive','INCOMPLETE',78),('broken','FAIL',1)]:
        with patch.object(sys,'argv',['musttail-support',str(root),'c-musttail-stage1','--','fixture']),patch.object(support,'probe',return_value=dict(status=status,reason='injected')),patch.object(support.subprocess,'call',return_value=7) as call,contextlib.redirect_stdout(io.StringIO()):
            rc=support.main();check('dispatch/'+label,rc==expected and call.call_count==int(status=='PASS'))
    for label in ['calling-convention-data-layout','calling-convention-canonical-environments','foam-protect-scopes','c-musttail-stage4b','c-musttail-scalar-fixture-labels']:
        check('mixed-suite/not-whole-skipped/'+label,not support.requires_musttail(label))
    # Installed but unusable and inconclusive probes cannot become SKIP.
    r=support.probe(out/'missing-compiler',['/nonexistent/aldor-test-compiler']);check('probe/unavailable-is-incomplete',r['status']=='INCOMPLETE')
    vals=[subprocess.CompletedProcess([],0,'',''),subprocess.CompletedProcess([],0,'',''),subprocess.CompletedProcess([],0,'1\n',''),subprocess.CompletedProcess([],1,'','injected supported compile failure')]
    with patch.object(support.subprocess,'run',side_effect=vals):r=support.probe(out/'broken-probe',['fixture'])
    check('probe/advertised-broken-is-fail',r['status']=='FAIL')
    # Include its reporting helper. Status diagnostics belong in validation.log;
    # successful gates are quiet and failures remain visible on the terminal.
    shell=(src/'modernization/validate.sh').read_text();start=shell.index('print_group_counts() {');gate=shell.index('run_core_gate() {');stop=shell.index('\n}',gate)+2;function=shell[start:stop]
    for code,status,aggregate in [(0,'0',0),(1,'1',1),(77,'SKIP',0),(78,'INCOMPLETE',1)]:
        w=out/('shell-'+str(code));w.mkdir()
        stdout='fixture command output\n';stderr='fixture command diagnostic\n' if code else ''
        command='printf %s '+shlex.quote(stdout)+'\nprintf %s '+shlex.quote(stderr)+' >&2\nprintf %s '+str(code)+' > '+shlex.quote(str(w/'command.status'))+'\nexit '+str(code)
        body='set -euo pipefail\nOUT='+shlex.quote(str(w))+'\nSRCROOT='+shlex.quote(str(src))+'\nROOT='+shlex.quote(str(root))+'\nALDOR_TEST_LEVEL=full\ncore_gate_status=0\ncore_progress=0\n'+function+'\nrun_core_gate fixture bash -c '+shlex.quote(command)+'\nprintf "aggregate=%s\\n" "$core_gate_status"\nexit "$core_gate_status"\n'
        p=run('shell-'+str(code),['bash','-c',body])
        terminal=(('Test group fixture: FAIL (status '+str(code)+')\n'
                   +'Gate fixture diagnostic evidence: '+str(w/'fixture.out')+'\n'+stdout
                   +'Gate fixture diagnostic evidence: '+str(w/'fixture.err')+'\n'+stderr)
                  if aggregate else '')+'aggregate='+str(aggregate)+'\n'
        retained = list(w.glob('fixture.work.*'))
        keep = code != 0 or env.get('ALDOR_KEEP_TEST_ARTIFACTS') == '1'
        prefix = 'Retained fixture work: '+str(retained[0])+'\n' if retained else ''
        report = (re.escape(prefix)+r'Test group fixture: [0-9]+s, status='+status
                  +r'; diagnostics '+re.escape(str(w))+r'/fixture\.\{out,err\}\n')
        check('release/'+status,
              len(retained) == int(keep) and all(path.is_dir() for path in retained)
              and p.returncode==aggregate and not p.stderr and p.stdout==terminal
              and (w/'command.status').read_text()==str(code)
              and (w/'fixture.status').read_text()==status+'\n'
              and (w/'fixture.out').read_text()==stdout
              and (w/'fixture.err').read_text()==stderr
              and re.fullmatch(report, (w/'validation.log').read_text()) is not None)
    a='0000 (__DATA,__thread_vars) external _fiThreadState\n';b='0000 (__DATA,__emutls_v) external ___emutls_v.fiThreadState\n'
    check('TLS/native-symbol',has_thread_state_symbol(a) and len(thread_state_definitions(a))==1);check('TLS/emulated-symbol',has_thread_state_symbol(b) and len(thread_state_definitions(b))==1);check('TLS/multiple-definitions-not-merged',len(thread_state_definitions(a+b))==2);check('TLS/no-suffix-guess',not has_thread_state_symbol('_fiThreadStateBogus\n'))
    # Exercise the same procedure boundaries and transfer rules as the gates.
    for ending in ('.cfi_endproc', 'LFE123:', '.seh_endproc', '.size CFU1_loop, .-CFU1_loop'):
        asm = '_CFU1_loop:\n b L14\n' + ending + '\n bl _CFU1_loop\n'
        body = assembly_function(asm, r'CFU\d+_loop')
        check('assembly/boundary/' + ending, bool(body) and 'bl ' not in body[0])
    for label, code, expected in (
            ('rv64-register', 'jr a5', True),
            ('rv64-compressed', 'c.jr x15', True),
            ('rv64-jalr', 'jalr zero, 0(t0)', True),
            ('rv64-numeric', 'jalr x0,x31,0', True),
            ('rv64-local', '.LBB2_3:\n 1:\n jr s11', True),
            ('rv64-return', 'jr ra', False),
            ('rv64-return-numbered', 'jalr x0,0(x1)', False),
            ('rv64-ret', 'ret', False),
            ('rv64-link', 'jalr ra,0(a5)', False),
            ('rv64-link-implicit', 'jalr a5', False),
            ('rv64-comment', 'ret # jr a5', False),
            ('rv64-adjacent', 'ret\n  other:\n jr a5', False),
            ('rv64-type', 'ret\n .type other,@function\n jr a5', False),
            ('arm64', 'br x16', True),
            ('register', 'jmp *%rax', True),
            ('memory', 'jmpq *24(%r10)', True),
            ('seh', '.seh_proc CFU1_loop\n rex64 jmpq *%r8\n .seh_endproc', True),
            ('coff-gcc-register', 'rex.W jmp *%rax', True),
            ('coff-gcc-memory', 'rex.W jmp *(%rax)', True),
            ('leaf', '.LBB0_1:\n jmpq *(%rcx)', True),
            ('macho-gcc-frame-labels', 'LFB123:\nLCFI0:\n br x16', True),
            ('macho-gcc-next-function', 'ret\nLater:\nLFB124:\n br x16', False),
            ('macho-gcc-end', 'ret\nLFE123:\n br x16', False),
            ('local', 'jmp .L4', False),
            ('call', 'callq *%rax\n retq', False),
            ('import', 'jmp *__imp_other(%rip)', False),
            ('coff-gcc-import', 'rex.W jmp *__imp_other(%rip)', False),
            ('thunk', 'jmp other@PLT', False),
            ('comment', 'ret # jmp *%rax', False),
            ('adjacent', 'ret\nLater:\n jmp *%r8', False),
            ('next-seh', 'ret\n.seh_endproc\n jmp *%rax', False)):
        asm = 'CFU1_loop:\n ' + code + '\nCFU2_loop:\n jmp *%rax\n'
        body = assembly_function(asm, r'CFU1_loop')
        check('assembly/' + label, bool(body) and
              bool(re.search(INDIRECT_BRANCH, body[0])) == expected)
    for op in ('bl', 'call', 'callq'):
        check('assembly/recursive/' + op,
              bool(re.search(DIRECT_CALL + r'_?CFU1_loop\b', op + ' _CFU1_loop')))
    for op, branch, call in (
            ('tail', True, False), ('j', True, False), ('c.j', True, False),
            ('jal zero,', True, False), ('jal x0,', True, False),
            ('jal', False, True), ('jal ra,', False, True),
            ('jal x1,', False, True), ('call', False, True)):
        line = '  ' + op + ' CFU1_loop'
        target = r'CFU1_loop\b'
        check('assembly/rv64-direct/' + op,
              bool(re.search(DIRECT_BRANCH + target, line)) == branch and
              bool(re.search(DIRECT_CALL + target, line)) == call and
              not re.search(DIRECT_BRANCH + r'CFU2_loop\b', line))
    ops = ('fadd.d', 'fsub.d', 'fmul.d', 'fdiv.d')
    listing = ''.join('  10:  00107053  ' + op + ' fa0,fa1,fa2\n' for op in ops)
    check('assembly/rv64-float', has_native_float_arithmetic(listing, 'riscv64'))
    for replacement in ('fadd.s', 'fmadd.d', 'faddXd', '# fadd.d'):
        check('assembly/rv64-float/' + replacement,
              not has_native_float_arithmetic(listing.replace('fadd.d', replacement), 'riscv64'))
    # Run only the extracted build-profile function, not the world builder.
    text=(src/'build-fns.sh').read_text();start=text.index('aldor_apply_build_compiler_profile()');stop=text.index('\n}',start)+2;function=text[start:stop]
    body='ALDOR_CALLING_CONVENTION=n3v2\nALDOR_TOOLCHAIN=probe\nALDOR_CC='+shlex.quote(cc_command()[0])+'\nALDORARGS=\n'+function+'\naldor_apply_build_compiler_profile\n';p=run('build-profile',['bash','-c',body]);check('profile/capability-not-family',p.returncode==(0 if state=='PASS' else 2) if state in ('PASS','SKIP') else p.returncode!=0)
    totals={k:sum(x[k] for x in results.values()) for k in ['passed','failed','skipped','incomplete']};data=dict(step='Build42.3a',totals=totals,results=results,capability=capability,commands=commands,artifact_dir=str(out));encoded=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Build42.3a musttail '+str(totals)+' artifacts '+str(out));return 78 if totals['incomplete'] else int(bool(totals['failed']))
if __name__=='__main__':raise SystemExit(main())
