# native_root_cases.py: Small paired native-root fixtures; expectations are
# independent of genc.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Small paired native-root fixtures; expectations are independent of genc."""
# Copyright (C) 2026 Stephen M. Watt.
# See legal/LICENSE in the Aldor distribution for licensing terms.
import re


def fixture():
    decl = lambda t, n, f=4: f'(Decl {t} "{n}" -1 {f})'
    r = '(RElt 5 (Cast Rec (Par 0)) 0)'
    a = '(AElt SInt (Par 1) (Par 0))'
    get = f'(Return (Cast Word {r}))'
    cases = []
    def add(name, params, body, local='', ret='Word', fmt=4, env=4, labels=2):
        assert all(int(level) < len(str(env).split())
                   for level in re.findall(r'\(Env (\d+)\)', body)), name
        cases.append((name, f'(Prog 0 {labels} {ret} {fmt} 0 0 0 0 '
                      f'(DDecl Params {params}) (DDecl Locals {local}) '
                      f'(DFluid) (DEnv {env}) (Seq {body}))'))
    owner = decl('Word', 'owner')
    arr = decl('Arr', 'array', 5)
    add('smoke', '', '(Return (Values))', ret='NOp', fmt=0)
    add('getRecord', owner, get)
    add('setRecord', owner+decl('SInt', 'value'),
        f'(Set {r} (Par 1)) {get}')
    add('getArray', arr+decl('SInt', 'index'), f'(Return (Cast Word {a}))')
    add('setArray', arr+decl('SInt', 'index')+decl('SInt', 'value'),
        f'(Set {a} (Par 2)) (Return (Cast Word {a}))')
    h = '(AElt SInt (SInt 0) (Cast Arr (RRElt 0 (Par 0) (Par 1))))'
    het = decl('Word', 'format')+decl('RRec', 'data')
    add('getHet', het, f'(Return (Cast Word {h}))')
    add('setHet', het+decl('SInt', 'value'), f'(Set {h} (Par 2)) (Return (Cast Word {h}))')
    add('getGar', decl('TR', 'gar', 6), '(Return (Cast Word (IRElt 6 (Par 0) 0)))')
    add('getSpan', owner, '(Return (Cast Word (AElt SInt (RElt 7 (Cast Rec (Par 0)) 1) (RElt 7 (Cast Rec (Par 0)) 0))))')
    loop = '(Set (Loc 0) (SInt 0)) (Label 0) (If (BCall SIntLE (Par 1) (Loc 0)) 1)'
    step = '(Set (Loc 0) (BCall SIntPlus (Loc 0) (SInt 1))) (Goto 0) (Label 1)'
    add('sumArray', arr+decl('SInt', 'count'),
        '(Set (Loc 1) (SInt 0)) '+loop+' (Set (Loc 1) (BCall SIntPlus (Loc 1) (AElt SInt (Loc 0) (Par 0)))) '+step+' (Return (Cast Word (Loc 1)))',
        decl('SInt', 'index')+decl('SInt', 'sum'))
    add('copyArray', arr+decl('SInt', 'count')+decl('Arr', 'target', 5),
        loop+' (Set (AElt SInt (Loc 0) (Par 2)) (AElt SInt (Loc 0) (Par 0))) '+step+' (Return (Word 0))', decl('SInt', 'index'))
    add('scalarArray', arr, '(Return (Cast Word (BCall SIntPlus (AElt SInt (SInt 0) (Par 0)) (SInt 1))))')
    add('modernScalar', arr, '(Return (Cast Word (BCall Nat64_Add (AElt Bits64 (SInt 0) (Par 0)) (Bits64 1 0 0 0 0 0 0 0))))')
    add('tupleGet', owner+arr, f'(Return (Values (Cast Word {r}) (Cast Word (AElt SInt (SInt 0) (Par 1)))))', ret='NOp', fmt=8)
    add('explicitGC', owner, '(BCall StoForceGC) '+get)
    add('allocation', owner, '(Set (Loc 0) (ANew SInt (SInt 1))) '+get, decl('Arr', 'scratch', 5))
    add('conditionalGC', owner+decl('Bool', 'collect'),
        '(If (BCall BoolNot (Par 1)) 0) (BCall StoForceGC) (Label 0) '+get)
    # Direct calls name both the current and parent environment levels.
    add('directGC', owner, '(OCall Word (Const 14) (Env 1) (Par 0)) '+get, env='4 4')
    add('indirectGC', owner+decl('Clos', 'callback'), '(CCall Word (Par 1) (Par 0)) '+get)
    add('foreignGC', owner, '(PCall C NOp (Glo 1) (Par 0)) '+get)
    add('boxing', owner, '(Set (Loc 0) (Cast Word (DFlo 1.5))) '+get, decl('Word', 'boxed'))
    add('lazy', owner+decl('Env', 'pending'), '(EEnsure (Par 1)) '+get)
    add('environmentEntry', owner, '(Set (Lex 0 0) (Word 1)) '+get, env=9)
    add('largeArgs', ''.join(decl('Word', f'p{i}') for i in range(104)), get)
    add('largeResults', owner, '(Return (Values '+' '.join(f'(Cast Word {r})' for _ in range(102))+'))', ret='NOp', fmt=10)
    add('tail', owner+decl('Clos', 'callback'), f'(Set (Loc 0) {r}) (Return (CCall Word (Par 1) (Par 0)))', decl('SInt', 'probe'))
    add('tupleBox', owner, '(Return (Values (Par 0) (Cast Word (DFlo 1.5))))', ret='NOp', fmt=8)
    add('tuplePure', owner, '(Return (Values (Par 0) (Word 0)))', ret='NOp', fmt=8)
    add('lazyInit', '', '(PCall C NOp (Glo 1) (Word 0)) (Return (Word 0))')
    add('largeTail', owner, f'(Set (Loc 0) {r}) (Return (OCall Word (Const 23) (Env 1) (Par 0) '+ ' '.join('(Word 0)' for _ in range(103))+'))', decl('SInt', 'probe'), env='4 4')
    # Cold collection cannot reach a later owner use; ordinary paths still read it.
    add('coldCollectExit', owner+decl('Bool', 'cold'),
        '(If (Par 1) 0) '+get+' (Label 0) (BCall StoForceGC) (Return (Word 0))')
    add('coldArrayExit', arr+decl('SInt', 'count')+decl('Bool', 'cold'),
        '(If (Par 2) 2) (Set (Loc 1) (SInt 0)) '+loop+
        ' (Set (Loc 1) (BCall SIntPlus (Loc 1) (AElt SInt (Loc 0) (Par 0)))) '+step+
        ' (Return (Cast Word (Loc 1))) (Label 2) (BCall StoForceGC) (Return (Word 0))',
        decl('SInt', 'index')+decl('SInt', 'sum'), labels=3)
    # Return/pass/capture uses remain live even without a subsequent projection.
    add('returnAliasGC', owner, '(Set '+r+' (SInt 41)) (Set (Loc 0) (Par 0)) '
        '(BCall StoForceGC) (Return (Loc 0))', decl('Word', 'alias'))
    add('passAliasGC', owner, '(Set '+r+' (SInt 41)) (Set (Loc 0) (Par 0)) '
        '(PCall C NOp (Glo 1) (Loc 0)) (Return (Word 0))', decl('Word', 'alias'))
    add('nestedOwnerGC', owner, '(PCall C NOp (Glo 1) (Cast Word '+r+')) (Return (Word 0))')
    add('loopBackGC', owner+decl('SInt', 'count'),
        '(Set (Loc 0) (SInt 0)) (Label 0) (If (BCall SIntLE (Par 1) (SInt 0)) 1) '
        '(Set (Loc 0) '+r+') (BCall StoForceGC) '
        '(Set (Par 1) (BCall SIntMinus (Par 1) (SInt 1))) (Goto 0) (Label 1) (Return (Cast Word (Loc 0)))',
        decl('SInt', 'read'))
    # Values escaping through memory are outside a local-only liveness proof.
    add('globalOwnerBeforeGC', owner, '(Set '+r+' (SInt 41)) '
        '(Set (Glo 2) (Par 0)) (BCall StoForceGC) (Return (Word 0))')
    add('globalScalarBeforeGC', owner, '(Set (Glo 2) (Cast Word '+r+')) '
        '(BCall StoForceGC) (Return (Word 0))')
    add('heapAliasBeforeGC', owner+decl('Word', 'target'),
        '(Set (Loc 0) (Par 0)) (Set '+r+' (SInt 41)) '
        '(Set (RElt 5 (Cast Rec (Par 1)) 0) (Cast SInt (Loc 0))) '
        '(BCall StoForceGC) (Return (Word 0))', decl('Word', 'alias'))
    formats = ('(DDecl Records '+decl('SInt', 'value')+')'
               '(DDecl TrailingArray (Decl NOp "" -1 1) '+decl('SInt', 'header')+decl('SInt', 'value')+')'
               '(DDecl Records '+decl('Arr', 'data', 5)+decl('SInt', 'first')+')'
               '(DDecl Multis '+decl('Word', 'a')+decl('Word', 'b')+')'
               '(DDecl LocalEnv '+decl('Word', 'cell')+')'
               '(DDecl Multis '+''.join(decl('Word', str(i)) for i in range(102))+')'
               '(DDecl CSig '+decl('Word', 'owner')+')')
    text = ('(Unit (DFmt (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) '
            '(GDecl Clos "rootCollect" 15 11 1 C) (GDecl Word "escaped" -1 4 0 Foam)) (DDecl Consts '+
            ''.join(decl('Prog', name) for name, _ in cases)+')'
            '(DDecl LocalEnv)(DDecl Fluids)(DDecl LocalEnv)'+formats+')'
            '(DDef '+''.join(f'(Def (Const {i}) {body})' for i, (_, body) in enumerate(cases))+
            '(Def (Glo 2) (Word 0)) (Def (Glo 0) (Clos (Env 0) (Const 0)))))\n')
    return text.replace("(Def (Const", "\n(Def (Const"), {name: i for i, (name, _) in enumerate(cases)}


