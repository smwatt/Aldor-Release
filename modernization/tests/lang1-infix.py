#!/usr/bin/env python3
# lang1-infix.py: N-ary-first infix resolution, contextual binary fallback
# and syntax boundaries.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""N-ary-first infix resolution, contextual binary fallback and syntax boundaries."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import sys
from string import Template

from native_test_toolchain import cc_command, cxx_command
from hosted_runtime_inputs import source_linker, verify as verify_hosted_runtime
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from process_runner import run_bounded

HEADER = '#include "axllib"\nimport from SingleInteger;\n#include "lang1-verify.as"\n'
CASES = {
    'fixed-and-boundaries': None,
    'verification-fails': HEADER + 'lang1Verify(false);\n',
    'typeof': None,
    'typed-pairs': None,
    'libraries': None,
    'macros': None,
    'category-defaults': None,
    'costs': None,
    'typeof-macro': None,
    'whole-chain-fallback': HEADER + '''
+(a: SingleInteger, b: SingleInteger, c: SingleInteger): SingleInteger == 999;
lang1Verify(1 + 2 + 3 + 4 = 10);
''',
    'contextual-fallback': HEADER + '''
+(a: SingleInteger, b: SingleInteger, c: SingleInteger): String == "nary";
x: SingleInteger := 1 + 2 + 3;
y: String := 1 + 2 + 3;
lang1Verify(x = 6); import from String; lang1Verify(y = "nary");
''',
    'typeof-nary': HEADER + '''
+(a: SingleInteger, b: SingleInteger, c: SingleInteger): String == "nary";
T == TypeOf(1 + 2 + 3);
x: T := "nary";
import from String;
lang1Verify(x = "nary");
''',
    'math-operators': HEADER + r'''
a: SingleInteger == 2;
b: SingleInteger == 3;
c: SingleInteger == 4;
(x: SingleInteger) ⊕ (y: SingleInteger): SingleInteger == x + y;
(x: SingleInteger) ⊖ (y: SingleInteger): SingleInteger == x - y;
(x: SingleInteger) ⊗ (y: SingleInteger): SingleInteger == x * y;
(x: SingleInteger) ⊘ (y: SingleInteger): SingleInteger == x + 3*y;
(x: SingleInteger) ⊙ (y: SingleInteger): SingleInteger == 10*x + y;
(x: SingleInteger) \\ (y: SingleInteger): SingleInteger == 100 + 10*x + y;
(x: SingleInteger) \ (y: SingleInteger): SingleInteger == 200 + 10*x + y;
_∖(x: SingleInteger, y: SingleInteger): SingleInteger == 300 + 10*x + y;
(p: Boolean) ⊢ (q: Boolean): Boolean == p and q;
(x: SingleInteger) ⊣ (y: SingleInteger): SingleInteger == x + 10*y;
(x: SingleInteger) ⊨ (y: SingleInteger): SingleInteger == x + 20*y;
(x: SingleInteger) ⫤ (y: SingleInteger): SingleInteger == x + 30*y;
(x: SingleInteger) ⟚ (y: SingleInteger): SingleInteger == x + 40*y;
(x: SingleInteger) ⟛ (y: SingleInteger): SingleInteger == x + 50*y;

lang1Verify(a⊕b⊗c = 14);
lang1Verify(a⊖b⊙c = -32);
lang1Verify(a⊘b = 11);
lang1Verify(a\\b = 123);
lang1Verify(a\b = 223);
lang1Verify(_∖(a,b) = 323);
lang1Verify(a ⊕ b \\ c = 136);
lang1Verify((\\)(a,b) = 123);
lang1Verify((_⊗)(b,c) = 12);
lang1Verify(a = 2 ⊢ b ⊗ c = 12);
lang1Verify((a⊣b) = 32);
lang1Verify((a⊨b) = 62);
lang1Verify((a⫤b) = 92);
lang1Verify((a⟚b) = 122);
lang1Verify((a⟛b) = 152);
''',
    'mismatched-matchfix': HEADER + 'x == ⌈1⌋;\n',
    'missing-typed-item': HEADER + 'x == (:1,:);\n',
    'splice': HEADER + '''
I ==> SingleInteger;
events: I := 0;
mark(x: I): I == { free events; events := 10*events + x; x; }
two(x: I): (I,I) == { mark(x); (x,x+1); }
empty(): () == { mark(9); () }
three(x: I,y: I,z: I): I == 100*x+10*y+z;
three(xs: Tuple I): I == 999;
four(a: I,b: I,c: I,d: I): I == 1000*a + three(b,c,d);
both(a: I,b: I): I == 10*a+b;
group(a: I,p: Cross(I,I)): I == { (b:I,c:I) := p; three(a,b,c); }
more(a: I): (I,I,I) == (a,&two(a+1));
⟦_⟧(a: I,b: I,c: I): I == three(a,b,c);

lang1Verify(four(mark(1),&two(2),mark(4)) = 1234);
lang1Verify(events = 124);
events := 0;
lang1Verify(four(&two(1),&two(3)) = 1234);
lang1Verify(events = 13);
events := 0;
lang1Verify(three(1,&empty(),2,3) = 123);
lang1Verify(events = 9);
lang1Verify(both(two(1)) = 12);
lang1Verify(three(1,&two(2)) = 123);
lang1Verify(three(1,(&two(2))) = 123);
lang1Verify(three(&two(1),3) = 123);
lang1Verify(three(1,&(2,3)) = 123);
lang1Verify(group(1,two(2)) = 123);
lang1Verify(⟦1,&two(2)⟧ = 123);
lang1Verify(three(1,&: :,2,3) = 123);
lang1Verify(three(more(1)) = 123);
v == (1,&two(2),4);
(p1:I,p2:I,p3:I,p4:I) := v;
lang1Verify(four(p1,p2,p3,p4) = 1234);
''',
    'splice-overloads': HEADER + '''
I ==> SingleInteger;
make(x:I): (I,I) == (x,x+1);
make(x:I): (Boolean,I) == (false,x);
make(x:I): (I,I,I) == (x,x+1,x+2);
f(x:I,y:I,z:I): I == 100*x+10*y+z;
n(xs: Tuple I): I == { import from Tuple I; length xs; }
take(x:I): (I,I) == (x,x+1);
lang1Verify(f(1,&make(2)) = 123);
lang1Verify(n(1,&take(2),4) = 4);
''',
    'splice-typed': HEADER + '''
I ==> SingleInteger;
import from String;
P ==> Cross(Type,I);
events: I := 0;
next(): I == { free events; events := events + 1; events; }
read(p: P): I == { (t:Type,n:I) := p; n; }
g(x:I, p:P, q:Cross(Type,String), r:P, y:I): Boolean == {
    (t:Type,s:String) := q;
    x=3 and read(p)=1 and s="abc" and read(r)=2 and y=7;
}
group(x:I, pq:Cross(P,P), y:I): I == {
    (p:P,q:P) := pq;
    1000*x+100*read(p)+10*read(q)+y;
}
one(x:I,p:P,y:I): I == 100*x+10*read(p)+y;
lang1Verify(g(3,&:next(),"abc"@String,next():,7));
lang1Verify(events=2);
lang1Verify(group(1,:2@I,3@I:,4)=1234);
lang1Verify(one(1,&:2@I:,3)=123);
(a:I,b:I,c:P,d:Cross(Type,String)) := (7,8,&:3@I,"abc"@String:);
(e:P,ft:Cross(Type,String),j:I,k:I) := (&:2@I,"def"@String:,1,4);
(l:Type,sl:String) := d;
(m:Type,sr:String) := ft;
lang1Verify(a=7 and b=8 and read(c)=3 and sl="abc");
lang1Verify(read(e)=2 and sr="def" and j=1 and k=4);
v == :42@I:;
(T:Type,u:I) := v;
lang1Verify(u=42);
''',
    'typed-dependent': HEADER + '''
import from String;
P == Cross(T:BasicType,T);
import from Tuple P;
eq(T:BasicType, value:T):Boolean == (value=value)$T;
unpack(p:P):(T:BasicType,T) == p;
check(p:P):Boolean == eq(unpack(p));
allThree(xs:Tuple P):Boolean ==
    length xs=3 and check(element(xs,1)) and check(element(xs,2)) and check(element(xs,3));
lang1Verify(allThree(:1@SingleInteger,"abc"@String,2@SingleInteger:));
''',
    'typed-product': HEADER + '''
I ==> SingleInteger;
-- A matching stored product needs no call to a user operation.
pair(T:Type,value:T): I == error "unexpected pair call";
calls:I := 0;
both():(I,I) == { free calls; calls := calls+1; (12,34); }
p:Cross(Type,Cross(I,I)) := :both():;
(t:Type,q:Cross(I,I)) := p;
(a:I,b:I) := q;
lang1Verify(a=12 and b=34);
lang1Verify(calls=1);
''',
    'missing-splice': HEADER + '''
I ==> SingleInteger;
two(x:I):(I,I) == (x,x+1);
h(a:I,b:I,c:I):I == a+b+c;
x:I := h(1,two(2));
''',
    'extra-splice': HEADER + '''
I ==> SingleInteger;
two(x:I):(I,I) == (x,x+1);
h(a:I,b:I,c:I):I == a+b+c;
x:I := h(1,&two(2),4);
''',
    'splice-correlation': HEADER + '''
I ==> SingleInteger;
f(x:I):(I,Boolean) == (x,true);
f(x:I):(Boolean,I) == (true,x);
h(a:I,b:I,c:I):I == a+b+c;
x:I := h(1,&f(2));
''',
    'splice-ambiguity': HEADER + '''
I ==> SingleInteger;
f(x:I):(I,I) == (x,x);
f(x:I):I == x;
h(a:I,b:I,c:I):I == a+b+c;
x:I := h(&f(1),&f(2));
''',
    'misplaced-splice': HEADER + 'x := &42;\n',
    'bad-typed-product': HEADER + 'x: Cross(Type,String) := :37@SingleInteger:;\n',
    'typed-matchfix': HEADER + '''
-- A successful conversion must evaluate the argument and invoke the hook once.
calls: SingleInteger := 0;
seen: SingleInteger := 0;
pair(T: Type, t: T): SingleInteger == { free calls; calls := calls + 1; 77; }
next(): SingleInteger == { free seen; seen := seen + 1; seen; }
a: SingleInteger == 1;
b: SingleInteger == 2;
c: SingleInteger == 3;
d: SingleInteger == 4;
e: SingleInteger == 5;
four(w: SingleInteger, x: SingleInteger, y: SingleInteger, z: SingleInteger): SingleInteger ==
        ((w*100 + x)*100 + y)*100 + z;
(l1: SingleInteger, l2: SingleInteger, l3: SingleInteger, l4: SingleInteger) := (a, b, &:c, d:);
(r1: SingleInteger, r2: SingleInteger, r3: SingleInteger, r4: SingleInteger) := (&:a,b:,d,e);
lang1Verify(four(l1,l2,l3,l4) = 1027777);
lang1Verify(four(r1,r2,r3,r4) = 77770405);
lang1Verify(four(a, &:b, c:, d) = 1777704);
lang1Verify(four(&:a,b:,d,e) = 77770405);
lang1Verify(four(a,b,&:c,d:) = 1027777);
lang1Verify(calls = 10);
bare: SingleInteger := : next() :;
lang1Verify(bare = 77);
lang1Verify(seen = 1);

[_](x: SingleInteger, y: SingleInteger): SingleInteger == x*100+y;
⦇_⦈(x: SingleInteger): SingleInteger == x + 10;
[|_|](x: SingleInteger): SingleInteger == x + 20;
⦃_⦄(x: SingleInteger): SingleInteger == x + 30;
ceil(x: SingleInteger): SingleInteger == x + 40;
⌊_⌋(x: SingleInteger): SingleInteger == x + 50;

lang1Verify([a,b] = 102);
lang1Verify(bracket(a,b) = [_](a,b));
lang1Verify(⦇a⦈ = 11);
lang1Verify((|a|) = (|_|)(a));
lang1Verify(⟦b⟧ = 22);
lang1Verify([|b|] = ⟦_⟧(b));
lang1Verify(⦃c⦄ = 33);
lang1Verify({|c|} = {|_|}(c));
lang1Verify(⌈d⌉ = 44);
lang1Verify(ceil(d) = ⌈_⌉(d));
lang1Verify(⌊e⌋ = 55);
lang1Verify(floor(e) = ⌊_⌋(e));
lang1Verify(⦇⟦⦃⌈⌊a⌋⌉⦄⟧⦈ = 151);
lang1Verify([: next(), four(a,b,c,d) :] = 7777);
lang1Verify(seen = 2);
lang1Verify(calls = 13);

(b1: SingleInteger, b2: SingleInteger) := : next(), four(a,b,c,d) :;
lang1Verify(b1 = 77 and b2 = 77);
lang1Verify(seen = 3 and calls = 15);
lang1Verify(four(:a:, b, :c:, d) = 77027704);
lang1Verify(⌈: next() :⌉ = 117);
lang1Verify(calls = 18 and seen = 4);
''',
    'typed-pair-nary': HEADER + '''
counter: SingleInteger := 0;
+(a: SingleInteger, b: SingleInteger, c: SingleInteger): String == {
    free counter; counter := counter + 1; "nary";
}
pair(T: Type, x: T): Boolean == true;
lang1Verify((: 1 + 2 + 3 :));
lang1Verify(counter = 1);
''',
    'unknown-contexts': HEADER + '''
+(a: SingleInteger, b: SingleInteger, c: SingleInteger): String == "nary";
pair(T: Type, value: T): T == value;
v == (1 + 2 + 3);
w == (: 1 + 2 + 3 :);
u := (: 1 + 2 + 3 :);
T == TypeOf((: 1 + 2 + 3 :));
x: T := "nary";
import from String;
lang1Verify(v = "nary"); lang1Verify(w = "nary"); lang1Verify(u = "nary"); lang1Verify(x = "nary");
''',
    'product-typeof': HEADER + '''
+(a: SingleInteger, b: SingleInteger, c: SingleInteger): String == "nary";
pair(T: Type, value: T): T == value;
P == TypeOf((1 + 2 + 3, 1 + 2 + 3));
p: P := ("nary", "nary");
q: P := (: (1 + 2 + 3, 1 + 2 + 3) :);
R == TypeOf((: 1 + 2 + 3, 1 + 2 + 3 :));
r: R := ("nary", "nary");
import from String;
(a: String, b: String) := q;
lang1Verify(a = "nary"); lang1Verify(b = "nary");
''',
    'tuple': HEADER + '''
+(a: SingleInteger, b: SingleInteger, c: SingleInteger): SingleInteger == c;
+(args: Tuple SingleInteger): SingleInteger == {
    import from Tuple SingleInteger;
    result: SingleInteger := 1000;
    for i in 1..length args repeat result := result + element(args,i);
    result;
}
(*)(a: SingleInteger, b: SingleInteger, c: SingleInteger, d: SingleInteger): SingleInteger == b;
(*)(args: Tuple SingleInteger): SingleInteger == 99;
lang1Verify(1 + 2 + 3 = 3);
lang1Verify(1 + 2 + 3 + 4 = 1010);
lang1Verify((1 + 2) + 3 = 6);
lang1Verify(1 * 2 * 3 * 4 = 2);
lang1Verify(1 * 2 * 3 = 99);
''',
    'right-fallback': HEADER + '''
lang1Verify(2 ^ 3 ^ 2 = 512);
''',
    'right-nary': HEADER + '''
(^)(a: SingleInteger, b: SingleInteger, c: SingleInteger): SingleInteger ==
    ((100*a) + (10*b)) + c;
lang1Verify(2 ^ 3 ^ 2 = 232);
lang1Verify((2 ^ 3) ^ 2 = 64);
lang1Verify(2 ^ (3 ^ 2) = 512);
lang1Verify(2 ^ 3 ^ 2 ^ 1 = 512);
''',
    'fixed-prefix': HEADER + '''
f(a: SingleInteger, b: SingleInteger): SingleInteger == 42;
f(xs: Tuple SingleInteger): SingleInteger == 99;
lang1Verify(f(1,2) = 42);
lang1Verify(f(1,2,3) = 99);
''',
    'fixed-type-query': HEADER + '''
counter: SingleInteger := 0;
f(a: SingleInteger, b: SingleInteger): SingleInteger == {
    free counter; counter := counter + 1; 42;
}
f(xs: Tuple SingleInteger): String == {
    free counter; counter := counter + 100; "tuple";
}
T == TypeOf(f(1,2));
x: T := 42;
lang1Verify(x = 42);
lang1Verify(counter = 0);
pair(U: Type, value: U): Boolean == true;
lang1Verify((: f(1,2) :));
lang1Verify(counter = 1);
''',
    'nondependent-pair': HEADER + '''
counter: SingleInteger := 0;
+(a: SingleInteger, b: SingleInteger, c: SingleInteger): String == {
    free counter; counter := counter + 100; "nary";
}
pair(T: Type, x: SingleInteger): Boolean == {
    import from String;
    if T has IntegerNumberSystem then x = 6 else false;
}
lang1Verify((: 1 + 2 + 3 :));
lang1Verify(counter = 0);
''',
    'fixed-result-conflict': HEADER + '''
f(a: SingleInteger, b: SingleInteger): SingleInteger == 42;
f(xs: Tuple SingleInteger): String == "tuple";
x: String := f(1,2);
''',
    'short-circuit': HEADER + '''
counter: SingleInteger := 0;
tick(): Boolean == { free counter; counter := counter + 1; true; }
lang1Verify(not (false and tick() and tick()));
lang1Verify(true or tick() or tick());
lang1Verify(counter = 0);
''',
    'missing-pair': HEADER + '''
x: SingleInteger := (: 1@SingleInteger :);
''',
    'ambiguous-pair': HEADER + '''
pair(T: with { 0: % }, value: T): SingleInteger == 1;
pair(T: with { 1: % }, value: T): SingleInteger == 2;
x: SingleInteger := (: 42@SingleInteger :);
''',
    'ambiguous-typeof': HEADER + '''
import from Integer;
T == TypeOf(1);
''',
    'once-and-order': HEADER + '''
counter: SingleInteger := 0;
next(): SingleInteger == { free counter; counter := counter + 1; counter; }
+(a: SingleInteger, b: SingleInteger, c: SingleInteger): SingleInteger ==
    ((100*a) + (10*b)) + c;
lang1Verify(next() + next() + next() = 123);
lang1Verify(counter = 3);
''',
    'ambiguous-nary': HEADER + '''
import from Integer;
+(a: SingleInteger, b: SingleInteger, c: SingleInteger): SingleInteger == 123;
+(a: Integer, b: Integer, c: Integer): SingleInteger == 456;
x: SingleInteger := 1 + 2 + 3;
''',
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    ap.add_argument('--case', choices=CASES)
    ap.add_argument('--legacy-compiler', type=Path,
                    help='Optional immutable pre-LANG1 compiler for fail-closed AO checks')
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    (root/'testout').mkdir(exist_ok=True)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='lang1-infix-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='', AXIOMXLARGS='',
               ALDOR_EXTRA_ALDOR_ARGS='', LIBPATH=str(root/'lib'),
               INCPATH=str(root/'include'), ALGEBRAROOT=str(root),
               ALGEBRA=str(root/'lib/libalgebra.al'),
               PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    records, commands = {}, []
    observations=[]
    library_archives = {}
    inputs=[*sorted((src/'modernization/tests').glob('lang1-*'))]
    inputs=[p for p in inputs if p.is_file()]
    input_hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    shutil.copyfile(src/'modernization/tests/lang1-verify.as',out/'lang1-verify.as')
    compiler_hash = hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest()

    def run(label, argv, work, timeout=60):
        argv = list(map(str, argv))
        try:
            p = run_bounded(argv, cwd=work, env=env, text=True, timeout=timeout)
        except subprocess.TimeoutExpired as e:
            p = subprocess.CompletedProcess(argv, 124, e.stdout or '', e.stderr or '')
        for name, text in [('out', p.stdout), ('err', p.stderr)]:
            (work/(label+'.'+name)).write_text(text)
        commands.append(dict(label=label, argv=argv, cwd=str(work), exit=p.returncode))
        return p

    def clean(p):
        return p.returncode == 0 and not any(x in p.stdout+p.stderr for x in
            ['(Error)', '(Fatal Error)', 'Program fault', 'Unhandled Exception', 'Assert failed'])

    def check(label, ok):
        records[label] = dict(passed=int(ok), failed=int(not ok), skipped=0, incomplete=0)

    if not a.case:
        p = run('syntax-build', [*cxx_command(), '-std=c++20',
            '-I'+str(src/'aldor/src'), '-I'+str(root/'include'),
            src/'modernization/tests/lang1-syntax.cpp', root/'lib/libascomp.a',
            '-lm', '-lz', '-o', out/'syntax'], out)
        check('syntax/build', clean(p))
        if clean(p):
            p = run('syntax-execute', [out/'syntax'], out)
            match = re.search(r'LANG1 SYNTAX PASS=(\d+) FAIL=0 SKIP=0', p.stdout)
            check('syntax/execute', clean(p) and bool(match))
            if match:
                records['syntax/execute']['passed'] = int(match[1])
                for q in (0, 3):
                    p = run('pretty-roundtrip-Q'+str(q), [root/'bin/aldor',
                        '-Q'+str(q), '-Wcheck', '-Ginterp', 'pretty-roundtrip.as'], out)
                    check('syntax/pretty-roundtrip-Q'+str(q), clean(p) and not p.stderr and p.stdout=='LANG1 VALUES PASS=5 FAIL=0 SKIP=0\n')

    for case, source in CASES.items():
        if a.case and a.case != case:
            continue
        if source is None:
            fixture = {'fixed-and-boundaries': 'infix'}.get(case, case)
            if case in ('macros', 'typeof-macro'): fixture = 'macro-client' if case == 'macros' else 'typeof-macro-client'
            source = (src/('modernization/tests/lang1-'+fixture+'.as')).read_text()
        report=re.search(r'lang1Report\(\s*(\d+)\s*\)',source)
        expected_values=int(report[1]) if report else len(re.findall(r'\blang1Verify\s*\(',source))
        if not report:source+='\nlang1Report('+str(expected_values)+');\n'
        base_root = root
        if case == 'libraries':
            control = out/'library-closure-controls'
            p = run('library-closure-controls', [sys.executable,
                src/'modernization/tests/lang1-library-closure.py', src,
                '--output', control], out)
            if p.returncode:
                check('libraries/closure-controls', False)
                continue
            closure = json.loads((control/'results.json').read_text())
            records['libraries/closure-controls'] = dict(passed=closure['passed'],
                failed=closure['failed'], skipped=closure['skipped'], incomplete=0)
            if closure['failed'] or closure['skipped']:
                continue
            # Existing build helpers operate on archive copies, never on the
            # selected compiler's installed libraries or another agent's tree.
            root = out/'library-overlay'
            root.mkdir(); (root/'lib').mkdir()
            shutil.copytree(base_root/'include', root/'include')
            shutil.copyfile(base_root/'.aldor-build-profile', root/'.aldor-build-profile')
            for name in ('bin', 'toolbin', 'share'):
                (root/name).symlink_to(base_root/name, target_is_directory=True)
            owned = ('libaldorstd.al', 'libaldorstd.a', 'libaxllib.al', 'libaxllib.a')
            watched = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in (base_root/'lib').iterdir()
                       if p.is_file() and p.suffix in ('.a', '.al')}
            for p in (base_root/'lib').iterdir():
                q = root/'lib'/p.name
                if p.name in owned:
                    shutil.copyfile(p, q)
                else:
                    q.symlink_to(p, target_is_directory=p.is_dir())
            profile = dict(line.split('=', 1) for line in
                (root/'.aldor-build-profile').read_text().splitlines() if '=' in line)
            saved_env = env
            env = dict(env, ALDORROOT=str(root), LIBPATH=str(root/'lib'),
                INCPATH=str(root/'include'), ALGEBRAROOT=str(root),
                ALGEBRA=str(root/'lib/libalgebra.al'),
                ALDORARGS='', AXIOMXLARGS='', ALDOR_EXTRA_ALDOR_ARGS='',
                PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+env['PATH'],
                ALDOR_TOOLCHAIN='clang' if 'clang' in profile['cc'] else 'gcc',
                ALDOR_CC=profile['cc'], ALDOR_CXX=profile['cxx'],
                ALDOR_CALLING_CONVENTION=profile['calling'],
                ALDOR_BOX_REP='NanBox' if profile['boxing'] == '2' else 'LoBox')
            p = run('affected-providers', ['bash', src/'modernization/tests/lang1-libraries.sh', src], root, timeout=300)
            check('libraries/affected-providers', p.returncode == 0)
            after = {name: hashlib.sha256((base_root/'lib'/name).read_bytes()).hexdigest()
                     if (base_root/'lib'/name).is_file() else None
                     for name in watched}
            library_archives = dict(before=watched, after=after,
                overlay=str(root), input_root=str(base_root),
                environment={name: env[name] for name in
                    ('ALDORROOT', 'LIBPATH', 'INCPATH', 'ALGEBRAROOT',
                     'ALGEBRA', 'ALDORARGS', 'AXIOMXLARGS',
                     'ALDOR_EXTRA_ALDOR_ARGS')})
            check('libraries/input-archives-unchanged', watched == after)
            if p.returncode:
                env = saved_env; root = base_root
                continue
        for q in (0, 3):
            work = out/(case+'-Q'+str(q))
            work.mkdir()
            shutil.copyfile(src/'modernization/tests/lang1-verify.as',work/'lang1-verify.as')
            (work/'probe.as').write_text(source)
            def values_ok(p,mode):
                prefix=''
                if mode=='AP' and case=='libraries':prefix='Internal Warning: abDefineeId comma bug\n'*4
                if mode=='AP' and case=='costs':prefix="\n#1 (Warning) Suspicious `:'.  Do you mean `local' or `default'?\n\n"
                if case=='verification-fails':
                    expected='LANG1 value verification failed\nUnhandled Exception: RuntimeError(??)\n(Aldor error) Halt\n'
                    return p.returncode==0 and not p.stderr and p.stdout==prefix+expected
                okay=clean(p) and not p.stderr and p.stdout==prefix+f'LANG1 VALUES PASS={expected_values} FAIL=0 SKIP=0\n'
                if okay:observations.append(dict(case=case,q=q,mode=mode,values=expected_values))
                return okay
            key = work.name
            extra_objects = []
            if case in ('macros', 'typeof-macro'):
                macro_fixture = 'lang1-macros.as' if case == 'macros' else 'lang1-typeof-macro.as'
                shutil.copyfile(src/'modernization/tests'/macro_fixture, work/'macros.as')
                p = run('macro-producer', [root/'bin/aldor', '-Q'+str(q),
                    '-Wcheck', '-Fao', '-Fc', 'macros.as'], work)
                check(key+'/macro-producer', clean(p))
                if not clean(p): continue
                check(key+'/macro-reader-floor',
                      int.from_bytes((work/'macros.ao').read_bytes()[12:14], 'little') == 6)
                if a.legacy_compiler:
                    p = run('legacy-reader', [a.legacy_compiler.resolve(),
                        '-Ffm=legacy.fm', 'macros.ao'], work)
                    check(key+'/legacy-reader-rejects', p.returncode != 0 and
                          'version' in (p.stdout+p.stderr).lower() and
                          'Program fault' not in p.stdout+p.stderr)
                p = run('macro-native', [*cc_command(), '-std=c99', '-O2',
                    '-I'+str(root/'include'), '-c', 'macros.c', '-o', 'macros.o'], work)
                check(key+'/macro-native', clean(p))
                if not clean(p): continue
                extra_objects.append('macros.o')
            p = run('source', [root/'bin/aldor', '-Q'+str(q), '-Qno-musttail',
                              '-Wcheck', '-Fap=syntax.ap', '-Fao', '-Ffm', '-Fc', 'probe.as'], work)
            if case in ('ambiguous-nary', 'missing-pair', 'ambiguous-pair', 'ambiguous-typeof',
                        'fixed-result-conflict', 'mismatched-matchfix', 'missing-typed-item',
                        'missing-splice', 'extra-splice', 'splice-correlation',
                        'splice-ambiguity', 'misplaced-splice', 'bad-typed-product'):
                diagnostic = p.stdout+p.stderr
                # Aldor returns its diagnostic count; this unresolved type
                # alias has two ordinary inference errors, the other probes one.
                expected_exit = 2 if case == 'ambiguous-typeof' else 1
                check(key+'/reject-invalid', p.returncode == expected_exit and '(Error)' in diagnostic
                      and (case != 'misplaced-splice' or 'A splice requires' in diagnostic)
                      and (case != 'mismatched-matchfix' or 'mismatched matchfix delimiters' in diagnostic)
                      and not any(marker in diagnostic for marker in
                        ('Fatal Error', 'Program fault', 'Internal Warning',
                         'Unhandled Exception', 'Assert failed', 'Assertion failed')))
                continue
            check(key+'/source', clean(p))
            if not clean(p):
                continue
            # The interpreter compiles its source privately under the same
            # basename and may remove probe.ao on exit. Retain the already
            # checked artifact for hosted lowering and identity inspection.
            shutil.copyfile(work/'probe.ao', work/'qualified.ao')
            p = run('AO-roundtrip', [root/'bin/aldor', '-Wcheck', '-Ffm=roundtrip.fm', 'probe.ao'], work)
            check(key+'/AO-roundtrip', clean(p))
            # #library is preprocessor state, not part of an executable AP
            # tree. Supply its original bindings explicitly when reading AP.
            bindings = ['-lAxlLib=axllib']
            if case == 'libraries': bindings.append('-lAldorStd=aldorstd')
            if case in ('macros', 'typeof-macro'): bindings.append('-lLang1Macros=macros.ao')
            p = run('AP-roundtrip', [root/'bin/aldor', '-Q'+str(q), *bindings, '-Wcheck',
                                     '-Ginterp', 'syntax.ap'], work)
            check(key+'/AP-roundtrip', values_ok(p,'AP'))
            code = (work/'probe.c').read_text()
            init = re.search(r'extern FiClos (G_\w+_probe);', code)
            check(key+'/initializer', bool(init))
            if init:
                (work/'driver.c').write_text('#include "probe.c"\nint main(void){fiInitialiseFpu();'
                    'INIT__0_probe();fiCall0(void,'+init[1]+');return 0;}\n')
                p = run('C99', [*cc_command(), '-std=c99', '-pedantic-errors', '-O2',
                    '-I'+str(root/'include'), '-c', 'driver.c', '-o', 'driver.o'], work)
                check(key+'/C99', clean(p))
                if clean(p):
                    libraries = [root/'lib/libaldorstd.a'] if case == 'libraries' else []
                    p = run('link', [*cxx_command(), 'driver.o', *extra_objects, *libraries, root/'lib/libaxllib.a',
                        root/'lib/libfoamlib.a', root/'lib/libfoam.a', '-lm', '-o', 'program'], work)
                    check(key+'/link', clean(p))
                    if clean(p):
                        if case=='verification-fails':
                            # RuntimeError needs the production entry wrapper's
                            # exception setup; the direct C call has none.
                            nw=work/'failure-native';nw.mkdir()
                            for filename in ('probe.as','lang1-verify.as'):shutil.copyfile(work/filename,nw/filename)
                            p=run('failure-native-wrapper',[root/'bin/aldor','-Q'+str(q),
                                '-laxllib','-Fx=checked-failure','probe.as'],nw)
                            check(key+'/failure-native-wrapper',clean(p))
                            if clean(p):check(key+'/native',values_ok(run('execute',[nw/'checked-failure'],nw),'native'))
                        else:
                            check(key+'/native', values_ok(run('execute', [work/'program'], work),'native'))
            if case == 'costs' and q == 3:
                symbols = dict(initializer=init[1])
                for name in ('binary', 'nary', 'tupleControl', 'query', 'packed'):
                    symbols[name] = re.search(r'extern FiClos (G_\w+__'+name+r'__\w+);', code)[1]
                driver = Template((src/'modernization/tests/lang1-cost-driver.c.in').read_text())
                (work/'cost-driver.c').write_text(driver.substitute(symbols))
                shutil.copyfile(src/'lib/aldorstd/test/reference/storage-count.c', work/'storage-count.c')
                with (work/'storage-count.c').open('a') as counter:
                    counter.write('\n/* Word arrays allocate inside the unchanged runtime. */\n'
                        'FiWord *storageWordArray(unsigned long n) {\n'
                        ' ++storageCounts[CENSUS_WordArray]; storageBytes += n*sizeof(FiWord);\n'
                        ' return fiArrNew_Word(n);\n}\n')
                p = run('cost-counter', [*cc_command(), '-std=c99', '-O2',
                    '-I'+str(root/'include'), '-c', 'storage-count.c', '-o', 'storage-count.o'], work)
                check(key+'/allocation-counter-build', clean(p))
                hooks = ['-Dfi0Alloc=storageAlloc', '-Dfi0RecAlloc=storageRecAlloc',
                         '-Dfi0AllocScalar=storageScalarAlloc', '-DfiClosMakeFun=storageClosMake',
                         '-DfiArrNew_Word=storageWordArray']
                for kind, flags in [('count', hooks), ('time', [])]:
                    p = run('cost-'+kind+'-compile', [*cc_command(), '-std=c99', '-O2',
                        '-D_POSIX_C_SOURCE=200809L', *flags, '-I'+str(root/'include'),
                        '-c', 'cost-driver.c', '-o', 'cost-'+kind+'.o'], work)
                    check(key+'/cost-'+kind+'-C99', clean(p))
                    if not clean(p): continue
                    p = run('cost-'+kind+'-link', [*cxx_command(), 'cost-'+kind+'.o',
                        'storage-count.o', root/'lib/libaxllib.a', root/'lib/libfoamlib.a',
                        root/'lib/libfoam.a', '-lm', '-o', 'cost-'+kind], work)
                    check(key+'/cost-'+kind+'-link', clean(p))
                    if kind == 'count' and clean(p):
                        check(key+'/allocation-boundary', clean(run('cost-allocations',
                            [work/'cost-count'], work)))
            iw=work/'isolated-interpreter';iw.mkdir()
            shutil.copyfile(work/'qualified.ao',iw/'probe.ao')
            if (work/'macros.ao').exists():shutil.copyfile(work/'macros.ao',iw/'macros.ao')
            check(key+'/interpreter', values_ok(run('interpreter', [root/'bin/aldor',
                '-Q'+str(q), *bindings, '-Wcheck', '-Ginterp', 'probe.ao'], iw),'interpreter'))
        if case == 'libraries':
            env = saved_env; root = base_root
    if not a.case:
        # Reuse the production archive linker, runtime loaders and host checks.
        # The language has already lowered to ordinary applications before AO.
        try:
            linker = source_linker(root, src, out/'hosted-cache')
            plan = linker.resolve(out/'typed-pairs-Q3/qualified.ao')
            negative = linker.resolve(out/'verification-fails-Q3/qualified.ao')
            for host, binary in [('SBCL', 'sbcl'), ('Guile', 'guile')]:
                for mode in ('source', 'compiled'):
                    name = 'hosted/'+host+'/'+mode
                    if not shutil.which(binary):
                        required = os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+
                            ('LISP' if host == 'SBCL' else 'SCHEME')) == '1'
                        records[name] = dict(passed=0, failed=int(required),
                                             skipped=int(not required), incomplete=0)
                        continue
                    verify_hosted_runtime(root,src,[host])
                    host_out=out/('hosted-'+host+'-'+mode);host_out.mkdir()
                    prepared=linker.prepare(plan,host,host_out,execution=mode)
                    driver=linker.driver(prepared,host_out,check_void=True)
                    output=linker.execute(prepared,driver)
                    okay=output==b'LANG1 VALUES PASS=13 FAIL=0 SKIP=0\nHOSTED INIT PASS\n'
                    check(name,okay)
                    if okay:observations.append(dict(case='typed-pairs',q=3,mode=host+'/'+mode,values=13))
                    neg_out=out/('hosted-fails-'+host+'-'+mode);neg_out.mkdir()
                    prepared=linker.prepare(negative,host,neg_out,execution=mode)
                    driver=linker.driver(prepared,neg_out,check_void=True)
                    failed_as_expected=False
                    try:linker.execute(prepared,driver)
                    except RuntimeError:
                        stdout=(neg_out/'execute.stdout').read_text();stderr=(neg_out/'execute.stderr').read_text()
                        halt='Unknown halt condition 0' if host=='SBCL' else 'FOAM Halt 0'
                        failed_as_expected=(linker.commands[-1]['exit']!=0 and stdout=='LANG1 value verification failed\n' and halt in stderr)
                    check(name+'/forced-failure',failed_as_expected)
            metadata = linker.interface(out/'macros-Q3/macros.ao')
            check('hosted/extended-macro-AO-interface', metadata['library']['version_minor'] == 6)
            commands.extend(linker.commands)
        except Exception as error:
            check('hosted/preparation', False)
            print('hosted/preparation: '+str(error), flush=True)
    counts = {k: sum(r[k] for r in records.values()) for k in
              ('passed', 'failed', 'skipped', 'incomplete')}
    check('compiler-identity-stable', compiler_hash ==
          hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest())
    counts = {k: sum(r[k] for r in records.values()) for k in
              ('passed', 'failed', 'skipped', 'incomplete')}
    check('fixture-inputs-stable',all(hashlib.sha256(p.read_bytes()).hexdigest()==input_hashes[str(p)] for p in inputs))
    counts = {k: sum(r[k] for r in records.values()) for k in ('passed','failed','skipped','incomplete')}
    data = dict(counts=counts, results=records, commands=commands, artifacts=str(out),observations=observations,sourceHashes=input_hashes,
                compiler_sha256=compiler_hash, library_archives=library_archives)
    (out/'results.json').write_text(json.dumps(data, indent=2)+'\n')
    destination = os.environ.get('ALDOR_LANG1_INFIX_RESULT_FILE') or os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE')
    if destination:
        Path(destination).write_text(json.dumps(data, indent=2)+'\n')
    print('LANG1 infix:', counts, '; artifacts:', out)
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__ == '__main__':
    raise SystemExit(main())
