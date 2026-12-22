#!/usr/bin/env python3
# build-identity.py: Seal and verify a complete installation, its source
# and build profile.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Seal and verify a complete installation, its source and build profile.

An incremental compiler build deliberately does not renew this seal: it does
not rebuild runtime or library products. Logs and test artifacts are excluded.
"""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import stat
import subprocess
import sys


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def inventory(directory, paths):
    result = {}
    for path in sorted(paths):
        if '__pycache__' in path.parts or path.suffix == '.pyc':
            continue
        if not path.is_file() and not path.is_symlink():
            continue
        value = dict(mode=stat.S_IMODE(path.stat().st_mode))
        if path.is_symlink():
            value['link'] = os.readlink(path)
        value['sha256'] = digest(path)
        result[path.relative_to(directory).as_posix()] = value
    return result


def editor_recovery_file(path):
    """Recognize Vim's non-input recovery format, not an arbitrary suffix.

    Keep normal untracked/generated inputs in the source seal. Only a hidden
    Vim swap name WITH Vim's binary header is excluded; a C/header input with
    the same spelling remains verified. Recovery files are never modified.
    """
    if (not re.fullmatch(r'\..+\.sw[a-p]', path.name)
            or path.is_symlink() or not path.is_file()):
        return False
    try:
        with path.open('rb') as stream:
            return stream.read(6) == b'b0VIM '
    except FileNotFoundError:
        # Vim can retire its recovery buffer during this read. The ordinary
        # inventory still detects a missing previously sealed real input.
        return False


def source_inventory(src):
    # Git canonicalizes /var and symlink aliases; use the same path basis for
    # relative inventory keys, including direct API callers and exported trees.
    src = Path(src).resolve()
    # Include uncommitted source files too; unrelated drafts outside distro and
    # Python caches are not build inputs. A standalone archive has no Git index.
    p = subprocess.run(['git', '--no-pager', '-C', str(src), 'rev-parse', '--show-toplevel'],
                       capture_output=True, text=True)
    revision = None
    tracked = set()
    top = Path(p.stdout.strip()).resolve() if p.returncode == 0 else None
    # An exported source may live BELOW another checkout's ignored build/.
    # Git discovering that ancestor does not make the export its tracked distro.
    if top is not None and src.resolve() == (top/'distro').resolve():
        prefix = src.resolve().relative_to(top).as_posix()
        p = subprocess.run(['git', '--no-pager', '-C', str(top), 'ls-files', '-z', '--cached',
                            '--others', '--exclude-standard', '--', prefix],
                           capture_output=True, check=True)
        paths = {top/os.fsdecode(name) for name in p.stdout.split(b'\0') if name}
        # A deliberately tracked fixture is an input even if it happens to
        # contain Vim recovery bytes. Only non-input editor buffers are ignored.
        indexed = subprocess.run(['git', '--no-pager', '-C', str(top), 'ls-files',
                                  '-z', '--cached', '--', prefix],
                                 capture_output=True, check=True)
        tracked = {top/os.fsdecode(name) for name in indexed.stdout.split(b'\0') if name}
        revision = subprocess.run(['git', '--no-pager', '-C', str(top), 'rev-parse', 'HEAD'],
                                  capture_output=True, text=True, check=True).stdout.strip()
    else:
        paths = set(src.rglob('*'))
    return inventory(src, (p for p in paths if p in tracked or not editor_recovery_file(p))), revision


def input_snapshot(root, src):
    source, revision = source_inventory(src)
    profile = root/'.aldor-build-profile'
    if not profile.is_file():
        raise ValueError('missing build profile: '+str(profile))
    profile_text = profile.read_text()
    tools = {}
    for line in profile_text.splitlines():
        key, separator, command = line.partition('=')
        if separator and key in ('cc', 'cxx'):
            path = shutil.which(command)
            if not path:
                raise ValueError('build tool unavailable: '+command)
            path = Path(path).resolve()
            p = subprocess.run([str(path), '--version'], capture_output=True, timeout=30)
            tools[key] = dict(command=command, path=str(path), sha256=digest(path),
                version_exit=p.returncode,
                version_sha256=hashlib.sha256(p.stdout+p.stderr).hexdigest())
    return dict(schema=1, source_directory=str(src), source_revision=revision,
                source=source, profile=profile_text, toolchain=tools,
                options={key: os.environ.get(key, '') for key in (
                    'GLOBAL_CFLAGS', 'GLOBAL_CXXFLAGS', 'GLOBAL_LDFLAGS',
                    'ALDOR_GMP_INCLUDE_DIR', 'ALDOR_GMP_LIB_DIR', 'ALDOR_MACOS_SDK_ARG',
                    'ALDOR_MACOS_CXX_COMPAT_FLAG',
                    'ALDOR_MACOS_SDK', 'ALDOR_CALLING_CONVENTION',
                    'ALDOR_BOX_REP_ID', 'UNICL', 'ALDOR_UNICL_CC', 'ALDOR_UNICL_LINK')})


def snapshot(root, src):
    result = input_snapshot(root, src)
    products = set()
    for name in ('bin', 'include', 'lib', 'toolbin', 'share'):
        directory = root/name
        if not directory.is_dir():
            raise ValueError('missing installation directory: '+str(directory))
        products.update(directory.rglob('*'))
    for required in ('bin/aldor', 'lib/libascomp.a', 'lib/libfoam.a', 'toolbin/testaldor'):
        if not (root/required).is_file():
            raise ValueError('missing required build product: '+required)
    result['products'] = inventory(root, products)
    return result


def compare(expected, current, products=True):
    failures = []
    if expected.get('schema') != 1:
        return ['unsupported build identity schema']
    if not os.path.samefile(expected['source_directory'], current['source_directory']):
        failures.append('source directory differs')
    # A documentation-only commit may change HEAD without changing distro.
    # Keep both revisions in evidence, but require exact source/product inputs.
    if expected['profile'] != current['profile']:
        failures.append('build profile differs')
    if expected.get('toolchain') != current['toolchain']:
        failures.append('compiler toolchain differs')
    if expected.get('options') != current['options']:
        failures.append('effective build options differ')
    for kind in (('source', 'products') if products else ('source',)):
        old, new = expected[kind], current[kind]
        for path in sorted(set(old) | set(new)):
            if old.get(path) != new.get(path):
                failures.append(kind+' differs: '+path)
    return failures


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('operation', choices=('start', 'seal', 'verify'))
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    ap.add_argument('--started-source', action='store_true',
                    help='require unchanged inputs captured before compilation')
    args = ap.parse_args()
    root, src = args.build_root.resolve(), args.source_root.resolve()
    path = root/'.aldor-build-identity.json'
    start_path = root/'.aldor-build-source-start.json'
    try:
        current = input_snapshot(root, src) if args.operation == 'start' else snapshot(root, src)
        if args.operation == 'start': path = start_path
        if args.operation in ('start', 'seal'):
            if args.operation == 'seal' and args.started_source:
                failures = compare(json.loads(start_path.read_text()), current, products=False)
                if failures:
                    raise ValueError('Inputs changed during build:\n'+'\n'.join(failures[:30]))
            temporary = path.with_name(path.name+'.tmp.'+str(os.getpid()))
            temporary.write_text(json.dumps(current, sort_keys=True, indent=2)+'\n')
            temporary.replace(path)
        else:
            failures = compare(json.loads(path.read_text()), current)
            if failures:
                raise ValueError('\n'.join(failures[:30]))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print('Build identity '+args.operation+' failed: '+str(error), file=sys.stderr)
        return 2
    print('Complete build identity '+args.operation+': PASS')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
