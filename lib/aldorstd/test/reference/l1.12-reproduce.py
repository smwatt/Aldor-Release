"""Rerun the exact immutable experimental binaries, copied outside the experiment."""
from pathlib import Path
import json, os, statistics, subprocess

base = Path(__file__).resolve().parent.parent
work = base / 'build/L1.12'
env = dict(os.environ, TMPDIR=str(work/'tmp'), PYTHONDONTWRITEBYTECODE='1')
rows = []
for kind, shapes in [('row', [(1,n) for n in [4,16,64,256,1024]]),
                     ('karatsuba', [(64,64),(128,128),(1024,1024),(4096,4096),(512,2048)])]:
    for n,m in shapes:
        folder = work/'reproduce'/('MaskedFourQ3' if kind=='row' else 'KQ3')
        args = [folder/'bench',n,m,0,5,0,0] if kind=='row' else [folder/'bench','time',n,m,0,5]
        p = subprocess.run(list(map(str,args)),cwd=work,env=env,capture_output=True,text=True,timeout=240)
        stem=work/'reproduce'/f'{kind}-{n}-{m}'
        stem.with_suffix('.out').write_text(p.stdout);stem.with_suffix('.err').write_text(p.stderr)
        assert p.returncode==0 and not p.stderr and 'PASS' in p.stdout,(args,p.stderr)
        by={}
        for line in p.stdout.splitlines():
            f=line.split()
            if kind=='row' and f[:1]==['ROW']:
                provider=f[4];it=int(f[6]);ns=int(f[7])/it
                assert int(f[8])==int(f[9])==0
            elif kind=='karatsuba' and f[:1]==['KROW']:
                leaf,cutoff=map(int,f[1:3]);provider=f'{leaf}/{cutoff}';it=int(f[4]);ns=int(f[5])/it
                assert int(f[7])==int(f[8])==0
            else:continue
            by.setdefault(provider,[]).append(ns)
        results={k:dict(median=statistics.median(v),minimum=min(v),maximum=max(v),samples=v)for k,v in by.items()}
        old,new=('base-add','four-add')if kind=='row'else('0/32','5/32')
        speedup=results[old]['median']/results[new]['median']
        rows.append(dict(kind=kind,n=n,m=m,pattern=0,results=results,speedup=speedup))
        print(kind,n,m,'old/new ns',round(results[old]['median'],2),round(results[new]['median'],2),'speedup',round(speedup,3),flush=True)
(work/'reproduce/results.json').write_text(json.dumps(rows,indent=2)+'\n')
assert all(r['speedup']>1.12 for r in rows if r['kind']=='karatsuba'), 'Investigate failure to reproduce before integration'
print('PASS exact experimental reproduction, allocation counters and GMP result/guard verification')
