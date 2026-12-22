"""Freeze accepted compiler products read-only; never build in their source root."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,tarfile

base=Path(__file__).resolve().parent.parent;repo=base.parent;w=base/'build/L1.13-compiler'
pin='5d00af718dff8bca8dd46d518bda3b79f3bf7aee'
source=repo/'build/build44-2-debug-repair/gcc-nanbox';root=w/'installations/accepted-5d00af71'
env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(w/'tmp'))
git=['git','--no-pager','-C',str(repo)]
subprocess.run([*git,'merge-base','--is-ancestor','031ed2a2',pin],env=env,check=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest(r):return {str(p.relative_to(r)):sha(p)for d in ['bin','lib','include','toolbin','share']for p in sorted((r/d).rglob('*'))if p.is_file()}
before=manifest(source)
assert not root.exists(),'Do not overwrite an established compiler cohort'
root.mkdir(parents=True)
for d in ['bin','lib','include','toolbin','share']:shutil.copytree(source/d,root/d,symlinks=True)
after=manifest(source);assert before==after==manifest(root),'Compiler products changed during snapshot'
archive=w/'evidence/source-5d00af71.tar'
with archive.open('wb')as f:subprocess.run([*git,'archive',pin,'distro','dev','build.sh','rebuild.sh','AGENTS.md'],env=env,stdout=f,check=True)
out=w/'accepted-5d00af71';out.mkdir()
with tarfile.open(archive)as t:
 for m in t:
  p=Path(m.name);assert not p.is_absolute()and'..'not in p.parts
  assert not('.github'in p.parts and'workflows'in p.parts)
  target=out/p
  if m.isdir():target.mkdir(parents=True,exist_ok=True)
  elif m.isfile():target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(t.extractfile(m).read());target.chmod(m.mode)
  elif m.issym():
   assert not Path(m.linkname).is_absolute()and out.resolve()in(target.parent/m.linkname).resolve().parents
   target.parent.mkdir(parents=True,exist_ok=True);target.symlink_to(m.linkname)
  else:raise AssertionError(m.name)
run=subprocess.run([root/'bin/aldor','-v'],env=dict(env,ALDORROOT=str(root)),text=True,capture_output=True,check=True)
(w/'evidence/accepted-5d00af71.json').write_text(json.dumps(dict(revision=pin,sourceProductRoot=str(source),
 copiedRoot=str(root),version=run.stdout+run.stderr,archiveSHA256=sha(archive),productHashes=before,
 sourceHashes={str(p.relative_to(out)):sha(p)for p in sorted(out.rglob('*'))if p.is_file()},
 qualification='Upstream focused Build44.2 acceptance, not definitive full distribution acceptance; see pinned dev/status.md',
 rootCopiedCoherently=True,sharedSourcesCopied=False),indent=2)+'\n')
print('PASS accepted compiler frozen',pin,run.stdout+run.stderr,len(before),'product hashes unchanged before/after copy')
