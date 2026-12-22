"""Local L1.10 regression gate. Extensive historical timing stays opt-in."""
from pathlib import Path
import hashlib,importlib.util,json,subprocess,sys
base=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('bint_build',base/'bench/bint-build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
baseline=json.loads((base/'build/L1.10-baseline/environment.json').read_text())
assert str(b.ROOT)==baseline['root'],'stable installation changed; establish a fresh baseline first'
for name,digest in baseline['hashes'].items():assert hashlib.sha256((b.ROOT/name).read_bytes()).hexdigest()==digest,('changed runtime/compiler',name)
w,cc,inst=b.prepare('L1.10-bint')
commands=[['test/bint-inventory.py'],['test/bint-semantics.py'],['test/bint-semantic-check.py'],['test/bint-bootstrap.py'],['test/bint-hosted.py'],['test/bint-prototype.py','Q3'],['test/bint-prototype.py','Q0'],['test/bint-prototype.py','noinline'],['test/bint-prototype.py','Q0native'],['test/bint-prototype.py','noinlinenative'],['bench/historical-bint.py']]
results=[]
for i,args in enumerate(commands):
 p=b.run(w,'readiness-'+str(i),[sys.executable,*[base/a if j==0 else a for j,a in enumerate(args)]],timeout=180)
 results.append(dict(argv=args,exit=p.returncode));print('PASS gate',*args,flush=True)
(w/'readiness.json').write_text(json.dumps(dict(baselineHashesVerified=len(baseline['hashes']),commands=results,expectedCohortRejections=['Q0 historical Integer literal','noinline historical Integer literal'],note='expected cohort rejection is NOT a passing unoptimized production switchover'),indent=2)+'\n')
print('PASS L1.10 readiness gate:',len(results),'commands; explicit old-cohort rejections retained; no production switchover')
