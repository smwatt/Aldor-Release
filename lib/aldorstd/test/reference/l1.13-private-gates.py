"""Install focused regressions into private copies of the normal compiler gate."""
from pathlib import Path
import difflib,shutil
base=Path(__file__).resolve().parent.parent;w=base/'build/L1.13-compiler'
src=w/'experimental/native-shifts';tests=src/'distro/modernization/tests'
shutil.copyfile(base/'bench/l1.13-shift-regression.py',tests/'inline-shifts.py')
shutil.copyfile(base/'bench/l1.13-shift-control.c',tests/'inline-shifts.c')
n='distro/modernization/primitive-regressions.py';old=(w/'baseline'/n).read_text()
new=old.replace('SUITES = (','SUITES = (\n    (\'inline-shifts\', \'inline-shifts.py\'),',1)
new=new.replace('ROUTINE_WORLD = {','ROUTINE_WORLD = {\n    \'inline-shifts\',',1)
(src/n).write_text(new)
patch=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+n,tofile='b/'+n))
for name in ['inline-shifts.py','inline-shifts.c']:
 s=(tests/name).read_text();patch+=''.join(difflib.unified_diff([],s.splitlines(True),fromfile='/dev/null',tofile='b/distro/modernization/tests/'+name))
(w/'evidence/native-shifts-regression.patch').write_text(patch)
print('PASS regression installed in private primitive gate; shared gate unchanged')
