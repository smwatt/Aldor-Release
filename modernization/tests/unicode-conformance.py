#!/usr/bin/env python3
# unicode-conformance.py: Offline L1.1 UTF-8, exhaustive repertoire and
# whole-identifier mapping checks.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Offline L1.1 UTF-8, exhaustive repertoire and whole-identifier mapping checks."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unicodedata as ud


def run(root, src):
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='unicode-conformance-', dir=scratch))
    commands, results = [], {}
    def check(name, ok, n=1):
        results[name] = dict(passed=n if ok else 0, failed=0 if ok else 1, skipped=0)
        if not ok: print('FAIL ' + name, flush=True)
    def command(args, data=None):
        p = subprocess.run(list(map(str,args)), input=data, capture_output=True)
        commands.append(dict(argv=list(map(str,args)), exit=p.returncode))
        (out/('%03d.out' % len(commands))).write_bytes(p.stdout)
        (out/('%03d.err' % len(commands))).write_bytes(p.stderr)
        if p.returncode: raise RuntimeError(p.stderr.decode(errors='replace'))
        return p.stdout.decode().splitlines()
    exe = out/'unicode-unit'
    command(shlex.split(os.environ.get('HOST_CXX', 'c++')) +
            ['-std=c++20','-O2','-Wall','-Wextra','-Werror','-I'+str(src/'aldor/src'),
             src/'aldor/src/unicode.cpp',src/'modernization/tests/unicode-unit.cpp','-o',exe])
    check('all-valid-scalars-encode-decode-and-source-nul', command([exe,'--scalars']) == ['1112064'],1112064)
    directory=src/'modernization/unicode/16.0.0'
    manifest=json.loads((directory/'SHA256.json').read_text())
    for name,v in manifest.items():
        raw=(directory/name).read_bytes() if name=='LICENSE.txt' else gzip.decompress((directory/(name+'.gz')).read_bytes())
        check('pinned-'+name, hashlib.sha256(raw).hexdigest()==v['sha256'])
    # Independent profile construction: Python UCD canonical decomposition and
    # explicit styled-alphabet ranges/holes, never the production generator.
    # Use the explicit base and mark lists from the language specification.
    expected={c:c for c in range(65,91)}|{c:c for c in range(97,123)}
    latin='ÆÐØÞßæðøþĐđĦħıĸŁłŊŋŒœŦŧƎƏƷǝǤǥȷəʒẞ'
    greek='ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩαβγδεζηθικλμνξοπρστυφχψωςϵϑϰϖϱϕ'
    expected.update({ord(c):ord(c) for c in latin+greek})
    bases=set(map(chr,expected))
    marks=''.join(map(chr,(
        0x300,0x301,0x302,0x303,0x304,0x306,0x307,0x308,0x309,0x30A,
        0x30B,0x30C,0x30F,0x311,0x313,0x314,0x31B,0x323,0x324,0x325,
        0x326,0x327,0x328,0x32D,0x32E,0x330,0x331,0x342,0x345)))
    pairs=[a+b for a in sorted(bases) for b in marks]
    accents={tuple(s):ud.normalize('NFC',s) for s in pairs}
    assert len(pairs)==4060 and sum(len(s)==1 for s in accents.values())==467
    for c in range(128,0x2000):
        d=tuple(ud.normalize('NFD',chr(c)))
        if d in accents and ud.name(chr(c),'').startswith(('LATIN ', 'GREEK ')):
            expected[c]=ord(accents[d])
    assert len(expected)==140+467+14
    latin_holes={0x210E:ord('h'),0x2102:ord('C'),0x210D:ord('H'),0x2115:ord('N'),0x2119:ord('P'),0x211A:ord('Q'),0x211D:ord('R'),0x2124:ord('Z'),0x212C:ord('B'),0x2130:ord('E'),0x2131:ord('F'),0x210B:ord('H'),0x2110:ord('I'),0x2112:ord('L'),0x2133:ord('M'),0x211B:ord('R'),0x212F:ord('e'),0x210A:ord('g'),0x2134:ord('o')}
    for c in latin_holes: expected[c]=ord('h') if c==0x210E else c
    admitted_base={ord(c) for c in greek}|set(range(65,91))|set(range(97,123))
    ranges=[(0x1D400,0x1D433,'bold'),(0x1D434,0x1D467,'italic'),(0x1D468,0x1D49B,'bolditalic'),(0x1D49C,0x1D4CF,'script'),(0x1D538,0x1D56B,'double'),(0x1D6A8,0x1D6E1,'bold'),(0x1D6E2,0x1D71B,'italic'),(0x1D71C,0x1D755,'bolditalic')]
    bold={}
    for lo,hi,style in ranges:
        for c in range(lo,hi+1):
            d=ud.decomposition(chr(c)).split()
            if len(d)!=2 or d[0]!='<font>' or int(d[1],16) not in admitted_base:continue
            base=int(d[1],16)
            if style=='bold':bold[base]=c
            expected[c]=base if style=='italic' else bold[base] if style=='bolditalic' else c
    expected.update({c:c for c in range(0x1D7CE,0x1D7E2)})
    got={int(row.split()[0],16):int(row.split()[1],16) for row in command([exe,'--inventory'])}
    check('exhaustive-profile-positive-negative-map',got==expected,0x110000-2048)
    if got!=expected:
        print('Profile extra='+repr(sorted(got.keys()-expected.keys())[:12])+' missing='+repr(sorted(expected.keys()-got.keys())[:12]),flush=True)
        (out/'profile-difference.json').write_text(json.dumps({'extra':sorted(got.keys()-expected.keys()),'missing':sorted(expected.keys()-got.keys()),'wrong':[c for c in got.keys()&expected.keys() if got[c]!=expected[c]]}))
    inventory={int(row.split('\t')[0],16):int(row.split('\t')[1],16) for row in (src/'modernization/unicode/identifier-profile.tsv').read_text().splitlines()[1:]}
    check('algorithm-matches-approved-inventory',got==inventory and len(inventory)==1066,len(inventory))
    def ordinary(s):
        i=0
        while i<len(s):
            c=s[i]
            if c in '%?' or (i>0 and (c=='!' or '0'<=c<='9')):i+=1;continue
            if ord(c) not in expected:return False
            i+=2 if i+1<len(s) and (c,s[i+1]) in accents else 1
        return bool(s)
    def canonical(s):
        if not ordinary(s):return s
        result=[];i=0
        while i<len(s):
            pair=tuple(s[i:i+2])
            if pair in accents:result.append(accents[pair]);i+=2
            else:result.append(chr(expected.get(ord(s[i]),ord(s[i]))));i+=1
        return ''.join(result)
    cases=['','x','if','0','1','12','!x','?x','%x','a!0?','_x','a_b','a b','a\x01b','Ω','Ω','K','K','가','가','𝑥ℓ','xℓ','𝛼∂','α∂','caféℓ','caféℓ','e\u0308','ë','é\u0301','𝑒\u0301','K\u0301','Ω\u0301']
    for c in expected:
        letter=chr(c)
        cases += [letter,'x'+letter,letter+'1','1'+letter,letter+'!','!'+letter,'?'+letter,letter+'ℓ','ℓ'+letter,letter+'ℓ'+letter,letter+'éℓ']
    for pair in pairs:
        cases += ['x'+pair+'0',pair+'ℓ','ℓ'+pair,'𝑥'+pair+'∂','1'+pair,pair+'!',
                  '𝑥'+pair+'ά',pair+'j\u0301',pair+'\u0307']
    # Admission precedes mapping: styling a base cannot make its following mark ordinary.
    cases += [chr(a)+b for a in expected for b in marks]
    cases += ['mały', 'rața', 'rat\u0326a', 'ź', 'ż', 'z\u0307', 'z\u0307ℓ',
              '𝑧\u0307', 'z\u0323', 'Ł\u0307', 'l\u0335', 'l\u0338', 'íj\u0301',
              'ǻ','ΐ','α\u0313\u0301','𝛼\u0307','ϕ\u0302','ə\u0301','άq\u0307']
    widths=command([exe],''.join('a '+s.encode().hex()+'\n' for s in pairs).encode())
    check('one-mark-atom-widths',widths==[str(len(s.encode())) for s in pairs],len(pairs))
    observed=command([exe],''.join('m '+s.encode().hex()+'\n' for s in cases).encode())
    wanted=[canonical(s).encode().hex() for s in cases]
    check('whole-identifier-conditional-identity',len(observed)==len(cases) and observed==wanted,len(cases))
    if observed!=wanted:
        bad=[dict(input=s,expected=w,observed=g) for s,w,g in zip(cases,wanted,observed) if w!=g]
        print('Canonical mismatch '+repr(bad[:4]),flush=True);(out/'conditional-failures.json').write_text(json.dumps(bad[:50]))
    classified=command([exe],''.join('o '+s.encode().hex()+'\n' for s in cases).encode())
    check('whole-word-initial-subsequent-admissibility',classified==['ordinary' if ordinary(s) else 'exceptional' for s in cases],len(cases))
    again=command([exe],''.join('m '+s+'\n' for s in observed).encode())
    check('canonicalization-idempotence',again==observed,len(cases))
    composed=command([exe],''.join('m '+(a+b).encode().hex()+'\n' for a,b in accents).encode())
    check('all-Latin-and-Greek-pairs',composed==[c.encode().hex() for c in accents.values()],len(accents))
    probes=[b'',b'a',b'\0',b'abc\0def',b'\x80',b'\xc0\x80',b'\xc1\xbf',b'\xe0\x80\xaf',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\xf5\x80\x80\x80',b'\xff',b'\xc2',b'\xe2\x82',b'\xf0\x9f\x98',b'\xc2a',b'\xe2a\xa0',b'\xf0\x9fa\x80',b'\xef\xbf\xbf',b'\xf4\x8f\xbf\xbf']
    observed=command([exe],''.join('v '+x.hex()+'\n' for x in probes).encode())
    def valid(b):
        try:return '\0' not in b.decode('utf8')
        except UnicodeDecodeError:return False
    check('independent-UTF8-negatives',len(observed)==len(probes) and all((x=='valid')==valid(b) for b,x in zip(probes,observed)),len(probes))
    report=dict(results=results,commands=commands,artifact_dir=str(out),unicode_version='16.0.0',independent_profile_ucd=ud.unidata_version)
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    counts={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped')}
    print('Unicode conformance: '+str(counts)+'; artifacts='+str(out),flush=True)
    return report


if __name__=='__main__':
    root,src=map(lambda s:Path(s).resolve(),sys.argv[1:3])
    r=run(root,src)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps(r,indent=2)+'\n')
    sys.exit(any(v['failed'] for v in r['results'].values()))
