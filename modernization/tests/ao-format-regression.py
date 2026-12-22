#!/usr/bin/env python3
# ao-format-regression.py: Required version 29 section storage and
# integration acceptance.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Required version 29 section storage and integration acceptance."""
import argparse,json,os,shlex,subprocess,tempfile,struct,zlib
from pathlib import Path

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path); ap.add_argument('source_root',type=Path)
    a=ap.parse_args(); root=a.build_root.resolve(); src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='ao-format-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root)); results={}; commands=[]
    def run(label,argv):
        p=subprocess.run(list(map(str,argv)),cwd=out,env=env,capture_output=True,text=True,timeout=120)
        (out/(label+'.out')).write_text(p.stdout); (out/(label+'.err')).write_text(p.stderr)
        commands.append(dict(argv=list(map(str,argv)),returncode=p.returncode)); return p
    def check(name,b,count=1):results[name]=dict(passed=count if b else 0,failed=0 if b else 1,skipped=0)
    p=run('compile',shlex.split(os.environ.get('HOST_CXX','c++'))+['-std=c++20','-Wall','-Wextra','-pedantic','-I'+str(src/'aldor/src'),src/'modernization/tests/ao-format.cpp','-lz','-o',out/'test'])
    check('transport-build',p.returncode==0)
    if p.returncode==0:
        p=run('transport',[out/'test']); check('transport-assertions',p.returncode==0 and p.stdout.strip().isdigit(),int(p.stdout.strip()) if p.stdout.strip().isdigit() else 1)
    (out/'smoke.fm').write_bytes((src/'modernization/tests/backend-smoke-arithmetic.fm').read_bytes())
    aldor=root/'bin/aldor'
    p=run('write',[aldor,'-Fao','smoke.fm']);check('write',p.returncode==0)
    if p.returncode==0:
        data=(out/'smoke.ao').read_bytes();check('envelope',data[:10]==b'ALDOAO\x02\x00\x12\x01')
        p=run('write-again',[aldor,'-Fao','smoke.fm']);check('deterministic',p.returncode==0 and (out/'smoke.ao').read_bytes()==data)
        for label,flags in [('read',['-Ffm=decoded.fm']),('interpreter',['-Ginterp'])]:
            p=run(label,[aldor,*flags,'smoke.ao']);check(label,p.returncode==0 and 'Program fault' not in p.stdout+p.stderr)
        # Build the same unit with codec 0, preserving every decoded byte.
        header=bytearray(data[8:536]); payload=bytearray(); count=int.from_bytes(header[6:8],'little')
        for i in range(count):
            p=16+i*32; codec=header[p+1]
            offset,stored,raw=struct.unpack_from('<QQQ',header,p+4)
            block=data[8+offset:8+offset+stored]
            if codec:block=zlib.decompress(block)
            check('section-equivalence-'+str(i),len(block)==raw and zlib.crc32(block)==int.from_bytes(header[p+28:p+32],'little'))
            header[p+1]=0; struct.pack_into('<QQQ',header,p+4,528+len(payload),len(block),len(block));payload.extend(block)
        (out/'raw.ao').write_bytes(data[:8]+header+payload)
        p=run('raw-read',[aldor,'-Ffm=raw.fm','raw.ao']);check('raw-read',p.returncode==0 and (out/'raw.fm').read_bytes()==(out/'decoded.fm').read_bytes())
        (out/'smoke.ao').write_bytes(data[:8]+header+payload)
        p=run('raw-interpreter',[aldor,'-Ginterp','smoke.ao']);check('raw-interpreter',p.returncode==0 and 'Program fault' not in p.stdout+p.stderr)
        (out/'smoke.ao').write_bytes(data)
        # Corruption in the FOAM section must be diagnosed by the production reader.
        for i in range(count):
            p=24+i*32
            if data[p]!=1:continue
            offset,stored,raw=struct.unpack_from('<QQQ',data,p+4)
            changed=bytearray(data);changed[8+offset+stored//2]^=128
            (out/'bad.ao').write_bytes(changed)
            p=run('corrupt-foam',[aldor,'-Ffm=bad.fm','bad.ao'])
            check('corrupt-foam',p.returncode==1 and 'Fatal Error' in p.stdout+p.stderr and 'Program fault' not in p.stdout+p.stderr)
            break
        for label,changed in [('truncated',data[:-1]),('old-envelope',data[:6]+b'\x01'+data[7:]),('bad-magic',data[:8]+b'\x11'+data[9:]),('bad-version',data[:10]+b'\x1c'+data[11:])]:
            (out/'bad.ao').write_bytes(changed)
            p=run(label,[aldor,'-Ffm=bad.fm','bad.ao']);check(label,p.returncode==1 and 'Fatal Error' in p.stdout+p.stderr and 'Program fault' not in p.stdout+p.stderr)
    # The real reference-liveness unit has empty symbol/type payloads. In a
    # GCC UBSan compiler this exposed fwrite(nullptr,1,0), not an AO mismatch.
    (out/'empty-section.fm').write_bytes((src/'modernization/tests/foam-arr-rec-reference-liveness.fm').read_bytes())
    p=run('empty-section-write',[aldor,'-Q0','-Fao=empty-section.ao','empty-section.fm'])
    okay=p.returncode==0 and not p.stdout+p.stderr and (out/'empty-section.ao').is_file()
    check('empty-section-write',okay)
    if okay:
        data=(out/'empty-section.ao').read_bytes()
        directory=data[8:]
        nsections=int.from_bytes(directory[6:8],'little')
        empty=[i for i in range(nsections) if struct.unpack_from('<QQQ',directory,16+i*32+4)[2]==0]
        check('real-empty-section-observed',bool(empty))
        p=run('empty-section-read',[aldor,'-Q0','-Ffm=empty-section-read.fm','empty-section.ao'])
        check('empty-section-read',p.returncode==0 and not p.stdout+p.stderr and
              (out/'empty-section-read.fm').read_text().lstrip().startswith('(Unit'))
    helper=out/'declaration-usage'
    p=run('declaration-build',shlex.split(os.environ.get('HOST_CXX','c++'))+
          ['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),
           src/'modernization/tests/foam-declaration-usage.cpp',root/'lib/libascomp.a',
           '-lm','-lz','-o',helper])
    check('declaration-build',p.returncode==0)
    if p.returncode==0:
        p=run('declaration-valid-kinds',[helper])
        check('declaration-valid-kinds',p.returncode==0 and p.stdout.strip().isdigit(),
              int(p.stdout.strip()) if p.stdout.strip().isdigit() else 1)
        declaration_limit=int(p.stdout.strip()) if p.returncode==0 and p.stdout.strip().isdigit() else None
        for mode in ('read','write','print'):
            for value in ((declaration_limit,72,255) if declaration_limit is not None else ()):
                p=run(f'declaration-{mode}-{value}',[helper,mode,value])
                check(f'declaration-{mode}-{value}',p.returncode==1 and
                      'invalid FOAM declaration usage' in p.stdout+p.stderr and
                      'Program fault' not in p.stdout+p.stderr)
    for kind in ('Rec','Bool','NotADeclarationKind'):
        (out/'invalid-decl.fm').write_text('(Unit (DFmt (DDecl '+kind+')) (DDef))')
        p=run('declaration-text-'+kind,[aldor,'-Q0','-Fao','-Ffm=invalid-decl-output.fm','invalid-decl.fm'])
        check('declaration-text-'+kind,p.returncode==1 and 'Fatal Error' in p.stdout+p.stderr
              and 'Program fault' not in p.stdout+p.stderr)
    report=dict(results=results,commands=commands,artifact_dir=str(out)); encoded=json.dumps(report,indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={k:sum(r[v] for r in results.values()) for k,v in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped')]}
    print('AO format: '+' '.join(f'{k}={v}' for k,v in totals.items()));print('Artifacts: '+str(out));return int(bool(totals['FAIL']))
if __name__=='__main__':raise SystemExit(main())
