"""Freeze the tested libdev source/evidence and verify protected references."""
from pathlib import Path
import datetime,hashlib,json,os,shutil,subprocess

base=Path(__file__).resolve().parent.parent;repo=base.parent
work=base/'build/L1.12';dest=base/'build/retained-L1.12-final'
git='/Applications/Xcode.app/Contents/Developer/usr/bin/git'
env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(work/'tmp'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(*args):
    p=subprocess.run(list(map(str,[git,'--no-pager','-C',repo,*args])),env=env,capture_output=True,check=True)
    return p.stdout
def checked_copy(src,target):
    target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():assert sha(src)==sha(target),('Frozen destination differs',target)
    else:shutil.copy2(src,target)
    return dict(sha256=sha(src),bytes=src.stat().st_size)

result=json.loads((work/'regression-final-result.json').read_text());assert result['exit']==0
clients=json.loads((work/'clients-comparison.json').read_text())
assert len(clients)==18 and all(r['before']==r['after']for r in clients)
e=json.loads((work/'environment.json').read_text());root=Path(e['root'])
for n,h in e['hashes'].items():assert sha(root/n)==h
for n,h in e['gmpHashes'].items():assert sha(Path(e['gmpRoot'])/n)==h
skill=repo/'.agents/skills/aldor-development/SKILL.md';assert sha(skill)==e['skillSHA256']
experiment=base/'experiments/classical-multiplication'
original=json.loads((work/'experiment-manifest.json').read_text())
assert{str(p.relative_to(experiment)):sha(p)for p in experiment.rglob('*')if p.is_file()}==original
checkpoint=base/'build/retained-L1.11-final'
frozen=0
for line in(checkpoint/'manifest.sha256').read_text().splitlines():
    h,n=line.split('  ',1);assert sha(checkpoint/n)==h;frozen+=1
assert frozen==2601
commit='a0b491bb8382c3521caec7f088ed8734bc4604bc'
assert run('cat-file','-t',commit).strip()==b'commit'
published=0
for row in run('ls-tree','-rz',commit,'--','libdev').split(b'\0'):
    if not row:continue
    fields,name=row.split(b'\t');mode,kind,oid=fields.split();assert kind==b'blob'
    p=base/'build/L1.11-publication/tree'/name.decode();data=p.read_bytes()
    assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==oid.decode(),name
    published+=1
references={}
for n in ['distro/modernization/tests/machine-new/mini-core.as','distro/modernization/tests/machine-new/mini-bigint.as']:
    data=(repo/n).read_bytes();assert data==run('show',commit+':'+n);references[n]=hashlib.sha256(data).hexdigest()
old=json.loads((checkpoint/'source-manifest.json').read_text())
cpp='bench/ntt_constexpr_zmod.cpp';assert sha(base/cpp)==old[cpp]['sha256'];references['libdev/'+cpp]=sha(base/cpp)
srcChanges=[]
for n,h in e['source'].items():
    if sha(base/n)!=h:srcChanges.append(n)
assert sorted(srcChanges)==['src/digit-arithmetic.as','src/integer-core.as'],srcChanges
run('diff','--check','--','libdev')

owned=['AGENTS.md','STATUS.md','Makefile','src/digit-arithmetic.as','src/integer-core.as',
       'bench/algorithm-client.as','bench/radix-bench.as','test/digit-check.py','test/digit-quality.py',
       'test/karatsuba-check.py','test/radix-check.py',
       *[str(p.relative_to(base))for folder,pattern in [('test','l1.12-*.py'),('bench','l1.12-*'),('doc','L1.12-*')]for p in(base/folder).glob(pattern)],
       'doc/Integer.md']
owned=sorted(set(owned));assert all((base/n).is_file()for n in owned)
audit=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    publishedCommit=commit,publishedTreeBlobsVerified=published,frozenCheckpointHashesVerified=frozen,
    independentExperimentFilesVerified=len(original),compilerAndRuntimeHashesUnchanged=True,
    gmpHashesUnchanged=True,skillHashUnchanged=True,references=references,
    sourceChanges=srcChanges,taskOwnedSourceFiles=owned,
    finalRepositoryHead=run('rev-parse','HEAD').decode().strip(),
    activeBranch=run('rev-parse','--symbolic-full-name','HEAD').decode().strip(),
    repositoryHeadQualification='Other sessions may commit compiler work. The source-manifest, not HEAD, identifies this uncommitted libdev implementation.',
    taskOwnedWriteAudit='Only libdev source/docs/tests/bench and libdev/build artifacts/temp/cache were written. No Git mutation, compiler/runtime/production/skill/install/experiment changes, publication or integration.',
    allTaskOwnedWritesConfinedToLibdev=True,regression=result)
(work/'final-audit.json').write_text(json.dumps(audit,indent=2)+'\n')

sources={}
for n in ['AGENTS.md','STATUS.md','Makefile','PUBLICATION.md']:
    if(base/n).is_file():sources[n]=checked_copy(base/n,dest/'source'/n)
for folder in ['src','test','bench','doc']:
    for p in sorted((base/folder).rglob('*')):
        if not p.is_file()or'__pycache__'in p.parts:continue
        n=str(p.relative_to(base));sources[n]=checked_copy(p,dest/'source'/n)
(dest/'source-manifest.json').write_text(json.dumps(sources,sort_keys=True,indent=2)+'\n')
evidence={}
for p in sorted(work.rglob('*')):
    if not p.is_file()or'tmp'in p.relative_to(work).parts:continue
    n=Path('L1.12')/p.relative_to(work);evidence[str(n)]=checked_copy(p,dest/'evidence'/n)
extras=['L1.12-client-evidence.json','L1.12-client-excerpts.md','L1.12-radix-code.json',
        'digit-results.json','digit-results-L1.12-before.json','karatsuba-results.json','hybrid-results.json',
        'ntt-results.json','ntt-transform-results.json','division-results.json','reciprocal-results.json',
        'reciprocal-ntt-results.json','reciprocal-hybrid-results.json','modular-results.json',
        'bigint-results.json','supported-results.json','storage-results.json','radix-results.json']
for n in extras:
    p=base/'build'/n
    if p.is_file():evidence[n]=checked_copy(p,dest/'evidence'/n)
for folder in ['bigint-Q3','radix-bench-L1.12','L1.11-baseline']:
    for p in sorted((base/'build'/folder).rglob('*')):
        if not p.is_file():continue
        n=Path(folder)/p.relative_to(base/'build'/folder);evidence[str(n)]=checked_copy(p,dest/'evidence'/n)
(dest/'evidence-manifest.json').write_text(json.dumps(evidence,sort_keys=True,indent=2)+'\n')
files=sorted(p for p in dest.rglob('*')if p.is_file()and p.name!='manifest.sha256')
(dest/'manifest.sha256').write_text(''.join(sha(p)+'  '+str(p.relative_to(dest))+'\n'for p in files))
print('PASS final write/preservation audit;',len(owned),'task source files;',published,'publication blobs;',len(sources),'source snapshot files;',len(evidence),'evidence files')
print('Source manifest SHA256',sha(dest/'source-manifest.json'))
print('All task-owned changes confined to libdev; no Git mutation or publication')
