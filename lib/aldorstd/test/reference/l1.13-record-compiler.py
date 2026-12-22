"""Build a one-object private compiler overlay, preserving the baseline runtime."""
from pathlib import Path
import argparse,difflib,json,os,shutil,subprocess

base=Path(__file__).resolve().parent.parent;w=base/'build/L1.13-compiler'
parser=argparse.ArgumentParser();parser.add_argument('--late-only',action='store_true');parser.add_argument('--constructors',action='store_true');args=parser.parse_args()
variant='record-builders'if args.constructors else'late-emerge'if args.late_only else'record-args'
src=w/'experimental'/variant;root=w/'installations'/variant
if not src.exists():shutil.copytree(w/'baseline',src,symlinks=True)
if not root.exists():shutil.copytree(w/'installations/staging-gcc-nanbox',root,symlinks=True)
name='distro/aldor/src/of_emerg.cpp';old=(w/'baseline'/name).read_text()
assert old.count('# include <limits>')==1
new=old.replace('# include <limits>','# include <limits>\n#include "of_recordargs.c0"',1)
point='        assert(foamTag(unit) == FOAM_Unit);';assert new.count(point)==1
new=new.replace(point,point+'\n        recordargs::unit(unit);',1);(src/name).write_text(new)
if not args.late_only:shutil.copyfile(base/'bench/l1.13-record-args.c0',src/'distro/aldor/src/of_recordargs.c0')
else:(src/name).write_text(old)
opt='distro/aldor/src/optfoam.cpp';optOld=(w/'baseline'/opt).read_text()
needle='        fpPatchUnit(foam);';assert optOld.count(needle)==1
optNew=optOld.replace(needle,needle+'\n\n        // Imported record operations may only become visible after patching.\n        if (optEnvMerge) { entering("emerg-late"); emMergeUnit(foam); }',1)
(src/opt).write_text(optNew)
inliner='distro/aldor/src/of_inlin.cpp';inlOld=(w/'baseline'/inliner).read_text();inlNew=inlOld
if args.constructors:
 fragment=(base/'bench/l1.13-constructor-inline.c0').read_text()
 point='local PriQ::Key\ninlPriqGetPriority(int depth, Foam call, int * psize, Foam * pinfo)'
 assert inlOld.count(point)==1
 inlNew=inlOld.replace(point,fragment+'\n'+point,1)
 point='        spaceFactor = inlGetSpaceFactor(call, progInfo);'
 assert inlNew.count(point)==1
 inlNew=inlNew.replace(point,'''        if (isLocal && inlSmallRecordBuilder(call, progInfo)) {
                *psize = progInfo->foamProg.size;
                foamFreeNode(progInfo);
                return 0;
        }

'''+point,1)
(src/inliner).write_text(inlNew)
previous=w/'evidence/record-args-initial-aldor'
if not args.late_only and not previous.exists():shutil.copy2(root/'bin/aldor',previous)
script=w/('evidence/build-'+variant+'.sh')
script.write_text('''#!/bin/bash
set -e
source "$ALDORROOT/toolbin/build-fns.sh"
export CFLAGS="-g -DUNUSED_LABELS -DNDEBUG -DTEST_ALL"
cd "$L13_SOURCE/distro/aldor/src"
compileCppIntoLib of_emerg libascomp
compileCppIntoLib optfoam libascomp
INLINE_BUILD
(cd "$ALDORROOT/lib"; ranlibCmd libascomp.a)
for main in main main_t; do
 target=aldor
 if [ "$main" = main_t ]; then target=aldor_t; fi
 "$HOST_CXX" "${GLOBAL_GMP_INCLUDE_ARGS[@]}" $GLOBAL_CXXFLAGS $CFLAGS -I"$PWD" -o "$ALDORROOT/bin/$target" \\
  "$PWD/$main.cpp" "$ALDORROOT/lib/libascomp.a" "${GLOBAL_GMP_LIB_ARGS[@]}" $GLOBAL_LDFLAGS -lm -lz
 ensureExecutable "$ALDORROOT/bin/$target"
done
'''.replace('INLINE_BUILD','compileCppIntoLib of_inlin libascomp'if args.constructors else''))
env=dict(os.environ,ALDORROOT=str(root),ALDORTMP=str(root/'tmp'),L13_SOURCE=str(src),
    PATH=str(root/'toolbin')+os.pathsep+str(root/'bin')+os.pathsep+os.environ['PATH'],
    TMPDIR=str(w/'tmp'),ALDOR_TOOLCHAIN='gcc',ALDOR_CC='/opt/local/bin/gcc-mp-15',ALDOR_CXX='/opt/local/bin/g++-mp-15',
    ALDOR_BOX_REP='NanBox',ALDOR_GMP_INCLUDE_DIR='/opt/homebrew/opt/gmp/include',ALDOR_GMP_LIB_DIR='/opt/homebrew/opt/gmp/lib',GIT_OPTIONAL_LOCKS='0')
r=subprocess.run(['bash',str(script)],env=env,text=True,capture_output=True,timeout=300)
(w/('evidence/'+variant+'-build.out')).write_text(r.stdout);(w/('evidence/'+variant+'-build.err')).write_text(r.stderr)
assert r.returncode==0,(r.stdout+r.stderr)[-6000:]
patch=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+name,tofile='b/'+name))
if args.late_only:patch=''
else:
 fragment=(src/'distro/aldor/src/of_recordargs.c0').read_text()
 patch+=''.join(difflib.unified_diff([],fragment.splitlines(True),fromfile='/dev/null',tofile='b/distro/aldor/src/of_recordargs.c0'))
patch+=''.join(difflib.unified_diff(optOld.splitlines(True),optNew.splitlines(True),fromfile='a/'+opt,tofile='b/'+opt))
patch+=''.join(difflib.unified_diff(inlOld.splitlines(True),inlNew.splitlines(True),fromfile='a/'+inliner,tofile='b/'+inliner))
(w/('evidence/'+variant+'.patch')).write_text(patch)
print('PASS private',variant,'compiler overlay; of_emerg/optfoam and executables rebuilt; runtime unchanged')
