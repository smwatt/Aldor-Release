# historical_reader.py: Complete source-pinned AO29 readers for historical
# rejection controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Complete source-pinned AO29 readers for historical rejection controls.

The pre-fluid performance compiler uses AO28 and is not an AO29 wire oracle.
These compiler-only roots have their own headers, tables, tools and archives;
no current library/provider is passed to an earlier compiler.
"""
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
from instruction_compilers import build_compiler, verify_compiler

REVISIONS = {'frontend': 'c221e023^', 'nonassoc': 'f048e08e^', 'builtin': 'dfb86bf8^'}


def resolve(source, candidate, kind, explicit=None):
    source,candidate=Path(source).resolve(),Path(candidate).resolve()
    repo=source.parent
    revision=subprocess.check_output(['git','-C',str(repo),'rev-parse',REVISIONS[kind]],text=True).strip()
    subprocess.run(['git','-C',str(repo),'merge-base','--is-ancestor',revision,'HEAD'],check=True,capture_output=True)
    def verify(root):
        record=verify_compiler(root,'1')
        if record.get('revision')!=revision or record.get('role')!='historical-reader':
            raise ValueError('wrong historical reader provenance: '+str(root))
        return Path(root).resolve(),record
    if explicit:
        executable=Path(explicit).resolve()
        root,record=verify(executable.parent.parent)
        if executable!=root/'bin/aldor':raise ValueError('reader is not the verified executable')
        return root,record
    cache=Path(os.environ.get('ALDOR_HISTORICAL_READERS_CACHE',candidate/'testout/historical-readers')).resolve()
    cache.mkdir(parents=True,exist_ok=True)
    with (cache/(kind+'.lock')).open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        pointer=cache/(kind+'.json')
        if pointer.is_file():
            prior=json.loads(pointer.read_text())
            if prior.get('revision')==revision:return verify(Path(prior['root']))
        destination=Path(tempfile.mkdtemp(prefix=kind+'-'+revision[:8]+'-',dir=cache))
        data=subprocess.check_output(['git','-C',str(repo),'archive',revision,'distro'])
        export=destination/'source';export.mkdir()
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            for member in archive.getmembers():
                path=Path(member.name)
                if path.is_absolute() or '..' in path.parts or not (member.isfile() or member.isdir()):
                    raise ValueError('unexpected historical source archive member')
            archive.extractall(export)
        (export/'distro/SOURCE-REVISION').write_text(revision+'\n')
        root,record=build_compiler(export/'distro',destination/'compiler','1')
        record.update(revision=revision,role='historical-reader',archive_sha256=hashlib.sha256(data).hexdigest())
        (root/'.aldor-instruction-compiler.json').write_text(json.dumps(record,indent=2)+'\n')
        root,record=verify(root)
        temp=pointer.with_suffix('.new');temp.write_text(json.dumps(dict(root=str(root),revision=revision),indent=2)+'\n');temp.replace(pointer)
        return root,record


def environment(root, current):
    env=dict(current,ALDORROOT=str(root),ALDORARGS='')
    paths=[p for p in env.get('PATH','').split(os.pathsep) if not (Path(p)/'build-fns.sh').is_file()]
    env['PATH']=os.pathsep.join([str(root/'bin'),str(root/'toolbin'),*paths])
    return env
