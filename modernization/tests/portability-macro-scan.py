#!/usr/bin/env python3
# portability-macro-scan.py: Check native environment macros, excluding
# C/C++ comments and literals.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Check native environment macros, excluding C/C++ comments and literals."""
from pathlib import Path
import re
import sys

MACROS = re.compile(r'\b(?:__CYGWIN__|__MINGW32__|__MINGW64__|__linux__|__APPLE__|__MACH__|__GNUC__|__clang__|__GLIBC__|__arch64__|__sun|__SVR4|_WIN32|_WIN64|_MSC_VER|__BORLANDC__|__STDC__|__MSDOS__|__hpux|__OpenBSD__)\b')
LITERALS = re.compile(r'''//[^\n]*|/\*.*?\*/|R"([^ ()\\\t\r\n]{0,16})\(.*?\)\1"|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*' ''', re.S | re.X)


def native_text(text):
    # Preserve line numbers for diagnostics; do not ignore real directives.
    return LITERALS.sub(lambda m: re.sub(r'[^\n]', ' ', m[0]), text)


def fma_guards(relative, text):
    # This public header also compiles as generated C. Its qualified Cygwin
    # implementation must select the target and its compiler's FMA builtin.
    # Admit only these two directives in their actual FMA context, not the
    # header as a whole or arbitrary uses of the same macros.
    if relative != 'aldor/src/foamc_float.h':
        return set()
    targets = list(re.finditer(
        r'^#if defined\(__CYGWIN__\) && defined\(__x86_64__\)$', text, re.M))
    functions = list(re.finditer(
        r'\bfoamc_f64_fma_native\(double a, double b, double c\)\s*\{\s*'
        r'(?P<guard>#if defined\(__clang__\))\s*'
        r'return __builtin_elementwise_fma\(a, b, c\);\s*#else\s*'
        r'return __builtin_fma\(a, b, c\);\s*#endif\s*\}', text))
    if len(targets) != 1 or len(functions) != 1:
        return set()
    target, function = targets[0], functions[0]
    if not re.search(r'FOAMC_FLOAT_OPS\(32, float, [^\n]+\)\s*$',
                     text[:target.start()]):
        return set()
    depth = 0
    end = target.end()
    for directive in re.finditer(r'^\s*#\s*(if|ifdef|ifndef|endif)\b',
                                 text[target.start():], re.M):
        depth += -1 if directive[1] == 'endif' else 1
        if depth == 0:
            end = target.start() + directive.end()
            break
    if not target.end() < function.start() < function.end() < end:
        return set()
    return {text.count('\n', 0, target.start()) + 1,
            text.count('\n', 0, function.start('guard')) + 1}


def self_test():
    cases = [
        ('#if defined(__clang__)\n#endif', True),
        ('int x = __GNUC__;', True),
        ('"#if defined(__clang__)\\n"', False),
        ('"escaped \\" __GNUC__"', False),
        ('R"policy(#if defined(__GNUC__))policy"', False),
        ('/* __APPLE__\n */ // __clang__\n', False),
        ("'x' /* comment */ __APPLE__", True),
        ('"__clang__"\n#ifdef __APPLE__', True),
        ('my__GNUC__identifier', False),
    ]
    for text, expected in cases:
        assert bool(MACROS.search(native_text(text))) == expected, text
    assert native_text('/* a\nb */ "x"\n').count('\n') == 2
    print('portability macro scanner: 10 controls PASS')


def main():
    self_test()
    root = Path(sys.argv[1])
    excluded = {'aldor/src/platform.h', 'aldor/src/axl_y.c',
                'aldor/tools/unix/preserve-lex.yy.c',
                'aldor/tools/unix/preserve-y.tab.c'}
    hits = []
    for directory in ('aldor/tools/unix', 'aldor/subcmd', 'aldor/src'):
        for path in sorted((root / directory).rglob('*')):
            if path.suffix not in ('.h', '.c', '.cpp', '.c0') or str(path.relative_to(root)) in excluded:
                continue
            text = native_text(path.read_text())
            allowed = fma_guards(str(path.relative_to(root)), text)
            for line, text in enumerate(text.splitlines(), 1):
                if MACROS.search(text) and line not in allowed:
                    hits.append(f'{path}:{line}: {text.strip()}')
    if hits:
        print('\n'.join(hits), file=sys.stderr)
        print('raw compilation-environment macro leaked outside platform.h/generated sources', file=sys.stderr)
    return int(bool(hits))


if __name__ == '__main__':
    raise SystemExit(main())