PURE = ('getRecord', 'setRecord', 'getArray', 'setArray', 'getHet', 'setHet',
        'getGar', 'getSpan', 'sumArray', 'copyArray', 'scalarArray', 'modernScalar',
        'tupleGet', 'tuplePure', 'coldCollectExit', 'coldArrayExit')
COLLECTING = ('explicitGC', 'allocation', 'conditionalGC', 'directGC', 'indirectGC',
              'foreignGC', 'boxing', 'lazy', 'environmentEntry', 'tupleBox', 'tail', 'largeTail',
              'returnAliasGC', 'passAliasGC', 'nestedOwnerGC', 'loopBackGC',
              'globalOwnerBeforeGC', 'globalScalarBeforeGC', 'heapAliasBeforeGC')


def function_body(code, name, uniform=False):
    start = re.search(r'(?m)^CF'+('U' if uniform else '')+r'\d+_'+re.escape(name)+r'\(', code)
    if not start:
        return None
    begin = code.index('{', start.start())
    depth = 0
    for token in re.finditer(r'"(?:\\.|[^"\\])*"|/\*.*?\*/|[{}]', code[begin:], re.S):
        if token[0] == '{':
            depth += 1
        elif token[0] == '}':
            depth -= 1
            if not depth:
                return code[start.start():begin+token.end()]
    return None


