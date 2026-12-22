# instruction_compilers.py: Complete private optimized compilers for the
# interpreter invocation audit.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Complete private optimized compilers for the interpreter invocation audit.

These are compiler-only artifacts, never full-distribution acceptance roots.
Every translation unit, generated table, public header and archive belongs to
its own source. Neither an O0 installed compiler nor a hybrid historical link
can establish the optimized historical instruction contract.
"""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile

PREFLUID_REVISION = '5b9b2d8982e7628665ed70499273c163e5f1a602'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inventory(directory):
    return {str(p.relative_to(directory)): digest(p)
            for p in sorted(directory.rglob('*'))
            if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}


def build_compiler(source, destination, boxing):
    """Build all implementation units using the source's own build scripts."""
    source, destination = Path(source).resolve(), Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    root = destination / 'root'
    root.mkdir()
    c_wrapper = destination / 'clang-o2'
    c_wrapper.write_text('#!/bin/sh\nexec /usr/bin/clang "$@" -O2\n')
    c_wrapper.chmod(0o755)
    wrapper = destination / 'clangxx-o2'
    wrapper.write_text('#!/bin/sh\nexec /usr/bin/clang++ "$@" -O2\n')
    wrapper.chmod(0o755)
    script = destination / 'build-compiler.sh'
    script.write_text('''#!/bin/bash
set -e
cd -- "$1"
source "$1/build-fns.sh"
initializeAldorRoot
(cd aldor/subcmd/unitools && bash build.sh build)
(cd aldor/tools && bash build.sh build)
(cd aldor/src && bash build.sh build)
''')
    env = dict(os.environ)
    for key in ('ALDORROOT', 'ALDORTMP', 'INCPATH', 'LIBPATH', 'ALGEBRA',
                'ALGEBRAROOT', 'ALDORARGS', 'ALDOR_EXTRA_ALDOR_ARGS',
                'HOST_CC', 'HOST_CXX', 'HOST_AR', 'HOST_RANLIB',
                'ALDOR_CALLING_CONVENTION', 'ALDOR_INCREMENTAL_SOURCES'):
        env.pop(key, None)
    env.update(ALDORROOT=str(root), ALDORTMP=str(root/'tmp'),
               ALDOR_TOOLCHAIN='clang', ALDOR_CC=str(c_wrapper),
               ALDOR_CXX=str(wrapper), ALDOR_BOX_REP='LoBox' if boxing == '1' else 'NanBox',
               PYTHONDONTWRITEBYTECODE='1')
    # The pinned scripts predate the -isysroot= spelling repair. Clang already
    # consumes SDKROOT; omit the redundant alias in this private child only.
    if env.get('ALDOR_MACOS_SDK'):
        env['SDKROOT'] = env.pop('ALDOR_MACOS_SDK')
    # The bootstrap scripts install their own tools before compiler generation.
    # Remove other Aldor tools from PATH to prevent accidental cross-root use.
    env['PATH'] = os.pathsep.join(p for p in env.get('PATH', '').split(os.pathsep)
                                  if not (Path(p)/'build-fns.sh').exists())
    before = inventory(source)
    command = ['bash', str(script), str(source)]
    p = subprocess.run(command, env=env, capture_output=True, text=True, timeout=600)
    (destination/'build.out').write_text(p.stdout)
    (destination/'build.err').write_text(p.stderr)
    record = dict(command=command, exit=p.returncode, source=str(source),
                  source_sha256=before, optimization='-O2', c_optimization='-O2', boxing=boxing,
                  cc='/usr/bin/clang', cxx='/usr/bin/clang++',
                  cxx_sha256=digest('/usr/bin/clang++'),
                  cxx_version=subprocess.check_output(['/usr/bin/clang++', '--version'], text=True),
                  wrapper_sha256=digest(wrapper), c_wrapper_sha256=digest(c_wrapper))
    (destination/'build.json').write_text(json.dumps(record, indent=2)+'\n')
    if p.returncode:
        raise ValueError('complete optimized compiler build failed; see '+str(destination))
    if before != inventory(source):
        raise ValueError('compiler build modified its source inputs: '+str(source))
    for relative in ('bin/aldor', 'lib/libascomp.a', 'include/foam_c.h', 'include/foam_c0.h'):
        if not (root/relative).is_file():
            raise ValueError('incomplete compiler artifact: '+relative)
    record['products'] = {name: inventory(root/name) for name in ('bin', 'include', 'lib', 'toolbin')}
    (root/'.aldor-instruction-compiler.json').write_text(json.dumps(record, indent=2)+'\n')
    return root, record


def prepare_baseline(source, destination, boxing):
    """Export the pinned pre-fluid source from Git, without a branch/worktree."""
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    repo = Path(source).resolve().parent
    ancestor = subprocess.run(['git', '-C', str(repo), 'merge-base', '--is-ancestor',
                               PREFLUID_REVISION, 'HEAD'], capture_output=True)
    if ancestor.returncode:
        raise ValueError('pinned pre-fluid source is unavailable or not an ancestor')
    data = subprocess.check_output(['git', '-C', str(repo), 'archive', PREFLUID_REVISION, 'distro'])
    archive_hash = hashlib.sha256(data).hexdigest()
    export = destination/'source'
    export.mkdir()
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for member in archive.getmembers():
            path = Path(member.name)
            if path.is_absolute() or '..' in path.parts or not (member.isfile() or member.isdir()):
                raise ValueError('unexpected source archive member '+member.name)
        archive.extractall(export)
    (export/'distro/SOURCE-REVISION').write_text(PREFLUID_REVISION+'\n')
    root, record = build_compiler(export/'distro', destination/'compiler', boxing)
    record.update(revision=PREFLUID_REVISION, archive_sha256=archive_hash)
    (root/'.aldor-instruction-compiler.json').write_text(json.dumps(record, indent=2)+'\n')
    return root, record


def verify_compiler(root, boxing, historical=False, require_c_optimization=False):
    root = Path(root).resolve()
    manifest = root/'.aldor-instruction-compiler.json'
    if not manifest.is_file():
        raise ValueError('complete optimized compiler provenance missing')
    record = json.loads(manifest.read_text())
    if record['optimization'] != '-O2' or record['boxing'] != boxing or record['exit']:
        raise ValueError('compiler optimization/boxing/build status mismatch')
    if require_c_optimization and record.get('c_optimization') != '-O2':
        raise ValueError('complete C99/C++ optimization provenance missing')
    if historical and record.get('revision') != PREFLUID_REVISION:
        raise ValueError('baseline is not the pinned pre-fluid compiler')
    if not record.get('products') or any(inventory(root/name) != hashes
                                        for name, hashes in record['products'].items()):
        raise ValueError('compiler products differ from complete-build provenance')
    if inventory(Path(record['source'])) != record['source_sha256']:
        raise ValueError('compiler source differs from complete-build provenance')
    if digest(record['cxx']) != record['cxx_sha256']:
        raise ValueError('compiler toolchain differs from build provenance')
    return record
