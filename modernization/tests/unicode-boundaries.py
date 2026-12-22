#!/usr/bin/env python3
# unicode-boundaries.py: Unicode AO/archive/C99/interpreter/actual-hosted
# boundary qualification.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Unicode AO/archive/C99/interpreter/actual-hosted boundary qualification."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

from native_test_toolchain import cc_command, cxx_command


def main():
    root,src=(Path(x).resolve() for x in sys.argv[1:3])
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='unicode-boundaries-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='')
    commands,results=[],{}
    last=None
    def check(name,ok,reason=''):
        results[name]=dict(passed=int(ok is True),failed=int(ok is False),skipped=int(ok is None),incomplete=0,reason=reason)
        if ok is not True:
            print(('SKIP ' if ok is None else 'FAIL ')+name+' '+reason,flush=True)
            if ok is False and last is not None:
                print('Last command output: '+repr((last.stdout+last.stderr)[-3000:]),flush=True)
    def run(label,args,work,old_root=None):
        nonlocal last
        args=list(map(str,args));p=subprocess.run(args,cwd=work,env=env if old_root is None else dict(env,ALDORROOT=str(old_root)),capture_output=True,timeout=180)
        (work/(label+'.out')).write_bytes(p.stdout);(work/(label+'.err')).write_bytes(p.stderr)
        commands.append(dict(argv=args,cwd=str(work),exit=p.returncode,ALDORROOT=str(root if old_root is None else old_root)))
        last=p
        return p
    def clean(p):return p.returncode==0 and not any(x in p.stdout+p.stderr for x in (b'(Error)',b'(Fatal Error)',b'Program fault',b'Unhandled Exception'))
    spec=importlib.util.spec_from_file_location('unicode_hosted',src/'hosted-link.py')
    hl=importlib.util.module_from_spec(spec);spec.loader.exec_module(hl)
    linker=None
    frontend=out/'frontend'
    p=run('frontend-build',cxx_command()+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),src/'modernization/tests/unicode-frontend.cpp',root/'lib/libascomp.a','-lm','-lz','-o',frontend],out)
    check('frontend-build',clean(p))
    provider='''#include "axllib"
Café: with {
    𝑥: SingleInteger -> SingleInteger;
    α: SingleInteger; 𝛂: SingleInteger;
    _if: SingleInteger; _ℓ: SingleInteger; _가: SingleInteger;
} == add {
    import from SingleInteger;
    x(n: SingleInteger): SingleInteger == n + 1;
    α: SingleInteger == 40; 𝛂: SingleInteger == 41;
    i_f: SingleInteger == 42; _ℓ: SingleInteger == 43; _가: SingleInteger == 44;
}
'''
    exceptional = ['a_\u00a0b', 'a_\u200bb', 'a_\x01b', 'a_\x7fb', 'a_|b', 'a_\\b']
    provider = provider.replace('} == add {', ''.join('    %s: SingleInteger;\n' % n for n in exceptional)+'} == add {')
    provider = provider.rstrip()[:-1]+''.join('    %s: SingleInteger == %d;\n' % (n,45+i) for i,n in enumerate(exceptional))+'}\n'
    conditional = ['x_ℓ','𝑥_ℓ','α_∂','𝛼_∂','_Ω','Ω','_K','K','_ᄀ_ᅡ','café_ℓ','café_ℓ','_ℓ𝑥','_ℓx','𝑥_ℓ𝑥','x_ℓx','_1𝑥','_1x','café']
    provider = provider.replace('} == add {', ''.join('    %s: SingleInteger;\n' % n for n in conditional)+'} == add {',1)
    provider = provider.rstrip()[:-1]+''.join('    %s: SingleInteger == %d;\n' % (n,60+i) for i,n in enumerate(conditional))+'}\n'
    provider += """OnlyExact: with { 𝑥_ℓ: SingleInteger; _Ω: SingleInteger; _ᄀ_ᅡ: SingleInteger; café_ℓ: SingleInteger; } == add {
    𝑥_ℓ: SingleInteger == 42; _Ω: SingleInteger == 43;
    _ᄀ_ᅡ: SingleInteger == 44; café_ℓ: SingleInteger == 45;
}
"""
    literal=(src/'modernization/tests/unicode-literal.as').read_text()
    client=literal.replace('print << "UNICODE LITERAL PASS" << newline;', '''
#library 𝑈__tag "provider.al"
import from 𝑈__tag;
import from Café;
check(x(41) = 42); check(α = 40); check(𝛂 = 41);
check(i_f = 42); check(_ℓ = 43); check(_가 = 44);
print << "UNICODE BOUNDARY PASS" << newline;
''')
    client += ''.join('check(%s = %d);\n' % (n,45+i) for i,n in enumerate(exceptional))
    client += ''.join('check(%s = %d);\n' % (n,60+i) for i,n in enumerate(conditional))
    client += 'check(_café = 77);\n'
    foreign=out/'foreign';foreign.mkdir()
    (foreign/'foreign.as').write_text('#include "axllib"\nimport { α: SingleInteger -> SingleInteger; } from Foreign C;\nf(x:SingleInteger):SingleInteger==α x;\n')
    p=run('reject-Unicode-FFI',[root/'bin/aldor','-Fc','foreign.as'],foreign)
    check('foreign-name-identity-rejection',p.returncode!=0 and b'Non-ASCII foreign linker name' in p.stdout+p.stderr and b'Program fault' not in p.stdout+p.stderr)
    bad_argv=[os.fsencode(root/'bin/aldor'),b'-l\xff=missing.ao',b'-Fap',b'foreign.as']
    p=subprocess.run(bad_argv,cwd=foreign,env=env,capture_output=True,timeout=30);last=p
    (foreign/'invalid-label.out').write_bytes(p.stdout);(foreign/'invalid-label.err').write_bytes(p.stderr)
    commands.append(dict(argv_bytes_hex=[x.hex() for x in bad_argv],cwd=str(foreign),exit=p.returncode))
    check('malformed-CLI-label-diagnostic',p.returncode>0 and b'Malformed UTF-8 in library label' in p.stdout+p.stderr and b'Program fault' not in p.stdout+p.stderr)
    for label, source in [('control-name', '#include "axllib"\na_\x01b: SingleInteger == 42;\n'),
                          ('control-literal', literal.split('t: Utf8Transport')[0]+'t: Utf8Transport == "_u00017";\n')]:
        work=out/label;work.mkdir();(work/'guard.as').write_text(source)
        p=run('compile',[root/'bin/aldor','-Fao','guard.as'],work)
        check(label+'/compile',clean(p))
        old=env.get('ALDOR_UNICODE_OLD_ROOT')
        if clean(p) and old:
            p=subprocess.run([str(Path(old)/'bin/aldor'),'-Ffm','guard.ao'],cwd=work,env=dict(env,ALDORROOT=old),capture_output=True,timeout=30)
            (work/'old-reader.out').write_bytes(p.stdout);(work/'old-reader.err').write_bytes(p.stderr)
            commands.append(dict(argv=[str(Path(old)/'bin/aldor'),'-Ffm','guard.ao'],cwd=str(work),exit=p.returncode))
            check(label+'/old-reader-guard',p.returncode!=0 and b'invalid or incompatible' in p.stdout+p.stderr)
        else:check(label+'/old-reader-guard',None,'sealed reader unavailable or compile failed')
    old_policy=env.get('ALDOR_UNICODE_POLICY_OLD_ROOT')
    if old_policy:
        prior=Path(old_policy);work=out/'policy-compatibility';work.mkdir()
        (work/'legacy.as').write_text('#include "axllib"\nLegacy: with { 𝑥_ℓ: SingleInteger; } == add { 𝑥_ℓ: SingleInteger == 42; }\n')
        p=run('old-name-producer',[prior/'bin/aldor','-Fao','legacy.as'],work,prior)
        check('policy/old-producer-29.4',clean(p) and int.from_bytes((work/'legacy.ao').read_bytes()[12:14],'little')==4)
        (work/'use.as').write_text('#include "axllib"\n#library Old "legacy.ao"\nimport from Old; import from Legacy;\nx: SingleInteger == x_ℓ;\n')
        p=run('reject-old-name-identity',[root/'bin/aldor','-Fao','use.as'],work)
        check('policy/reject-lost-old-name-identity',not clean(p) and b'retired identifier policy' in p.stdout+p.stderr)
        (work/'literal.as').write_text(literal)
        p=run('old-literal-producer',[prior/'bin/aldor','-Fao','literal.as'],work,prior)
        check('policy/old-literal-only-29.4',clean(p) and int.from_bytes((work/'literal.ao').read_bytes()[12:14],'little')==4)
        p=run('new-read-old-literal',[root/'bin/aldor','-Ffm=old-literal.fm','literal.ao'],work)
        check('policy/allow-old-29.4-byte-literal',clean(p))
        p=run('new-literal-producer',[root/'bin/aldor','-Fao=new-literal.ao','literal.as'],work)
        check('policy/new-literal-only-stays-29.4',clean(p) and int.from_bytes((work/'new-literal.ao').read_bytes()[12:14],'little')==4)
        p=run('old-read-new-literal',[prior/'bin/aldor','-Ffm=from-new.fm','new-literal.ao'],work,prior)
        check('policy/old-reader-allows-unaffected-byte-literal',clean(p))
    else:check('policy/retired-Unicode-producer-controls',None,'set ALDOR_UNICODE_POLICY_OLD_ROOT to the B46-L1 overlay')
    transport='Aé😀_u0041\né\nAé😀_u0041\nAé😀_u0041\n'.encode()
    expected=transport+b'UNICODE BOUNDARY PASS\n'
    for q in (0,3):
        for calling in ('legacy','n3v2'):
            name='q%d-%s'%(q,calling);work=out/name;work.mkdir()
            flag='-Qmusttail' if calling=='n3v2' else '-Qno-musttail'
            flags=['-Q'+str(q),flag]
            (work/'provider.as').write_text(provider);(work/'client.as').write_text(client)
            p=run('provider',[root/'bin/aldor',*flags,'-Fao','-Fc','provider.as'],work)
            provider_ok=clean(p)
            check(name+'/provider',provider_ok)
            if provider_ok:
                check(name+'/conditional-name-AO29.5',int.from_bytes((work/'provider.ao').read_bytes()[12:14],'little')==5)
                if old_policy:
                    p=run('old-policy-reader',[Path(old_policy)/'bin/aldor','-Ffm=retired.fm','provider.ao'],work,old_policy)
                    check(name+'/old-policy-reader-rejects-new-name-unit',not clean(p) and b'invalid or incompatible' in p.stdout+p.stderr)
                data=bytearray((work/'provider.ao').read_bytes());data[12:14]=b'\4\0';(work/'forged.ao').write_bytes(data)
                p=run('forged-name-policy',[root/'bin/aldor','-Ffm=forged.fm','forged.ao'],work)
                check(name+'/reject-forged-29.4-name-policy',not clean(p))
                # Restore the provider result used by the normal continuation.
                p=run('provider-confirm',[root/'bin/aldor',*flags,'-Fao','-Fc','provider.as'],work)

            if not clean(p):print((p.stdout+p.stderr).decode(errors='replace'));continue
            p=run('archive',[root/'bin/uniar','rc','provider.al','provider.ao'],work);check(name+'/archive',clean(p))
            (work/'cli.as').write_text(client.replace('#library 𝑈__tag "provider.al"',''))
            p=run('CLI-label',[root/'bin/aldor',*flags,'-l𝑈_tag=provider.al','-Fao','cli.as'],work)
            check(name+'/CLI-label-canonicalization-and-underscore',clean(p))
            negative = '#include "axllib"\n#library 𝑈__tag "provider.al"\nimport from 𝑈__tag;\nimport from OnlyExact;\n'
            for index, missing in enumerate(['x_ℓ','Ω','_가','café_ℓ']):
                negative_file='negative-'+str(index)+'.as'
                (work/negative_file).write_text(negative+'wrong: SingleInteger == '+missing+';\n')
                p=run('negative-name-'+str(index),[root/'bin/aldor',*flags,'-Fao',negative_file],work)
                check(name+'/distinct-cross-unit-name-'+str(index),not clean(p) and b'Program fault' not in p.stdout+p.stderr)
            (work/'negative-label.as').write_text(client.replace('import from 𝑈__tag;','import from U__tag;'))
            p=run('negative-label',[root/'bin/aldor',*flags,'-Fao','negative-label.as'],work)
            check(name+'/exceptional-label-preserves-style',not clean(p) and b'Program fault' not in p.stdout+p.stderr)

            p=run('client',[root/'bin/aldor',*flags,'-Fao','-Ffm','-Fc','client.as'],work)
            check(name+'/client',clean(p))
            if not clean(p):print((p.stdout+p.stderr).decode(errors='replace'));continue
            code=(work/'client.c').read_bytes()+(work/'provider.c').read_bytes()
            no_comments=re.sub(rb'/\*.*?\*/|//[^\n]*',b'',code,flags=re.S)
            check(name+'/ASCII-C-and-exact-byte-escapes',all(b<128 for b in no_comments) and b'\\303\\251\\360\\237\\230\\200' in code and b'_UTF8_' in code)
            for stem in ('provider','client'):
                p=run(stem+'-C99',cc_command()+['-std=c99','-pedantic-errors','-I'+str(root/'include'),'-c',stem+'.c','-o',stem+'.o'],work)
                check(name+'/'+stem+'-C99',clean(p))
            # Actual AO and text readers reconstruct the same byte-bearing FOAM.
            p=run('AO-read',[root/'bin/aldor',*flags,'-Ffm=from-ao.fm','client.ao'],work)
            strings=lambda path:re.findall(rb'"(?:[^"\\]|\\.)*"|\|(?:[^|\\]|\\.)*\|',path.read_bytes())
            check(name+'/AO-name-and-literal-roundtrip',clean(p) and strings(work/'from-ao.fm')==strings(work/'client.fm'))
            p=run('direct-FOAM-wire-text-roundtrip',[frontend,'--foam-roundtrip','client.fm'],work)
            check(name+'/exact-canonical-FOAM-wire-text-roundtrip',clean(p) and p.stdout==b'FOAM ROUNDTRIP PASS\n')
            textdir=work/'text';textdir.mkdir();shutil.copyfile(work/'client.fm',textdir/'client.fm')
            p=run('FOAM-read',[root/'bin/aldor',*flags,'-Fc','client.fm'],textdir)
            check(name+'/FOAM-C-generation',clean(p))
            p=run('FOAM-native-build',[root/'bin/aldor',*flags,'-Ccc='+shlex.join(cc_command()),'-Cargs=-std=c99','-laxllib','-Fx=program','client.fm',work/'provider.o'],textdir)
            check(name+'/FOAM-native-build',clean(p))
            if clean(p):
                p=run('FOAM-native-execute',[textdir/'program'],textdir)
                check(name+'/FOAM-native-bytes-and-names',clean(p) and p.stdout==expected)
            interp=work/'interpreter';interp.mkdir();shutil.copyfile(work/'client.ao',interp/'client.ao');shutil.copyfile(work/'provider.al',interp/'provider.al');shutil.copyfile(work/'provider.ao',interp/'provider.ao')
            p=run('interpreter',[root/'bin/aldor',*flags,'-laxllib','-Ginterp','client.ao'],interp)
            check(name+'/interpreter',clean(p) and p.stdout==expected)
            p=run('native-link',[root/'bin/aldor',*flags,'-Ccc='+shlex.join(cc_command()),'-Cargs=-std=c99','-laxllib','-Fx=program','client.ao','provider.o'],work)
            check(name+'/native-link',clean(p))
            if clean(p):
                p=run('native-execute',[work/'program'],work);check(name+'/native-bytes-and-names',clean(p) and p.stdout==expected)
            old=env.get('ALDOR_UNICODE_OLD_ROOT')
            if old:
                oldenv=dict(env,ALDORROOT=old)
                p=subprocess.run([str(Path(old)/'bin/aldor'),'-Ffm=old.fm','client.ao'],cwd=work,env=oldenv,capture_output=True,timeout=30)
                (work/'old-reader.out').write_bytes(p.stdout);(work/'old-reader.err').write_bytes(p.stderr)
                check(name+'/old-reader-rejects-Unicode',p.returncode!=0 and b'invalid or incompatible' in p.stdout+p.stderr and b'Program fault' not in p.stdout+p.stderr)
            else:check(name+'/old-reader-guard',None,'set ALDOR_UNICODE_OLD_ROOT to the sealed baseline for historical reader execution')
            if calling!='legacy':continue
            if env.get('ALDOR_TEST_SHARED_HOST','1')!='1':
                check(name+'/hosted-affinity',None,'hosted controls execute in the first routine world');continue
            if linker is None:linker=hl.HostedLinker(root,src,cache=out/'hosted-cache')
            try:plan=linker.resolve(work/'client.ao',archives=[root/'lib/libaxllib.al',work/'provider.al'])
            except (hl.LinkError,OSError,subprocess.SubprocessError) as e:
                check(name+'/hosted-plan',False,str(e));continue
            check(name+'/hosted-plan',True)
            for host,binary in [('SBCL','sbcl'),('Guile','guile')]:
                for execution in ('source','compiled'):
                    key=name+'/'+host+'/'+execution
                    if not shutil.which(binary):
                        required=env.get('ALDOR_PRIMITIVE_REQUIRE_'+('LISP' if host=='SBCL' else 'SCHEME'))=='1'
                        check(key,False if required else None,binary+' missing');continue
                    target=work/(host+'-'+execution)
                    try:
                        prepared=linker.prepare(plan,host,target,execution=execution)
                        driver=linker.driver(prepared,target)
                        if host=='SBCL':
                            driver.write_text('(setf *print-circle* t *print-level* 5 *print-length* 8)\n'+driver.read_text())
                        output=linker.execute(prepared,driver)
                        okay=output==expected+b'HOSTED INIT PASS\n'
                        check(key,okay,'exact byte/naming assertions and real archive client' if okay else 'observed='+repr(output)+' expected='+repr(expected+b'HOSTED INIT PASS\n'))
                    except (hl.LinkError,OSError,subprocess.SubprocessError) as e:check(key,False,str(e))
    if linker:commands+=linker.commands
    report=dict(results=results,commands=commands,artifact_dir=str(out),compiler_sha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest())
    encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    counts={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped','incomplete')}
    print('Unicode boundaries: '+str(counts)+'; artifacts='+str(out),flush=True)
    return int(counts['failed']>0)


if __name__=='__main__':raise SystemExit(main())
