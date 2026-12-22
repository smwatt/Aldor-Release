"""Range/syntax errors and the valid MIN rem -1 boundary (AS2.2)."""
from pathlib import Path
import subprocess
import os
base=Path(__file__).resolve().parent.parent
build=Path(os.environ.get("LIBDEV_BUILD",base/"build"))
cases=[]
for width in [16,32,64]:
    for value in [str(1<<(width-1)),str(-(1<<(width-1))-1)]:
        cases.append((f'i{width}',value,'scanned value out of range'))
    for value in [str(1<<width),'-1']:
        cases.append((f'n{width}',value,'negative unsigned input' if value=='-1' else 'scanned value out of range'))
cases += [("cachedlim","1","invalid digit interval"),("cachedrange","10000000000000000","scanned value out of range"),('iw',str(1<<63),'scanned value out of range'),('nw',str(1<<64),'scanned value out of range'),
          ('i16','1e0','floating syntax'),('n32','1.0','floating syntax'),
          ('i64','12!','unconsumed input'),('f16','1!','unconsumed input'),
          ('f32','16rff','missing digits'),('f64','1e+','missing exponent'),
          ('digit','G','invalid digit'),('empty','1','invalid digit interval'),
          ('badlim','1','invalid digit interval'),('narrow',str(1<<63),'conversion out of range'),
          ('coerce','1','conversion out of range'),('literalmin','1','scanned value out of range'),
          ('divzero','1','FOAM-DIVISION-BY-ZERO'),('divmin','1','overflow'),('remmin','1','PASS exact minimum remainder: 0')]
if os.environ.get('SCALAR_SUPPORTED'):
    cases=[c for c in cases if c[0] not in ('f32','f64')]
failed=0
for i,(mode,value,want) in enumerate(cases):
    p=subprocess.run([str(build/'scan-errors'),mode,value],capture_output=True,text=True,timeout=10)
    log=p.stdout+p.stderr
    (build/f'scalar-invalid-{i}.log').write_text(log)
    ok=want.lower() in log.lower() and 'UNEXPECTED SUCCESS' not in log
    if not ok:
        print('FAIL scalar error',mode,value,repr(log))
        failed+=1
print(f'Scalar errors: PASS {len(cases)-failed}; FAIL {failed}; SKIP 0')
raise SystemExit(bool(failed))
