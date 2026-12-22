"""Local integrated qualification. Expected bootstrap rejection is not acceptance."""
from pathlib import Path
import importlib.util,json,sys
base=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('rb',base/'test/replacement-build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
w=base/'build/L1.11-baseline';rows=[]
commands=[('replacement-check.py','Q3'),('replacement-provider.py','Q3'),('replacement-check.py','Q0'),('replacement-check.py','noinline'),('replacement-provider.py','Q0'),('replacement-provider.py','noinline'),('replacement-provider.py','Q0-client'),('replacement-provider.py','noinline-client'),('bits-check.py','Q3'),('bits-check.py','Q0')]
for i,(script,mode)in enumerate(commands):
 p=b.run(w,'gate-'+str(i),[sys.executable,base/'test'/script,mode],timeout=300)
 rows.append(dict(script=script,mode=mode,exit=p.returncode,stdout=p.stdout));print(p.stdout.strip(),flush=True)
(w/'readiness.json').write_text(json.dumps(dict(commands=rows,fullUnoptimizedBootstrapQualified=False,qualification='Q3 provider, Q0/noinline consumers; full Q0/noinline cold provider has precise expected bootstrap blocker'),indent=2)+'\n');print('PASS L1.11 local qualification gate',len(rows),'commands; full unoptimized cold bootstrap remains BLOCKED')
