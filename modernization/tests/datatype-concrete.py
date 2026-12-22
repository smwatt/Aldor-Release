#!/usr/bin/env python3
# datatype-concrete.py: Concrete private-Rep DataTypes: separate AO, typed
# calls and allocation.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Concrete private-Rep DataTypes: separate AO, typed calls and allocation."""
# Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import struct
from string import Template
import subprocess
import sys
import tempfile
import time
import zlib

from native_test_toolchain import cc_command, cxx_command, source_calling_flag
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from process_runner import run_bounded


PAIRS = [(2**64-1, 1), (-2**64, 3), (2**100+17, 2**65+5),
         (-2**100+9, -17), (2**127-1, 7), (-2**127, 5), (0, -3),
         (-1, 2**80), (17, -5), (2**90+7, 2**90+7)]

# Rejected boundaries must not silently fall back to Word. The two formerly
# rejected C/D cases now have compilation controls here and execute through
# datatype-dependent.py's independently compiled Q0/Q3 bodies.
NEGATIVE = {
    'alias-missing-Rep': ('D:AliasIdentityAgain == add { identity(x:%):%==x; }', 'private Rep definition'),
    'alias-ordinary-generic': ('id(T:Type,x:T):T==x; bad(x:AliasNamed128):AliasNamed128==id(AliasNamed128,x);', 'did not match any possible parameter type'),
    'alias-nominal-distinction': ('bad(x:AliasNamed128):Named128==x;', 'requires an expression of type'),
    'deep-alias-ordinary-generic': ('\n'.join(['Deep0 == Named128;'] +
        ['Deep%d == Deep%d;' % (i, i-1) for i in range(1, 70)]) +
        '\nid(T:Type,x:T):T==x; bad(x:Deep69):Deep69==id(Deep69,x);',
        'did not match any possible parameter type'),
    'missing-Rep': ('D: DataType with {} == add {}', 'private Rep definition'),
    'aggregate-Rep': ('D: DataType with {} == add { Rep == Record(x: SingleInteger); }', 'statically known scalar layout'),
    'map-domain-list': ('bad:BasicType -> BasicType == List;', 'requires an expression of type'),
    'cyclic-Rep': ('D: DataType with {} == add { Rep == %; }', 'Cyclic or unresolved'),
    'duplicate-Rep': ('D: DataType with {} == add { Rep == Int128$MachineNew; Rep == Int64$MachineNew; }', 'Constant `Rep'),
    'runtime-constructor': ('Factory(T:Type): DataType with {} == add { Rep == Int128$MachineNew; }', 'Runtime-dependent DataType constructors'),
    'semantic-assignment': ('bad(x:Int128):Alternate128 == x;', 'requires an expression of type Alternate128'),
    'semantic-mapping': ('id(x:Int128):Int128 == x; bad():Alternate128 -> Alternate128 == id;', 'requires an expression of type'),
    'ordinary-generic': ('id(T:Type,x:T):T == x; bad(x:Int128):Int128 == id(Int128,x);', 'did not match any possible parameter type'),
    'ordinary-category-generic': ('zeroOf(T:WideArithmetic):T == zero()$T; bad():Int128 == zeroOf(Int128);', 'category-value escape'),
    'category-erasure': ('erased:WideArithmetic == Int128;', 'category-value escape'),
    'private-Rep': ('bad(x:Int128):Rep$Int128 == x;', 'Rep'),
    'ordinary-Array': ('bad(x:Int128):Array Int128 == new(2,x);', 'did not match any possible parameter type'),
    'ordinary-Record': ('bad(x:Int128):Int128 == { import from Record(value:Int128); r := [x]; r.value; }', 'did not match any possible parameter type'),
    'ordinary-Cross': ('bad(x:Int128):Cross(Int128,Int128) == (x,x);', 'did not match any possible parameter type'),
    'ordinary-Tuple': ('bad(x:Int128):Tuple Int128 == tuple(x,x);', 'did not match any possible parameter type'),
    'ordinary-extension': ('extend Int128: with { identity:%->%; } == add { identity(x:%):% == x; }', 'requires an expression of type Type'),
    'extension-widen-layout': ('Probe(T:Type,x:T):with{}==add; extend Probe(T:DataType,x:T):with{}==add;', 'Expected type Type.'),
    'extension-narrow-layout': ('Probe(T:DataType,x:T):with{}==add; extend Probe(T:Type,x:T):with{}==add;', 'Intrinsic DataType value transport in extensions'),
    'extension-concrete-layout': ('Probe(x:SingleInteger):with{}==add; extend Probe(x:Int128):with{}==add;', 'Expected type SingleInteger.'),
    'extension-wide-layout': ('Probe(x:Int128):with{}==add; extend Probe(x:Int128):with{}==add;', 'Intrinsic DataType value transport in extensions'),
    'extension-conditional-export': ('define EB:Category==with{} define ES:Category==EB with{marker:()->Boolean;} define EE:Category==with{extra:()->Boolean;} ESmall:EB==add; Probe(R:EB):with{}==add; extend Probe(R:ES):EE==add{extra():Boolean==true;} bad:Boolean==extra()$Probe(ESmall);', 'no suitable meanings'),
    'not-a-constructor': ('Bad:DataType(Int128$MachineNew) == add;', 'operator'),
    'packed-mapping': ('packed(x:Int128):*Int128 == x;', 'did not match any possible parameter type'),
    'ordinary-default': ('D:DataType with { LegacyIdentityDefault; } == add { Rep == Int128$MachineNew; }', 'DataType defaults require'),
    'foreign-Fortran': ('import { ffi: Int128 -> Int128; } from Foreign Fortran; f(x:Int128):Int128 == ffi x;', 'DataType values in Foreign Fortran signatures'),
}
DEPENDENT = {
    'box-Rep': 'D: DataType with {} == add { Rep == Box$MachineNew; }',
    'box-call': 'id(T:DataType,x:T):T==x; rawBoxCall(x:Box$MachineNew):Box$MachineNew==id(Box$MachineNew,x);',
    'runtime-layout': 'identity(T: DataType, x:T):T == x;',
    'runtime-category-layout': 'id(T:CarrierIdentity,x:T):T == identity(x)$T;',
}


