# native_test_toolchain.py: Use the selected build's compiler roles and
# actual source calling profile.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Use the selected build's compiler roles and actual source calling profile.

This only configures regression subprocesses; it changes no compiler default.
"""
from pathlib import Path
import os
import re
import shlex
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from process_runner import sbcl_path

# AArch64 and x86-64 (AT&T syntax). Cygwin can prefix a tail transfer
# with Clang's rex64 or GCC's rex.W after restoring an SEH stack frame.
_JUMP = r'(?:(?:rex64|rex\.W)[ \t]+)?jmpq?[ \t]+'
_REG = r'%r(?:[abcd]x|[sd]i|[sb]p|[89]|1[0-5])'
_MEMORY = r'-?(?:0x[\da-fA-F]+|\d+)?\(' + _REG + r'(?:,' + _REG + r'(?:,[1248])?)?\)'

# RV64 calls write ra. A tail jump discards the link and must not
# be a return through ra (x1). Match both ABI and numbered registers.
_RV_REG = r'(?:a[0-7]|t[0-6]|s(?:[0-9]|10|11)|fp|x(?:[5-9]|[12]\d|3[01]))'
_RV_ZERO = r'(?:zero|x0)[ \t]*,[ \t]*'
_RV_INDIRECT = (r'(?:(?:c\.)?jr[ \t]+' + _RV_REG +
                r'|jalr[ \t]+' + _RV_ZERO + r'(?:0?\(' + _RV_REG +
                r'\)|' + _RV_REG + r'[ \t]*,[ \t]*0))(?=[ \t]*(?:[#;]|$))')
INDIRECT_BRANCH = (r'(?m)^[ \t]*(?:' + _RV_INDIRECT + r'|br[ \t]+x\d+|' +
                   _JUMP + r'\*(?:' + _REG + '|' + _MEMORY + r'))(?=[ \t#;]|$)')
DIRECT_BRANCH = (r'(?m)^[ \t]*(?:b[ \t]+|' + _JUMP +
                 r'|(?:tail|(?:c\.)?j)[ \t]+|jal[ \t]+' + _RV_ZERO + ')')
DIRECT_CALL = (r'(?m)^[ \t]*(?:(?:bl|callq?)[ \t]+|jal(?![ \t]+(?:zero|x0)[ \t]*,)[ \t]+'
               r'(?:(?:ra|x1)[ \t]*,[ \t]*)?)')


def has_native_float_arithmetic(assembly, machine):
    if machine == 'riscv64':
        # Match the mnemonic column of assembly or objdump, never a
        # symbol, comment, single-precision operation or fused substitute.
        instructions = re.findall(
            r'(?m)^[ \t]*(?:[0-9a-f]+:[ \t]+(?:[0-9a-f]{2,8}[ \t]+)*)?'
            r'(f(?:add|sub|mul|div)\.d)[ \t]+', assembly)
        return len(set(instructions)) == 4
    ops = {'arm64': ('fadd', 'fsub', 'fmul', 'fdiv'),
           'aarch64': ('fadd', 'fsub', 'fmul', 'fdiv'),
           'x86_64': ('addsd', 'subsd', 'mulsd', 'divsd')}
    return all(re.search(r'\b' + re.escape(op) + r'\b', assembly)
               for op in ops.get(machine, ()))


def assembly_function(assembly, symbol):
    """Match one named procedure, including a PE/COFF leaf without SEH."""
    # Stop at the next non-local label even if it has no .def or .globl.
    # Mach-O uses L... for local labels, ELF and COFF also use .L...
    # Darwin GCC emits LFB/LCFI frame labels within the procedure.
    end = (r'^[ \t]*\.(?:cfi_endproc|seh_endproc|size|def|globl|section)\b|'
           r'^[ \t]*\.type[ \t]+[^,\n]+,[ \t]*[@%]function\b|'
           r'^[ \t]*\.?LFE\d+:|^[ \t]*(?!L(?:\d|BB\d|FB\d|CFI\d|tmp\d|loh\d|func_|CPI\d|JTI\d))'
           r'[A-Za-z_$][\w.$]*:|\Z')
    return re.search(r'(?ms)^[ \t]*_?' + symbol + r':.*?(?=' + end + ')', assembly)

def cxx_command():
    command=shlex.split(os.environ.get('HOST_CXX',os.environ.get('ALDOR_CXX',os.environ.get('CXX','c++'))))
    # The native builder already probes these options. Keep its SDK workaround
    # when a focused regression compiles implementation C++ directly.
    command+=shlex.split(os.environ.get('ALDOR_MACOS_CXX_COMPAT_FLAG',''))
    command+=shlex.split(os.environ.get('ALDOR_MACOS_SDK_ARG',''))
    return command

def source_calling_flag():
    # Compiler default is legacy. Only the explicit n3v2 profile requests
    # Clang's mandatory C tail calls; default must not be interpreted as n3v2.
    profile=os.environ.get('ALDOR_CALLING_CONVENTION','default')
    if profile not in ('default','legacy','n3v2'):
        raise ValueError('unsupported ALDOR_CALLING_CONVENTION: '+profile)
    return '-Qmusttail' if profile=='n3v2' else '-Qno-musttail'


def cc_command():
    return shlex.split(os.environ.get('HOST_CC',os.environ.get('ALDOR_CC',os.environ.get('CC','cc'))))


LINUX = sys.platform.startswith('linux')
CYGWIN = sys.platform == 'cygwin'
SHARED_FLAGS = ['-shared', '-fPIC'] if LINUX else ['-dynamiclib']
if CYGWIN:
    SHARED_FLAGS = ['-shared']
DEAD_STRIP = '-Wl,--gc-sections' if LINUX or CYGWIN else '-Wl,-dead_strip'
NM_GLOBAL = ['nm', '-g'] if LINUX or CYGWIN else ['nm', '-m']
NM_DEFINED = ['nm', '-g', '--defined-only'] if LINUX or CYGWIN else ['nm', '-gU']


def archive_group(*archives):
    # The runtime bootstrap and AxlLib can reference one another.
    if LINUX or CYGWIN:
        return ['-Wl,--start-group', *archives, '-Wl,--end-group']
    return list(archives)


def box_representation(symbols):
    # nm -g --defined-only (ELF) or -gU (Mach-O). Never infer from absence.
    matches = set(re.findall(r'(?m)^[^\n]*[ \t][TW][ \t]+_?fiBoxBits32_(LoBox|NanBox|NanBoxU48)$', symbols))
    if len(matches) != 1:
        raise ValueError('expected exactly one defined LoBox or NanBox marker')
    if 'NanBox' in matches:
        raise ValueError('obsolete signed NanBox runtime, rebuild with unsigned48')
    return 'NanBox' if 'NanBoxU48' in matches else 'LoBox'


def has_thread_state_symbol(text):
    # Darwin GCC and Cygwin use emulated TLS metadata for the same C-linkage variable.
    return bool(re.search(r'(?:^|\s)(?:_?fiThreadState|_?__emutls_v\.fiThreadState)\s*$', text, re.M))


def thread_state_definitions(text):
    return [line for line in text.splitlines()
            if '(undefined)' not in line and has_thread_state_symbol(line)
            and re.search(r'\b(?:external|[BD])\s+\S+$', line)]


def compiler_family(command):
    if not shutil.which(command[0]):
        return None
    macros = subprocess.check_output([*command, '-dM', '-E', '-x', 'c', '-'],
                                     input='', text=True, timeout=30)
    for family, macro in [('Clang', '__clang_major__'), ('GCC', '__GNUC__')]:
        match = re.search(r'^#define ' + macro + r' (\d+)$', macros, re.M)
        if match:
            return family + match[1]
    return None


GCC_CANDIDATES = ['gcc-14', 'gcc-mp-14']
if sys.platform == 'darwin':
    # Apple's unversioned gcc is Clang. Try the matrix GCC before GCC 14.
    GCC_CANDIDATES[:0] = ['gcc-mp-15', 'gcc-15', '/opt/local/bin/gcc-mp-15']
    GCC_CANDIDATES.append('/opt/local/bin/gcc-mp-14')
GCC_CANDIDATES.append('gcc')


def native_c_compilers(*, optional_gcc=False):
    """Each required C family with its real version and ABI role."""
    selected = cc_command()
    label = compiler_family(selected)
    for family, candidates in [('Clang', ['clang']), ('GCC', GCC_CANDIDATES)]:
        if label and label.startswith(family):
            yield selected, label, family == 'GCC'
            continue
        for candidate in candidates:
            name = compiler_family([candidate])
            if name and name.startswith(family):
                yield [candidate], name, family == 'GCC'
                break
        else:
            if family == 'GCC' and optional_gcc:
                yield None, family, True
            else:
                raise RuntimeError('missing required C compiler family ' + family)


def gcc14_command():
    for command in [cc_command(), *([cc] for cc in GCC_CANDIDATES)]:
        if compiler_family(command) == 'GCC14':
            return command
    return None
