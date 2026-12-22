"""Create/verify the isolated baseline; never modify the experiment or checkpoint."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess

base=Path(__file__).resolve().parent.parent;work=base/'build/L1.12';work.mkdir(exist_ok=True)
tmp=work/'tmp';tmp.mkdir(exist_ok=True)
root=(Path.home()/'bin/aldor'/os.uname().machine/'vCurrent').resolve()
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'],TMPDIR=str(tmp),PYTHONDONTWRITEBYTECODE='1',GIT_OPTIONAL_LOCKS='0')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(args,required=True):
    p=subprocess.run(list(map(str,args)),cwd=base,env=env,text=True,capture_output=True)
    if required:assert not p.returncode,(args,p.stderr)
    return dict(exit=p.returncode,stdout=p.stdout,stderr=p.stderr)
experiment=base/'experiments/classical-multiplication'
old=json.loads((experiment/'environment/environment.json').read_text())
hashes={n:sha(root/n)for n in old['sha256']}
file=work/'environment.json'
state=json.loads(file.read_text())if file.exists()else{}
assert not state or (state['root']==str(root)and state['hashes']==hashes),'Baseline changed; do not mix benchmark series'
version=run([root/'bin/aldor','-v']);assert'1.5.3'in version['stdout']+version['stderr']
gmp=Path('/opt/homebrew/opt/gmp').resolve();gmpHashes={n:sha(gmp/n)for n in old['gmp_sha256']}
assert hashes==old['sha256']and gmpHashes==old['gmp_sha256'],'Rebuild both experiment controls before comparison with a different toolchain'
manifest=json.loads((experiment/'artifact-manifest.json').read_text())
for n,h in manifest.items():assert sha(experiment/n)==h,('experiment changed',n)
current={str(f.relative_to(experiment)):sha(f)for f in experiment.rglob('*')if f.is_file()}
saved=work/'experiment-manifest.json'
if saved.exists():assert json.loads(saved.read_text())==current,'Concurrent experiment changes: inspect without reverting'
else:saved.write_text(json.dumps(current,sort_keys=True,indent=2)+'\n')
checkpoint=base/'build/retained-L1.11-final'
for line in (checkpoint/'manifest.sha256').read_text().splitlines():
    h,n=line.split('  ',1);assert sha(checkpoint/n)==h,('frozen checkpoint changed',n)
sources=json.loads((checkpoint/'source-manifest.json').read_text());original={}
for n,r in sources.items():
    if not n.startswith('src/'):continue
    target=work/'before/source'/Path(n).name;target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():assert sha(target)==r['sha256'],n
    else:shutil.copyfile(checkpoint/'source'/n,target)
    original[n]=r['sha256']
for name in ['KQ3','MaskedFourQ3']:
    target=work/'reproduce'/name;target.mkdir(parents=True,exist_ok=True)
    if not(target/'bench').exists():shutil.copyfile(experiment/name/'bench',target/'bench');(target/'bench').chmod(0o755)
    assert sha(target/'bench')==sha(experiment/name/'bench')
state.update(root=str(root),version=version['stdout']+version['stderr'],hashes=hashes,
    command_v=run(['bash','-c','command -v aldor'])['stdout'],experimentCompilerUnchanged=True,
    nativeCompiler=run(['/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/clang','--version'])['stdout'],
    gmpRoot=str(gmp),gmpHashes=gmpHashes,source=original,
    box='native64 NanBox (FOAM_BOX_REP=2); exact headers hashed',
    frozenPublication='a0b491bb8382c3521caec7f088ed8734bc4604bc',
    frozenManifestSHA256=sha(checkpoint/'manifest.sha256'))
state['hardwareQuery']=run(['/usr/sbin/sysctl','-n','hw.model','hw.ncpu','hw.memsize','machdep.cpu.brand_string'],False)
state['uname']=run(['/usr/bin/uname','-smr']);state['os']=run(['/usr/bin/sw_vers'])
state['gmpProbe']=run([work/'tuned/Q3/bench','environment'])if(work/'tuned/Q3/bench').exists()else None
file.write_text(json.dumps(state,indent=2)+'\n')
print('PASS unchanged compiler/runtime/GMP; frozen source;2601 checkpoint hashes;',len(current),'unchanged experiment files')