def ao_sections(data):
    result = {}
    for i in range(int.from_bytes(data[14:16], 'little')):
        p = 24+i*32
        offset, stored, raw = struct.unpack_from('<QQQ', data, p+4)
        block = data[8+offset:8+offset+stored]
        if data[p+1]: block = zlib.decompress(block)
        if len(block) != raw: raise ValueError('invalid generated AO section')
        result[data[p]] = block
    return result


def replace_ao_section(data, name, block):
    # Re-encode valid transport/checksums, so negative controls exercise the
    # type/carrier contract rather than merely detecting a damaged checksum.
    sections = ao_sections(data); sections[name] = block
    header = bytearray(data[:536]); payload = bytearray()
    for i, (tag, content) in enumerate(sections.items()):
        p = 24+i*32
        header[p+1] = 0
        struct.pack_into('<QQQI', header, p+4, 528+len(payload), len(content),
                         len(content), zlib.crc32(content))
        payload.extend(content)
    return bytes(header+payload)


def bits(value):
    value %= 2**128
    return '{UINT64_C(%d),UINT64_C(%d)}' % (value % 2**64, value >> 64)


def driver(code, provider):
    def symbol(text, suffix):
        matches = re.findall(r'^extern FiClos (G_\w+'+suffix+r');', text, re.M)
        if len(matches) != 1:
            raise ValueError('expected one generated global for '+suffix)
        return matches[0]
    # The existing backend truncates external C identifiers. These fixture
    # names have distinct twelve-character prefixes; require a unique match.
    names = {name: symbol(code, '_client__'+name[:12]+r'\w*') for name in
             ('add128', 'sub128', 'mul128', 'neg128', 'eq128', 'lt128', 'le128',
              'quo128', 'rem128', 'div128', 'arithmetic128', 'identity128',
              'apply128', 'mixed128', 'mixedResults', 'makeAdder128',
              'integerControl', 'trueControl', 'falseControl', 'memberControl',
              'alternateControl', 'identityControl', 'category128', 'category64',
              'catAlias', 'catLocal', 'domAlias', 'domBack', 'domRemote',
              'assignment128', 'foreign128', 'ordinaryControl', 'categoryExtra',
              'override128', 'courtesyControl')}
    names['provider_init'] = symbol(provider, '_provider')
    names['client_init'] = symbol(code, '_client')
    rows = []
    for a, b in PAIRS:
        q = abs(a)//abs(b) * (-1 if (a < 0) != (b < 0) else 1)
        r = a-q*b
        values = [a, b, a+b, a-b, a*b, -a, q, r, (a+b)*(a-b), a^b]
        rows.append('{'+','.join(map(bits, values))+',%d,%d,%d}' %
                    (a == b, a < b, a <= b))
    names['cases'] = ',\n'.join(rows)
    names['declarations'] = ', '.join(names[n] for n in names if n != 'cases')
    return Template(r'''#include "foam_c.h"
#include <stdio.h>
extern unsigned long stoBytesAlloc;
extern int INIT__0_provider(void), INIT__0_client(void), INIT__0_ordinary(void);
extern FiClos $declarations;
static unsigned long checks;
static int diagnose;
static unsigned long previous;
#define CHECK(x) do { int ok=(x); ++checks; if(diagnose && stoBytesAlloc!=previous) fprintf(stderr,"allocation at line %d: %lu\n",__LINE__,stoBytesAlloc-previous); previous=stoBytesAlloc; if (!ok) { fprintf(stderr,"FAIL line %d\n",__LINE__); return 1; } } while (0)
static int equal(FiBits128 a, FiBits128 b) { return a.lo==b.lo && a.hi==b.hi; }
static FiBits128 c2(FiClos c,FiBits128 a,FiBits128 b) { return ((FiBits128(*)(FiEnv,FiBits128,FiBits128))c->prog->fun)(c->env,a,b); }
static FiBits128 c1(FiClos c,FiBits128 a) { return ((FiBits128(*)(FiEnv,FiBits128))c->prog->fun)(c->env,a); }
static FiWord cmp(FiClos c,FiBits128 a,FiBits128 b) { return ((FiWord(*)(FiEnv,FiBits128,FiBits128))c->prog->fun)(c->env,a,b); }
static FiWord w0(FiClos c) { return ((FiWord(*)(FiEnv))c->prog->fun)(c->env); }
FiBits128 datatypeC(FiBits128 a, FiBits128 b) { FiBits128 r={a.lo^b.lo,a.hi^b.hi}; return r; }
static FiBits128 apply(FiClos f,FiBits128 x) { return ((FiBits128(*)(FiEnv,FiClos,FiBits128))$apply128->prog->fun)($apply128->env,f,x); }
static const struct Case { FiBits128 a,b,sum,diff,product,neg,q,r,polynomial,xored; int eq,lt,le; } cases[] = {
$cases
};
static int arithmetic(FiWord yes,FiWord no,FiWord integer) {
    for(unsigned i=0;i<sizeof(cases)/sizeof(cases[0]);++i) {
        const struct Case *p=&cases[i]; FiBits128 q={13,17},r={19,23},wide={29,31}; FiWord n=0,b=0;
        CHECK(equal(c2($add128,p->a,p->b),p->sum));
        CHECK(equal(c2($sub128,p->a,p->b),p->diff));
        CHECK(equal(c2($mul128,p->a,p->b),p->product));
        CHECK(equal(c1($neg128,p->a),p->neg));
        CHECK(cmp($eq128,p->a,p->b)==(p->eq?yes:no));
        CHECK(cmp($lt128,p->a,p->b)==(p->lt?yes:no));
        CHECK(cmp($le128,p->a,p->b)==(p->le?yes:no));
        CHECK(equal(c2($quo128,p->a,p->b),p->q));
        CHECK(equal(c2($rem128,p->a,p->b),p->r));
        ((void(*)(FiEnv,FiBits128,FiBits128,FiBits128*,FiBits128*))$div128->prog->fun)($div128->env,p->a,p->b,&q,&r);
        CHECK(equal(q,p->q)); CHECK(equal(r,p->r));
        CHECK(equal(c2($arithmetic128,p->a,p->b),p->polynomial));
        CHECK(equal(c2($assignment128,p->a,p->b),p->a));
        CHECK(equal(c2($foreign128,p->a,p->b),p->xored));
        CHECK(((FiWord(*)(FiEnv,FiWord))$ordinaryControl->prog->fun)($ordinaryControl->env,integer)==integer);
        CHECK(equal(apply($identity128,p->a),p->a));
        CHECK(equal(c1($category128,p->a),p->a));
        CHECK(equal(c1($categoryExtra,p->a),p->a));
        CHECK(equal(c1($catAlias,p->a),p->a));
        CHECK(equal(c1($catLocal,p->a),p->a));
        CHECK(equal(c1($domAlias,p->a),p->a));
        CHECK(equal(c1($domBack,p->a),p->a));
        CHECK(equal(c1($domRemote,p->a),p->a));
        CHECK(equal(c1($override128,p->a),p->a));
        CHECK(((FiBits64(*)(FiEnv,FiBits64))$category64->prog->fun)($category64->env,p->a.lo)==p->a.lo);
        ((void(*)(FiEnv,FiBits128,FiWord,FiWord,FiBits128*,FiWord*,FiWord*))$mixedResults->prog->fun)($mixedResults->env,p->a,integer,yes,&wide,&n,&b);
        CHECK(equal(wide,p->a)); CHECK(n==integer); CHECK(b==yes);
    }
    return 0;
}
int main(void) {
    unsigned long start=stoBytesAlloc,module,first,before,after,capture; FiWord yes,no,integer; FiClos captured; FiBits128 v;
    fiInitialiseFpu(); INIT__0_ordinary(); INIT__0_provider(); INIT__0_client();
    ((void(*)(FiEnv))$provider_init->prog->fun)($provider_init->env);
    ((void(*)(FiEnv))$client_init->prog->fun)($client_init->env); module=stoBytesAlloc;
    CHECK(module>start);
    yes=w0($trueControl); no=w0($falseControl); integer=w0($integerControl);
    CHECK(yes!=no); CHECK(w0($memberControl)==yes); CHECK(w0($identityControl)==yes);
    CHECK(w0($courtesyControl)==yes);
    v=((FiBits128(*)(FiEnv))$alternateControl->prog->fun)($alternateControl->env);
    CHECK(v.lo==1 && v.hi==0);
    if(arithmetic(yes,no,integer))return 1;
    v=((FiBits128(*)(FiEnv,FiBits128,FiWord,FiWord))$mixed128->prog->fun)($mixed128->env,cases[0].a,integer,yes);
    CHECK(equal(v,cases[0].a));
    v=((FiBits128(*)(FiEnv,FiBits128,FiWord,FiWord))$mixed128->prog->fun)($mixed128->env,cases[0].a,integer,no);
    CHECK(equal(v,cases[0].neg)); first=stoBytesAlloc;
    before=stoBytesAlloc;
    captured=((FiClos(*)(FiEnv,FiBits128))$makeAdder128->prog->fun)($makeAdder128->env,cases[0].a);
    capture=stoBytesAlloc-before;
    CHECK(capture>0);
    CHECK(equal(apply(captured,cases[0].b),cases[0].sum));
    fiStoForceGC(); CHECK(equal(apply(captured,cases[0].b),cases[0].sum));
    before=stoBytesAlloc;
    for(int i=0;i<20;++i) { if(arithmetic(yes,no,integer))return 1; CHECK(equal(apply(captured,cases[0].b),cases[0].sum)); }
    after=stoBytesAlloc;
    if(after!=before) { fprintf(stderr,"steady allocation: %lu bytes\n",after-before); diagnose=1; previous=stoBytesAlloc; if(arithmetic(yes,no,integer))return 1; }
    CHECK(after==before);
    printf("checks=%lu module=%lu first=%lu capture=%lu steady=%lu\n",checks,module-start,first-module,capture,after-before);
    return 0;
}
''').substitute(names)


