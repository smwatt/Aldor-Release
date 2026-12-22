#!/usr/bin/env python3
# generated-output-foreign-controls.py: Execute selected generated programs
# with independent, typed foreign providers.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Execute selected generated programs with independent, typed foreign providers."""
import argparse
import json
import os
import platform
import shlex
import shutil
from pathlib import Path
import re
import subprocess
import tempfile
from native_test_toolchain import cc_command, cxx_command
from generated_output_diagnostics import generation_diagnostics_match


PROVIDERS = {
    'builtin1': '', 'hilbert': '', 'mandel': '', 'mandel_t': '', 't1088': '',
    'bug1200': '', 'default9': '', 'pack3': '',
    'pack0': 'FiDFlo times(FiDFlo x,FiDFlo y){return x*y;}\n',
    'pack1': '',
    'pack2': '',
    'exptoc2': '''extern void quotient(FiWord,FiWord,FiWord*,FiWord*);
extern void print(FiWord);
void bar(void){FiWord q,r;quotient(37,5,&q,&r);if(q!=7||r!=2)abort();print(q);print(r);}
''',
    'forn3': 'void zzz(FiWord a,FiPtr b,FiPtr c){(void)a;(void)b;(void)c;}\n',
    't947': '''static FiDFlo cell;
FiWord bar(FiDFlo x){if(x!=216.2127)abort();cell=x;return (FiWord)&cell;}
FiWord apply(FiWord p,FiWord index){(void)index;if(p!=(FiWord)&cell)abort();return p;}
''',
    'forn4': '''FiWord earth=42;static unsigned seen;
extern FiWord fact(FiWord);
static FiWord text(FiWord s,FiWord n,unsigned bit){if(strcmp((char*)s,"hello")||n!=2)abort();seen|=bit;return n;}
FiWord moo(FiWord s,FiWord n){return text(s,n,1);}
FiWord noo(FiWord s,FiWord n){return text(s,n,2);}
FiWord xxfoo(FiWord s,FiWord n){return text(s,n,4);}
FiWord xxboo(FiWord s,FiWord n){return text(s,n,8);}
FiWord xxhoo(FiWord s,FiWord n){return text(s,n,16);}
void xxbar(void){seen|=32;}
void xxmover(FiWord x){if(x!=42||seen!=63)abort();puts("FOREIGN INTERFACE PASS");}
''',
    'forn5': '''FiSFlo x_(FiWord aa,FiWord bb,FiWord cc,FiWord dd,FiWord ee,FiWord ff,FiWord gg,FiWord hh,FiSInt nb,FiSInt ne){
FiComplexSF *a=(FiComplexSF*)aa;FiComplexDF *f=(FiComplexDF*)ff;
FiSInt *c=(FiSInt*)cc,*g=(FiSInt*)gg;FiDFlo *d=(FiDFlo*)dd;FiSFlo *h=(FiSFlo*)hh;
if(a->real!=1.5f||a->imag!=2.5f||*c!=99||*d!=101.1||nb!=5||ne!=5||strcmp((char*)bb,"hello")||strcmp((char*)ee,"world")||f->real!=5.5||f->imag!=6.5)abort();
for(int i=0;i<10;++i)if(g[i]!=1000)abort();
a->real=1000;a->imag=2000;*(char*)bb='X';*(char*)ee='X';*c=5000;*d=89.8;f->real=67.5;f->imag=68.5;
for(int i=0;i<10;++i)g[i]=0;for(int i=0;i<6;++i)h[i]=(FiSFlo)(10+i);return 3.5f;}
FiSFlo y_(FiWord aa,FiWord bb,FiWord cc,FiWord dd,FiWord ee,FiWord ff,FiWord gg,FiWord hh,FiSInt nb,FiSInt ne){
FiComplexSF *a=(FiComplexSF*)aa;FiComplexDF *f=(FiComplexDF*)ff;
if(a->real!=1.5f||a->imag!=2.5f||*(FiSInt*)cc!=99||*(FiDFlo*)dd!=101.1||nb!=5||ne!=5||strcmp((char*)bb,"hello")||strcmp((char*)ee,"world")||f->real!=5.5||f->imag!=6.5)abort();
for(int i=0;i<10;++i)if(((FiSInt*)gg)[i]!=1000)abort();
for(int i=0;i<6;++i)if(((FiSFlo*)hh)[i]!=(FiSFlo)(10+i))abort();return 3.5f;}
''',
    'forn6o': '''FiDFlo y_(FiWord a,FiWord b){if(*(FiSInt*)a!=7||((FiComplexSF*)b)->real!=3)abort();return 3.75;}
FiSInt x_(FiDFlo (*f)(FiWord,FiWord),FiWord p,void (*g)(FiWord,FiWord,int)){
if(*(FiSInt*)p!=1)abort();FiSInt n=7;FiComplexSF z={3,4};FiSFlo s=1.25f;char text[]="callback";
FiDFlo answer=f((FiWord)&n,(FiWord)&z);if(answer!=99.9&&answer!=3.75)abort();g((FiWord)&s,(FiWord)text,8);return 42;}
'''
}