def policy_checks(code, n3v2):
    checks = {}
    for name in PURE+('largeArgs', 'largeResults'):
        for uniform in ([False, True] if n3v2 and name not in
                        ('getArray', 'setArray', 'getGar', 'sumArray', 'copyArray',
                         'scalarArray', 'modernScalar', 'tupleGet', 'coldArrayExit') else [False]):
            body = function_body(code, name, uniform)
            need = n3v2 and name in ('largeArgs', 'largeResults')
            checks[name+('/uniform' if uniform else '/typed')] = (
                body is not None and ('gcRoot' in body) == need)
    for name in COLLECTING:
        body = function_body(code, name, n3v2)
        checks[name+'/retained'] = body is not None and 'gcRoot' in body
    if n3v2:
        checks['mandatory-tail'] = '__attribute__((musttail))' in function_body(code, 'tail', True)
    return checks


def driver():
    _, ids = fixture()
    fn = lambda n: f'CF{ids[n]}_{n}'
    calls = [f'CHECK({fn("getRecord")}(0,r)==41);',
             f'CHECK({fn("setRecord")}(0,r,42)==42);CHECK({fn("setRecord")}(0,r,41)==41);',
             f'CHECK({fn("getArray")}(0,a,0)==41);CHECK({fn("setArray")}(0,a,1,1)==1);',
             f'CHECK({fn("getHet")}(0,(FiWord)(uintptr_t)fmt,h)==41);CHECK({fn("setHet")}(0,(FiWord)(uintptr_t)fmt,h,42)==42);',
             f'CHECK({fn("getGar")}(0,g)==41);CHECK({fn("getSpan")}(0,(FiWord)(uintptr_t)s)==41);',
             f'CHECK({fn("sumArray")}(0,a,2)==42);CHECK({fn("copyArray")}(0,a,2,b)==0);CHECK(b[0]==41&&b[1]==1);',
             f'CHECK({fn("scalarArray")}(0,a)==42);CHECK({fn("modernScalar")}(0,a)==42);',
             f'{fn("tupleGet")}(0,r,a,&out[0],&out[1]);CHECK(out[0]==41&&out[1]==41);',
             f'{fn("tuplePure")}(0,r,&out[0],&out[1]);CHECK(out[0]==r&&out[1]==0);']
    for name in ('explicitGC', 'allocation', 'directGC', 'foreignGC', 'boxing', 'environmentEntry', 'largeTail'):
        calls.append(f'CHECK({fn(name)}(0,r)==41);')
    calls += [f'CHECK({fn("conditionalGC")}(0,r,0)==41);CHECK({fn("conditionalGC")}(0,r,1)==41);',
              f'CHECK({fn("indirectGC")}(0,r,callback)==41);CHECK({fn("tail")}(0,r,callback)==41);',
              f'CHECK({fn("lazy")}(0,r,pending)==41);',
              f'CHECK({fn("largeArgs")}(0,r,'+','.join('0' for _ in range(103))+')==41);',
              f'{fn("largeResults")}(0,r,'+','.join(f'&out[{i}]' for i in range(102))+');for(unsigned i=0;i<102;i++)CHECK(out[i]==41);',
              f'{fn("tupleBox")}(0,r,&out[0],&out[1]);CHECK(out[0]==r);CHECK(fiUnBoxDFlo(out[1])==1.5);']
    calls += [f'CHECK({fn("coldCollectExit")}(0,r,0)==41);CHECK({fn("coldCollectExit")}(0,r,1)==0);',
              f'CHECK({fn("coldArrayExit")}(0,a,2,0)==42);CHECK({fn("coldArrayExit")}(0,a,2,1)==0);',
              f'CHECK({fn("returnAliasGC")}(0,r)==r);CHECK({fn("passAliasGC")}(0,r)==0);',
              f'CHECK({fn("nestedOwnerGC")}(0,r)==0);CHECK({fn("loopBackGC")}(0,r,2)==41);']
    calls += [f'CHECK({fn("globalOwnerBeforeGC")}(0,r)==0);CHECK({fn("globalScalarBeforeGC")}(0,r)==0);',
              f'CHECK({fn("heapAliasBeforeGC")}(0,r,r)==0);((PFmt5)(uintptr_t)r)->X0_value=41;']
    return '''#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include "smoke.c"
extern int stoCtl(int,...);
extern void stoGc(void);
static unsigned collections;
void rootCollect(FiWord p){(void)p;++collections;stoGc();}
#define CHECK(x) do{if(!(x)){fprintf(stderr,"ROOT FAIL line %d\\n",__LINE__);exit(3);}}while(0)
int main(void){fiInitialiseFpu();INIT__0_smoke();
 FiWord r=(FiWord)fi0Alloc(sizeof(struct Fmt5),CENSUS_Rec);
 volatile FiWord callerRoot=r;
 ((PFmt5)(uintptr_t)r)->X0_value=41;
 FiSInt *a=(FiSInt*)fi0Alloc(2*sizeof(FiSInt),CENSUS_SIntArray);
 FiSInt *b=(FiSInt*)fi0Alloc(2*sizeof(FiSInt),CENSUS_SIntArray);
 a[0]=41;a[1]=1;b[0]=b[1]=0;
 FiSInt fmt[2]={0,sizeof(FiSInt)};
 FiRRec h=(FiRRec)fi0Alloc(sizeof(FiSInt),CENSUS_RRec);*(FiSInt*)h=41;
 PFmt6 g=(PFmt6)fi0Alloc(sizeof(struct Fmt6)+2*sizeof(g->tail[0]),CENSUS_TrailingArray);g->X0_header=41;
 PFmt7 s=(PFmt7)fi0Alloc(sizeof(struct Fmt7),CENSUS_Rec);s->X0_data=a;s->X1_first=0;
 FiWord out[102];
''' + f'FiClos callback=fiClosMake(0,C{ids["explicitGC"]}_explicitGC);\nFiEnv pending=fiEnvPush(0,0);pending->info=(FiWord)fiClosMake(0,C{ids["lazyInit"]}_lazyInit);\n' + '''
 if(getenv("NATIVE_ROOT_TRACE"))stoCtl(2,stderr);
''' + '\n'.join(calls) + '''
 CHECK(collections>=2);(void)callerRoot;
 puts("Native no-collection roots PASS");return 0;}
'''
