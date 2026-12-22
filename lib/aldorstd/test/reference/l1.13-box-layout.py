"""Private repair of Box width being mistaken for an intrinsic DataType layout."""
from pathlib import Path
import difflib,hashlib,json,os,shutil,subprocess

base=Path(__file__).resolve().parent.parent;w=base/'build/L1.13-compiler';pin=w/'accepted-5d00af71'
source=w/'experimental/box-layout';root=w/'installations/box-layout'
if not source.exists():shutil.copytree(pin,source,symlinks=True)
if not root.exists():shutil.copytree(w/'installations/accepted-5d00af71',root,symlinks=True)
changes={
 'tform.cpp':('''        return foamBitsWidth(tag) || tag == FOAM_Word || tag == FOAM_Bool ||''',
 '''        // Box's legacy width query is not an intrinsic DataType ABI proof.
        return (tag != FOAM_Box && foamBitsWidth(tag)) || tag == FOAM_Word || tag == FOAM_Bool ||'''),
 'gf_data.cpp':('''        if(carrier==FOAM_RepCell) return value;
        if(!tfDataCarrierSupported(carrier)) {''',
 '''        if(carrier==FOAM_RepCell) return value;
        // Historical Box is an ordinary Type transported through Word. It
        // must not publish a raw Box code as an intrinsic scalar DataType.
        if(carrier==FOAM_Box && !tfIsDataCategory(gen0AbType(source)))
                carrier=FOAM_Word;
        if(!tfDataCarrierSupported(carrier)) {'''),
 'gf_add.cpp':('''        if (carrier == FOAM_LIMIT) return domain;
        assert(tfDataCarrierSupported(carrier));''',
 '''        if (carrier == FOAM_LIMIT || carrier == FOAM_Box) return domain;
        assert(tfDataCarrierSupported(carrier));''')}
patch='';hashes={}
for name,(old,new)in changes.items():
 p='distro/aldor/src/'+name;s=(pin/p).read_text();assert s.count(old)==1
 text=s.replace(old,new,1);(source/p).write_text(text)
 patch+=''.join(difflib.unified_diff(s.splitlines(True),text.splitlines(True),fromfile='a/'+p,tofile='b/'+p))
 hashes[p]=hashlib.sha256(text.encode()).hexdigest()
(w/'evidence/box-layout.patch').write_text(patch)
script=w/'evidence/build-box-layout.sh'
script.write_text('''#!/bin/bash
set -e
source "$ALDORROOT/toolbin/build-fns.sh"
export CFLAGS="-g -DUNUSED_LABELS -DNDEBUG -DTEST_ALL"
cd "$L13_SOURCE/distro/aldor/src"
compileCppIntoLib tform libascomp
compileCppIntoLib gf_data libascomp
compileCppIntoLib gf_add libascomp
(cd "$ALDORROOT/lib"; ranlibCmd libascomp.a)
for main in main main_t;do
 target=aldor
 if [ "$main" = main_t ];then target=aldor_t;fi
 "$HOST_CXX" "${GLOBAL_GMP_INCLUDE_ARGS[@]}" $GLOBAL_CXXFLAGS $CFLAGS -I"$PWD" -o "$ALDORROOT/bin/$target" \
  "$PWD/$main.cpp" "$ALDORROOT/lib/libascomp.a" "${GLOBAL_GMP_LIB_ARGS[@]}" $GLOBAL_LDFLAGS -lm -lz
 ensureExecutable "$ALDORROOT/bin/$target"
done
''')
env=dict(os.environ,ALDORROOT=str(root),ALDORTMP=str(root/'tmp'),L13_SOURCE=str(source),
 PATH=str(root/'toolbin')+os.pathsep+str(root/'bin')+os.pathsep+os.environ['PATH'],TMPDIR=str(w/'tmp'),
 ALDOR_TOOLCHAIN='gcc',ALDOR_CC='/opt/local/bin/gcc-mp-15',ALDOR_CXX='/opt/local/bin/g++-mp-15',ALDOR_BOX_REP='NanBox',
 ALDOR_GMP_INCLUDE_DIR='/opt/homebrew/opt/gmp/include',ALDOR_GMP_LIB_DIR='/opt/homebrew/opt/gmp/lib',GIT_OPTIONAL_LOCKS='0')
r=subprocess.run(['bash',str(script)],env=env,capture_output=True,text=True,timeout=300)
(w/'evidence/box-layout-build.out').write_text(r.stdout);(w/'evidence/box-layout-build.err').write_text(r.stderr)
assert r.returncode==0,(r.stdout+r.stderr)[-4000:]
(w/'evidence/box-layout.json').write_text(json.dumps(dict(baseline='5d00af718dff8bca8dd46d518bda3b79f3bf7aee',sourceHashes=hashes),indent=2)+'\n')
print('PASS private Box layout compiler built; runtime/library products unchanged')
