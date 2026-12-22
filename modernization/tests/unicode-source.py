#!/usr/bin/env python3
# unicode-source.py: B46-L1 source and boundary acceptance, with retained
# commands and diagnostics.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B46-L1 source and boundary acceptance, with retained commands and diagnostics."""
import hashlib
import json
import os
import shlex
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    root, src = (Path(x).resolve() for x in sys.argv[1:3])
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='unicode-source-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='')
    commands,results={},{}
    def check(name, ok, n=1):
        results[name]=dict(passed=n if ok else 0,failed=0 if ok else 1,skipped=0,incomplete=0)
        if not ok:print('FAIL '+name,flush=True)
    def run(name,args,work):
        p=subprocess.run(list(map(str,args)),cwd=work,env=env,capture_output=True,timeout=180)
        (work/(name+'.out')).write_bytes(p.stdout);(work/(name+'.err')).write_bytes(p.stderr)
        commands[str(work.relative_to(out))+'/'+name]=dict(argv=list(map(str,args)),cwd=str(work),exit=p.returncode)
        return p
    def clean(p):return p.returncode==0 and not any(x in p.stdout+p.stderr for x in (b'(Error)',b'(Fatal Error)',b'Program fault',b'Unhandled Exception'))
    def parse(name,text,ok=True,contains=None):
        work=out/name;work.mkdir(parents=True)
        (work/'probe.as').write_bytes(text if isinstance(text,bytes) else text.encode())
        p=run('parse',[root/'bin/aldor','-Mno-emax','-Fap','probe.as'],work)
        good=clean(p) if ok else p.returncode!=0 and b'Program fault' not in p.stdout+p.stderr
        if contains:good=good and contains.encode() in p.stdout+p.stderr
        check(name,good)
        if not good:print((p.stdout+p.stderr).decode(errors='backslashreplace'),flush=True)
        return (work/'probe.ap').read_bytes() if clean(p) and (work/'probe.ap').exists() else None
    frontend=out/'frontend'
    p=run('frontend-build',shlex.split(env.get('HOST_CXX','c++'))+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),src/'modernization/tests/unicode-frontend.cpp',root/'lib/libascomp.a','-lm','-lz','-o',frontend],out)
    check('frontend-build',clean(p))
    if clean(p):
        names=['if','x','α','𝐱','café','ℓ','가','𝓁','ð','a!','a_b','?','x\u200b','\u0378','a\u00a0b','a\x01b','a\x7fb','a|b','a\\b','𝑥ℓ','ℓ𝑥','𝛼∂','caféℓ','caℓfé','Ω','K','가','e\u0305','𝑒\u0301','K\u0301','Ω\u0301']
        uncomposed=['q\u0307','j\u0301','íj\u0301','ə\u0301','α\u0307','ϕ\u0302','ı\u0307x']
        names=uncomposed+names
        names += [chr(int(line.split('\t')[1],16)) for line in (src/'modernization/unicode/identifier-profile.tsv').read_text().splitlines()[1:]]
        payload=''.join('i '+x.encode().hex()+'\n' for x in names).encode()
        p=subprocess.run([frontend],input=payload,env=env,capture_output=True,timeout=30)
        (out/'source-roundtrip.out').write_bytes(p.stdout);(out/'source-roundtrip.err').write_bytes(p.stderr)
        check('all-canonical-name-source-roundtrips',p.returncode==0 and len(p.stdout.splitlines())==len(names) and all(x.startswith(b'OK:') for x in p.stdout.splitlines()),len(names))
        check('uncomposed-print-without-escapes',p.stdout.splitlines()[:len(uncomposed)]==
              [b'OK:'+(x+'\n').encode().hex().encode() for x in uncomposed],len(uncomposed))
        values=['Aé😀_u0041','e\u0301','"_\n--++','\U0010ffff']
        payload=''.join('s '+x.encode().hex()+'\n' for x in values).encode()
        p=subprocess.run([frontend],input=payload,env=env,capture_output=True,timeout=30)
        (out/'literal-source-roundtrip.out').write_bytes(p.stdout);(out/'literal-source-roundtrip.err').write_bytes(p.stderr)
        check('literal-source-roundtrips',p.returncode==0 and p.stdout.splitlines()==[x.encode().hex().encode() for x in values],len(values))
    # Each pair must define the same symbol when scanned from source.
    extended=[('î','i\u0302'),('ź','z\u0301'),('ü','u\u0308'),('rața','rat\u0326a'),
              ('ż','z\u0307'),('Ż','Z\u0307'),('ẋ','x\u0307'),('İ','I\u0307'),
              ('_e_\u0308','_ë'),('mały','ma_ły'),('Ǿ','Ø\u0301'),('íj\u0301','i\u0301j\u0301'),
              ('ά','α\u0301'),('ά','ά'),('Ώ','Ω\u0301'),('ϊ','ι\u0308'),('ἀ','α\u0313'),
              ('ᾶ','α\u0342'),('ᾳ','α\u0345'),('έq\u0307','ε\u0301q\u0307')]
    parse('extended-latin-examples','î == 1; ź == 2; ü == 3; café == 4; mały == 5; rața == 6; ż == 7;\n')
    parse('uncomposed-examples','q\u0307 == 1; j\u0301 == 2; íj\u0301 == 3; ǝ == 4; ə == 5; ı == 6;\n')
    parse('greek-examples','α\u0307 == 1; ϕ\u0302 == 2; λόγος == 3; ά == 4; α\u0308β\u0301 == 5;\n')
    parse('styled-examples','𝐇𝐚𝐮𝐬 == 1; ℍ𝕠𝕞 == 2;\n')
    # Warn once per token. Distinctive Greek anywhere in that token rules
    # out the warning. Check that the diagnostic never changes the AP.
    def greek_warning(name,source,count,detail=b''):
        work=out/('lookalike-'+name);work.mkdir()
        (work/'probe.as').write_text(source+'\n',encoding='utf-8')
        args=[root/'bin/aldor','-Fap','probe.as']
        p=run('default',args,work)
        diagnostics=p.stdout+p.stderr
        check('lookalike-'+name,clean(p) and diagnostics.count(b'(Warning)')==count
              and diagnostics.count(b'contains Greek')==count and detail in diagnostics)
        if count and clean(p):
            before=(work/'probe.ap').read_bytes()
            p=run('disabled',args[:1]+['-Mno-ALDOR_W_GreekLookalike']+args[1:],work)
            check('lookalike-off-'+name,clean(p) and b'(Warning)' not in p.stdout+p.stderr
                  and before==(work/'probe.ap').read_bytes())
    greek_warning('owner','ΑΟΚ == 1; ΟΠΑ == 2;',1,b'U+0391')
    greek_warning('reverse','ΠΑΟ == 1; ΑΟΠ == 2; Π == 3; Οα == 4;',0)
    greek_warning('latin','AOK == 1; x == "AOK"; 𝐇𝐚𝐮𝐬 == 2; ℍ𝕠𝕞 == 3;',0)
    greek_warning('mixed','fοo == 1; xΟ9 == 2;',2,b'U+03BF')
    greek_warning('string','x == "ΑΟΚ"; y == "ΟΠΑ";',1,b'string literal')
    greek_warning('separate','Ο == "ο";',2)
    greek_warning('string-scope','x == "OK ΑΟΚ then Π"; y == "Π ΟΑ";',0)
    greek_warning('escapes','x == "_u039F"; y == "_U00039F_u03A0";',1,b'U+039F')
    greek_warning('comment','-- ΑΟΚ\n+++ ΑΟΚ\nx == "plain";',0)
    greek_warning('decorated','Ό == 1; Ο\u0301 == 2; 𝚨 == 3; 𝚨𝚷 == 4;',3)
    greek_warning('accented-context','x == "Αἄ"; y == "οϕ"; z == "ΑΔ";',0)
    greek_warning('escaped-name','_Ο == 1; _ΠΟ == 2;',1)
    for ch,latin in zip('ΑΒΕΖΗΙΚΜΝΟΡΤΥΧο','ABEZHIKMNOPTYXo'):
        greek_warning('letter-%04x'%ord(ch),ch+' == 1;',1,('Latin '+latin).encode())
    for i,bad in enumerate(['z\u0307\u0301','ü\u0307','𝑧\u0307','z\u0307\u0307','l\u0335',
                            'ǻ','q\u0307\u0301','ϊ\u0301','ι\u0308\u0301','ά\u0307','ά\u0307',
                            '𝛼\u0307','α\u0313\u0301','α\u0344','1\u0307','?\u0307']):
        parse('excluded-mark-sequence-%d'%i,bad+' == 42;\n',False)
    for a,b in extended + [('x','𝑥'),('x','_𝑥'),('𝐱','𝒙'),('α','𝛼'),('𝛂','𝜶'),('café','cafe\u0301'),('_e_\u0301','é'),('%𝑥','%x'),('𝟏𝑥','𝟏x'),('𝑥_!','x!'),('_?𝑥','_?x'),('𝑥_ℓ','_𝑥_ℓ'),('_ℓ𝑥','_ℓ_𝑥'),('x_ℓ','_x_ℓ'),('a__𝑥','_a__𝑥')]:
        first=parse('equal-%d-a'%len(results),a+' == 42;\n')
        second=parse('equal-%d-b'%len(results),b+' == 42;\n')
        check('canonical-'+a+'-'+b, first is not None and first==second)
    distinct=[('z','ż'),('ż','ź'),('Ż','ż'),('mały','maly'),('Ł','ł'),
              ('rața','raţa'),('ż_ℓ','z\u0307_ℓ'),('i','ı'),('ə','ǝ'),('q','q\u0307'),
              ('α','ά'),('α','α\u0307'),('ϕ\u0302','φ\u0302'),('ά_ℓ','α\u0301_ℓ')]
    for a,b in distinct + [('x','𝐱'),('α','𝛂'),('ϵ','ε'),('R','ℝ'),('l','𝓁'),('𝓁','_ℓ'),('𝟏','𝟙'),('𝟏','1'),('_Ω','Ω'),('_K','K'),('_ᄀ_ᅡ','_가'),('_a_\u0302_\u0301','_ấ'),('x_ℓ','𝑥_ℓ'),('α_∂','𝛼_∂'),('_ℓx','_ℓ𝑥'),('x_ℓx','𝑥_ℓ𝑥'),('café_ℓ','café_ℓ'),('_ℓcafé','_ℓcafé'),('ca_ℓfé','ca_ℓfé'),('_1x','_1𝑥'),('_!x','_!𝑥'),('a__x','a__𝑥'),('𝑒_\u0301','é'),('_K_\u0301','Ḱ'),('_Ω_\u0301','_Ώ')]:
        first=parse('distinct-%d-a'%len(results),a+' == 42;\n')
        second=parse('distinct-%d-b'%len(results),b+' == 42;\n')
        check('distinct-'+a+'-'+b,first is not None and second is not None and first!=second)
    for text in ('_if','i_f','_𝑖𝑓','𝑖_𝑓'):
        parse('keyword-'+str(len(results)),text+' == 42;\n')
    parse('styled-keyword','𝑖𝑓 == 42;\n',False)
    parse('styled-accent-admission-before-mapping','𝑒́ == 42;\n',False)
    escaped=parse('outside-literal-numerical-pattern','_u0041 == 42;\n')
    ordinary=parse('outside-literal-historical-name','u0041 == 42;\n')
    check('numerical-escapes-stay-literal-only',escaped is not None and escaped==ordinary)
    profile=[line.split('\t') for line in (src/'modernization/unicode/identifier-profile.tsv').read_text().splitlines()[1:]]
    text=''.join('p%d%s == 42;\n'%(i,chr(int(row[0],16))) for i,row in enumerate(profile))
    ap=parse('complete-profile',text)
    check('complete-profile-canonical-count',ap is not None and ap.count(b'(Define ')==len(profile),len(profile))
    # A separately compiled client must find the same names with only the
    # producer's AO available. Use Lang directly, without an installed AxlLib.
    units=out/'accented-units';units.mkdir()
    lang=src/'lib/axllib/src/lang.as'
    compiler=root/'bin/aldor'
    p=run('lang',[compiler,'-Mno-ALDOR_W_WillObsolete','-I'+str(lang.parent),
                  '-Fao=lang.ao',lang],units)
    check('accented-units-lang',clean(p))
    imports='#library LangLib "lang.ao"\nimport from LangLib;\n'
    spellings=[('ż','z\u0307'),('mały','mały'),('rața','rat\u0326a'),('q\u0307','q\u0307'),
               ('íj\u0301','i\u0301j\u0301'),('α\u0307','α\u0307'),('ά','ά'),('Ω\u0301','Ώ'),
               ('ϕ\u0302','ϕ\u0302'),('ə','ə'),('ǝ','ǝ'),('ı','ı')]
    provider=imports+'X: with == add;\n'+''.join(a+'(x:X):X == x;\n' for a,b in spellings)
    client=imports+'#library Provider "provider.ao"\nimport from Provider;\n'
    client+=''.join('use%d(x:X):X == %s(x);\n'%(i,b) for i,(a,b) in enumerate(spellings))
    for unit,text in [('provider',provider),('client',client)]:
        source=units/(unit+'.as')
        source.write_text(text,encoding='utf-8')
        p=run(unit,[compiler,'-Y.','-Fao',source.name],units)
        check('accented-units-'+unit,clean(p) and (units/(unit+'.ao')).is_file())
        if unit=='provider':source.rename(units/'provider.as.saved')
    for i,c in enumerate(['ſ','ế','\u0307','\u0308','\u0326','ℓ','∂','∇','∞','ΐ','ἄ','ɑ','Ϝ','Ϛ','Ϟ','Ϡ','𝔁','𝔵','𝖝','𝘹','𝚡','²','₁','\u0301','\u0378','\u200b','\u00a0','\ufeff','가']):
        parse('excluded-%d'%i,c+' == 42;\n',False)
        parse('escaped-%d'%i,'_'+c+' == 42;\n')
    for i,b in enumerate([b'\x80',b'\xc0\x80',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\xe2\x82',b'\0']):
        for context in (b'-- ',b'+++ ',b'x=="',b'#if NEVER\n-- '):
            parse('invalid-%d-%d'%(i,len(results)),context+b+b'\n',False,'Malformed UTF-8 or NUL')
    ap=parse('integer-ascii','x==12_345; y==16rF_F; z==1.2_e3;\n')
    check('integer-separators-preserved',ap is not None and b'12345' in ap and b'16rFF' in ap)
    parse('space-continuation','a_ b == 42;\nx_\n y == 43;\n')
    parse('unicode-comments','-- café 𝑥 _u0000\n+++ τεκμήριο _U110000\nx==42;\n')
    for i,(text,expected) in enumerate([
        ('_u0041','A'),('_U000041','A'),('_u00e9','é'),('_U01f600','😀'),
        ('_u00410','A0'),('_U10FFFF','\U0010ffff'),('_u123','u123'),
        ('_u12g4','u12g4'),('__u0041','_u0041'),('_u005Fu0041','_u0041'),
        ('z_u0307','z\u0307'),('e_u0301','e\u0301'),('_u0022','"'),('_u005F','_'),('_u000A','\n')]):
        ap=parse('literal-positive-%d'%i,'x=="'+text+'";\n')
        # AP is S-expression syntax: quote/backslash are escaped, Unicode isn't normalized.
        encoded=expected.replace('\\','\\\\').replace('"','\\"').encode()
        check('literal-bytes-%d'%i,ap is not None and b'(LitString "'+encoded+b'")' in ap)
    for i,text in enumerate(['_u0000','_U000000','_uD800','_uDFFF','_U00D800','_U110000','_UFFFFFF']):
        parse('literal-invalid-%d'%i,'x=="'+text+'";\n',False,'Invalid Unicode scalar')
    report=dict(results=results,commands=commands,artifact_dir=str(out),compiler_sha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest())
    encoded=json.dumps(report,indent=2,ensure_ascii=False)+'\n';(out/'results.json').write_text(encoded)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    counts={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped','incomplete')}
    print('Unicode source: '+str(counts)+'; artifacts='+str(out),flush=True)
    return int(counts['failed']>0)


if __name__=='__main__':raise SystemExit(main())
