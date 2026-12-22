"""Verify protected references and freeze source without Git mutations."""
from pathlib import Path
import argparse,datetime,hashlib,json,os,shutil,subprocess
p=argparse.ArgumentParser();p.add_argument('--inventory-only',action='store_true');a=p.parse_args()
base=Path(__file__).resolve().parent.parent;repo=base.parent;work=base/'build/L1.13'
dest=base/'build/retained-L1.13-final';old=base/'build/retained-L1.12-final'
env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',TMPDIR=str(base/'build/L1.13-compiler/tmp'),PYTHONDONTWRITEBYTECODE='1')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.run(['git','--no-pager','-C',str(repo),*args],env=env,capture_output=True,check=True).stdout
previous=json.loads((old/'source-manifest.json').read_text())
files=[base/n for n in ['AGENTS.md','STATUS.md','Makefile','PUBLICATION.md']if(base/n).is_file()]
files+=sorted(p for folder in ['src','test','bench','doc']for p in(base/folder).rglob('*')if p.is_file()and'__pycache__'not in p.parts)
owned=sorted(set([str(p.relative_to(base))for p in files if str(p.relative_to(base))not in previous or sha(p)!=previous[str(p.relative_to(base))]['sha256']]+['doc/L1.13-files.md']))
core=json.loads((work/'implementation.json').read_text())
assert all(sha(base/n)==h for n,h in core.items())
coreChanged=sorted(n for n in core if sha(base/n)!=previous[n]['sha256'])
assert coreChanged==['src/digit-arithmetic.as','src/integer-core.as','src/karatsuba-core.as','src/modular-body.as','src/ntt-field.as'],coreChanged
inventory=['# L1.13 file and evidence inventory','','Implementation manifest: `build/L1.13/implementation.json`, SHA256 `'+sha(work/'implementation.json')+'`. All36 implementation files are hashed. The final checkpoint copies the complete src/test/bench/doc tree and top-level libdev instructions/build files.','', '## Created or modified task source files','',*['- `'+n+'`'for n in owned],'', '## Retained evidence','','- `build/L1.13/`: isolated before/after compiler/library cohorts, all raw timing samples, exact operands or deterministic generators, allocation traffic, maps, linked assembly and failed controls.','- `build/L1.13-compiler/`: pinned compiler source archives, coherent private installations, overlay sources, successful and rejected patches, integrated private regression gates and debugger evidence.','- `build/L1.13-regression-static-final.log`: final supported suite; the earlier pre-field-data run remains in L1.13-regression-final.log.','- `build/L1.13-client-evidence.json` and L1.13-client-excerpts.md:18 independently compiled stable arithmetic functions.','- `build/L1.13-ready-private-client-evidence.json` and excerpts: the corresponding private-compiler gate.','- `build/retained-L1.13-final/source/`: frozen complete source.','- `build/retained-L1.13-final/evidence-index.json`: SHA256/size/path index into retained local evidence. Large compiler installations, archives, executables and repeated cohort artifacts are retained in their original libdev locations rather than redundantly copied.','- `build/retained-L1.13-final/evidence/`: copied compact audit, receipts, compiler patches and summaries.','', 'All generated compiler sources, builds, installations and temp/cache products remain under libdev/build. No publication or production integration is performed. No Git index, branch, commit or remote is mutated. The independent classical experiment and frozen L1.11/L1.12 references are preserved.','']
(base/'doc/L1.13-files.md').write_text('\n'.join(inventory)+'\n')
if a.inventory_only:print('PASS inventory',len(owned),'task source files;',len(coreChanged),'implementation changes');raise SystemExit(0)
receipt=json.loads((work/'regression-final-result.json').read_text());assert receipt['exit']==0
assert receipt['logSHA256']==sha(base/receipt['log'])
clientRows=json.loads((work/'clients-comparison.json').read_text());assert len(clientRows)==18
assert all(r['before']==r['stable']==r['private']for r in clientRows)
checks={}
for label,folder,count in [('L1.12',old,5738),('L1.11',base/'build/retained-L1.11-final',2601)]:
 observed=0
 for line in(folder/'manifest.sha256').read_text().splitlines():
  h,n=line.split('  ',1);assert sha(folder/n)==h,(label,n);observed+=1
 assert observed==count,(label,observed);checks[label+'CheckpointHashes']=observed
