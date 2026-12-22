"""Durable local checkpoint; no writes or Git mutations outside libdev."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,shutil,subprocess,ast,re
base=Path(__file__).resolve().parent.parent;build=base/'build';repo=base.parent
spec=importlib.util.spec_from_file_location('rb',base/'test/replacement-build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
prior=json.loads((build/'L1.11-baseline/source-manifest.json').read_text());env0=json.loads((build/'L1.11-baseline/environment.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args,required=True):
 p=subprocess.run(list(map(str,args)),cwd=base,env=b.ENV,text=True,capture_output=True,timeout=120)
 if required:assert p.returncode==0,(args,p.returncode,p.stderr)
 return dict(exit=p.returncode,stdout=p.stdout,stderr=p.stderr)
hashes={n:sha(b.ROOT/n)for n in env0['hashes']};assert hashes==env0['hashes']
version=run([b.ROOT/'bin/aldor','-v']);assert'1.5.3'in version['stdout']+version['stderr']
# The accepted archive is verified, never rewritten.
old=build/'retained-L1.10-final';assert sha(old/'manifest.sha256')==env0['retainedL110ManifestSHA256']
verifiedOld=0
for line in (old/'manifest.sha256').read_text().splitlines():
 digest,name=line.split('  ',1);assert sha(old/name)==digest,('accepted evidence changed',name);verifiedOld+=1
accepted=json.loads((old/'final-audit.json').read_text());refs={'mini-core':repo/'distro/modernization/tests/machine-new/mini-core.as','mini-bigint':repo/'distro/modernization/tests/machine-new/mini-bigint.as','ntt_constexpr_zmod':base/'bench/ntt_constexpr_zmod.cpp'}
refHashes={n:sha(p)for n,p in refs.items()};assert refHashes==accepted['referenceHashes']
allNames=run(['rg','--files','--hidden','-g','!build/**','-g','!**/__pycache__/**'])['stdout'].splitlines()
ownedNew=lambda n:n in ['src/integer-float.as','src/bint-compatibility.as']or n.startswith(('test/replacement-','test/bits-','bench/replacement-','doc/L1.11-'))
names=[n for n in allNames if n in prior or ownedNew(n)];concurrentExcluded=sorted(set(allNames)-set(names));sources={n:dict(bytes=(base/n).stat().st_size,sha256=sha(base/n))for n in sorted(names)}
modified=sorted(n for n in sources if n in prior and sources[n]['sha256']!=prior[n]['sha256']);added=sorted(n for n in sources if n not in prior);removed=sorted(set(prior)-set(sources));assert not removed,removed
allowedSource={'src/digit-arithmetic.as','src/integer-core.as','src/integer-rep.as','src/new-integer.as','src/number-scan.as'}
assert all(n in allowedSource for n in modified if n.startswith('src/'))
for n in modified+added:
 p=base/n;assert p.resolve().is_relative_to(base.resolve()),n
 if p.suffix=='.py':ast.parse(p.read_text(),filename=n)
 if p.suffix in ['.as','.fm','.c','.py','.md']or n=='Makefile':
  for i,line in enumerate(p.read_text().splitlines(),1):assert line.rstrip()==line,('trailing whitespace',n,i)
check=run(['git','--no-pager','diff','--check','--',str(base)]);(build/'L1.11-baseline/final-diff-check.json').write_text(json.dumps(check,indent=2)+'\n')
code={n:v for n,v in sources.items()if n=='Makefile'or n.startswith(('src/','test/','bench/'))};codePayload=json.dumps(code,sort_keys=True,indent=2)+'\n';codeSHA=hashlib.sha256(codePayload.encode()).hexdigest()
files=base/'doc/L1.11-files.md';lines=['# L1.11 exact snapshot and file inventory','', 'All task-owned changes are confined to libdev. No compiler/runtime/production library/shared skill/installation edit, Git staging/history/branch mutation or production switchover. Other repository activity was not reverted. Concurrent libdev/experiments work is excluded from this task snapshot and preserved in place.','', 'Exact code/test/benchmark/Makefile manifest SHA256: `'+codeSHA+'`.','', 'Full source/evidence checkpoint: `build/retained-L1.11-final/`. Its source-manifest.json records every tested baseline/task source/document hash; code-manifest.json records the tested implementation and local gates; manifest.sha256 records every retained file except itself. final-audit.json identifies the runtime/toolchain, references, executed gates, and write audit. No Git checkpoint was created.','', '## Modified files','']+['- `'+n+'`'for n in modified]+['','## New files','']+['- `'+n+'`'for n in sorted(set(added)|{'doc/L1.11-files.md'})]+['','## Retained evidence','', '- L1.11-baseline: exact installation/hash baseline, initial222-entry manifest, commands/logs, broad and narrow regression logs, expected failures, raw source/caller audits and final gate results.', '- L1.11-Q3/Q0/noinline:28 provider source/AO/FOAM/C/objects per configuration; raw/native FP entry; independent existing FOAM client; actual sign/U16 FOAM->AO->C constants; broad legacy traps; provider/GC/error results and maps; bits clients/value/error/allocation controls.', '- L1.11-quality:84 actual AO decodes, source/object/import/linked-member closure, disposal lowering reproducer, complete native excerpts,59-operation disposition and18-client comparison.', '- L1.11-bench-*: all measured samples, byte/object/GC/RSS information, full linked assembly and source copies for final cohorts. Earlier variants are retained even when their GC distributions are unfavorable.', '- L1.11-packing-lowering: one-line source variants, recompiled dependent cohorts, optimized FOAM/C and linked native code; literal/resolved-factor timings with GC-conditioned samples explicit.', '- L1.11-literal-global-referral and Q3/replacement-entry-packed-original.*: exact unmodified failing sources/AO/C/diagnostics for static BInt globals and nested packed foreign calls.', '- accepted-client-current: current18-client source/AO/FOAM/C/assembly and public arithmetic oracle data. Full annotated current-client evidence is also retained.', '', 'Accepted L1.10 archive and all original references are hash-verified unchanged. Prior runtime failure evidence is retained, not relabeled as repaired.']
files.write_text('\n'.join(lines)+'\n')
for path in [base/'STATUS.md',base/'doc/L1.11-validation.md']:
 s=path.read_text();s=re.sub(r'\nExact L1\.11 code/test/benchmark manifest SHA256: `[^`]+`\.\n','\n',s);s+='\nExact L1.11 code/test/benchmark manifest SHA256: `'+codeSHA+'`.\n';path.write_text(s)
allNames=run(['rg','--files','--hidden','-g','!build/**','-g','!**/__pycache__/**'])['stdout'].splitlines()
ownedNew=lambda n:n in ['src/integer-float.as','src/bint-compatibility.as']or n.startswith(('test/replacement-','test/bits-','bench/replacement-','doc/L1.11-'))
names=[n for n in allNames if n in prior or ownedNew(n)];concurrentExcluded=sorted(set(allNames)-set(names));sources={n:dict(bytes=(base/n).stat().st_size,sha256=sha(base/n))for n in sorted(names)}
checkpoint=build/'retained-L1.11-final';checkpoint.mkdir(exist_ok=True)
for n in sources:
 target=checkpoint/'source'/n;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(base/n,target)
sourcePayload=json.dumps(sources,sort_keys=True,indent=2)+'\n';sourceSHA=hashlib.sha256(sourcePayload.encode()).hexdigest();(checkpoint/'source-manifest.json').write_text(sourcePayload);(checkpoint/'code-manifest.json').write_text(codePayload)
evidence=[]
for p in sorted(build.iterdir()):
 if not p.name.startswith('L1.11')or p.name.startswith('L1.11-final-'):continue
 for f in sorted(p.rglob('*'))if p.is_dir()else[p]:
  if not f.is_file():continue
  rel=f.relative_to(build);target=checkpoint/'evidence'/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,target);evidence.append(str(rel))
for n in ['arithmetic-client.as','arithmetic-client.ao','arithmetic-client.fm','arithmetic-client.c','assembly.out','cases.json','oracle.out']:
 p=build/'bigint-Q3'/n;target=checkpoint/'evidence/accepted-client-current'/n;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target);evidence.append('accepted-client-current/'+n)
skill=repo/'.agents/skills/aldor-development/SKILL.md';audit=dict(utc=datetime.now(timezone.utc).isoformat(),startRevision=env0['revision'],endRevision=run(['git','--no-pager','rev-parse','HEAD'])['stdout'].strip(),branch=run(['git','--no-pager','symbolic-ref','--short','HEAD'],False),compilerRoot=str(b.ROOT),version=version,hashes=hashes,additionalInstalledHeaderHashes={str(p.relative_to(b.ROOT)):sha(p)for p in sorted((b.ROOT/'include').glob('*.h'))},nativeCompiler=run([b.CC,'--version']),nativeCxxCompiler=run([b.CC+'++','--version']),uname=run(['/usr/bin/uname','-smr']),hardware=run(['/usr/sbin/sysctl','-n','hw.model','hw.ncpu','hw.memsize','machdep.cpu.brand_string'],False),os=run(['/usr/bin/sw_vers'],False),referenceHashes=refHashes,verifiedAcceptedL110Files=verifiedOld,skillStartSHA256=env0['skillSHA256'],skillEndSHA256=sha(skill),skillUnchanged=env0['skillSHA256']==sha(skill),codeManifestSHA256=codeSHA,sourceManifestSHA256=sourceSHA,sourceEntries=len(sources),modified=modified,added=sorted(set(added)|{'doc/L1.11-files.md'}),removed=removed,evidenceFiles=len(evidence),concurrentLibdevPathsExcluded=concurrentExcluded,broadRegression=dict(exit=0,log='L1.11-regression-final.log',lines=len((build/'L1.11-regression-final.log').read_text().splitlines())),narrowArchitectureLog='L1.11-arithmetic-final.log',readiness=json.loads((build/'L1.11-baseline/readiness.json').read_text()),compiledAODecodes=len(json.loads((build/'L1.11-quality/dependencies.json').read_text())),clientComparison=json.loads((build/'L1.11-quality/clients-comparison.json').read_text()),remainingBlockers=['full Q0/noinline cold bootstrap','production carrier/ABI/disposal integration','global float service selection/interpreter/hosted transitions','retained GC/runtime referrals'],writeAudit=dict(authorizedRoot=str(base),taskOwnedChangesOutsideLibdev=False,compilerRuntimeProductionInstallationWrites=False,skillWrites=False,gitMutations=False,githubActionsUsed=False,temporaryRoot=str(b.TMP),method='Reviewed task commands/script destinations; all generated and copied files use libdev paths; source/reference/installation manifests checked; scoped Git diff check only; unrelated concurrent work neither changed nor reverted.'))
payload=json.dumps(audit,indent=2)+'\n';(build/'L1.11-final-audit.json').write_text(payload);(checkpoint/'final-audit.json').write_text(payload);(checkpoint/'README.md').write_text('L1.11 durable local checkpoint. No Git or production switchover.\n\nCode manifest SHA256: '+codeSHA+'\nSource manifest SHA256: '+sourceSHA+'\n\nQualified native island and exact remaining integration blockers are recorded in source/doc/L1.11-validation.md and L1.11-integration.md. All task-owned writes are confined to libdev.\n')
manifest=[sha(p)+'  '+str(p.relative_to(checkpoint))for p in sorted(checkpoint.rglob('*'))if p.is_file()and p.name!='manifest.sha256'];(checkpoint/'manifest.sha256').write_text('\n'.join(manifest)+'\n')
print(json.dumps(dict(codeSHA256=codeSHA,sourceSHA256=sourceSHA,sourceFiles=len(sources),evidenceFiles=len(evidence),modified=modified,added=audit['added'],outsideTaskWrites=False,acceptedL110FilesVerified=verifiedOld),indent=2),flush=True)
