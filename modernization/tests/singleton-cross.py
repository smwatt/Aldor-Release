#!/usr/bin/env python3
# singleton-cross.py: Check singleton representation, separately compiled
# values and type rules.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Check singleton representation, separately compiled values and type rules.

The leaf allocation check calls actual emitted functions without module setup;
the separate Aldor client checks valid managed values and mutable aliasing.
Neither check claims allocation-free domain construction or library bootstrap.
"""

from native_test_toolchain import sbcl_path, CYGWIN, DEAD_STRIP
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from native_test_toolchain import cc_command, cxx_command


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    source = args.source.resolve()
    tests = source / 'modernization/tests'
    (root / 'testout').mkdir(exist_ok=True)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / 'testout')
    out = Path(tempfile.mkdtemp(prefix='singleton-cross-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='')
    env['PATH'] = os.pathsep.join((str(root / 'bin'), str(root / 'toolbin'),
                                   os.environ['PATH']))
    libraries = [root / 'lib/libfoam.a', root / 'lib/libfoamlib.a']
    if CYGWIN:
        # PE links retain the runtime initializer's AxlLib dependencies.
        libraries = ['-Wl,--start-group', *libraries, root / 'lib/libaxllib.a',
                     '-Wl,--end-group']
    results = {}
    commands = []
    fixtures = ('singleton-provider.as', 'singleton-client.as',
                'singleton-raw.as', 'singleton-narrow.as')
    inputs = [root / 'bin/aldor', root / 'lib/libaxllib.al',
              root / 'lib/libfoamlib.al', root / 'include/foam_c.h']
    inputs.extend(tests / name for name in fixtures)
    hashes = {str(path): digest(path) for path in inputs}

    def check(name, ok, count=1):
        results[name] = dict(passed=count if ok else 0, failed=int(not ok), skipped=0)
        return ok

    def optional(name, reason):
        results[name] = dict(passed=0, failed=0, skipped=1, reason=reason)

    def run(work, name, argv):
        argv = list(map(str, argv))
        try:
            proc = subprocess.run(argv, cwd=work, env=env, capture_output=True,
                                  text=True, timeout=120)
        except (OSError, subprocess.TimeoutExpired) as error:
            proc = subprocess.CompletedProcess(argv, 125, '', str(error))
        (work / (name + '.out')).write_text(proc.stdout)
        (work / (name + '.err')).write_text(proc.stderr)
        commands.append(dict(name=name, argv=argv, cwd=str(work), exit=proc.returncode))
        return proc

    def clean(proc):
        errors = ('Compiler bug', 'Program fault', '(Error)', '(Fatal Error)',
                  'Unhandled Exception')
        return proc.returncode == 0 and not any(
            error in proc.stdout + proc.stderr for error in errors)

    def hosted(work):
        # Copy exact emitted identity Progs into a normalized FOAM driver.
        # This tests the backend transport, not unsupported hosted library
        # bootstrap. The original bodies/signatures are retained verbatim.
        programs = []
        for module, names in (('raw', ('liftRaw', 'unliftRaw')),
                              ('provider', ('genericLift', 'genericUnlift'))):
            text = (work / ('singleton-' + module + '.fm')).read_text()
            for name in names:
                match = re.search(r'\(Const \d+ ' + name + r'\)\s*(\(Prog\b)', text)
                if not check('hosted/extract/' + name, bool(match)):
                    return
                start = match.start(1)
                depth = 0
                for end in range(start, len(text)):
                    depth += (text[end] == '(') - (text[end] == ')')
                    if depth == 0:
                        break
                program = text[start:end + 1]
                if not check('hosted/identity/' + name,
                             bool(re.search(r'\(Seq \(Return \(Par [01] x\)\)\)\)$',
                                            program))):
                    return
                programs.append(program)
        target = work / 'hosted'
        target.mkdir()
        declarations = ' '.join('(Decl Prog "leaf" -1 4)' for _ in programs)
        definitions = '\n'.join(f'(Def (Const {i}) {body})'
                                 for i, body in enumerate(programs, 1))
        fixture = '''(Unit
 (DFmt
  (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init)
                 (GDecl SInt "answer" -1 4 0 Foam))
  (DDecl Consts (Decl Prog "smoke" -1 4) DECLARATIONS)
  (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv)
  (DDecl Records (Decl SInt "value" -1 4)))
 (DDef
  (Def (Const 0)
   (Prog 0 3 NOp 0 8192 0 0 0 (DDecl Params)
    (DDecl Locals (Decl Rec "original" -1 5) (Decl Rec "returned" -1 5))
    (DFluid) (DEnv 4)
    (Seq
     (Set (Glo 1) (OCall SInt (Const 2) (Env 0)
                    (OCall SInt (Const 1) (Env 0) (SInt 42))))
     (If (BCall SIntEQ (Glo 1) (SInt 42)) 0)
     (BCall Halt (SInt 101)) (Label 0)
     (Set (Loc 0) (RNew 5))
     (Set (RElt 5 (Loc 0) 0) (SInt 17))
     (Set (Loc 1) (Cast Rec
       (OCall Word (Const 4) (Env 0) (Nil)
         (OCall Word (Const 3) (Env 0) (Nil) (Cast Word (Loc 0))))))
     (If (BCall PtrEQ (Cast Ptr (Loc 0)) (Cast Ptr (Loc 1))) 1)
     (BCall Halt (SInt 102)) (Label 1)
     (Set (RElt 5 (Loc 1) 0) (SInt 42))
     (If (BCall SIntEQ (RElt 5 (Loc 0) 0) (SInt 42)) 2)
     (BCall Halt (SInt 103)) (Label 2) (Return (Values)))))
  DEFINITIONS
  (Def (Glo 0) (Clos (Env 0) (Const 0)))
  (Def (Glo 1) (SInt 0))))
'''
        fixture = fixture.replace('DECLARATIONS', declarations)
        (target / 'smoke.fm').write_text(fixture.replace('DEFINITIONS', definitions))
        proc = run(target, 'interpreter', [root / 'bin/aldor', '-Ginterp', 'smoke.fm'])
        check('hosted/normalized-FOAM/interpreter', clean(proc))
        for backend, option, suffix, runtime in (
                ('SBCL', '-Scommon', 'lsp', 'foam_l.lsp'),
                ('Guile', '-Sscheme', 'scm', 'foam_s.scm')):
            output = target / ('smoke.' + suffix)
            proc = run(target, backend + '-generate',
                       [root / 'bin/aldor', option, '-Flsp=' + str(output), 'smoke.fm'])
            if not check('hosted/' + backend + '/generation', clean(proc)):
                continue
            binary = shutil.which('sbcl' if backend == 'SBCL' else 'guile')
            if not binary:
                required = env.get('ALDOR_PRIMITIVE_REQUIRE_' +
                                   ('LISP' if backend == 'SBCL' else 'SCHEME')) == '1'
                if required:
                    check('hosted/' + backend + '/availability', False)
                else:
                    optional('hosted/' + backend + '/execution', 'runtime not on PATH')
                continue
            for mode in ('source', 'compiled'):
                filename = sbcl_path if backend == 'SBCL' else str
                runtime_path = json.dumps(filename(root / 'lib' / runtime))
                generated_path = json.dumps(filename(output))
                if backend == 'SBCL':
                    load = '(load ' + generated_path + ')'
                    if mode == 'compiled':
                        load = '(load (compile-file ' + generated_path + '))'
                    body = (f'(load {runtime_path})\n{load}\n'
                            '(in-package "FOAM-USER")\n(|CCall| |G-smoke|)\n'
                            '(assert (= |G-answer| 42))\n(format t "SINGLETON PASS~%")\n')
                    argv = [binary, '--noinform', '--script']
                else:
                    load = '(load ' + generated_path + ')'
                    if mode == 'compiled':
                        compiled = json.dumps(str(target / 'smoke.go'))
                        load = ('(use-modules (system base compile))\n'
                                f'(compile-file {generated_path} #:output-file {compiled} '
                                '#:env (current-module))\n'
                                f'(load-compiled {compiled})')
                    body = (f'(load {runtime_path})\n{load}\n(|CCall| |G-smoke|)\n'
                            '(if (= |G-answer| 42) (display "SINGLETON PASS\\n") '
                            '(error "wrong result"))\n')
                    argv = [binary, '--no-auto-compile', '-s']
                driver = target / (backend + '-' + mode + '.' + suffix)
                driver.write_text(body)
                proc = run(target, backend + '-' + mode, [*argv, filename(driver)])
                check('hosted/' + backend + '/' + mode,
                      clean(proc) and 'SINGLETON PASS' in proc.stdout)

    for q in (0, 3, 5):
        work = out / ('Q' + str(q))
        work.mkdir()
        for name in fixtures:
            shutil.copyfile(tests / name, work / name)
        flags = [root / 'bin/aldor', '-Q' + str(q), '-laxllib']
        generated = True
        for module in ('provider', 'raw'):
            proc = run(work, module, [*flags, '-Fao', '-Fo', '-Fc', '-Ffm',
                                      'singleton-' + module + '.as'])
            generated &= check(f'Q{q}/{module}/generation', clean(proc))
        if not generated:
            continue

        # A client must work from the producer interface/object alone.
        (work / 'singleton-provider.as').unlink()
        proc = run(work, 'client', [*flags, '-Fao', '-Fc', '-Ffm', '-Fx=client',
                                   'singleton-client.as', 'singleton-provider.o',
                                   'singleton-raw.o'])
        if check(f'Q{q}/client/generation-source-removed', clean(proc)):
            interpreter = work / 'interpreter'
            interpreter.mkdir()
            for name in ('singleton-client.ao', 'singleton-provider.ao', 'singleton-raw.ao'):
                shutil.copyfile(work / name, interpreter / name)
            for name, argv in (
                    ('native', [work / 'client']),
                    ('interpreter', [*flags, '-Ginterp', 'singleton-client.ao'])):
                proc = run(interpreter if name == 'interpreter' else work, name, argv)
                check(f'Q{q}/{name}/managed-values-aliasing-once',
                      clean(proc) and proc.stdout ==
                      'Singleton Cross PASS=25 FAIL=0 SKIP=0\n', 25)

        # The old inliner also rejects an ordinary generic Int32 identity
        # followed by scalar comparison. Keep this separate-call control
        # explicit rather than attributing that inherited failure to Cross.
        proc = run(work, 'narrow', [*flags, '-Qno-inline', '-Fao', '-Fx=narrow',
                                   'singleton-narrow.as', 'singleton-provider.o',
                                   'singleton-raw.o'])
        if check(f'Q{q}/narrow/no-inline-generation', clean(proc)):
            proc = run(work, 'narrow-native', [work / 'narrow'])
            check(f'Q{q}/narrow/no-inline-native', clean(proc) and
                  proc.stdout == 'Singleton narrow PASS=1 FAIL=0 SKIP=0\n')
            narrow_interp = work / 'narrow-interpreter'
            narrow_interp.mkdir()
            for name in ('singleton-narrow.ao', 'singleton-provider.ao', 'singleton-raw.ao'):
                shutil.copyfile(work / name, narrow_interp / name)
            proc = run(narrow_interp, 'run', [*flags, '-Qno-inline', '-Ginterp',
                                             'singleton-narrow.ao'])
            check(f'Q{q}/narrow/no-inline-interpreter', clean(proc) and
                  proc.stdout == 'Singleton narrow PASS=1 FAIL=0 SKIP=0\n')

        # Inspect all emitted lift/unlift entries, including the generic T
        # argument. Transport has no wrapper record, field operation or call.
        for module in ('provider', 'raw'):
            code = (work / ('singleton-' + module + '.c')).read_text()
            functions = re.findall(
                r'static\s+(\w+)\s*\n(CF\d+_\w+)\(([^)]*)\)\s*\n'
                r'\{\s*return (P\d+_x);\s*\}', code)
            leaves = [row for row in functions if re.search(
                r'_(?:lift|unlift|genericLift|genericUnlift)', row[1])]
            expected = 16 if module == 'provider' else 6
            if not check(f'Q{q}/{module}/identity-entry-bodies',
                         len(leaves) == expected, expected):
                continue
            calls = []
            for result, name, params, returned in leaves:
                args = params.split(',')
                value_type = args[-1].strip().split()[0]
                values = ['fiNil'] + ['(FiWord) 0'] * (len(args) - 2)
                if value_type == 'FiBits128':
                    values.append('wide')
                    calls.append(f'        returned = {name}({", ".join(values)});')
                    calls.append('        if (returned.lo != wide.lo || '
                                 'returned.hi != wide.hi) return 3;')
                else:
                    values.append(f'({value_type}) 42')
                    calls.append(f'        if ({name}({", ".join(values)}) != '
                                 f'({result}) 42) return 3;')
            driver = '''#include "foam_c.h"
static unsigned long allocations;
static double *countAlloc(unsigned long n, int tag)
{
    ++allocations;
    return fi0Alloc(n, tag);
}
static double *countRecAlloc(unsigned long n, int tag)
{
    ++allocations;
    return fi0RecAlloc(n, tag);
}
#define fi0Alloc countAlloc
#define fi0RecAlloc countRecAlloc
'''
            driver += '#include "singleton-' + module + '.c"\n'
            driver += '#undef fi0Alloc\n#undef fi0RecAlloc\n'
            driver += 'int main(void)\n{\n    unsigned i;\n'
            if module == 'raw':
                driver += ('    FiBits128 wide = {UINT64_C(0x0123456789abcdef), '
                           'UINT64_C(0xfedcba9876543210)};\n'
                           '    FiBits128 returned;\n')
            driver += '    for (i = 0; i < 100; ++i) {\n'
            driver += '\n'.join(calls) + '\n    }\n'
            driver += '    return allocations != 0;\n}\n'
            (work / (module + '-driver.c')).write_text(driver)
            proc = run(work, module + '-C99', [
                *cc_command(), '-std=c99', '-pedantic-errors', '-O0',
                '-ffunction-sections', '-fdata-sections', '-I' + str(root / 'include'),
                '-c', module + '-driver.c', '-o', module + '-driver.o'])
            valid = check(f'Q{q}/{module}/C99', clean(proc))
            if valid:
                proc = run(work, module + '-link', [
                    *cxx_command(), module + '-driver.o', DEAD_STRIP,
                    *libraries, '-lm',
                    '-o', module + '-driver'])
                valid = check(f'Q{q}/{module}/link', clean(proc))
            if valid:
                proc = run(work, module + '-zero-allocation',
                           [work / (module + '-driver')])
                check(f'Q{q}/{module}/leaf-value-zero-allocation', clean(proc),
                      100 * expected)

        # Layout is the physical component type, including 32-bit scalars.
        code = (work / 'singleton-raw.c').read_text()
        for physical in ('FiSInt', 'FiBits32'):
            pattern = (r'struct Fmt\d+ \{\s*' + physical + r' X0_head;\s*'
                       + physical + r' X1_value;\s*' + physical + r' X2_tail;\s*\};')
            check(f'Q{q}/layout/{physical}', bool(re.search(pattern, code)))
        wide_pattern = (r'struct Fmt\d+ \{\s*FiBits32 X0_head;\s*'
                        r'FiBits128 X1_value;\s*FiBits32 X2_tail;\s*\};')
        check(f'Q{q}/layout/FiBits128', bool(re.search(wide_pattern, code)))

        # Call the actual emitted constructors and getters. One record is
        # expected; its singleton field must not allocate another record.
        layout_checks = []
        for constructor, getter, physical in (
                ('newRawCells', 'rawCellValue', 'FiSInt'),
                ('newCells32', 'cellValue32', 'FiBits32')):
            ctor = re.search(r'static (PFmt\d+) (CF\d+_' + constructor + r')\(', code)
            get = re.search(r'static \w+ (CF\d+_' + getter + r')\(', code)
            if not check(f'Q{q}/layout/{constructor}/entries', bool(ctor and get)):
                continue
            pointer, function = ctor.groups()
            layout_checks.append(f'''    {{
        volatile {pointer} record;
        unsigned long before = allocations;
        record = {function}(fiNil, 17, 42, 19);
        if (allocations != before + 1) return 4;
        if (sizeof(*record) != 3 * sizeof({physical})) return 5;
        if ({get[1]}(fiNil, record) != 42) return 6;
        stoGc();
        if (record->X0_head != 17 || record->X2_tail != 19) return 7;
        if ({get[1]}(fiNil, record) != 42) return 8;
    }}''')
        if len(layout_checks) == 2:
            ctor = re.search(r'static (PFmt\d+) (CF\d+_newWideCells)\(', code)
            get = re.search(r'static FiBits128 (CF\d+_wideCellValue)\(', code)
            if check(f'Q{q}/layout/wide/entries', bool(ctor and get)):
                layout_checks.append(f'''    {{
        struct NaturalWide {{ FiBits32 head; FiBits128 value; FiBits32 tail; }};
        FiBits128 wide = {{UINT64_C(0x0123456789abcdef),
                          UINT64_C(0xfedcba9876543210)}};
        FiBits128 returned;
        volatile {ctor[1]} record;
        unsigned long before = allocations;
        record = {ctor[2]}(fiNil, 17, wide, 19);
        if (allocations != before + 1) return 9;
        if (sizeof(*record) != sizeof(struct NaturalWide)) return 10;
        returned = {get[1]}(fiNil, record);
        if (returned.lo != wide.lo || returned.hi != wide.hi) return 11;
        stoGc();
        returned = {get[1]}(fiNil, record);
        if (returned.lo != wide.lo || returned.hi != wide.hi) return 12;
    }}''')
            leaf_driver = (work / 'raw-driver.c').read_text()
            preamble = leaf_driver[:leaf_driver.index('int main(void)')]
            (work / 'layout-driver.c').write_text(
                preamble + 'extern void stoGc(void);\nint main(void)\n{\n' +
                '\n'.join(layout_checks) + '\n    return 0;\n}\n')
            proc = run(work, 'layout-C99', [
                *cc_command(), '-std=c99', '-pedantic-errors', '-O0',
                '-ffunction-sections', '-fdata-sections', '-I' + str(root / 'include'),
                '-c', 'layout-driver.c', '-o', 'layout-driver.o'])
            valid = check(f'Q{q}/layout/C99', clean(proc))
            if valid:
                proc = run(work, 'layout-link', [
                    *cxx_command(), 'layout-driver.o', DEAD_STRIP,
                    *libraries, '-lm',
                    '-o', 'layout-driver'])
                valid = check(f'Q{q}/layout/link', clean(proc))
            if valid:
                proc = run(work, 'layout-values-collection-request',
                           [work / 'layout-driver'])
                check(f'Q{q}/layout/values-one-record-collection-request', clean(proc),
                      len(layout_checks))

        negatives = {
            'two-layers': 'bad(x:Cross(Cross(SingleInteger))):SingleInteger == x;',
            'converted-tie': '''
import from SingleInteger;
f(x:SingleInteger,y:Cross(SingleInteger)):SingleInteger == 1;
f(x:Cross(SingleInteger),y:SingleInteger):SingleInteger == 2;
z:SingleInteger := f(1@SingleInteger,2@SingleInteger);
''',
            'direct-result': '''
import from SingleInteger, String;
f(x:SingleInteger):String == "direct";
f(x:Cross(SingleInteger)):SingleInteger == 2;
z:SingleInteger := f(1@SingleInteger);
''',
        }
        for name, body in negatives.items():
            path = work / (name + '.as')
            path.write_text('#include "axllib"\n' + body + '\n')
            proc = run(work, name, [*flags, '-Fao', path.name])
            check(f'Q{q}/reject/{name}', proc.returncode != 0 and
                  '(Error)' in proc.stdout + proc.stderr and
                  'Compiler bug' not in proc.stdout + proc.stderr)

        if q == 0:
            hosted(work)

    check('inputs-preserved', all(digest(Path(path)) == value
                                  for path, value in hashes.items()))
    report = dict(results=results, commands=commands, inputSha256=hashes,
                  artifacts=str(out))
    encoded = json.dumps(report, indent=2) + '\n'
    (out / 'results.json').write_text(encoded)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals = {key: sum(row[key] for row in results.values())
              for key in ('passed', 'failed', 'skipped')}
    print(f'Singleton Cross: {totals}; artifacts: {out}')
    return int(totals['failed'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())
