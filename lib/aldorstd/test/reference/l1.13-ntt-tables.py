"""Natural out-of-line generic transform traversal, preserving field operations."""
from pathlib import Path
import hashlib,json,shutil
base=Path(__file__).resolve().parent.parent;source=base/'build/L1.13/table-boundary-source';source.mkdir(exist_ok=True)
for p in(base/'src').glob('*.as'):shutil.copyfile(p,source/p.name)
p=source/'ntt-kernel.as';old=p.read_text();s=old
point=' local product!(r:NewArray(Digit)'
assert s.count(point)==1
s=s.replace(point,''' -- Resolve each substantial generic traversal once at domain construction.
 -- This boundary keeps its invariant field environment separate from packing.
 local forwardTable!:(NewArray(F),Index,SNat,Index)->():=tableDIF!;
 local inverseTable!:(NewArray(F),Index,SNat,Index)->():=tableDIT!;
'''+point,1)
oldCall='  tableDIF!(a,ws,n,rootsStart);tableDIF!(a,ys,n,rootsStart);i:=0;'
assert s.count(oldCall)==1;s=s.replace(oldCall,'  forwardTable!(a,ws,n,rootsStart);forwardTable!(a,ys,n,rootsStart);i:=0;',1)
oldCall='  tableDIT!(a,ws,n,rootsStart);';assert s.count(oldCall)==1;s=s.replace(oldCall,'  inverseTable!(a,ws,n,rootsStart);',1)
p.write_text(s)
(source/'experiment.json').write_text(json.dumps(dict(before=hashlib.sha256(old.encode()).hexdigest(),after=hashlib.sha256(s.encode()).hexdigest(),description='Same generic Montgomery operations and traversal. Only the substantial table functions remain out of line.'),indent=2)+'\n')
print('PASS isolated generic transform-boundary source prepared')
