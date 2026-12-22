# nonreference-scalar-vectors.py: Additional Build 36.3 semantic, transport
# and ABI vectors (required gate).
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Additional Build 36.3 semantic, transport and ABI vectors (required gate)."""
import os
import ctypes
from pathlib import Path
import re
import shlex

WIDTHS = (1, 2, 4, 8, 16, 32, 64, 128)


def lit(width, value):
    value &= (1 << width) - 1
    return f'(Bits{width} ' + ' '.join(map(str, value.to_bytes(max(1, width // 8), 'little'))) + ')'


def eq(width, expr, value):
    return f'(Cast Bool (BitsOp Bits1 4 {expr} {lit(width, value)}))'


def unit(statements, checks, locals='', functions=(), formats=(), globals='', definitions=''):
    body = list(statements)
    for i, cond in enumerate(checks):
        body += [f'(If {cond} {i})', '(BCall Halt (SInt 99))', f'(Label {i})']
    body += ['(Set (Glo 1) (Bits1 1))', '(Return (Values))']
    return f'''(Unit
 (DFmt
  (DDecl Globals (GDecl Clos "transport" -1 4 0 Init)
   (GDecl Bits1 "observed" -1 4 0 Foam) {globals})
  (DDecl Consts (Decl Prog "transport" -1 4)
   {' '.join(f'(Decl Prog "f{i}" -1 4)' for i in range(1,len(functions)+1))})
  (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv) {' '.join(formats)})
 (DDef
  (Def (Const 0) (Prog 0 {len(checks)} NOp 0 8192 0 0 0
   (DDecl Params) (DDecl Locals {locals}) (DFluid) (DEnv 4)
   (Seq {' '.join(body)})))
  {' '.join(f'(Def (Const {i}) {f})' for i,f in enumerate(functions,1))}
  (Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (Bits1 0)) {definitions}))
'''


def echo(tag):
    return f'''(Prog 0 0 {tag} 4 0 0 0 0
      (DDecl Params (Decl {tag} "arg" -1 4)) (DDecl Locals)
      (DFluid) (DEnv 4) (Seq (Return (Par 0))))'''


def run_vectors(src, root, out, run, record):
    cc = shlex.split(os.environ.get('HOST_CC', 'cc'))
    cxx = shlex.split(os.environ.get('HOST_CXX', 'c++'))
    aldor = root / 'bin/aldor'

    optimizer = out/'optimizer'
    optimizer.mkdir()
    opt_ok = run('optimizer-build', cxx + ['-std=c++20', '-I' + str(src/'aldor/src'),
        '-I' + str(root/'include'), src/'modernization/tests/nonreference-optimize.cpp',
        root/'lib/libascomp.a', '-lm', '-lz', '-o', optimizer/'optimize'], optimizer)
    record('vectors/optimizer-driver-build', opt_ok)

    def exercise(name, fm, foreign='', interpret=True):
        for opt in (0, 3):
            work = out / f'vectors-{name}-q{opt}'
            work.mkdir()
            (work / 'transport.fm').write_text(fm)
            prepared = True
            if opt == 3:
                prepared = opt_ok and run('optimize-Foam',
                    [optimizer/'optimize', 'transport.fm', 'optimized.fm'], work)
                if prepared:
                    (work/'transport.fm').write_text((work/'optimized.fm').read_text())
            ok = prepared and run('generate', [aldor, f'-q{opt}', '-Fc', '-Fao', 'transport.fm'], work)
            if ok:
                text = (work / 'transport.c').read_text()
                a = re.search(r'extern FiBits1 (G_\w+_observed);', text)
                b = re.search(r'extern FiClos (G_\w+_transport);', text)
                ok = bool(a and b)
                if ok:
                    (work / 'driver.c').write_text('#include "transport.c"\n' + foreign +
                        f'\nint main(void) {{ INIT__0_transport(); '
                        f'((void (*)(FiEnv)){b.group(1)}->prog->fun)({b.group(1)}->env); '
                        f'return {a.group(1)} == 1 ? 0 : 1; }}\n')
                    ok = run('C99-object', cc + ['-std=c99', '-pedantic-errors', '-ffp-contract=off',
                        '-I' + str(root/'include'), '-c', 'driver.c', '-o', 'driver.o'], work)
                if ok:
                    ok = run('C99-link', cxx + ['driver.o', root/'lib/libaxllib.a',
                        root/'lib/libfoam.a', root/'lib/libfoamlib.a', '-lm', '-o', 'driver'], work)
                if ok:
                    ok = run('C99-run', [work/'driver'], work)
            record(f'vectors/{name}/C99-q{opt}', ok)
            if interpret:
                record(f'vectors/{name}/interpreter-q{opt}', prepared and run('interpreter',
                    [aldor, f'-q{opt}', '-Ginterp', 'transport.fm'], work))

    for width in WIDTHS:
        mask = (1 << width) - 1
        a, b = mask ^ (mask >> 1), int('55'*16, 16) & mask
        checks = []
        for op, value in ((0, a & b), (1, a | b), (2, a ^ b)):
            checks.append(eq(width, f'(BitsOp Bits{width} {op} {lit(width,a)} {lit(width,b)})', value))
        checks.append(eq(width, f'(BitsOp Bits{width} 3 {lit(width,a)})', mask ^ a))
        checks.append(eq(128, f'(BitsOp Bits128 6 {lit(width,1 << (width-1))})', 1 << (width-1)))
        signed = (1 << (width-1)) - (1 << width)
        checks.append(eq(128, f'(BitsOp Bits128 5 {lit(width,1 << (width-1))})', signed))
        checks.append(eq(8, f'(Cast Bits8 {lit(width,mask)})', mask & 255))
        checks.append(eq(width, f'(Cast Bits{width} (Cast Bits1 {lit(width,mask)}))', 1))
        exercise(f'Bits{width}-operations', unit([], checks))
        # Closure calls use generated fiCallSpecial macros: aggregate literal
        # commas must remain inside parentheses during macro argument parsing.
        closure_checks = [eq(width, f'(CCall Bits{width} (Loc 0) {lit(width,v)})',v)
                          for v in (0, 1, mask, 1 << (width-1), b)]
        exercise(f'Bits{width}-closure-ABI', unit(
            ['(Set (Loc 0) (Clos (Env 0) (Const 1)))'], closure_checks,
            '(Decl Clos "closure" -1 4)', [echo(f'Bits{width}')]))


        # Mixed-width multivalues preserve order and typed result pointers.
        value = int('fedcba98765432100123456789abcdef',16) & mask
        other = mask ^ value
        multi = f'''(Prog 0 0 NOp 5 0 0 0 0
         (DDecl Params (Decl Bits{width} "p" -1 4)) (DDecl Locals)
         (DFluid) (DEnv 4)
         (Seq (Return (Values (Par 0) {lit(width,other)} (Bits8 165)))))'''
        fmt = f'(DDecl Multis (Decl Bits{width} "a" -1 4) (Decl Bits{width} "b" -1 4) (Decl Bits8 "c" -1 4))'
        statements = [f'(Set (Values (Loc 0) (Loc 1) (Loc 2)) (MFmt 5 (OCall NOp (Const 1) (Env 0) {lit(width,value)})))',
            f'(Set (Loc 3) (ANew Bits{width} (SInt 2)))',
            f'(Set (AElt Bits{width} (SInt 1) (Loc 3)) (Loc 0))',
            f'(Set (Loc 4) (RNew 6))', f'(Set (RElt 6 (Loc 4) 0) (Loc 1))']
        locals = f'(Decl Bits{width} "a" -1 4) (Decl Bits{width} "b" -1 4) (Decl Bits8 "c" -1 4) (Decl Arr "arr" -1 Bits{width}) (Decl Rec "rec" -1 6)'
        # Decl's format operand is numeric even for an array's element type.
        locals = locals.replace(f'-1 Bits{width}', f'-1 {84+WIDTHS.index(width)}')
        checks = [eq(width, '(Loc 0)', value), eq(width, '(Loc 1)', other), eq(8,'(Loc 2)',165),
            eq(width, f'(AElt Bits{width} (SInt 1) (Loc 3))', value),
            eq(width, '(RElt 6 (Loc 4) 0)', other)]
        exercise(f'Bits{width}-multi-memory', unit(statements, checks, locals,
            [multi], [fmt, f'(DDecl Records (Decl Bits{width} "value" -1 4))']))

    exercise('Bits128-computed-global', unit([], [eq(128,'(Glo 2)',165)],
        globals='(GDecl Bits128 "wideConstant" -1 4 0 Foam)',
        definitions='(Def (Glo 2) (Cast Bits128 (Bits8 165)))'))

    side = ('(Prog 0 0 Bits1 4 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4) '
            '(Seq (Set (Glo 2) (BCall SIntPlus (Glo 2) (SInt 1))) (Return (Bits1 1))))')
    exercise('single-evaluation', unit([
        '(Set (Loc 0) (Clos (Env 0) (Const 1)))',
        '(Set (Loc 1) (Clos (Env 0) (Const 2)))',
        '(Set (Loc 2) (CCall Bits1 (Loc 0) (Cast Bits1 (Cast Bool (CCall Bits1 (Loc 1))))))'],
        [eq(1,'(Loc 2)',1), '(BCall SIntEQ (Glo 2) (SInt 1))'],
        '(Decl Clos "identity" -1 4) (Decl Clos "side" -1 4) (Decl Bits1 "result" -1 4)',
        [echo('Bits1'),side], globals='(GDecl SInt "counter" -1 4 0 Foam)',
        definitions='(Def (Glo 2) (SInt 0))'))

    word_bytes = ctypes.sizeof(ctypes.c_void_p)
    raw_checks = []
    for width in (8,16,32,64,128):
        raw_bytes = ((width//8 + word_bytes-1)//word_bytes)*word_bytes
        raw_checks.append(f'(BCall SIntEQ (BCall RawRepSize (BCall TypeInt{width})) (SInt {raw_bytes}))')
    exercise('fixed-scalar-raw-sizes', unit([],raw_checks))

    # Equal-width FP bitcasts retain signed zero, subnormals, infinities and NaN payloads.
    for width, tag, values in ((32,'SFlo',(0,0x80000000,1,0x3fc00000,0x7f800000,0x7fc12345)),
                               (64,'DFlo',(0,0x8000000000000000,1,0x3ff8000000000000,0x7ff0000000000000,0x7ff8123456789abc))):
        checks = [eq(width, f'(Cast Bits{width} (OCall {tag} (Const 1) (Env 0) (Cast {tag} {lit(width,v)})))',v) for v in values]
        numeric = f'(BCall BIntToSInt (BCall {tag}Truncate (Cast {tag} {lit(width,values[3])})))'
        checks += [f'(BCall SIntEQ {numeric} (SInt 1))']
        checks += ['(BCall SIntEQ (Cast SInt (BitsOp Bits64 5 (Bits8 128))) (SInt -128))',
                   '(BCall SIntEQ (Cast SInt (BitsOp Bits64 6 (Bits8 128))) (SInt 128))']
        exercise(tag+'-typed-call-bitcasts', unit([],checks,functions=[echo(tag)]))
        closure_checks = [eq(width, f'(Cast Bits{width} (CCall {tag} (Loc 0) (Cast {tag} {lit(width,v)})))',v)
                          for v in values]
        exercise(tag+'-closure-ABI', unit(['(Set (Loc 0) (Clos (Env 0) (Const 1)))'],
            closure_checks, '(Decl Clos "closure" -1 4)', [echo(tag)]))

        # Foreign C signature retains the FP ABI class. Interpreter has no
        # arbitrary foreign-function loader; internal typed-call parity is above.
        fmt = f'(DDecl CSig (Decl {tag} "arg" -1 4))'
        glob = f'(GDecl Clos "nrForeign" {6 if width==32 else 7} 5 1 C)'
        checks = [eq(width,f'(Cast Bits{width} (PCall C {tag} (Glo 2) (Cast {tag} {lit(width,v)})))',v) for v in values]
        foreign = f'\n{ "float" if width==32 else "double" } nrForeign({ "float" if width==32 else "double" } x) {{ return x; }}\n'
        exercise(tag+'-foreign-ABI', unit([],checks,formats=[fmt],globals=glob), foreign, interpret=False)

    # Aggregate C ABI by-value call/return, separate from the FOAM closure protocol.
    v = 0xfedcba98765432100123456789abcdef
    fmt = '(DDecl CSig (Decl Bits128 "arg" -1 4))'
    glob = '(GDecl Clos "nrWide" 91 5 1 C)'
    foreign = '\nFiBits128 nrWide(FiBits128 x) { FiBits128 y = {x.hi, x.lo}; return y; }\n'
    exercise('Bits128-foreign-ABI', unit([], [eq(128,f'(PCall C Bits128 (Glo 2) {lit(128,v)})',
        ((v & ((1<<64)-1))<<64) | (v>>64))], formats=[fmt],globals=glob),foreign,interpret=False)

    standalone = out/'Bits128-no-runtime'
    standalone.mkdir()
    ok = run('C99-standalone-build', cc + ['-std=c99', '-pedantic-errors',
        '-I' + str(root/'include'), src/'modernization/tests/nonreference-byvalue.c',
        '-o', standalone/'byvalue'], standalone)
    if ok:
        ok = run('C99-standalone-execution', [standalone/'byvalue'], standalone)
    record('vectors/Bits128/standalone-no-runtime', ok)

    for name, expression in [('opcode', '(BitsOp Bits1 99 (Bits1 1))'),
                             ('float-width', '(Cast Bits128 (Cast DFlo (Bits64 0 0 0 0 0 0 0 0)))')]:
        invalid = out/('invalid-'+name)
        invalid.mkdir()
        (invalid/'transport.fm').write_text(unit([], [f'(Cast Bool {expression})']))
        for mode, flag in [('C99','-Fc'),('interpreter','-Ginterp')]:
            rejected = not run('invalid-'+mode, [aldor,flag,'transport.fm'], invalid)
            diagnostic = (invalid/('invalid-'+mode+'.out')).read_text() + (invalid/('invalid-'+mode+'.err')).read_text()
            record('diagnostics/'+name+'/'+mode, rejected and 'unsupported' in diagnostic.lower())

    # Bits carriers now execute in both installed hosted runtimes. Preserve the
    # old regression's exact fixture, replacing rejection with actual execution.
    import json, shutil
    for backend,target,ext,runtime in [('SBCL','common','lsp','foam_l.lsp'),('Guile','scheme','scm','foam_s.scm')]:
        work=out/('hosted-bits-'+backend);work.mkdir()
        (work/'transport.fm').write_text(unit([], [eq(128,lit(128,1),1)]))
        ok=run('generate',[aldor,'-S'+target,'-Flsp=generated.'+ext,'transport.fm'],work)
        if backend=='SBCL':
            driver=f'(load {json.dumps(str(root/"lib"/runtime))})\n(load "generated.lsp")\n(in-package "FOAM-USER")\n(|CCall| |G-transport|)\n(assert (= |G-observed| 1))\n'
            command=['sbcl','--noinform','--no-userinit','--no-sysinit','--script','driver.lsp']
        else:
            driver=f'(load {json.dumps(str(root/"lib"/runtime))})\n(load "generated.scm")\n(|CCall| |G-transport|)\n(if (not (= |G-observed| 1)) (error "wrong Bits result"))\n'
            command=['guile','--no-auto-compile','-s','driver.scm']
        (work/('driver.'+ext)).write_text(driver)
        if not shutil.which(command[0]):
            required=os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+('LISP' if backend=='SBCL' else 'SCHEME'))=='1'
            record('backends/new-Bits-'+backend+'-runtime-unavailable',False if required else None)
            continue
        ok=ok and run('execute',command,work)
        record('backends/new-Bits-'+backend+'-execution',ok)
