#include "axltop.h"
#include "foamop.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#define OP(name, ordinal) static_assert(name == ordinal);
#include "foam-opcode-ordinals.inc"
#undef OP
static unsigned checks;
static void check(bool ok) { if (!ok) { fprintf(stderr, "failed check %u\n", checks+1); exit(1); } ++checks; }
/* Private descriptor exercises heterogeneous results and an immediate argument.
 * It is never registered with foamInit or submitted to a backend. */
static const FoamOpSlot arguments[] = {{FOAM_Bits8,-1,false},{FOAM_SInt,-1,true}};
static const FoamOpSlot results[] = {{FOAM_Bits128,-1,false},{FOAM_Bits1,-1,false}};
static const FoamOpDescriptor descriptor = {"test-only",2,2,arguments,results,false,
        FoamOpException::MayRaise,{FoamOpSupport::Unsupported,FoamOpSupport::Unsupported,
        FoamOpSupport::Unsupported,FoamOpSupport::Unsupported}};
static const FoamOpSlot results64[] = {{FOAM_Bits64,-1,false},{FOAM_Bits1,-1,false}};
static const FoamOpDescriptor descriptor64 = {"test-only-64",2,2,arguments,results64,false,
        FoamOpException::MayRaise,{FoamOpSupport::Unsupported,FoamOpSupport::Unsupported,
        FoamOpSupport::Unsupported,FoamOpSupport::Unsupported}};
static const FoamOpDescriptor *resolve(FoamOp op, FoamOpParameters parameters) {
        if (foamOpOperation(op) != 63) return nullptr;
        if (!parameters.count || parameters.values[0] == 128) return &descriptor;
        return parameters.values[0] == 64 ? &descriptor64 : nullptr;
}
static bool replaceBuiltin(Foam f, AInt op) {
        if (foamTag(f)==FOAM_BCall) { f->foamBCall.op=op; return true; }
        bool found=false;
        foamIter(f,arg,if (!found) found=replaceBuiltin(*arg,op));
        return found;
}
int main(int argc, char **argv) {
        osInit(); dbInit(); sxiInit(); foamInit();
        if (argc >= 3) {
                unsigned n = unsigned(strtoul(argv[2],nullptr,0));
                if (!strcmp(argv[1],"bad-audit") && argc == 4) {
                        FILE *fp=fopen(argv[3],"r"); if (!fp) return 2;
                        Foam unit=foamRdSExpr(fp,nullptr,nullptr); fclose(fp);
                        if (!replaceBuiltin(unit,n)) return 2;
                        foamAudit(unit);
                }
                else if (!strcmp(argv[1],"bad-read")) {
                        Buffer b=Buffer::create(); BUF_PUT_BYTE(b,FOAM_BVal); BUF_PUT_HINT(b,n);
                        b.start(); foamFrBuffer(b);
                }
                else if (!strcmp(argv[1],"bad-write")) {
                        Foam f=foamNewBVal(n); Buffer b=Buffer::create(); foamToBuffer(b,f);
                }
                else return 2;
                return 0;
        }
        FoamOp op = 0;
        FoamOpInfo info{};
        for (unsigned i=0; i<unsigned(FOAM_BVAL_LIMIT); ++i) {
                check(foamOpEncodeLegacy(i,op) && op==i && foamOpFamily(op)==0);
                check(foamOpInfo(i,info) && info.legacy==&foamBValInfo(i));
                const auto &old=foamBValInfo(i);
                check(info.name()==old.str && info.argumentCount()==old.argCount
                      && info.resultCount()==old.retCount && info.hasSideEffects()==bool(old.hasSideFx));
                for (unsigned j=0;j<old.argCount;++j) check(info.argument(j).type==old.argTypes[j]);
                for (unsigned j=0;j<old.retCount;++j) check(info.result(j).type==
                        (old.retType==FOAM_NOp ? old.retTypes[j] : old.retType));
                check(info.exceptions()==FoamOpException::Unspecified
                      && info.support(FoamOpBackend::C99)==FoamOpSupport::Unknown);
                for (FoamTag tag : {FOAM_BVal,FOAM_BCall}) {
                        Foam f=foamNew(tag,1,AInt(i));
                        Buffer b=Buffer::create(); foamToBuffer(b,f); b.start();
                        check(foamEqual(f,foamFrBuffer(b))); b.free();
                        FILE *fp=tmpfile(); check(fp!=nullptr);
                        foamWrSExpr(fp,f,0); rewind(fp);
                        check(foamEqual(f,foamRdSExpr(fp,nullptr,nullptr))); fclose(fp);
                        foamFree(f);
                }
        }
        for (unsigned f=1;f<32;++f) for (unsigned w=0;w<8;++w)
        for (unsigned m=0;m<4;++m) for (unsigned n=0;n<64;++n) {
                check(foamOpEncode(f,w,m,n,op) && foamOpFamily(op)==f
                      && foamOpWidth(op)==w && foamOpMode(op)==m && foamOpOperation(op)==n);
                check(!foamOpInfo(op,info) || (!info.legacy && info.support(FoamOpBackend::Interpreter)==info.support(FoamOpBackend::C99)
                      && info.support(FoamOpBackend::C99)==foamScalarSupport(op,FoamOpBackend::C99)
                      && info.support(FoamOpBackend::CommonLisp)==(info.support(FoamOpBackend::C99)==FoamOpSupport::Implemented ? FoamOpSupport::Implemented : FoamOpSupport::Unsupported)
                      && info.support(FoamOpBackend::Scheme)==info.support(FoamOpBackend::CommonLisp)));
                Buffer b=Buffer::create(); BUF_PUT_HINT(b,op); b.start(); int decoded;
                BUF_GET_HINT(b,decoded); check(decoded==op); b.free();
        }
        for (unsigned i=FOAM_BVAL_LIMIT;i<2048;++i) check(!foamOpInfo(i,info));
        check(!foamOpInfo(65536,info)); check(!foamOpInfo(unsigned(-1),info));
        check(!foamOpEncode(0,0,0,0,op)); check(!foamOpEncode(32,0,0,0,op));
        check(!foamOpEncode(1,8,0,0,op)); check(!foamOpEncode(1,0,4,0,op));
        check(!foamOpEncode(1,0,0,64,op)); check(!foamOpEncodeLegacy(FOAM_BVAL_LIMIT,op));
        FoamOpFamilyInfo family{1,1u<<7,1u<<3,resolve};
        check(foamOpEncode(1,7,3,63,op) && foamOpInfo(op,info,&family,1));
        check(info.resultCount()==2 && info.result(0).type==FOAM_Bits128
              && info.result(1).type==FOAM_Bits1 && info.argument(1).immediate);
        check(info.support(FoamOpBackend::C99)==FoamOpSupport::Unsupported);
        check(foamOpEncode(1,7,3,62,op) && !foamOpInfo(op,info,&family,1));
        check(foamOpEncode(1,6,3,63,op) && !foamOpInfo(op,info,&family,1));
        check(foamOpEncode(1,7,2,63,op) && !foamOpInfo(op,info,&family,1));
        AInt destinationWidth = 128;
        check(foamOpEncode(1,7,3,63,op) && foamOpInfo(op,info,&family,1,{&destinationWidth,1}));
        destinationWidth = 64;
        check(foamOpInfo(op,info,&family,1,{&destinationWidth,1}) && info.result(0).type==FOAM_Bits64);
        destinationWidth = 17;
        check(!foamOpInfo(op,info,&family,1,{&destinationWidth,1}));
        printf("%u\n", checks);
}
