"""Prepare a generic two-stage fusion experiment; unchanged workspace plan."""
from pathlib import Path
import hashlib,json,shutil
base=Path(__file__).resolve().parent.parent;source=base/'src';out=base/'build/L1.13/paired-ntt-source'
if not out.exists():shutil.copytree(source,out)
s=(source/'ntt-kernel.as').read_text();body=(base/'bench/l1.13-ntt-pairs.as').read_text();marker=' local tableDIF!'
assert s.count(marker)==1;s=s.replace(marker,body+'\n'+marker,1)
old='  tableDIF!(a,ws,n,rootsStart);tableDIF!(a,ys,n,rootsStart);i:=0;';assert s.count(old)==1
s=s.replace(old,old.replace('tableDIF!','tableDIF4!'))
old='  tableDIT!(a,ws,n,rootsStart);';assert s.count(old)==1;s=s.replace(old,old.replace('tableDIT!','tableDIT4!'))
(out/'ntt-kernel.as').write_text(s)
(out/'experiment-manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(out.glob('*.as'))},indent=2)+'\n')
print('PASS paired-stage experiment prepared; production NTT unchanged')
