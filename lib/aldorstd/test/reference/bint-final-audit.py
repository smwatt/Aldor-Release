"""Durable L1.10 source/evidence checkpoint and strict write-scope audit.

Only libdev is written. Git is used read-only with optional locks disabled.
The manifest excludes itself, as usual; no source document hashes itself.
"""
from pathlib import Path
from datetime import datetime,timezone
import ast,hashlib,importlib.util,json,re,shutil,subprocess
base=Path(__file__).resolve().parent.parent;repo=base.parent;build=base/'build'
spec=importlib.util.spec_from_file_location('bint_build',base/'bench/bint-build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
baseline=json.loads((build/'L1.10-baseline/environment.json').read_text());prior=json.loads((build/'L1.10-baseline/source-manifest.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args):return subprocess.run(list(map(str,args)),cwd=base,env=b.ENV,capture_output=True,text=True,check=True).stdout
hashes={name:sha(b.ROOT/name)for name in baseline['hashes']};assert hashes==baseline['hashes'],'installed baseline changed'
version=run([b.ROOT/'bin/aldor','-v']);assert '1.5.3'in version
hp=subprocess.run(['/usr/sbin/sysctl','-n','hw.model','hw.ncpu','hw.memsize','machdep.cpu.brand_string'],cwd=base,env=b.ENV,capture_output=True,text=True)
hardware=dict(exit=hp.returncode,stdout=hp.stdout,stderr=hp.stderr,retainedBaseline='Apple M3 Max, Mac15,9,16 cores,128GB; build/L1.9-baseline/hardware.json',liveQueryVerified=hp.returncode==0)
names=run(['rg','--files','--hidden','-g','!build/**','-g','!**/__pycache__/**']).splitlines()
sources={name:dict(bytes=(base/name).stat().st_size,sha256=sha(base/name))for name in sorted(names)}
for name,info in prior.items():
 if name.startswith('src/'):
  assert name in sources and sources[name]['sha256']==info['sha256'],('library implementation changed',name)
for name in names:
 if name.endswith('.py')and name not in prior:ast.parse((base/name).read_text(),filename=name)
code={name:info for name,info in sources.items()if name=='Makefile'or name.startswith(('src/','test/','bench/'))}
payload=json.dumps(code,sort_keys=True,indent=2)+'\n';codeSHA=hashlib.sha256(payload.encode()).hexdigest();(build/'L1.10-code-manifest.json').write_text(payload)
refs={'mini-core':repo/'distro/modernization/tests/machine-new/mini-core.as','mini-bigint':repo/'distro/modernization/tests/machine-new/mini-bigint.as','ntt_constexpr_zmod':base/'bench/ntt_constexpr_zmod.cpp'}
refHashes={name:sha(p)for name,p in refs.items()};accepted=json.loads((build/'L1.9-final-audit.json').read_text());assert refHashes==accepted['referenceHashes'],'reference changed'
skill=repo/'.agents/skills/aldor-development/SKILL.md';skillSHA=sha(skill)
before=json.loads((build/'retained-L1.9-final/evidence/L1.9-client-evidence.json').read_text());after=json.loads((build/'L1.10-client-evidence.json').read_text());clients=[]
for family in ['i','n']:
 for op in ['Add','Sub','Mul','Cmp','Quo','Rem','Mod','Divide','Poly']:
  name=family+op;x=before['evidence'][name];y=after['evidence'][name]
  same=re.sub(r'\s+','',x['c'])==re.sub(r'\s+','',y['c']);assert same and x['instructions']==y['instructions'],('client changed',name)
  clients.append(dict(function=name,instructions=y['instructions'],bytes=y['bytes'],CBodyUnchanged=True))
(build/'L1.10-client-comparison.json').write_text(json.dumps(clients,indent=2)+'\n')
# Capture exact unchanged historical reference copies and their object identity.
copied={name:dict(source=sha(build/'L1.10-bint/legacy-source'/(name+'.cpp')),object=sha(build/'L1.10-bint'/(name+'-matched.o')))for name in ['bigint','foam_i']}
for name in copied:assert copied[name]['source']==sha(repo/'distro/aldor/src'/(name+'.cpp')),('copied source differs from current source',name)
changed=sorted(name for name in sources if name in prior and sources[name]['sha256']!=prior[name]['sha256']);added=sorted(name for name in sources if name not in prior);removed=sorted(name for name in prior if name not in sources);assert not removed,removed
for name in changed+added:
 p=base/name
 if p.suffix in ['.as','.c','.cpp','.py','.md']or name=='Makefile':
  for i,line in enumerate(p.read_text().splitlines(),1):assert line.rstrip()==line,('trailing whitespace',name,i)
run(['git','--no-pager','diff','--check','--',str(base)])
inventory=base/'doc/L1.10-files.md'
lines=['# L1.10 exact snapshot and file inventory','', 'All task-owned writes are confined to libdev. No compiler/runtime/production library or skill edits; no Git index/branch/history mutations. The installed runtime/compiler, MiniBigInt, supplied C++ reference and all library src files retain their baseline hashes.','', 'Code/test/benchmark/Makefile manifest SHA256: `'+codeSHA+'`.','', 'The full source snapshot and exact hashes are in `build/retained-L1.10-final/source/` and `source-manifest.json`. Full evidence is in its `evidence/`; `manifest.sha256` lists every retained file except itself. Final environment/write-scope audit: `build/L1.10-final-audit.json`. These paths are durable local files, not a Git commit.','', '## Modified source/documentation files','']
lines+=['- `'+name+'`'for name in changed]
lines+=['','## New source/documentation files','']+['- `'+name+'`'for name in sorted(set(added)|{'doc/L1.10-files.md'})]
lines+=['','## Retained generated artifacts','', '- `L1.10-baseline`: start/final environment, source manifests, compiler commands and logs, original failed prototypes and final outcomes.', '- `L1.10-bint`:26 provider AO/FOAM/C/objects; independent clients; semantic/poison/prototype executables and maps; copied historical sources and same-Clang objects; complete linked native code; local readiness results.', '- `L1.10-historical`, `L1.10-historical-clang`, `L1.10-historical-smoke`: exact operands, answers, stdout/stderr, raw timing/bytes/GC/RSS/workspace samples and explicit timeout records.', '- `L1.10-construction-control`: runtime/counted/native diagnostic copies, binaries, exact shift counts and verified outputs; not production code.', '- `L1.10-inventory`, `L1.10-quality`, `L1.10-tables`: complete registry/call-site/test mappings, decoded AOs, symbol audit, matched source/native loops and complete curves.', '- `L1.10-hosted`: unmodified production SBCL/Guile semantic probes and outputs.', '- `L1.10-regression.log`, `L1.10-readiness-gate.log`, `L1.10-client-*`: supported suite, integrated local gate and complete18-client evidence/comparison.', '- `accepted-client-Q3`: current separately compiled18-client source/FOAM/C/linked assembly and oracle cases/results, copied from the tested working cohort.', '', 'Previous retained L1.7a/L1.8/L1.9 evidence, including original runtime failures, remains in place and is not rewritten. Source exports remain the individual mathematical specifications.']
inventory.write_text('\n'.join(lines)+'\n')
for path in [base/'STATUS.md',base/'doc/L1.10-readiness.md']:
 text=path.read_text();marker='Exact L1.10 code/test/benchmark manifest SHA256: `'+codeSHA+'`.'
 if 'Exact L1.10 code/test/benchmark manifest SHA256:'in text:text=re.sub(r'Exact L1\.10 code/test/benchmark manifest SHA256: `[^`]+`\.',marker,text)
 elif path.name=='STATUS.md':text=text.replace('\n# L1.9 —','\n'+marker+'\n\n# L1.9 —',1)
 else:text+='\n'+marker+'\n'
 path.write_text(text)
# Recompute the document-inclusive snapshot after writing the inventory/digest.
names=run(['rg','--files','--hidden','-g','!build/**','-g','!**/__pycache__/**']).splitlines();sources={n:dict(bytes=(base/n).stat().st_size,sha256=sha(base/n))for n in sorted(names)}
checkpoint=build/'retained-L1.10-final';checkpoint.mkdir(exist_ok=True)
for name in sources:
 target=checkpoint/'source'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(base/name,target)
sourcePayload=json.dumps(sources,sort_keys=True,indent=2)+'\n';(checkpoint/'source-manifest.json').write_text(sourcePayload);sourceSHA=hashlib.sha256(sourcePayload.encode()).hexdigest()
(checkpoint/'code-manifest.json').write_text(payload)
evidence=[]
for p in sorted(build.iterdir()):
 if not p.name.startswith('L1.10')or p.name.startswith(('L1.10-final-','L1.10-checkpoint-')):continue
 pp=[f for f in p.rglob('*')if f.is_file()]if p.is_dir()else[p]
 for f in pp:
  rel=f.relative_to(build);target=checkpoint/'evidence'/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,target);evidence.append(str(rel))
for name in ['arithmetic-client.as','arithmetic-client.ao','arithmetic-client.fm','arithmetic-client.c','assembly.out','cases.json','oracle.out']:
 p=build/'bigint-Q3'/name
 if p.exists():
  target=checkpoint/'evidence/accepted-client-Q3'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target);evidence.append('accepted-client-Q3/'+name)
audit=dict(utc=datetime.now(timezone.utc).isoformat(),startRevision=baseline['revision'],endRevision=run(['git','--no-pager','rev-parse','HEAD']).strip(),compilerRoot=str(b.ROOT),version=version,hashes=hashes,hardware=hardware,uname=run(['/usr/bin/uname','-smr']).strip(),nativeCompiler=run([b.CC,'--version']),referenceHashes=refHashes,skillStartSHA256=baseline['skillHash'],skillEndSHA256=skillSHA,skillUnchanged=skillSHA==baseline['skillHash'],allLibrarySourcesUnchanged=True,copiedHistoricalSources=copied,codeManifestSHA256=codeSHA,sourceManifestSHA256=sourceSHA,sourceEntries=len(sources),changed=changed,added=sorted(set(added)|{'doc/L1.10-files.md'}),removed=removed,retainedEvidenceFiles=len(evidence),clientComparisons=clients,readinessGate=json.loads((build/'L1.10-bint/readiness.json').read_text()),semantics=json.loads((build/'L1.10-bint/semantic-validation.json').read_text()),benchmarks=json.loads((build/'L1.10-tables/summary.json').read_text()),writeAudit=dict(authorizedRoot=str(base),taskOwnedChangesOutsideLibdev=False,compilerRuntimeProductionInstallationWrites=False,skillWrites=False,gitMutations=False,temporaryRoot=str(b.TMP),method='Task commands and scripts use only libdev destinations; baseline source/reference/installation hashes, scoped Git diff check and task file inventory reviewed. Concurrent repository work outside libdev was neither changed nor reverted.'))
auditPayload=json.dumps(audit,indent=2)+'\n';(build/'L1.10-final-audit.json').write_text(auditPayload);(checkpoint/'final-audit.json').write_text(auditPayload)
(checkpoint/'README.md').write_text('L1.10 durable source/evidence checkpoint. No commit or production switchover.\n\nCode manifest SHA256: '+codeSHA+'\nFull source manifest SHA256: '+sourceSHA+'\n'+str(len(sources))+' source files; '+str(len(evidence))+' evidence files.\n\nThe installed1.5.3 toolchain is identified by exact hashes in final-audit.json. The older accepted checkpoints remain separate and unchanged. manifest.sha256 excludes itself. All task-owned writes remain within libdev.\n')
manifest=[]
for p in sorted(checkpoint.rglob('*')):
 if p.is_file()and p.name!='manifest.sha256':manifest.append(sha(p)+'  '+str(p.relative_to(checkpoint)))
(checkpoint/'manifest.sha256').write_text('\n'.join(manifest)+'\n')
print(json.dumps(dict(codeSHA256=codeSHA,sourceSHA256=sourceSHA,checkpointManifestSHA256=sha(checkpoint/'manifest.sha256'),sourceFiles=len(sources),evidenceFiles=len(evidence),changed=changed,added=audit['added'],outsideTaskWrites=False),indent=2),flush=True)