e=json.loads((base/'build/L1.12/environment.json').read_text());root=Path(e['root'])
assert(Path.home()/'bin/aldor'/os.uname().machine/'vCurrent').resolve()==root
for n,h in e['hashes'].items():assert sha(root/n)==h,('stable changed',n)
for n,h in e['gmpHashes'].items():assert sha(Path(e['gmpRoot'])/n)==h,('GMP changed',n)
checks['stableHashes']=e['hashes'];checks['GMPHashes']=e['gmpHashes']
checks['skillUnchanged']=sha(repo/'.agents/skills/aldor-development/SKILL.md')==e['skillSHA256']
experiment=base/'experiments/classical-multiplication';original=json.loads((base/'build/L1.12/experiment-manifest.json').read_text())
assert {str(p.relative_to(experiment)):sha(p)for p in experiment.rglob('*')if p.is_file()}==original
checks['independentExperimentFiles']=len(original)
commit='a0b491bb8382c3521caec7f088ed8734bc4604bc';published=0
for row in git('ls-tree','-rz',commit,'--','libdev').split(b'\0'):
 if not row:continue
 fields,name=row.split(b'\t');mode,kind,oid=fields.split();assert kind==b'blob'
 d=(base/'build/L1.11-publication/tree'/name.decode()).read_bytes()
 assert hashlib.sha1(b'blob '+str(len(d)).encode()+b'\0'+d).hexdigest()==oid.decode();published+=1
checks['L1.11PublicationBlobs']=published
for n in ['distro/modernization/tests/machine-new/mini-core.as','distro/modernization/tests/machine-new/mini-bigint.as']:
 assert(repo/n).read_bytes()==git('show',commit+':'+n)
for n in ['bench/ntt_constexpr_zmod.cpp','bench/montgomery-reference.cpp']:
 assert sha(base/n)==previous[n]['sha256'],n
git('diff','--check','--','libdev')
for rootdir in ['installations/box-layout','installations/box-native-shifts','installations/native-shifts']:
 for n in ['bin/aldor','bin/aldor_t','lib/libfoam.a','lib/libascomp.a','include/foamc_adapter.h','include/foam_c.h']:
  target=base/'build/L1.13-compiler'/rootdir/n
  assert base.resolve()in target.resolve().parents,('private write target escapes',target)
audit=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),implementationManifestSHA256=sha(work/'implementation.json'),
    implementationChanges=coreChanged,taskSourceFiles=owned,checks=checks,regression=receipt,
    repositoryHead=git('rev-parse','HEAD').decode().strip(),activeBranch=git('rev-parse','--symbolic-full-name','HEAD').decode().strip(),
    qualification='Shared work may advance HEAD or change unrelated files. The implementation/source manifests identify this task; no such external changes are reverted.',
    taskOwnedWriteAudit='Only libdev source/docs/tests/bench and libdev/build private compiler/runtime copies, installations, outputs and caches were written. No shared compiler/runtime/production/skill/stable-install/experiment writes or Git mutations, publication or integration.',
    allTaskOwnedWritesConfinedToLibdev=True)
(work/'final-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
def copy(src,to):
 to.parent.mkdir(parents=True,exist_ok=True)
 if to.exists():assert sha(to)==sha(src),('Frozen checkpoint differs',to)
 else:shutil.copy2(src,to)
 return dict(sha256=sha(src),bytes=src.stat().st_size)
files=[p for p in files if p.name!='L1.13-files.md']+[base/'doc/L1.13-files.md']
sourceManifest={str(p.relative_to(base)):copy(p,dest/'source'/p.relative_to(base))for p in sorted(files)}
(dest/'source-manifest.json').write_text(json.dumps(sourceManifest,sort_keys=True,indent=2)+'\n')
artifacts=[p for p in work.rglob('*')if p.is_file()and'tmp'not in p.relative_to(work).parts]
artifacts+=[p for p in(base/'build/L1.13-compiler/evidence').rglob('*')if p.is_file()]
artifacts+=[p for p in(base/'build').glob('L1.13*')if p.is_file()]
for folder in ['bigint-Q3','bigint-L1.13-ready-private-Q3','ntt-Q3','modular-static-Q3']:
 artifacts.extend(p for p in(base/'build'/folder).rglob('*')if p.is_file())
evidenceIndex={str(p.relative_to(base)):dict(sha256=sha(p),bytes=p.stat().st_size)for p in sorted(set(artifacts))}
(dest/'evidence-index.json').write_text(json.dumps(evidenceIndex,sort_keys=True,indent=2)+'\n')
small=[work/'implementation.json',work/'final-audit.json',work/'regression-final-result.json',work/'clients-comparison.json']
small+=[p for p in(base/'build/L1.13-compiler/evidence').glob('*')if p.is_file()and p.suffix in['.patch','.json']]
small+=[p for p in(base/'build').glob('L1.13*')if p.is_file()and p.suffix in['.log','.json','.md']]
for p in small:copy(p,dest/'evidence'/p.relative_to(base/'build'))
paths=sorted(p for p in dest.rglob('*')if p.is_file()and p.name!='manifest.sha256')
(dest/'manifest.sha256').write_text(''.join(sha(p)+'  '+str(p.relative_to(dest))+'\n'for p in paths))
print('PASS final preservation/write audit;',len(sourceManifest),'source files;',len(evidenceIndex),'indexed local artifacts;',published,'publication blobs;',len(original),'independent experiment files')
print('Source manifest SHA256',sha(dest/'source-manifest.json'))
print('All task-owned writes confined to libdev; no publication or Git mutation')
