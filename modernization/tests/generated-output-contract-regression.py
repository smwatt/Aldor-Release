#!/usr/bin/env python3
# generated-output-contract-regression.py: Build43.4b: generation contracts
# and separately identified executable controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build43.4b: generation contracts and separately identified executable controls."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from generated_output_diagnostics import generation_diagnostics_match
from native_test_toolchain import cc_command, cxx_command


SUBJECTS = ('hilbert0', 'matops', 't619', 'forn4', 't934', 't1024', 't1142')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    ap.add_argument('--case', action='append', choices=SUBJECTS)
    args = ap.parse_args()
    root, src = args.build_root.resolve(), args.source_root.resolve()
    tests = src/'lib/axllib/test'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='generated-output-contracts-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='', PYTHONDONTWRITEBYTECODE='1')
    spec = importlib.util.spec_from_file_location('hl', src/'hosted-link.py')
    hl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hl)
    linker = hl.HostedLinker(root, src, cache=out/'metadata-cache')
    contract = json.loads((src/'modernization/tests/build43-4-output-contract.json').read_text())['cases']
    selected = [c for c in contract if Path(c['source']).stem in (args.case or SUBJECTS)]
    selected = [c for c in selected if c['output'] not in ('hilbert.c',)]
    results, commands, matrix, optional = {}, [], [], []
    compilers = [('Clang21', shutil.which('clang')),
                 ('GCC15', shutil.which('gcc-mp-15') or shutil.which('gcc-15'))]

    def check(name, okay, reason=''):
        results[name] = dict(passed=int(okay), failed=int(not okay), skipped=0, incomplete=0, reason=reason)

    def run(label, argv, work, cwd=None):
        argv = list(map(str, argv))
        p = subprocess.run(argv, cwd=cwd or work, env=env, capture_output=True, timeout=120)
        (work/(label+'.stdout')).write_bytes(p.stdout)
        (work/(label+'.stderr')).write_bytes(p.stderr)
        commands.append(dict(argv=argv, cwd=str(cwd or work), exit=p.returncode))
        return p

    def generation(name, p, source):
        okay = p.returncode == 0 and generation_diagnostics_match(source, p.stdout, p.stderr)
        check(name, okay, '' if okay else 'Unexpected source diagnostic or generation failure; retained streams')
        return okay

    cflags = ['-std=c99', '-pedantic-errors', '-Werror=strict-prototypes', '-Werror=unused-result', '-Werror=unused-value',
              '-I'+str(root/'include'), '-I'+str(tests)]
    done = set()
    for mode in ('modern', 'historical'):
        flags = ['-Qscalar-emit', '-Qcfold-new', '-Qpeep-new'] if mode == 'modern' else [
            '-Qno-scalar-emit', '-Qno-cfold-new', '-Qno-peep-new']
        for case in selected:
            subject = Path(case['source']).stem
            label = mode+'/'+case['output']
            work = out/mode/case['output']
            work.mkdir(parents=True)
            options = case['options']
            p = run('directive', [root/'bin/aldor', *options, *flags, '-F'+case['kind'],
                    '-R', work, case['source']], work, tests)
            if not generation(label+'/original-directive', p, case['source']):
                continue
            actual = work/case['output']
            repeat = work/'repeat'
            repeat.mkdir()
            p = run('repeat', [root/'bin/aldor', *options, *flags, '-F'+case['kind'],
                    '-R', repeat, case['source']], work, tests)
            check(label+'/deterministic-bytes', p.returncode == 0 and
                  generation_diagnostics_match(case['source'], p.stdout, p.stderr) and
                  actual.read_bytes() == (repeat/case['output']).read_bytes())
            matrix.append(dict(output=case['output'],profile=mode,status='GENERATED',
                original_options=options,source_sha256=hl.digest(tests/case['source']),
                actual=str(actual),sha256=hl.digest(actual),
                expected_advisory_count=p.stdout.count(b'(Warning)')))
            if (subject, mode) not in done:
                done.add((subject, mode))
                audit = out/mode/(subject+'-audit')
                audit.mkdir()
                p = run('source', [root/'bin/aldor', *options, *flags, '-Fao', '-Ffm', '-Fc',
                        '-R', audit, case['source']], audit, tests)
                if not generation(mode+'/'+subject+'/source-compilation', p, case['source']):
                    continue
                checked = audit/'checked'
                checked.mkdir()
                p = run('FOAM-audit', [root/'bin/aldor', '-Q0', *flags, '-Wcheck', '-Fao',
                        '-R', checked, audit/(subject+'.fm')], audit)
                check(mode+'/'+subject+'/serialized-FOAM-audit', p.returncode==0 and not p.stdout and not p.stderr)
                metadata = linker.interface(audit/(subject+'.ao'))
                hl.write_json(audit/'interface.json', metadata)
                check(mode+'/'+subject+'/actual-AO-interface', metadata['initializers'] == [subject])
                if subject == 't1142':
                    checked_source = audit/'source-check'
                    checked_source.mkdir()
                    p = run('source-check', [root/'bin/aldor', *options, *flags, '-Wcheck', '-Fc',
                            '-R', checked_source, case['source']], audit, tests)
                    generation(mode+'/'+subject+'/original-source-Wcheck', p, case['source'])
                # Supply real libax0 when resolving its logical Axiom exports.
                # This is metadata/definition availability, never runtime success.
                if subject in ('hilbert0','matops','t619'):
                    plan = linker.resolve(audit/(subject+'.ao'), [root/'lib/libax0.al'])
                    hl.write_json(audit/'dependency-plan.json', plan)
                    axiom = [m for m in plan['discovered'] if m['id'] in plan['selected'] and
                             'axiom' in m['interface']['initializers']]
                    check(mode+'/'+subject+'/real-logical-axiom-provider',
                          len(axiom) == 1 and axiom[0]['member'] == 'attrib.ao')
                    foreign = [x for x in plan['external_imports'] if x['declaration']['protocol']=='Lisp']
                    optional.append(dict(subject=subject,profile=mode,status='NOT_EXECUTED',
                        logical_provider=axiom[0]['id'] if axiom else None,
                        provider_sha256=axiom[0]['sha256'] if axiom else None,
                        reason='Real AO closure resolves; legacy Axiom Lisp foreign runtime is outside this generation contract',
                        foreign_names=sorted(set(x['declaration']['identity'] for x in foreign))))
            else:
                audit = out/mode/(subject+'-audit')
                metadata = json.loads((audit/'interface.json').read_text())
            code = actual if case['kind']=='c' else audit/(subject+'.c')
            if subject == 'forn4':
                for header in re.findall(r'^#include "([^"]+)"', code.read_text(), re.M):
                    if header != 'foam_c.h':
                        (code.parent/header).write_text('#include "foam_c.h"\nextern FiWord earth;\n'
                            'void xxbar(void);FiWord xxfoo(FiWord,FiWord);FiWord xxboo(FiWord,FiWord);'
                            'FiWord xxhoo(FiWord,FiWord);void xxmover(FiWord);\n')
            for family, cc in compilers:
                if not cc:
                    check(label+'/'+family+'/available', False, 'Required strict C99 compiler unavailable')
                    continue
                p = run(family+'-syntax', [cc, *cflags, '-fsyntax-only', code], work)
                check(label+'/'+family+'/actual-generated-C99', p.returncode == 0 and not p.stdout and not p.stderr)
            if case['kind']=='lsp':
                if subject == 'forn4':
                    optional.append(dict(subject=subject,profile=mode,status='NOT_EXECUTED',
                        reason='C foreign interfaces compile and run in the native provider control; standalone Lisp definitions compile/load, but hosted C-provider initialization is outside the original generation contract'))
                for execution in ('source','compiled'):
                    directory = work/execution
                    directory.mkdir()
                    if not shutil.which('sbcl'):
                        required = env.get('ALDOR_PRIMITIVE_REQUIRE_LISP')=='1'
                        results[label+'/'+execution+'/Lisp-definitions'] = dict(passed=0,failed=int(required),skipped=int(not required),incomplete=0)
                        continue
                    program = '(load '+json.dumps(str(root/'lib/foam_l.lsp'))+')\n'
                    if execution=='compiled':
                        program += '(multiple-value-bind (file warnings failure) (compile-file '+json.dumps(str(actual))+\
                            ' :output-file '+json.dumps(str(directory/'module.fasl'))+' :verbose nil :print nil)\n'\
                            '(assert (not warnings)) (assert (not failure)) (load file))\n'
                    else:
                        program += '(load '+json.dumps(str(actual))+')\n'
                    # Defined domain exports stay Nil until the actual generated
                    # client initializer runs. No runtime provider is fabricated.
                    for g in metadata['globals']:
                        if g['direction']=='export' and g['protocol']=='Foam' and g['carrier']=='Word':
                            program += '(assert (null (symbol-value (intern '+json.dumps('G-'+g['identity'])+' "FOAM-USER"))))\n'
                    program += '(format t "DEFINITIONS ONLY PASS~%")\n'
                    driver = directory/'driver.lsp'
                    driver.write_text(program)
                    p = run('definitions', ['sbcl','--dynamic-space-size','4096','--noinform','--no-userinit',
                            '--no-sysinit','--script',driver], directory)
                    check(label+'/'+execution+'/Lisp-definitions', p.returncode==0 and
                          p.stdout==b'DEFINITIONS ONLY PASS\n' and not p.stderr)

    # The historical Q1 crash and Q2 complaint are checked where they occurred.
    if 't1024' in (args.case or SUBJECTS):
        for mode in ('modern','historical'):
            optional.append(dict(subject='t1024',profile=mode,status='NOT_CONSTRUCTED',
                reason='No public private-NilRec instance is invented. The original Q1/Q2 crash regression requires audited FOAM and actual C compilation, checked at Q0 through Q3.'))
            flags = ['-Qscalar-emit','-Qcfold-new','-Qpeep-new'] if mode=='modern' else [
                '-Qno-scalar-emit','-Qno-cfold-new','-Qno-peep-new']
            for level in range(4):
                work=out/mode/('NilRec-Q'+str(level));work.mkdir()
                p=run('generate',[root/'bin/aldor','-Q'+str(level),*flags,'-Wcheck','-Ffm','-Fc','-Fao',
                    '-R',work,'t1024.as'],work,tests)
                generation(mode+'/NilRec/Q'+str(level)+'/audit-and-generate',p,'t1024.as')
                for family,cc in compilers:
                    if cc:
                        p=run(family+'-compile',[cc,*cflags,'-c',work/'t1024.c','-o',work/(family+'.o')],work)
                        check(mode+'/NilRec/Q'+str(level)+'/'+family+'/compile',not p.returncode and not p.stderr)

    # Executable controls use actual public contracts, separately from generation.
    if 't934' in (args.case or SUBJECTS):
        for family,cc in compilers:
            if not cc:continue
            work=out/('POSIX-'+family);work.mkdir()
            p=run('compile',[cc,*cflags,src/'modernization/tests/build43-4b-posix-control.c','-o',work/'program'],work)
            check(family+'/POSIX-native/compile',not p.returncode and not p.stderr)
            if not p.returncode:
                p=run('execute',[work/'program'],work)
                check(family+'/POSIX-native/wait-waitpid-status-pipe',not p.returncode and
                      p.stdout==b'POSIX STATUS PASS\n' and not p.stderr)
    for subject in ('t934','t1142'):
        if subject not in (args.case or SUBJECTS):continue
        for mode in ('modern','historical'):
            work=out/mode/(subject+'-execution');work.mkdir()
            source=(tests/(subject+'.as')).read_bytes()
            tail=((src/'modernization/tests/build43-4b-process-control.as').read_bytes() if subject=='t934' else
                  b'\nimport from ExpressionTree, Boolean;\nif not leaf?(sample$ExpressionTree) then error "tree leaf contract";\nprint << "TREE SAMPLE PASS" << newline;\n')
            (work/(subject+'.as')).write_bytes(source+b'\n'+tail)
            flags=['-Qscalar-emit','-Qcfold-new','-Qpeep-new'] if mode=='modern' else [
                '-Qno-scalar-emit','-Qno-cfold-new','-Qno-peep-new']
            p=run('generate',[root/'bin/aldor','-O',*flags,'-Wcheck','-Fc','-Fao',subject+'.as'],work)
            if not generation(mode+'/'+subject+'/public-control-generation',p,subject+'.as'):continue
            for family,cc in compilers:
                if not cc:continue
                p=run(family+'-compile',[cc,*cflags,'-c',work/(subject+'.c'),'-o',work/(family+'.o')],work)
                check(mode+'/'+subject+'/'+family+'/public-control-C99',not p.returncode and not p.stderr)
                if p.returncode:continue
                code=(work/(subject+'.c')).read_text()
                entry=re.search(r'extern FiClos (G_\w+_'+subject+r');',code)
                if not entry:
                    check(mode+'/'+subject+'/entry',False);continue
                driver=work/(family+'-driver.c')
                driver.write_text('#include "'+subject+'.c"\nint main(void){fiInitialiseFpu();INIT__0_'+subject+'();fiCall0(void,'+entry[1]+');return 0;}\n')
                p=run(family+'-driver',[cc,*cflags,'-c',driver,'-o',work/(family+'-driver.o')],work)
                check(mode+'/'+subject+'/'+family+'/driver-C99',not p.returncode and not p.stderr)
                if p.returncode:continue
                p=run(family+'-link',[*cxx_command(),work/(family+'-driver.o'),root/'lib/libaxllib.a',root/'lib/libfoam.a','-lm','-o',work/(family+'-program')],work)
                check(mode+'/'+subject+'/'+family+'/public-control-link',not p.returncode and not p.stderr)
                if not p.returncode:
                    p=run(family+'-execute',[work/(family+'-program')],work)
                    check(mode+'/'+subject+'/'+family+'/public-control-execution',not p.returncode and not p.stderr and
                          p.stdout==(b'ALDOR PROCESS PASS\n' if subject=='t934' else b'TREE SAMPLE PASS\n'))

    # Diagnostics themselves are a strict oracle, not a broad warning allowlist.
    if 't1142' in (args.case or SUBJECTS):
        fixture=(out/'modern/t1142.c/directive.stdout').read_bytes()
        check('diagnostic-oracle/reject-extra-warning',not generation_diagnostics_match('t1142.as',fixture+b'warning: unexpected\n',b''))
        check('diagnostic-oracle/reject-missing-warning',not generation_diagnostics_match('t1142.as',b'',b''))
        check('diagnostic-oracle/reject-stderr',not generation_diagnostics_match('t1142.as',fixture,b'error\n'))
    counts={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped','incomplete')}
    data=dict(results=results,counts=counts,matrix=matrix,optional_integrations=optional,
              commands=commands+linker.commands,compiler_sha256=hl.digest(root/'bin/aldor'),artifact_dir=str(out),
              scope='Generation, type/audit/C99 and definition-loading checks are not runtime execution. Only named public controls execute; no NilRec private instance or Axiom/hosted-C provider is invented.')
    text=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(text)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Generated output contracts: '+str(counts)+' artifacts '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':
    raise SystemExit(main())
