#!/usr/bin/env python3
# partial-datatype.py: Single Partial(DataType): typed storage, nested
# states and legacy native ABI.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Single Partial(DataType): typed storage, nested states and legacy native ABI."""
from pathlib import Path
import hashlib, json, os, re, shutil, subprocess, sys, tempfile
from native_test_toolchain import cc_command, cxx_command


def main():
    root, src = (Path(x).resolve() for x in sys.argv[1:3])
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='partial-datatype-', dir=scratch))
    fixtures = src/'modernization/tests/partial-datatype'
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
            p = subprocess.run(argv, cwd=work, env=env, capture_output=True, timeout=90)
        except (OSError, subprocess.SubprocessError) as error:
            p = subprocess.CompletedProcess(argv, 125, b'', str(error).encode())
        (work/(label+'.out')).write_bytes(p.stdout)
        (work/(label+'.err')).write_bytes(p.stderr)
        commands.append(dict(cwd=str(work), argv=argv, exit=p.returncode))
        return p

    def generate(work, q, stem, extra=(), library='axllib'):
        p = run(work, stem+'-generate', [root/'bin/aldor', '-l'+library, '-Q'+str(q), '-Qno-del-assert',
                '-Wcheck', '-Mno-ALDOR_W_OverRideLibraryFile', *extra, '-Fao', '-Ffm', '-Fc', '-Fo', stem+'.as'])
        return check(str(work.relative_to(out))+'/'+stem+'/generate', not p.returncode and not p.stdout and not p.stderr)

    def native(work, stem, objects, libraries=('axllib','foam','foamlib')):
        scope=str(work.relative_to(out))
        code = (work/(stem+'.c')).read_text()
        names = re.findall(r'^extern FiClos (G_\w+_'+re.escape(stem)+r');', code, re.M)
        if not check(scope+'/'+stem+'/initializer', len(names) == 1): return False
        init = names[0]
        units = [Path(p).stem for p in objects]
        driver = '#include "foam_c.h"\n'
        driver += '#include <stdio.h>\nextern FiClos G_JZH8P_partial__Partial__4878,G_BQUVY_partial__Partial__4900;\n'
        driver += ''.join('extern int INIT__0_'+u+'(void);\n' for u in units)
        driver += 'extern FiClos '+init+';\nint main(void){fiInitialiseFpu();'
        driver += ''.join('INIT__0_'+u+'();' for u in units)
        driver += '((FiWord(*)(FiEnv))'+init+'->prog->fun)('+init+'->env);'
        driver += 'if(!G_BQUVY_partial__Partial__4900 || G_JZH8P_partial__Partial__4878!=G_BQUVY_partial__Partial__4900)return 1;'
        driver += 'puts("PARTIAL-ALIAS IDENTITY PASS");return 0;}\n'
        (work/'driver.c').write_text(driver)
        p = run(work, stem+'-driver-compile', cc_command()+['-std=c99', '-pedantic-errors',
                '-I'+str(root/'include'), '-c', 'driver.c', '-o', 'driver.o'])
        if not check(scope+'/'+stem+'/driver', not p.returncode): return False
        p = run(work, stem+'-native-link', cxx_command()+list(map(str, objects))+['driver.o']+
                [str(root/'lib'/('lib'+library+'.a'))for library in libraries]+['-lm','-o','program'])
        return check(scope+'/'+stem+'/link', not p.returncode)

    for q in (0, 3):
        work = out/('Q'+str(q)); work.mkdir()
        bootstrap=work/'bootstrap';bootstrap.mkdir()
        shutil.copyfile(src/'lib/axllib/src/langx.as',bootstrap/'langx.as')
        if not generate(bootstrap,q,'langx'):continue
        legacy = work/'legacy'; legacy.mkdir()
        shutil.copyfile(fixtures/'legacy-partial.as.in', legacy/'partial.as')
        (legacy/'oldclient.as').write_text('''#include "axllib"
#library PC "partial.ao"
P == (Partial$PC)(SingleInteger);
import from P, SingleInteger, Boolean;
p:P := coerce(-17);
if failed? p or retract(p) ~= -17 then error "PARTIAL-LEGACY bad value";
if not failed?(failed$P) then error "PARTIAL-LEGACY bad failure";
import from TextWriter, String, Character;
print << "PARTIAL-LEGACY PASS" << newline;
''')
        if not all(generate(legacy, q, stem) for stem in ('partial', 'oldclient')): continue
        (legacy/'oldinline.as').write_text((legacy/'oldclient.as').read_text().replace(
            'P ==', 'inline from PC;\nP ==').replace(
            'p:P :=', 'inline from P;\np:P :=').replace(
            'PARTIAL-LEGACY', 'PARTIAL-LEGACY-INLINE'))
        if not generate(legacy, q, 'oldinline', ('-Qinline-all',)): continue
        shutil.copyfile(fixtures/'oldgeneric.as', legacy/'oldgeneric.as')
        if not generate(legacy, q, 'oldgeneric'): continue
        (legacy/'mixedcache.as').write_text('''#include "axllib"
#library PC "partial.ao"
import from Pointer, Boolean;
old:Pointer := (Partial$PC)(SingleInteger) pretend Pointer;
current:Pointer := (Partial$AxlLib)(SingleInteger) pretend Pointer;
other:Pointer := (Partial$AxlLib)(String) pretend Pointer;
if not(old=current) or old=other then error "PARTIAL-MIXED-CACHE identity failure";
import from TextWriter, String, Character;
print << "PARTIAL-MIXED-CACHE PASS" << newline;
''')
        if not generate(legacy, q, 'mixedcache'):continue
        (legacy/'oldaccess.as').write_text('''#assert AssertConfig
#assert LibraryLanguage
#include "axllib"
#library PC "partial.ao"
save(T: Type, x: T): (Partial$PC)(T) == {
    import from (Partial$PC)(T);
    coerce x;
}
''')
        if not generate(legacy, q, 'oldaccess'): continue
        # One canonical producer: a separately recompiled same-named Partial
        # can have different private syme hashes from the active archive.
        # Consumers and native objects must use the installed matching member.
        p = run(work, 'canonical-interface', [root/'bin/uniar', 'x', root/'lib/libaxllib.al', 'partial.ao'])
        if not check(work.name+'/canonical-interface', p.returncode == 0 and (work/'partial.ao').read_bytes().startswith(b'ALDOAO')): continue
        p = run(work, 'canonical-foam', [root/'bin/aldor', '-Ffm', 'partial.ao'])
        if not check(work.name+'/canonical-foam', p.returncode == 0 and not p.stderr): continue
        p = run(work, 'canonical-native-symbols', ['nm', '-g', root/'lib/libaxllib.a'])
        if not check(work.name+'/canonical-native-symbols', p.returncode == 0): continue
        new_code = p.stdout.decode()
        shutil.copyfile(src/'modernization/tests/datatype-int128.as', work/'provider.as')
        shutil.copyfile(fixtures/'execution.as', work/'execution.as')
        shutil.copyfile(fixtures/'access.as', work/'access.as')
        if not all(generate(work, q, stem) for stem in ('provider', 'access', 'execution')): continue
        old_code = (legacy/'partial.c').read_text()
        old_foam, new_foam = (legacy/'partial.fm').read_text(), (work/'partial.fm').read_text()
        check(work.name+'/ABI/native-spellings', all(name in code for name, code in [
            ('G_JZH8P_partial__Partial__4878', old_code), ('G_BQUVY_partial__Partial__4900', new_code)]))
        check(work.name+'/ABI/FOAM-spellings', all(name in code for name, code in [
            ('partial_Partial_487807205', old_foam), ('partial_Partial_490013187', new_foam)]))
        shutil.copyfile(work/'partial.ao', legacy/'partial.ao')
        (legacy/'stale.as').write_text('''#assert AssertConfig
#assert LibraryLanguage
#include "axllib"
#library OldAccess "oldaccess.ao"
through == save$OldAccess;
''')
        p = run(legacy, 'stale-interface', [root/'bin/aldor', '-laxllib', '-Q'+str(q), '-Fao', 'stale.as'])
        check(work.name+'/stale-source-interface', 0 < p.returncode < 124 and
              b"Required interface missing from `partial.ao' for `oldaccess.ao'; rebuild provider and dependent objects." in p.stdout and
              b'Program fault' not in p.stdout+p.stderr)
        if native(work, 'execution', ['provider.o', 'access.o', 'execution.o']):
            p = run(work, 'native-execute', [work/'program'])
            check(work.name+'/native/values', p.returncode == 0 and p.stdout == b'PARTIAL-DATATYPE PASS=37\nPARTIAL-ALIAS IDENTITY PASS\n' and not p.stderr, 38)
        interpreted = work/'interp'; interpreted.mkdir()
        for stem in ('partial', 'provider', 'access', 'execution'):
            shutil.copyfile(work/(stem+'.ao'), interpreted/(stem+'.ao'))
        shutil.copyfile(legacy/'oldclient.ao', interpreted/'oldclient.ao')
        shutil.copyfile(legacy/'oldinline.ao', interpreted/'oldinline.ao')
        shutil.copyfile(legacy/'oldgeneric.ao', interpreted/'oldgeneric.ao')
        shutil.copyfile(legacy/'mixedcache.ao', interpreted/'mixedcache.ao')
        p = run(interpreted, 'interpreter', [root/'bin/aldor', '-Ginterp', '-laxllib', '-Q'+str(q), '-Qno-del-assert', 'execution.ao'])
        check(work.name+'/interpreter/values', p.returncode == 0 and p.stdout == b'PARTIAL-DATATYPE PASS=37\n' and not p.stderr, 37)
        p = run(interpreted, 'old-AO-new-provider', [root/'bin/aldor', '-Ginterp', '-laxllib', '-Q'+str(q), '-Qno-del-assert', 'oldclient.ao'])
        check(work.name+'/old-AO/new-provider', p.returncode == 0 and p.stdout == b'PARTIAL-LEGACY PASS\n' and not p.stderr)
        p = run(interpreted, 'old-inlined-AO-new-provider', [root/'bin/aldor', '-Ginterp', '-laxllib', 'oldinline.ao'])
        check(work.name+'/old-inlined-AO/new-provider', p.returncode == 0 and p.stdout == b'PARTIAL-LEGACY-INLINE PASS\n' and not p.stderr)
        p = run(interpreted, 'old-generic-AO-new-provider', [root/'bin/aldor', '-Ginterp', '-laxllib', 'oldgeneric.ao'])
        check(work.name+'/old-generic-AO/new-provider', p.returncode == 0 and
              p.stdout == b'PARTIAL-OLD-GENERIC PASS\n' and not p.stderr, 4)
        p = run(interpreted, 'mixed-cache', [root/'bin/aldor', '-Ginterp', '-laxllib', 'mixedcache.ao'])
        check(work.name+'/mixed-cache/interpreter',p.returncode==0 and p.stdout==b'PARTIAL-MIXED-CACHE PASS\n' and not p.stderr)
        # A failing value check must remain observable at Q3 even though the
        # historical native RuntimeError wrapper may exit zero after Halt.
        (work/'falsecase.as').write_text((fixtures/'execution.as').read_text().replace(
            'print << "PARTIAL-DATATYPE PASS="', 'verify(false);\nprint << "PARTIAL-DATATYPE PASS="'))
        p = run(work, 'false-compile', [root/'bin/aldor', '-Q'+str(q), '-laxllib',
                '-Fx=falsecase', 'falsecase.as', 'provider.o', 'access.o'])
        if check(work.name+'/false-compile', p.returncode == 0):
            p = run(work, 'false-native', [work/'falsecase'])
            check(work.name+'/false-native', p.returncode in (0, 1) and
                  p.stdout == b'PARTIAL-DATATYPE value failure\nUnhandled Exception: RuntimeError(??)\n(Aldor error) Halt\n' and not p.stderr)
        shutil.copyfile(legacy/'oldclient.c', work/'oldclient.c')
        if native(work, 'oldclient', [legacy/'oldclient.o']):
            p = run(work, 'old-native-new-provider', [work/'program'])
            check(work.name+'/old-native/new-provider', p.returncode == 0 and p.stdout == b'PARTIAL-LEGACY PASS\nPARTIAL-ALIAS IDENTITY PASS\n' and not p.stderr, 2)
        shutil.copyfile(legacy/'oldinline.c', work/'oldinline.c')
        if native(work, 'oldinline', [legacy/'oldinline.o']):
            p = run(work, 'old-inlined-native-new-provider', [work/'program'])
            check(work.name+'/old-inlined-native/new-provider', p.returncode == 0 and p.stdout == b'PARTIAL-LEGACY-INLINE PASS\nPARTIAL-ALIAS IDENTITY PASS\n' and not p.stderr, 2)
        shutil.copyfile(legacy/'oldgeneric.c', work/'oldgeneric.c')
        if native(work, 'oldgeneric', [legacy/'oldgeneric.o']):
            p = run(work, 'old-generic-native-new-provider', [work/'program'])
            check(work.name+'/old-generic-native/new-provider', p.returncode == 0 and
                  p.stdout == b'PARTIAL-OLD-GENERIC PASS\nPARTIAL-ALIAS IDENTITY PASS\n' and not p.stderr, 5)
        shutil.copyfile(legacy/'mixedcache.c',work/'mixedcache.c')
        if native(work,'mixedcache',[legacy/'mixedcache.o']):
            p=run(work,'mixed-cache-native',[work/'program'])
            check(work.name+'/mixed-cache/native',p.returncode==0 and
                  p.stdout==b'PARTIAL-MIXED-CACHE PASS\nPARTIAL-ALIAS IDENTITY PASS\n' and not p.stderr,2)
        (work/'emptycase.as').write_text('''#include "axllib"
#library Wide "provider.ao"
import from Wide, Partial(Int128), Boolean;
p:Partial(Int128):=failed;
v:Int128:=retract p;
if v=v then error "PARTIAL empty retraction unexpectedly succeeded";
''')
        p=run(work,'empty-compile',[root/'bin/aldor','-Q'+str(q),'-laxllib',
              '-Fx=emptycase','emptycase.as','provider.o'])
        if check(work.name+'/empty/compile',not p.returncode):
            p=run(work,'empty-execute',[work/'emptycase'])
            check(work.name+'/empty/reject',p.returncode in (0,1) and p.stdout==
                  b'cannot retract failed\nUnhandled Exception: RuntimeError(??)\n(Aldor error) Halt\n' and not p.stderr)
        negatives = {
            'dynamic-name': ('n:String == "aliascase__old__000000000";\nData__ExportAlias(n,f pretend Word$Machine);', 'name must be a literal'),
            'cross-module': ('Data__ExportAlias("other__old",f pretend Word$Machine);', 'remain in its defining module'),
            'computed': ('Data__ExportAlias("aliascase__old",((x:SingleInteger):SingleInteger +-> x) pretend Word$Machine);', 'current-module constant closure'),
            'imported': ('Data__ExportAlias("aliascase__old",List pretend Word$Machine);', 'current-module constant closure'),
            'nested': ('publish():()==Data__ExportAlias("aliascase__old",f pretend Word$Machine);', 'module level'),
            'duplicate': ('Data__ExportAlias("aliascase__old",f pretend Word$Machine);\nData__ExportAlias("aliascase__old",f pretend Word$Machine);', 'name already exists'),
            'mutable': ('g:SingleInteger->SingleInteger := (x:SingleInteger):SingleInteger +-> x;\nData__ExportAlias("aliascase__old",g pretend Word$Machine);', 'current-module constant closure'),
        }
        negatives['nonvoid'] = ('n:SingleInteger==Data__ExportAlias("aliascase__old",f pretend Word$Machine);', 'ABI alias must return ()')
        negatives['wrong-carrier'] = ('Data__ExportAlias("aliascase__old",f pretend SingleInteger);', 'ABI alias closure boundary must be Machine Word')
        for label,(body,diagnostic) in negatives.items():
            directory=work/label;directory.mkdir()
            signature = {'nonvoid':'(String,Word$Machine)->SingleInteger',
                         'wrong-carrier':'(String,SingleInteger)->()'}.get(label, '(String,Word$Machine)->()')
            (directory/'aliascase.as').write_text('#include "axllib"\nimport { Data__ExportAlias:'+signature+'; } from Builtin;\nf(x:SingleInteger):SingleInteger==x;\n'+body+'\n')
            p=run(directory,'reject',[root/'bin/aldor','-Q'+str(q),'-Fao','aliascase.as'])
            check(work.name+'/reject/'+label,0 < p.returncode < 124 and diagnostic.encode() in p.stdout+p.stderr and
                  b'Program fault' not in p.stdout+p.stderr)
        foamlib=work/'foamlib';foamlib.mkdir()
        (foamlib/'flclient.as').write_text('''#include "foamlib"
import from Machine;
macro R==DFlo$Machine;
D:DataType with { sample:()->%; value:%->R; }==add {
    Rep==R;
    sample():%==per(1@R);
    value(x:%):R==rep x;
}
import from D, Partial(D), Boolean;
p:Partial(D):=coerce sample();
if failed? p then error "FOAMLIB-PARTIAL unexpected failure";
if not(coerce(value(retract p)=1)@Boolean) then error "FOAMLIB-PARTIAL bad value";
if not failed?(failed@Partial(D)) then error "FOAMLIB-PARTIAL bad failure";
import from TextWriter, String, Character;
print << "FOAMLIB-PARTIAL PASS" << newline;
''')
        # FoamLib supplies the value provider; AxlLib supplies the existing
        # external rtexns/bootstrap-exception dependency of native code.
        if generate(foamlib,q,'flclient',library='foamlib') and native(foamlib,'flclient',['flclient.o'],('foamlib','foam','axllib')):
            p=run(foamlib,'execute',[foamlib/'program'])
            check(work.name+'/foamlib/native',p.returncode==0 and
                  p.stdout==b'FOAMLIB-PARTIAL PASS\nPARTIAL-ALIAS IDENTITY PASS\n' and not p.stderr,2)
        for profile, options in [('default', []), ('before-definition', []), ('unhashed-unlimited', ['-Cno-idhash','-Cidlen=0'])]:
            directory=work/('alias-'+profile);directory.mkdir()
            (directory/'aliascase.as').write_text('''#include "axllib"
import { Data__ExportAlias:(String,Word$Machine)->(); } from Builtin;
answer(x:SingleInteger):SingleInteger==x;
Data__ExportAlias("aliascase__old",answer pretend Word$Machine);
import from SingleInteger, Boolean;
if answer(42) ~= 42 then error "EXPORT-ALIAS bad value";
''')
            if profile == 'before-definition':
                alias_source=(directory/'aliascase.as').read_text()
                definition='answer(x:SingleInteger):SingleInteger==x;\n'
                publication='Data__ExportAlias("aliascase__old",answer pretend Word$Machine);\n'
                assert definition+publication in alias_source
                (directory/'aliascase.as').write_text(alias_source.replace(definition+publication, publication+definition))
            if not generate(directory,q,'aliascase',options): continue
            code=(directory/'aliascase.c').read_text()
            exports=re.findall(r'^FiClos (G_\w+);',code,re.M)
            original=[x for x in exports if 'answer' in x]
            alias=[x for x in exports if 'old' in x]
            initializer=re.findall(r'^extern FiClos (G_(?:\w+_)?aliascase);',code,re.M)
            if not check(work.name+'/alias/'+profile+'/declarations',
                         len(original)==len(alias)==len(initializer)==1): continue
            p=run(directory,'C99',cc_command()+['-std=c99','-pedantic-errors',
                  '-I'+str(root/'include'),'-c','aliascase.c','-o','aliascase.o'])
            if not check(work.name+'/alias/'+profile+'/C99',not p.returncode):continue
            if options:
                # The installed dependency closure uses its recorded C naming
                # profile. A different naming profile qualifies this emitted
                # unit, not mixed-profile runtime linking of all its imports.
                assignment=re.escape(alias[0])+r'\s*=\s*(?:\(FiClos\)\s*)?'+re.escape(original[0])+r'\s*;'
                check(work.name+'/alias/'+profile+'/assignment',bool(re.search(assignment,code)))
                p=run(directory,'symbols',['nm','-g','aliascase.o'])
                check(work.name+'/alias/'+profile+'/defined-symbols',not p.returncode and all(
                      re.search(r'(?m)^\S+ [BCDS] _?'+re.escape(x)+r'$',p.stdout.decode())for x in original+alias))
                continue
            (directory/'driver.c').write_text('#include "foam_c.h"\n#include <stdio.h>\n'
                +'extern int INIT__0_aliascase(void);\nextern FiClos '
                +','.join(original+alias+initializer)+';\nint main(void){fiInitialiseFpu();INIT__0_aliascase();'
                +'((FiWord(*)(FiEnv))'+initializer[0]+'->prog->fun)('+initializer[0]+'->env);'
                +'if(!'+original[0]+'||'+original[0]+'!='+alias[0]+')return 1;'
                +'puts("EXPORT-ALIAS PASS");return 0;}\n')
            p=run(directory,'driver',cc_command()+['-std=c99','-pedantic-errors',
                  '-I'+str(root/'include'),'-c','driver.c','-o','driver.o'])
            if not check(work.name+'/alias/'+profile+'/driver',not p.returncode):continue
            p=run(directory,'link',cxx_command()+['aliascase.o','driver.o',root/'lib/libaxllib.a',
                  root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','program'])
            if not check(work.name+'/alias/'+profile+'/link',not p.returncode):continue
            p=run(directory,'execute',[directory/'program'])
            check(work.name+'/alias/'+profile+'/identity',p.returncode==0 and
                  p.stdout==b'EXPORT-ALIAS PASS\n' and not p.stderr)

    totals = {key: sum(row[key] for row in results.values()) for key in ('passed', 'failed', 'skipped', 'incomplete')}
    report = dict(results=results, commands=commands, totals=totals, artifact_dir=str(out),
                  compiler_sha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest(),
                  runtime_sha256=hashlib.sha256((root/'lib/libfoam.a').read_bytes()).hexdigest())
    text = json.dumps(report, indent=2)+'\n'
    (out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Partial DataType: '+' '.join(k+'='+str(totals[v]) for k,v in
          [('PASS','passed'), ('FAIL','failed'), ('SKIP','skipped'), ('INCOMPLETE','incomplete')]))
    print('Artifacts: '+str(out))
    return int(totals['failed'] != 0 or totals['incomplete'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())