# Original callback fixtures, independent of the generator's declarations.
# The Word parameters are the established address carriers; dereference the
# actual by-reference integer/complex arguments and exercise both result ABIs.
PROVIDERS['forn6'] = PROVIDERS['forn6o']
_COMPLEX_CALLBACK_PROVIDER = r"""
static int xcalls, ycalls;
#ifdef ABI_RETURN_STRUCT
extern FiComplexSF xl1_(void);
static FiComplexSF invoke(FiComplexSF (*f)(void)) { return f(); }
FiComplexSF x_(void) { ++xcalls; FiComplexSF z={3.25f,-4.5f};return z; }
#else
extern void xl1_(FiComplexSF *);
static FiComplexSF invoke(void (*f)(FiComplexSF *)) { FiComplexSF z;f(&z);return z; }
void x_(FiComplexSF *r) { ++xcalls;r->real=3.25f;r->imag=-4.5f; }
#endif
static void verify(void) {
    FiComplexSF z;
    if(xcalls!=4 || ycalls!=2)abort();
#ifdef ABI_RETURN_STRUCT
    z=xl1_();
#else
    xl1_(&z);
#endif
    if(z.real!=99.9f || z.imag!=99.9f)abort();
    puts("COMPLEX CALLBACK ABI PASS");
}
#ifdef ABI_RETURN_STRUCT
void y_(FiComplexSF (*f)(void)) {
#else
void y_(void (*f)(FiComplexSF *)) {
#endif
    FiComplexSF z=invoke(f);
    ++ycalls;
    if(ycalls==1) {
        if(z.real!=99.9f || z.imag!=99.9f || atexit(verify))abort();
    } else if(ycalls==2) {
        if(z.real!=3.25f || z.imag!=-4.5f)abort();
    } else abort();
}
"""
PROVIDERS['forn7'] = _COMPLEX_CALLBACK_PROVIDER
PROVIDERS['forn7a'] = '#define ABI_RETURN_STRUCT\n'+_COMPLEX_CALLBACK_PROVIDER


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    ap.add_argument('--case', action='append', help='original source stem, for example forn6')
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='generated-foreign-controls-', dir=scratch))
    tests = src/'lib/axllib/test'
    commands, results, outputs = [], {}, {}
    cases = json.loads((src/'modernization/tests/build43-4-output-contract.json').read_text())['cases']
    # Generation-only regressions do not acquire an invented public runtime
    # construction merely because their textual references are accepted.
    selected = [c for c in cases if c['accepted'] and c['kind'] in ('c', 'fm')
                and c.get('acceptance_contract') != 'generation']
    selected += [c for c in cases if c['output'] == 'forn4.c' and not c['accepted']]
    selected += [dict(source=name+'.as', output=name+'.c', kind='c', accepted=True,
                      options=['-Nsys=fortran-cmplx-'+abi])
                 for name, abi in [('forn6', 'void'), ('forn7', 'void'), ('forn7a', 'struct')]]
    if a.case:
        unknown = set(a.case) - {Path(c['source']).stem for c in selected}
        if unknown:
            ap.error('unknown generated-output subject: '+', '.join(sorted(unknown)))
        selected = [c for c in selected if Path(c['source']).stem in a.case]
    if not selected:
        ap.error('no generated-output subjects selected')
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='')

    def check(name, ok, reason=''):
        results[name] = dict(passed=int(ok), failed=int(not ok), skipped=0, incomplete=0, reason=reason)

    def run(name, argv, work, cwd=None):
        argv = list(map(str, argv))
        p = subprocess.run(argv, cwd=cwd or work, env=env, capture_output=True, timeout=120)
        (work/(name+'.stdout')).write_bytes(p.stdout)
        (work/(name+'.stderr')).write_bytes(p.stderr)
        commands.append(dict(argv=argv, cwd=str(cwd or work), exit=p.returncode))
        return p

    def actual_fortran(subject, label, work, expected):
        selected_fc = os.environ.get('ALDOR_FORTRAN_CC')
        if not selected_fc:
            selected_fc = next((shutil.which(name) for name in
                ('gfortran-mp-15', 'gfortran-15', 'gfortran15', 'gfortran') if shutil.which(name)), None)
        if not selected_fc:
            required = os.environ.get('ALDOR_PRIMITIVE_REQUIRE_FORTRAN') == '1'
            results[label+'/actual-Fortran-available'] = dict(passed=0, failed=int(required),
                skipped=int(not required), incomplete=0, reason='GNU Fortran 15 is required for this additional external ABI control')
            return
        fc = shlex.split(selected_fc)
        p = run('Fortran-version', [*fc, '--version'], work)
        version_ok = p.returncode == 0 and not p.stderr and re.search(rb'GNU Fortran[^\n]*\b15\.', p.stdout)
        check(label+'/actual-Fortran15', bool(version_ok))
        if not version_ok: return
        library_name = 'libgfortran.dylib' if platform.system() == 'Darwin' else 'libgfortran.so'
        p = run('Fortran-runtime', [*fc, '-print-file-name='+library_name], work)
        library = Path(os.fsdecode(p.stdout.strip()))
        check(label+'/actual-Fortran-runtime', p.returncode == 0 and not p.stderr and library.is_file())
        if p.returncode or p.stderr or not library.is_file(): return
        fixture = 'build43-5-forn'+('6' if subject == 'forn6' else '7')+'-provider.f90'
        shutil.copy2(src/'modernization/tests'/fixture, work/'actual-provider.f90')
        p = run('Fortran-compile', [*fc, '-std=f2008', '-pedantic-errors',
            *(['-ff2c'] if subject == 'forn7' else []), '-c', 'actual-provider.f90', '-o', 'actual-provider.o'], work)
        check(label+'/actual-Fortran-compile', p.returncode == 0 and not p.stderr)
        if p.returncode or p.stderr: return
        p = run('Fortran-link', [*cxx_command(), 'driver.o', 'actual-provider.o',
            root/'lib/libaxllib.a', root/'lib/libfoam.a', library, '-lm', '-o', 'Fortran-program'], work)
        check(label+'/actual-Fortran-link', p.returncode == 0 and not p.stderr)
        if p.returncode or p.stderr: return
        p = run('Fortran-execute', [work/'Fortran-program'], work)
        if subject in ('forn7', 'forn7a'):
            suffix = b'COMPLEX CALLBACK ABI PASS\n'
            if not expected.endswith(suffix):
                check(label+'/actual-Fortran-execution', False)
                return
            expected = expected[:-len(suffix)]
        check(label+'/actual-Fortran-execution', p.returncode == 0 and p.stdout == expected and not p.stderr)

    for case in selected:
        subject = Path(case['source']).stem
        for mode in ['modern', 'historical']:
            label = subject+'/'+mode
            work = out/subject/mode
            work.mkdir(parents=True)
            opts = ['-Qno-scalar-emit', '-Qno-cfold-new', '-Qno-peep-new'] if mode == 'historical' else [
                '-Qscalar-emit', '-Qcfold-new', '-Qpeep-new']
            extra = case['options']
            p = run('generate', [root/'bin/aldor', *extra, *opts, '-Qno-musttail', '-Fc', '-Ffm', '-R', work, subject+'.as'], work, tests)
            check(label+'/generate', p.returncode == 0 and
                  generation_diagnostics_match(case['source'], p.stdout, p.stderr))
            if p.returncode:
                continue
            if case['accepted']:
                reference = tests.parent/'testout'/case['output']
                historical = reference.parent/'profiles/historical'/case['output']
                if mode == 'historical' and historical.is_file():
                    reference = historical
                check(label+'/executed-artifact-matches-reference',
                      (work/case['output']).read_bytes() == reference.read_bytes())
            if case['kind'] == 'fm':
                (work/(subject+'.c')).rename(work/'source-lowering.c')
                p = run('actual-FOAM-to-C', [root/'bin/aldor', '-Q0', '-Qno-musttail',
                    '-Fc', subject+'.fm'], work)
                check(label+'/actual-FOAM-input', p.returncode == 0 and not p.stdout and not p.stderr)
                if p.returncode:
                    continue
            code = (work/(subject+'.c')).read_text()
            if subject == 'forn4':
                for header in re.findall(r'^#include "([^"]+)"', code, re.M):
                    if header == 'foam_c.h':
                        continue
                    (work/header).write_text('#include "foam_c.h"\nextern FiWord earth;\n'
                        'void xxbar(void);FiWord xxfoo(FiWord,FiWord);FiWord xxboo(FiWord,FiWord);'
                        'FiWord xxhoo(FiWord,FiWord);void xxmover(FiWord);\n')
            provider = PROVIDERS['forn5' if subject == 'forn5o' else subject]
            (work/'provider.c').write_text('#include "foam_c.h"\n#include <stdlib.h>\n#include <stdio.h>\n#include <string.h>\n'+provider)
            c_stem = subject.replace('_', '__')
            closure = re.search(r'extern FiClos (G_\w+_'+c_stem+r');', code)
            check(label+'/entry-identity', bool(closure))
            if not closure:
                continue
            (work/'driver.c').write_text('#include "'+subject+'.c"\nint main(void){fiInitialiseFpu();'
                'INIT__0_'+c_stem+'();fiCall0(void,'+closure[1]+');'+
                ('if(fact(5)!=120)return 1;' if subject == 'forn4' else '')+'return 0;}\n')
            p = run('compile', [*cc_command(), '-std=c99', '-pedantic-errors', '-I'+str(root/'include'),
                '-c', 'driver.c', 'provider.c'], work)
            diagnostic = p.stderr.decode('utf8', 'backslashreplace')
            check(label+'/C99-interface', p.returncode == 0 and not p.stderr,
                  diagnostic[-1500:])
            if p.returncode:
                continue
            p = run('link', [*cxx_command(), 'driver.o', 'provider.o', root/'lib/libaxllib.a', root/'lib/libfoam.a',
                '-lm', '-o', 'program'], work)
            check(label+'/link', p.returncode == 0 and not p.stderr)
            if p.returncode:
                continue
            p = run('execute', [work/'program'], work)
            okay = p.returncode == 0 and not p.stderr
            if subject == 'exptoc2': okay = okay and p.stdout == b'7\n2\n'
            if subject == 'forn4': okay = okay and p.stdout == b'FOREIGN INTERFACE PASS\n'
            if subject == 'forn3':
                lines = p.stdout.splitlines()
                okay = okay and len(lines) == 33 and tuple(map(float, lines[0].split(b'->'))) == (0.0, 0.0) and tuple(map(float, lines[11].split(b'->'))) == (0.0, 1.0)
            if subject in ('forn6', 'forn6o'): okay = okay and b'1.25callback' in p.stdout
            if subject in ('forn7', 'forn7a'): okay = okay and p.stdout.endswith(b'COMPLEX CALLBACK ABI PASS\n')
            if subject == 't947': okay = okay and abs(float(p.stdout)-216.2127) < 1e-12
            if subject in ('pack0', 'pack1', 'pack2'):
                okay = okay and p.stdout == b'6.7200000000000006\n'
            if subject in ('builtin1', 'hilbert', 'mandel', 'mandel_t', 'pack3'):
                # Runtime references retain their historical CRLF convention.
                # Generated C/FOAM above is compared with literal bytes.
                expected = (tests.parent/'testout'/(subject+'.out')).read_bytes().replace(b'\r\n', b'\n')
                okay = okay and p.stdout == expected
            if subject in ('bug1200', 'default9', 't1088'):
                okay = okay and p.stdout == b''
            check(label+'/typed-provider-execution', okay)
            if okay and subject in ('forn6', 'forn7', 'forn7a'):
                actual_fortran(subject, label, work, p.stdout)
            outputs[(subject, mode)] = p.stdout
        if (subject, 'modern') in outputs and (subject, 'historical') in outputs:
            check(subject+'/exact-rollback-output', outputs[subject, 'modern'] == outputs[subject, 'historical'])
    counts = {k: sum(v[k] for v in results.values()) for k in ('passed', 'failed', 'skipped', 'incomplete')}
    data = dict(results=results, counts=counts, commands=commands, artifact_dir=str(out))
    encoded = json.dumps(data, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Generated foreign controls: '+str(counts)+' artifacts '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__ == '__main__':
    raise SystemExit(main())
