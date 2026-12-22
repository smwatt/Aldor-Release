"""Export one immutable compiler commit; never copy the changing shared sources."""
from pathlib import Path
import hashlib,json,os,subprocess,tarfile

base=Path(__file__).resolve().parent.parent;repo=base.parent
w=base/'build/L1.13-compiler';e=w/'evidence';e.mkdir(parents=True,exist_ok=True)
git='/Applications/Xcode.app/Contents/Developer/usr/bin/git'
env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',PYTHONDONTWRITEBYTECODE='1')
pin='031ed2a2b886d80e7b3eaf3717091c2157896252'
def run(*args):return subprocess.run([git,'--no-pager','-C',str(repo),*args],env=env,capture_output=True,check=True).stdout
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert run('rev-parse',pin+'^{commit}').decode().strip()==pin
assert subprocess.run([git,'--no-pager','-C',str(repo),'merge-base','--is-ancestor','f1918d0e',pin],env=env).returncode==0
l12=base/'build/retained-L1.12-final'
for line in(l12/'manifest.sha256').read_text().splitlines():
    h,n=line.split('  ',1);assert sha(l12/n)==h,n
sources=json.loads((l12/'source-manifest.json').read_text())
for n,r in sources.items():
    if n.startswith('src/'):assert sha(base/n)==r['sha256'],n
tar=e/'source-031ed2a2.tar'
if not tar.exists():
    with tar.open('wb')as f:
        subprocess.run([git,'--no-pager','-C',str(repo),'archive','--format=tar',pin,
            'distro','dev','build.sh','rebuild.sh','VERSION','AGENTS.md','LEGAL','README.md','.gitattributes','.gitignore'],
            env=env,stdout=f,check=True)
baseline=w/'baseline';excluded=[]
if not baseline.exists():
    baseline.mkdir()
    with tarfile.open(tar)as t:
        for member in t:
            path=Path(member.name)
            assert not path.is_absolute()and'..'not in path.parts
            if '.github'in path.parts and'workflows'in path.parts:excluded.append(member.name);continue
            target=baseline/path
            if member.isdir():target.mkdir(parents=True,exist_ok=True)
            elif member.isfile():
                target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(t.extractfile(member).read());target.chmod(member.mode)
            elif member.issym():
                assert not Path(member.linkname).is_absolute()
                assert(baseline.resolve()in (target.parent/member.linkname).resolve().parents)
                target.parent.mkdir(parents=True,exist_ok=True);target.symlink_to(member.linkname)
            else:raise AssertionError(member.name)
manifest={str(p.relative_to(baseline)):dict(sha256=sha(p),bytes=p.stat().st_size)for p in sorted(baseline.rglob('*'))if p.is_file()}
saved=e/'baseline-source-manifest.json'
if saved.exists():assert json.loads(saved.read_text())==manifest
else:saved.write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert(baseline/'distro/SOURCE-REVISION').read_text().strip()==pin
state=dict(revision=pin,commit=run('show','-s','--format=%H%n%cs%n%s',pin).decode(),
    archiveSHA256=sha(tar),manifestSHA256=sha(saved),sourceFiles=len(manifest),excludedWorkflows=excluded,
    l12SourceManifestSHA256=sha(l12/'source-manifest.json'),
    workingTreeStatusAtStart=run('status','--short','--untracked-files=no').decode(),
    sharedWorkingTreeCopied=False,stableRoot=str((Path.home()/'bin/aldor'/os.uname().machine/'vCurrent').resolve()))
(e/'baseline.json').write_text(json.dumps(state,indent=2)+'\n')
for name in ['experimental','installations','tmp']:(w/name).mkdir(exist_ok=True)
print('PASS pinned compiler',pin,len(manifest),'files; L1.12 checkpoint and live arithmetic sources verified')