def main():
    root, distro = (Path(x).resolve() for x in sys.argv[1:3])
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='datatype-concrete-', dir=scratch))
    fixtures = distro/'modernization/tests'
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='',
               PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    results, commands = {}, []
    start = time.monotonic()

    def check(name, ok, count=1):
        results[name] = dict(passed=count if ok else 0, failed=0 if ok else 1,
                             skipped=0, incomplete=0)
        if not ok: print('FAIL: '+name, flush=True)
        return ok

    def run(work, name, argv):
        argv = list(map(str, argv)); began = time.monotonic()
        try:
            p = run_bounded(argv, cwd=work, env=env, timeout=60)
            rc, so, se = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired as error:
            rc, so, se = 124, error.output or b'', error.stderr or b'timeout'
        except OSError as error:
            rc, so, se = 125, b'', str(error).encode()
        (work/(name+'.out')).write_bytes(so)
        (work/(name+'.err')).write_bytes(se)
        commands.append(dict(argv=argv, cwd=str(work), exit=rc, seconds=time.monotonic()-began))
        return rc, so.decode(errors='replace'), se.decode(errors='replace')

    def finish():
        totals = {k:sum(r[f] for r in results.values()) for k,f in
                  [('PASS','passed'),('FAIL','failed'),('SKIP','skipped'),('INCOMPLETE','incomplete')]}
        report = dict(results=results, totals=totals, commands=commands,
                      seconds=time.monotonic()-start, artifact_dir=str(out),
                      compiler_sha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest(),
                      runtime_sha256=hashlib.sha256((root/'lib/libfoam.a').read_bytes()).hexdigest())
        (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
        if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
            Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps(report,indent=2)+'\n')
        print('Concrete DataTypes: '+' '.join('%s=%d'%i for i in totals.items()))
        print('Artifacts: '+str(out))
        return int(totals['FAIL'] != 0 or totals['INCOMPLETE'] != 0)

    rc, symbols, _ = run(out,'runtime-symbols',['nm','-g',root/'lib/libfoam.a'])
    boxes = set(re.findall(r'(?m)^[0-9a-fA-F]+ T _?fiBoxBits32_(LoBox|NanBoxU48)$',symbols))
    if not check('runtime/Box-profile',rc==0 and len(boxes)==1): return finish()
    box = '-DFOAM_BOX_REP='+('1' if boxes=={'LoBox'} else '2')
    calling=source_calling_flag()
    reader=out/'ao-reader'
    rc,so,se=run(out,'reader-build',cxx_command()+['-std=c++20',box,'-I'+str(distro/'aldor/src'),'-I'+str(root/'include'),fixtures/'datatype-ao-reader.cpp',root/'lib/libascomp.a','-lm','-lz','-o',reader])
    if not check('AO/full-reader-build',rc==0 and not so and not se): return finish()
    for q in (0,3):
        work=out/('Q'+str(q)); work.mkdir()
        # A dependent package argument revisits the same implicit selector.
        # Both AST type-slot states must survive constructor filtering.
        # Recursive domain imports must follow constructor publication.
        for regression, fixture, library in [('dependent-selector','datatype-dependent-selector.as','aldor'),
                                             ('recursive-domain','datatype-recursive-domain.as','axllib'),
                                             ('parameterized-extension','datatype-parameterized-extension.as','aldor')]:
            selector=work/regression; selector.mkdir()
            shutil.copyfile(fixtures/fixture,selector/'selector.as')
            rc,so,se=run(selector,'generate',[root/'bin/aldor','-Q'+str(q),calling,'-Qno-del-assert','-Wcheck','-Fao','-Ffm','-Fc','selector.as'])
            if not check('Q%d/%s/generate'%(q,regression),rc==0 and not so and not se): return finish()
            interpreted=selector/'interpreted'; interpreted.mkdir()
            native=selector/'native'; native.mkdir()
            for directory in (interpreted,native):
                shutil.copyfile(selector/'selector.as',directory/'selector.as')
            rc,so,se=run(interpreted,'interpreter',[root/'bin/aldor','-Q'+str(q),calling,'-Qno-del-assert','-Ginterp','selector.as'])
            check('Q%d/%s/interpreter'%(q,regression),rc==0 and not so and not se)
            rc,so,se=run(native,'native-build',[root/'bin/aldor','-Q'+str(q),calling,'-Qno-del-assert',
                '-Ccc='+cc_command()[0],
                '-Cargs='+shlex.join(cc_command()[1:]+['-std=c99','-pedantic-errors',box]),
                '-Fx=selector','-l'+library,'selector.as'])
            if check('Q%d/%s/native-build'%(q,regression),rc==0 and not so and not se):
                rc,so,se=run(native,'execute',[native/'selector'])
                check('Q%d/%s/native'%(q,regression),rc==0 and not so and not se)
        consumer=work/'consumer'; consumer.mkdir()
        for stem, name in [('ordinary','datatype-ordinary.as'),('provider','datatype-int128.as'),
                           ('alias-shim','datatype-alias-shim.as'),('client','datatype-client.as')]:
            directory=consumer if stem=='client' else work
            (directory/(stem+'.as')).write_bytes((fixtures/name).read_bytes())
            rc, so, se=run(directory,stem+'-generate',[root/'bin/aldor','-Q'+str(q),calling,'-Qno-inline','-Wcheck','-Fao','-Ffm','-Fc',stem+'.as'])
            if not check('Q%d/%s/generate'%(q,stem),rc==0 and not so and not se): return finish()
            if stem=='ordinary':
                shutil.copyfile(work/'ordinary.ao',consumer/'ordinary.ao')
                check('Q%d/ordinary-AO29.0'%q,int.from_bytes((work/'ordinary.ao').read_bytes()[12:14],'little')==0)
            if stem=='provider':
                # The client receives only the interface object, in another
                # compiler process with no provider source/C/FOAM available.
                shutil.copyfile(work/'provider.ao',consumer/'provider.ao')
                before={ext:(work/('provider.'+ext)).read_bytes() for ext in ('ao','fm','c')}
                rc,so,se=run(work,'provider-repeat',[root/'bin/aldor','-Q'+str(q),calling,'-Qno-inline','-Wcheck','-Fao','-Ffm','-Fc','provider.as'])
                check('Q%d/deterministic'%q,rc==0 and not so and not se and all((work/('provider.'+ext)).read_bytes()==data for ext,data in before.items()))
                check('Q%d/AO29.1'%q,int.from_bytes(before['ao'][12:14],'little')==1)
            if stem=='alias-shim':
                shutil.copyfile(work/'alias-shim.ao',consumer/'alias-shim.ao')
        code=(consumer/'client.c').read_text()
        shutil.copyfile(consumer/'client.c',work/'client.c')
        for name,source in DEPENDENT.items():
            supported=consumer/name;supported.mkdir()
            shutil.copyfile(work/'provider.ao',supported/'provider.ao')
            (supported/'supported.as').write_text('#include "axllib"\n#library Provider "provider.ao"\nimport from Provider;\n'+source+'\n')
            rc,so,se=run(supported,'generate',[root/'bin/aldor','-Q'+str(q),calling,'-Qno-inline','-Wcheck','-Fao','-Fc','supported.as'])
            check('Q%d/compile/%s'%(q,name),rc==0 and not so and not se and (name=='box-Rep' or 'fiDataBufferCapture' in (supported/'supported.c').read_text()))
        for name,(source,diagnostic) in NEGATIVE.items():
            rejected=consumer/name;rejected.mkdir()
            shutil.copyfile(work/'provider.ao',rejected/'provider.ao')
            (rejected/'negative.as').write_text('#include "axllib"\n#library Provider "provider.ao"\nimport from Provider;\n'+source+'\n')
            rc,so,se=run(rejected,'generate',[root/'bin/aldor','-Q'+str(q),'-Fao','-Fc','negative.as'])
            check('Q%d/reject/%s'%(q,name),rc>0 and rc<124 and diagnostic in so+se and 'Program fault' not in so+se)
        data=(work/'provider.ao').read_bytes()
        rc,so,se=run(work,'full-read',[reader,'provider.ao'])
        match=re.fullmatch(r'types=(\d+) carriers=(\d+)\n',so)
        check('Q%d/AO/full-read'%q,rc==0 and match is not None and int(match[1])>0 and int(match[2])>=2 and not se)
        sections=ao_sections(data)
        symec=int.from_bytes(sections[5][:2],'little') # LIB_Name
        types=sections[9] # LIB_Type: type stream, then one UShort per syme
        bad_carrier=types[:-2]+b'\xff\xff'
        minor_zero=bytearray(data);minor_zero[12:14]=b'\0\0'
        # This negative control must remain newer than the current reader,
        # rather than treating an accepted capability extension as corruption.
        maximum_minor=int(re.search(r'maximumMinor\s*=\s*(\d+)',
            (distro/'aldor/src/aoformat.h').read_text())[1])
        minor_future=bytearray(data);minor_future[12:14]=(maximum_minor+1).to_bytes(2,'little')
        for name,broken in [('missing-carriers',replace_ao_section(data,9,types[:-2*symec])),
                            ('invalid-carrier',replace_ao_section(data,9,bad_carrier)),
                            ('forged-minor-zero',minor_zero),('unsupported-minor',minor_future)]:
            rejected=consumer/name;rejected.mkdir()
            (rejected/'provider.ao').write_bytes(broken)
            (rejected/'negative.as').write_text('#include "axllib"\n#library Provider "provider.ao"\nimport from Provider;\nf(x:Int128):Int128 == x;\n')
            for mode,argv in [('full',[reader,'provider.ao']),('lazy',[root/'bin/aldor','-Fao','negative.as'])]:
                rc,so,se=run(rejected,mode,argv)
                check('Q%d/AO/reject/%s/%s'%(q,name,mode),rc==1 and 'Fatal Error' in so+se and 'Program fault' not in so+se)
        # Minor 2 retains the minor-1 carrier trailer. Lazy clients must still
        # retrieve it even when the provider also contains newer FOAM features.
        newer=consumer/'minor-two';newer.mkdir()
        minor_two=bytearray(data);minor_two[12:14]=b'\2\0'
        (newer/'provider.ao').write_bytes(minor_two)
        (newer/'client.as').write_text('#include "axllib"\n#library Provider "provider.ao"\nimport from Provider;\nidentity(x:Int128):Int128 == x;\n')
        rc,so,se=run(newer,'full',[reader,'provider.ao'])
        check('Q%d/AO/minor-two/full'%q,rc==0 and re.fullmatch(r'types=\d+ carriers=\d+\n',so) is not None and not se)
        rc,so,se=run(newer,'lazy',[root/'bin/aldor','-Q'+str(q),calling,'-Fao','-Fc','client.as'])
        if check('Q%d/AO/minor-two/lazy'%q,rc==0 and not so and not se):
            check('Q%d/AO/minor-two/carrier'%q,bool(re.search(r'static FiBits128 CF\d+_identity\(FiEnv \w+, FiBits128 \w+\);',(newer/'client.c').read_text())))
        shutil.copyfile(fixtures/'datatype-execution.as',consumer/'execution.as')
        rc,so,se=run(consumer,'interpreter',[root/'bin/aldor','-Q'+str(q),'-Ginterp','execution.as'])
        check('Q%d/interpreter'%q,rc==0 and so=='DATATYPE-CONTROL PASS\n' and not se)
        check('Q%d/typed-direct'%q, bool(re.search(r'static FiBits128 CF\d+_add128\(FiEnv \w+, FiBits128 \w+, FiBits128 \w+\);',code)))
        check('Q%d/typed-indirect'%q, bool(re.search(r'static FiBits128 CF\d+_apply128\(FiEnv \w+, FiClos \w+, FiBits128 \w+\);',code)))
        check('Q%d/mixed-components'%q, bool(re.search(r'static FiBits128 CF\d+_mixed128\(FiEnv \w+, FiBits128 \w+, FiWord \w+, FiWord \w+\);',code)))
        try:
            (work/'driver.c').write_text(driver(code,(work/'provider.c').read_text()))
        except ValueError as error:
            (work/'driver-generation.err').write_text(str(error)+'\n')
            check('Q%d/driver-generation'%q,False)
            return finish()
        for stem in ('ordinary','provider','alias-shim','client','driver'):
            rc, so, se=run(work,stem+'-compile',cc_command()+['-std=c99','-pedantic-errors','-O'+str(0 if q==0 else 2),box,'-I'+str(root/'include'),'-c',stem+'.c','-o',stem+'.o'])
            if not check('Q%d/%s/C99'%(q,stem),rc==0 and not so and not se): return finish()
        rc, so, se=run(work,'link',cxx_command()+['ordinary.o','provider.o','alias-shim.o','client.o','driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','program'])
        if not check('Q%d/link'%q,rc==0 and not so and not se): return finish()
        rc, so, se=run(work,'execute',[work/'program'])
        summary=re.fullmatch(r'checks=(\d+) module=(\d+) first=(\d+) capture=(\d+) steady=0\n',so)
        if not check('Q%d/execution'%q,rc==0 and bool(summary) and not se): return finish()
        check('Q%d/runtime-assertions'%q,True,int(summary[1]))
    return finish()


if __name__ == '__main__':
    sys.exit(main())
