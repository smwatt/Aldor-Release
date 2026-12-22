#!/usr/bin/env python3
# build-identity-regression.py: Missing, stale, tampered and aliased
# complete-installation identities.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Missing, stale, tampered and aliased complete-installation identities."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch


def main():
    tool = Path(sys.argv[1]).resolve()/'modernization/build-identity.py'
    spec = importlib.util.spec_from_file_location('build_identity', tool)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    checks = 0
    with tempfile.TemporaryDirectory(prefix='build-identity-') as tmp:
        out = Path(tmp)
        src, root = out/'source', out/'root'
        src.mkdir(); (src/'code.cpp').write_text('source\n')
        for name in ('bin', 'include', 'lib', 'toolbin', 'share', 'testout'):
            (root/name).mkdir(parents=True)
        for name in ('bin/aldor', 'lib/libascomp.a', 'lib/libfoam.a', 'toolbin/testaldor', 'include/foam_c.h'):
            (root/name).write_text(name+'\n')
        profile = root/'.aldor-build-profile'
        compiler = out/'toolchain-compiler'
        compiler.write_text('#!/bin/sh\necho identity-probe-compiler\n')
        compiler.chmod(0o755)
        profile_text = 'boxing=1\ncc='+str(compiler)+'\ncxx='+str(compiler)+'\n'
        profile.write_text(profile_text)
        old = module.snapshot(root, src)
        # Recognized editor buffers can appear, change and disappear without
        # changing a build input. Similar names and actual untracked inputs do
        # participate: this is not a blanket hidden/suffix exclusion.
        swap=src/'.code.cpp.swp'
        swap.write_bytes(b'b0VIM 9.1'+bytes(128))
        assert not module.compare(old,module.snapshot(root,src));checks+=1
        swap.write_bytes(b'b0VIM 9.1'+bytes(256))
        assert not module.compare(old,module.snapshot(root,src));checks+=1
        swap.unlink()
        assert not module.compare(old,module.snapshot(root,src));checks+=1
        swap.write_text('a real generated input, despite its spelling\n')
        assert module.compare(old,module.snapshot(root,src));checks+=1
        swap.unlink()
        swap.write_bytes(b'b0VIM 9.1'+bytes(128))
        link=src/'recovery-input';link.symlink_to(swap)
        assert module.compare(old,module.snapshot(root,src));checks+=1
        link.unlink()
        with patch.object(Path,'open',side_effect=FileNotFoundError()):
            assert not module.editor_recovery_file(swap);checks+=1
        with patch.object(Path,'open',side_effect=PermissionError()):
            try:module.editor_recovery_file(swap)
            except PermissionError:checks+=1
            else:raise AssertionError('non-disappearance I/O failure was hidden')
        swap.unlink()
        for name in ('generated.h','untracked.cpp','input.ao'):
            extra=src/name;extra.write_text('real input\n')
            assert module.compare(old,module.snapshot(root,src));checks+=1
            extra.unlink()
        saved = compiler.read_bytes(); compiler.write_bytes(saved+b'# changed compiler\n')
        assert module.compare(old, module.snapshot(root, src)); checks += 1
        compiler.write_bytes(saved)
        saved = os.environ.get('GLOBAL_CXXFLAGS')
        os.environ['GLOBAL_CXXFLAGS'] = 'changed build options'
        assert module.compare(old, module.snapshot(root, src)); checks += 1
        if saved is None: del os.environ['GLOBAL_CXXFLAGS']
        else: os.environ['GLOBAL_CXXFLAGS'] = saved
        assert not module.compare(old, module.snapshot(root, src)); checks += 1
        alias = out/'alias'; alias.symlink_to(src, target_is_directory=True)
        assert not module.compare(old, module.snapshot(root, alias)); checks += 1
        (root/'testout/observed.log').write_text('diagnostic')
        assert not module.compare(old, module.snapshot(root, src)); checks += 1
        for path in (src/'code.cpp', root/'bin/aldor', root/'include/foam_c.h', root/'lib/libfoam.a'):
            saved = path.read_bytes(); path.write_bytes(saved+b'changed')
            assert module.compare(old, module.snapshot(root, src)); checks += 1
            path.write_bytes(saved)
        profile.write_text('boxing=2\n')
        assert module.compare(old, module.snapshot(root, src)); checks += 1
        profile.write_text(profile_text)
        (root/'lib/unexpected.a').write_text('stale product')
        assert module.compare(old, module.snapshot(root, src)); checks += 1
        (root/'lib/unexpected.a').unlink()
        for op, expected in [('verify', 2), ('seal', 0), ('verify', 0)]:
            p = subprocess.run([sys.executable, str(tool), op, str(root), str(src)],
                               capture_output=True, text=True)
            assert p.returncode == expected, (op, p.stdout, p.stderr); checks += 1
        # The build seal must describe the inputs used BEFORE compilation,
        # rather than accepting edited source just because it exists at seal time.
        p=subprocess.run([sys.executable,str(tool),'start',str(root),str(src)],capture_output=True,text=True)
        assert p.returncode==0,(p.stdout,p.stderr);checks+=1
        original=(src/'code.cpp').read_bytes()
        (src/'code.cpp').write_bytes(original+b'edited during build\n')
        p=subprocess.run([sys.executable,str(tool),'seal',str(root),str(src),'--started-source'],capture_output=True,text=True)
        assert p.returncode==2 and 'source differs: code.cpp' in p.stderr,(p.stdout,p.stderr);checks+=1
        (src/'code.cpp').write_bytes(original)
        p=subprocess.run([sys.executable,str(tool),'seal',str(root),str(src),'--started-source'],capture_output=True,text=True)
        assert p.returncode==0,(p.stdout,p.stderr);checks+=1
        (root/'.aldor-build-source-start.json').unlink()
        p=subprocess.run([sys.executable,str(tool),'seal',str(root),str(src),'--started-source'],capture_output=True,text=True)
        assert p.returncode==2,(p.stdout,p.stderr);checks+=1
        outer = out/'outer'; outer.mkdir()
        subprocess.run(['git','init','--quiet',str(outer)],check=True,capture_output=True)
        (outer/'.gitignore').write_text('build/\n')
        exported = outer/'build/export/distro'; exported.mkdir(parents=True)
        (exported/'input.cpp').write_text('exported source\n')
        first, revision = module.source_inventory(exported)
        assert revision is None and set(first) == {'input.cpp'}; checks += 1
        (exported/'input.cpp').write_text('changed export\n')
        assert module.source_inventory(exported)[0] != first; checks += 1
        # Tracked recovery-format fixtures are real inputs. Recognition of an
        # editor format must never override the repository's explicit inventory.
        repo=out/'tracked';repo.mkdir();dist=repo/'distro';dist.mkdir()
        fixture=dist/'.fixture.swp';fixture.write_bytes(b'b0VIM 9.1'+bytes(128))
        def git(*args):
            return subprocess.run(['git','--no-pager','-c','core.hooksPath=/dev/null',
                '-c','commit.gpgsign=false','-c','user.name=Identity fixture',
                '-c','user.email=identity@example.invalid','-C',str(repo),*args],
                capture_output=True,check=True)
        git('init','--quiet');git('add','-f','distro/.fixture.swp')
        git('commit','--quiet','-m','track input fixture')
        first,_=module.source_inventory(dist)
        assert '.fixture.swp' in first;checks+=1
        fixture.write_bytes(b'b0VIM 9.1'+bytes(256))
        assert module.source_inventory(dist)[0]!=first;checks+=1
    print('Build identity: '+str(checks)+' PASS / 0 FAIL')


if __name__ == '__main__':
    main()
