// Stage 4R: library caches keep original wire offsets; interpreter tapes are private.
#include "axltop.h"
#include "foamop.h"
#include "lib.h"
#include "fname.h"
#include "stab.h"
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <climits>
#include <stdexcept>
#include <vector>

static unsigned passed, failed;
static void check(const char *name, bool ok) {
    printf("CHECK %s %s\n",ok ? "PASS" : "FAIL",name);
    ok ? ++passed : ++failed;
}
static void require(const char *name, bool ok) {
    check(name,ok);
    if(!ok) throw std::runtime_error(name);
}
static unsigned tagCount(Foam f,FoamTag tag) {
    unsigned n=foamTag(f)==tag;
    foamIter(f,a,n+=tagCount(*a,tag));
    return n;
}
static unsigned builtinCount(Foam f) {
    unsigned n=foamTag(f)==FOAM_BCall && foamIsNewBuiltin(f);
    foamIter(f,a,n+=builtinCount(*a));
    return n;
}
static unsigned locatedCount(Foam f) {
    unsigned n=foamPos(f)!=SrcPos::none;
    foamIter(f,a,n+=locatedCount(*a));
    return n;
}
static unsigned markOldBitsPositions(Foam f,SrcPos pos) {
    unsigned n=foamTag(f)==FOAM_BitsOp;
    if(n) foamPos(f)=pos;
    foamIter(f,a,n+=markOldBitsPositions(*a,pos));
    return n;
}
static unsigned matchingPositions(Foam f,SrcPos pos) {
    unsigned n=foamPos(f)==pos;
    foamIter(f,a,n+=matchingPositions(*a,pos));
    return n;
}
static bool canonical(Foam f) {
    return tagCount(f,FOAM_ScalarOp)==0 && tagCount(f,FOAM_BitsOp)==0;
}
static std::vector<UByte> bytes(Buffer b) {
    return std::vector<UByte>(b.bytes(),b.bytes()+b.size());
}
int main(int argc,char **argv) {
    osInit();dbInit();sxiInit();foamInit();stabInitGlobal();stabInitFile();
    if((argc==3 || argc==4) && !std::strcmp(argv[1],"bad-bcall-count")) {
        long count=std::strtol(argv[2],nullptr,10);
        if(count< -1 || count>INT_MAX) return 2;
        FoamOp selector;if(!foamOpFromName("Int32_Add",selector)) return 2;
        if(argc==4) {
            unsigned long requested=std::strtoul(argv[3],nullptr,10);
            if(requested>65535) return 2;
            selector=FoamOp(requested);
        }
        Buffer b=Buffer::create();
        BUF_PUT_BYTE(b,foamWireTag(FOAM_BCall,0));
        BUF_PUT_SINT(b,count);BUF_PUT_HINT(b,selector);
        Length encoded=b.position();
        // Deterministic invalid padding makes the pre-fix tiny-input witness
        // reject at an unrelated child wire tag, rather than reading garbage.
        std::memset(b.bytes()+encoded,255,b.size()-encoded);
        fprintf(stderr,"MALFORMED-BYTES %lu DECLARED-ARGC %ld SELECTOR %u\n",
                (unsigned long)encoded,count,unsigned(selector));
        b.start();Foam decoded=foamFrBuffer(b);foamBuiltinValidate(decoded);return 0;
    }
    if(argc==2 && !std::strcmp(argv[1],"good-bcall")) {
        FoamOp selector;if(!foamOpFromName("Int32_Add",selector)) return 2;
        Foam left=foamNewEmpty(FOAM_Bits32,4),right=foamNewEmpty(FOAM_Bits32,4);
        for(unsigned i=0;i<4;++i) {
            foamArgv(left)[i].data=i ? 0 : 19;
            foamArgv(right)[i].data=i ? 0 : 23;
        }
        Foam call=foamNew(FOAM_BCall,3,selector,left,right);
        Buffer b=Buffer::create();foamToBuffer(b,call);b.start();
        Foam decoded=foamFrBuffer(b);foamBuiltinValidate(decoded);
        check("valid-fixed-arity-bcall-binary-roundtrip",foamEqual(call,decoded) &&
                foamTag(decoded)==FOAM_BCall && foamArgc(decoded)==3);
        foamFree(call);foamFree(decoded);b.free();
        // Historical transport permits selector-only synthetic calls; this
        // includes the optimizer-only Phi node, which execution rejects later.
        for(auto old : {FOAM_BVal_SIntPlus,FOAM_BVal_ssaPhi}) {
            Foam legacy=foamNew(FOAM_BCall,1,old);
            Buffer wire=Buffer::create();foamToBuffer(wire,legacy);wire.start();
            Foam restored=foamFrBuffer(wire);
            check(old==FOAM_BVal_ssaPhi ? "legacy-phi-selector-only-transport"
                                       : "legacy-selector-only-transport",
                  foamEqual(legacy,restored) && foamArgc(restored)==1);
            foamFree(legacy);foamFree(restored);wire.free();
        }
        printf("SUMMARY %u %u\n",passed,failed);return failed ? 1 : 0;
    }
    if(argc!=2) return 2;
    try {
        Lib lib=libRead(FileName::parse(argv[1]));
        require("open-frozen-old-archive",lib!=nullptr);
        // Header loading sets up the original lazy constant offset table first.
        Foam header=libGetProgHdr(lib,0);
        require("lazy-program-header",header && foamTag(header)==FOAM_Prog &&
                header->foamProg.body==nullptr);
        require("original-buffer-and-offsets",lib->unitb && lib->constp && lib->constc>0);
        UByte *rawPointer=lib->unitb.bytes();
        auto original=bytes(lib->unitb);
        std::vector<int> offsets(lib->constp,lib->constp+lib->constc);
        lib->unitb.start();
        Foam old=foamFrBuffer(lib->unitb);
        require("fixture-really-has-old-bits-wire-nodes",tagCount(old,FOAM_BitsOp)>0);
        unsigned wirePositions=locatedCount(old);
        // The frozen fm-produced archive may have no source positions. Independently
        // mark compatibility nodes to prove replacement transfers nonempty positions.
        SrcPos marker=SrcPos::fromPacked(42);
        unsigned marked=markOldBitsPositions(old,marker);
        Foam annotated=foamNormalizeBuiltins(old);
        check("normalization-preserves-explicit-node-positions",canonical(annotated) &&
                marked>0 && matchingPositions(annotated,marker)==marked);
        foamFree(annotated);
        Foam lazy=libGetFoamConstant(lib,0);
        require("lazy-body-normalized-with-declarations",lazy && canonical(lazy) && builtinCount(lazy)>0);
        // Deliberately start in the middle: private decoding must restore this.
        lib->unitb.setPosition(lib->unitb.size()/2);
        Length saved=lib->unitb.position();
        Buffer first=libGetUnitBuffer(lib);
        require("first-private-canonical-tape",first && first.bytes()!=rawPointer);
        auto firstBytes=bytes(first);UByte *firstPointer=first.bytes();
        check("raw-pointer-preserved",lib->unitb.bytes()==rawPointer);
        check("raw-bytes-preserved",bytes(lib->unitb)==original);
        check("raw-position-preserved",lib->unitb.position()==saved);
        check("lazy-offsets-preserved",std::vector<int>(lib->constp,lib->constp+lib->constc)==offsets);
        first.start();Foam firstUnit=foamFrBuffer(first);
        check("first-tape-canonical",canonical(firstUnit) && builtinCount(firstUnit)>0);
        foamFree(firstUnit);
        Buffer second=libGetUnitBuffer(lib);
        require("second-tape-independent",second && second.bytes()!=firstPointer && second.bytes()!=rawPointer);
        check("first-tape-lifetime-preserved",first.bytes()==firstPointer && bytes(first)==firstBytes);
        check("repeated-tape-bytes-identical",bytes(second)==firstBytes);
        check("repeated-raw-position-preserved",lib->unitb.position()==saved);
        check("repeated-lazy-offsets-preserved",std::vector<int>(lib->constp,lib->constp+lib->constc)==offsets);
        Foam again=libGetFoamConstant(lib,0);
        check("lazy-cache-retained-after-tape-load",again==lazy && canonical(again));
        Foam laterHeader=libGetProgHdr(lib,0);
        check("header-after-tape-load",laterHeader && foamTag(laterHeader)==FOAM_Prog &&
                laterHeader->foamProg.retType==header->foamProg.retType &&
                laterHeader->foamProg.body==nullptr);
        // Full loading must still decode the original wire image and attach its
        // position section before normalization changes the instruction shapes.
        lib->unitb.start();Foam whole=libGetFoam(lib);
        require("whole-unit-normalized",whole && canonical(whole) && builtinCount(whole)>0);
        check("whole-unit-preserves-frozen-position-data",locatedCount(whole)==wirePositions);
        // libGetFoam may release raw wire storage; independent tapes stay valid.
        check("first-tape-survives-whole-library-load",first.bytes()==firstPointer && bytes(first)==firstBytes);
        check("second-tape-survives-whole-library-load",bytes(second)==firstBytes);
        foamFreeNode(header);foamFreeNode(laterHeader);
        first.free();second.free();libClose(lib);
    } catch(const std::exception &e) {
        fprintf(stderr,"library regression stopped: %s\n",e.what());
    }
    printf("SUMMARY %u %u\n",passed,failed);
    return failed ? 1 : 0;
}
