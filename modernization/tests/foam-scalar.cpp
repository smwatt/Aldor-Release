// Scalar metadata and transport; no backend arithmetic implementation implied.
#include "axltop.h"
#include "foamop.h"
#include "foamc_fint.hpp"
#include "foam-scalar-literals.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <cstdint>
static unsigned checks,currentOp;
static void checkImpl(bool b,const char *expression) {if(!b){fprintf(stderr,"failed scalar check %u (selector %u): %s\n",checks+1,currentOp,expression);exit(1);}++checks;}
#define check(b) checkImpl((b),#b)
static bool equal(Foam a,Foam b) {
    if(foamTag(a)!=foamTag(b) || foamArgc(a)!=foamArgc(b))return false;
    if(foamTag(a)==FOAM_SFlo)return foamToSFlo(a)==foamToSFlo(b);
    if(foamTag(a)==FOAM_DFlo)return foamToDFlo(a)==foamToDFlo(b);
    if(foamTag(a)!=FOAM_BCall)return foamEqual(a,b);
    if(foamArgv(a)[0].data!=foamArgv(b)[0].data)return false;
    for(int i=1;i<foamArgc(a);++i)if(!equal(foamArgv(a)[i].code,foamArgv(b)[i].code))return false;
    return true;
}
int main(int argc,char **argv) {
    osInit();dbInit();sxiInit();foamInit();
    if(argc==3 && !strcmp(argv[1],"bad-count")) {
        Buffer b=Buffer::create();BUF_PUT_BYTE(b,foamWireTag(FOAM_ScalarOp,0));
        BUF_PUT_SINT(b,strtol(argv[2],nullptr,0));b.start();foamFrBuffer(b);return 0;
    }
    if(argc==3 && (!strcmp(argv[1],"bad-write") || !strcmp(argv[1],"bad-read"))) {
        auto op=strtoul(argv[2],nullptr,0); Buffer b=Buffer::create();
        if(!strcmp(argv[1],"bad-write")) {
            Foam f=foamNewEmpty(FOAM_ScalarOp,1);foamArgv(f)[0].data=op;foamToBuffer(b,f);
        } else {
            BUF_PUT_BYTE(b,foamWireTag(FOAM_ScalarOp,0));BUF_PUT_SINT(b,1);BUF_PUT_HINT(b,op);b.start();foamFrBuffer(b);
        }
        return 0;
    }
    if(argc==3 && !strcmp(argv[1],"audit")) {
        FILE *f=fopen(argv[2],"r");if(!f)return 2;
        Foam unit=foamRdSExpr(f,nullptr,nullptr);fclose(f);
        check(foamAudit(unit));return 0;
    }
    if(argc==2 && !strcmp(argv[1],"coverage")) {
        puts("selector\tname\tfamily\twidth\tmode\targuments\tresults\tC99\tinterpreter\tmathematical_selector\tannotation_count\targument_types\tresult_types");
        for(unsigned op=2048;op<65536;++op) {
            FoamOpInfo i{};if(!foamOpInfo(op,i))continue;
            printf("%u\t%s\t%u\t%u\t%u\t%u\t%u\t%d\t%d\t%u\t%u\t",op,i.name(),foamOpFamily(op),1u<<foamOpWidth(op),foamOpMode(op),i.argumentCount(),i.resultCount(),i.support(FoamOpBackend::C99)==FoamOpSupport::Implemented,i.support(FoamOpBackend::Interpreter)==FoamOpSupport::Implemented,foamChainBase(op),foamChainAnnotations(i));
            for(unsigned a=0;a<i.argumentCount();++a)printf("%s%s",a?",":"",foamStr(i.argument(a).type));
            putchar('\t');
            for(unsigned a=0;a<i.resultCount();++a)printf("%s%s",a?",":"",foamStr(i.result(a).type));
            putchar('\n');
        }
        return 0;
    }
    if(argc==2 && !strcmp(argv[1],"inventory")) {
        puts("family\toperation\twidth\tmode\tbase_name\targuments\tresults");
        for(unsigned op=2048;op<65536;++op) {
            FoamOpInfo i{};if(!foamOpInfo(op,i))continue;
            printf("%u\t%u\t%u\t%u\t%s\t%u\t%u\n",foamOpFamily(op),foamOpOperation(op),1u<<foamOpWidth(op),foamOpMode(op),i.orthogonal->name,i.argumentCount(),i.resultCount());
        }
        return 0;
    }
    for(unsigned code=0;code<65536;++code) {
        FoamScalarInfo type;bool valid=foamScalarInfo({std::uint16_t(code)},type);
        if(!valid) continue;
        FoamScalarType decoded;check(foamScalarFromName(type.name,decoded) && decoded.code==code);
        Buffer b=Buffer::create();BUF_PUT_HINT(b,code);b.start();int n;BUF_GET_HINT(b,n);check(n==int(code));b.free();
        // B41.0a: Word/Bool identities are not fixed-width encodings.
        check(type.width==(foamScalarUsesWord(type.type) ? 0u : (1u<<(code&7))));
        if(type.kind==FoamScalarKind::Flo && type.width==16)check(type.carrier==FOAM_Bits16);
        if(type.kind==FoamScalarKind::Flo && type.width==128)check(type.carrier==FOAM_Bits128);
    }
    // Independent contract checks, beyond registry-driven round trips.
    struct Expected {const char *name;unsigned selector,args,results,argType,resultType;};
    for(auto e:{Expected{"Int32_Add",0x1500,2,1,21,21},
                Expected{"Int32_AddChk",0x1580,2,2,21,21},
                Expected{"Int32_Cmp",0x1510,2,1,21,0},
                Expected{"Nat64_Div",0x1e03,2,2,30,30},
                Expected{"Flo64_MulAdd",0x2606,3,1,38,38},
                Expected{"Flo64_Cmp",0x2610,2,1,38,0},
                Expected{"Flo16_Add",0x2400,2,1,36,36},
                Expected{"Flo16_Cmp",0x2410,2,1,36,0},
                Expected{"Flo16_EQ",0x2411,2,1,36,8},
                Expected{"Flo16_Sqrt",0x2407,1,1,36,36},
                Expected{"Flo16_Next",0x2408,1,1,36,36},
                Expected{"Flo16ToFlo32",0x2417,1,1,36,37},
                Expected{"Flo32ToFlo16",0x2533,1,1,37,36},
                Expected{"Flo64ToFlo16",0x2633,1,1,38,36},
                Expected{"Flo128ToFlo16",0x2733,1,1,39,36},
                Expected{"Flo128ToFlo32",0x2734,1,1,39,37},
                Expected{"Flo16ToFlo64",0x2435,1,1,36,38},
                Expected{"Flo128ToFlo64",0x2735,1,1,39,38},
                Expected{"Flo16ToFlo128",0x2436,1,1,36,39},
                Expected{"Flo32ToFlo128",0x2536,1,1,37,39},
                Expected{"Flo64ToFlo128",0x2636,1,1,38,39},
                Expected{"Bits16_BitcastFlo16",0x2437,1,1,12,36},
                Expected{"Flo16_BitcastBits16",0x2438,1,1,36,12},
                Expected{"Bits32_BitcastFlo32",0x2537,1,1,13,37},
                Expected{"Flo32_BitcastBits32",0x2538,1,1,37,13},
                Expected{"Bits64_BitcastFlo64",0x2637,1,1,14,38},
                Expected{"Flo64_BitcastBits64",0x2638,1,1,38,14},
                Expected{"Bits128_BitcastFlo128",0x2737,1,1,15,39},
                Expected{"Flo128_BitcastBits128",0x2738,1,1,39,15},
                Expected{"Flo16_IsZero",0x242c,1,1,36,8},
                Expected{"Bits128_Concat",0x0f24,2,1,14,15},
                Expected{"Char32_Valid",0x2d18,1,1,45,8},
                Expected{"Char32_EQ",0x2d11,2,1,45,8},
                Expected{"Char32_NE",0x2d12,2,1,45,8},
                Expected{"Char32_LT",0x2d13,2,1,45,8},
                Expected{"Char32_LE",0x2d14,2,1,45,8},
                Expected{"Convert128_SignExtend1",0x4702,1,1,8,15},
                Expected{"Convert128_ZeroExtend64",0x4710,1,1,14,15},
                Expected{"Convert32_IntToNatSat",0x4540,1,1,21,29},
                Expected{"Convert32_NatToIntSat",0x4541,1,1,29,21}}) {
        currentOp=e.selector;
        FoamOp selector;FoamOpInfo info{};
        check(foamOpFromName(e.name,selector) && selector==e.selector && foamOpInfo(selector,info));
        check(info.argumentCount()==e.args && info.resultCount()==e.results);
        check(info.argument(0).scalar.code==e.argType);
        check(e.resultType ? info.result(0).scalar.code==e.resultType : info.result(0).type==FOAM_SInt);
    }
    FoamOp flo16Add;FoamOpInfo flo16AddInfo{};
    check(foamOpFromName("Flo16_Add",flo16Add) && foamOpInfo(flo16Add,flo16AddInfo)
          && flo16AddInfo.argumentCount()==2
          && flo16AddInfo.argument(0).scalar.code==36
          && flo16AddInfo.argument(1).scalar.code==36);
    FoamOp checkedFloat;FoamOpInfo checkedFloatInfo{};
    FoamOp checkedAdd;FoamOpInfo checkedAddInfo{};
    check(foamOpFromName("Int32_AddChk",checkedAdd) && foamOpInfo(checkedAdd,checkedAddInfo));
    check(checkedAddInfo.result(0).type==FOAM_Bits32
          && checkedAddInfo.result(1).type==FOAM_Bits1);
    check(foamOpFromName("Flo64ToInt32Chk",checkedFloat) && checkedFloat==0x269a
          && foamOpInfo(checkedFloat,checkedFloatInfo));
    check(checkedFloatInfo.argumentCount()==1 && checkedFloatInfo.resultCount()==2
          && checkedFloatInfo.argument(0).type==FOAM_DFlo
          && checkedFloatInfo.result(0).type==FOAM_Bits32
          && checkedFloatInfo.result(1).type==FOAM_Bits1);
    for(auto entry:{std::pair<const char*,unsigned>{"Flo64ToInt16Chk",0x2698},
                    {"Flo64ToInt64Chk",0x269c},{"Flo64ToInt128Chk",0x269e}}) {
        FoamOp selector;FoamOpInfo info{};
        check(foamOpFromName(entry.first,selector) && selector==entry.second && foamOpInfo(selector,info));
        unsigned width=entry.second==0x2698?16:entry.second==0x269c?64:128;
        check(info.argumentCount()==1 && info.resultCount()==2 && info.argument(0).type==FOAM_DFlo);
        check(info.result(0).scalar.code==16+(width==16?4:width==64?6:7));
        check(info.result(1).type==FOAM_Bits1);
        for(auto backend:{FoamOpBackend::Interpreter,FoamOpBackend::C99,FoamOpBackend::CommonLisp,FoamOpBackend::Scheme})
            check(info.support(backend)==FoamOpSupport::Implemented);
    }
    const char *flo128Destinations[]={"Int16","Nat16","Int32","Nat32","Int64","Nat64","Int128","Nat128"};
    // Independently fixed signatures and totality of typed carry operations.
    for(unsigned widthCode=0;widthCode<8;++widthCode)
    for(unsigned operation=37;operation<=38;++operation) {
        FoamOp candidate=0x0800+(widthCode<<8)+operation;FoamOpInfo carry{};
        check(foamOpInfo(candidate,carry));
        check(carry.argumentCount()==3 && carry.resultCount()==2);
        check(carry.argument(0).type==FOAM_Bits1 && carry.result(1).type==FOAM_Bits1);
        check(carry.argument(1).scalar.code==8+widthCode &&
              carry.argument(2).scalar.code==8+widthCode &&
              carry.result(0).scalar.code==8+widthCode);
        check(!carry.hasSideEffects() && carry.exceptions()==FoamOpException::CannotRaise);
    }
    unsigned registered=0,familyCounts[32]{};
    for(unsigned op=2048;op<65536;++op) {
        currentOp=op;FoamOpInfo info{};if(!foamOpInfo(op,info))continue;++registered;++familyCounts[foamOpFamily(op)];
        check(info.orthogonal && !info.legacy);
        for(auto backend:{FoamOpBackend::Interpreter,FoamOpBackend::C99,FoamOpBackend::CommonLisp,FoamOpBackend::Scheme})check(info.support(backend)==((backend==FoamOpBackend::C99 || backend==FoamOpBackend::Interpreter || backend==FoamOpBackend::CommonLisp || backend==FoamOpBackend::Scheme) ? foamScalarSupport(info.selector,backend) : FoamOpSupport::Unsupported));
        std::string name=info.name();FoamOp decoded=0;
        check(name.find('.')==std::string::npos && foamOpFromName(name,decoded) && decoded==op);
        Foam f=foamNewEmpty(FOAM_BCall,info.argumentCount()+1);foamArgv(f)[0].data=op;
        for(unsigned i=0;i<info.argumentCount();++i) {
            auto slot=info.argument(i);if(slot.scalar.code) {FoamScalarInfo type;check(foamScalarInfo(slot.scalar,type) && type.carrier==slot.type);} else check(slot.type!=FOAM_NOp);
            foamArgv(f)[i+1].code=scalarZero(slot.type);
        }
        for(unsigned i=0;i<info.resultCount();++i) {auto slot=info.result(i);if(slot.scalar.code) {FoamScalarInfo type;check(foamScalarInfo(slot.scalar,type) && type.carrier==slot.type);} else check(slot.type!=FOAM_NOp);}
        foamBuiltinValidate(f);
        Buffer b=Buffer::create();foamToBuffer(b,f);b.start();Foam back=foamFrBuffer(b);check(equal(f,back));foamFree(back);b.free();
        FILE *file=tmpfile();check(file!=nullptr);foamWrSExpr(file,f,0);rewind(file);back=foamRdSExpr(file,nullptr,nullptr);check(equal(f,back));foamFree(back);fclose(file);foamFree(f);
    }
    // Integer MinVal/MaxVal are zero-argument typed constants. Check exact
    // selector spellings, results and evaluator bit patterns without invoking
    // host signed arithmetic (especially for 128-bit endpoints).
    for(unsigned widthCode=0;widthCode<8;++widthCode) for(unsigned family:{2u,3u})
    for(unsigned operation:{29u,30u}) {
        FoamOp candidate;FoamOpInfo constant{};
        check(foamOpEncode(family,widthCode,0,operation,candidate));
        check(foamOpInfo(candidate,constant) && constant.argumentCount()==0 && constant.resultCount()==1);
        check(constant.name()==std::string(family==2?"Int":"Nat")+std::to_string(1u<<widthCode)+(operation==29?"_MinVal":"_MaxVal"));
        check(constant.result(0).scalar.code==(family==2?16:24)+widthCode);
        foamc_result result{};check(foamcScalarEvaluate(candidate,nullptr,result)==FOAMC_OK && result.count==1);
        unsigned width=1u<<widthCode;uint64_t lo=0,hi=0;
        if(width==128) {
            if(family==2) {hi=operation==29?UINT64_C(0x8000000000000000):UINT64_C(0x7fffffffffffffff);lo=operation==29?0:UINT64_MAX;}
            else {lo=operation==29?0:UINT64_MAX;hi=operation==29?0:UINT64_MAX;}
        } else {
            uint64_t sign=UINT64_C(1)<<(width-1);
            lo=family==2?(operation==29?sign:sign-1):(operation==29?0:(sign<<1)-1);
            if(width<64) lo&=(UINT64_C(1)<<width)-1;
        }
        check(result.values[0].bits.lo==lo && result.values[0].bits.hi==hi);
    }
    unsigned zeroOneConstants=0;
    for(unsigned widthCode=4;widthCode<8;++widthCode) for(unsigned family:{2u,3u})
    for(unsigned operation:{31u,32u}) {
        FoamOp candidate;FoamOpInfo constant{};
        check(foamOpEncode(family,widthCode,0,operation,candidate));
        check(foamOpInfo(candidate,constant) && constant.argumentCount()==0 && constant.resultCount()==1);
        check(constant.name()==std::string(family==2?"Int":"Nat")+std::to_string(1u<<widthCode)+(operation==31?"_Zero":"_One"));
        check(constant.result(0).scalar.code==(family==2?16:24)+widthCode);
        foamc_result result{};check(foamcScalarEvaluate(candidate,nullptr,result)==FOAMC_OK && result.count==1);
        check(result.values[0].bits.lo==(operation==31?0:1) && result.values[0].bits.hi==0);
        ++zeroOneConstants;
    }
    check(zeroOneConstants==16);
    // Existing assignments plus widening signatures and typed constants.
    unsigned extensions=0;
    for(unsigned destination=0;destination<8;++destination)
    for(unsigned source=0;source<8;++source)
    for(unsigned operation:{2u+source,10u+source}) {
        FoamOp candidate;foamOpEncode(8,destination,0,operation,candidate);
        FoamOpInfo extension{};
        check(foamOpInfo(candidate,extension)==(source<destination));
        if(source>=destination)continue;
        ++extensions;
        check(extension.argumentCount()==1 && extension.resultCount()==1);
        check(foamFixedBitWidth(extension.argument(0).type)==(1u<<source));
        check(foamFixedBitWidth(extension.result(0).type)==(1u<<destination));
        check(!extension.hasSideEffects() && extension.exceptions()==FoamOpException::CannotRaise);
    }
    unsigned truncations=0;
    for(unsigned source=0;source<8;++source) for(unsigned destination=0;destination<source;++destination) {
        FoamOp candidate;foamOpEncode(8,destination,0,18+source,candidate);FoamOpInfo trunc{};
        check(foamOpInfo(candidate,trunc));++truncations;
        check(trunc.argumentCount()==1 && trunc.resultCount()==1);
        check(trunc.argument(0).scalar.code==8+source && trunc.result(0).scalar.code==8+destination);
        check(trunc.name()==std::string("Bits")+std::to_string(1u<<source)+"_Trunc"+std::to_string(1u<<destination));
    }
    unsigned numericWidenings=0;
    const char *sourceNames[]={"Int","Nat","Nat"},*destinationNames[]={"Int","Nat","Int"};
    for(unsigned kind=0;kind<3;++kind) for(unsigned source=0;source<8;++source)
    for(unsigned destination=source+1;destination<8;++destination) {
        FoamOp candidate;foamOpEncode(8,destination,0,26+kind*8+source,candidate);FoamOpInfo conversion{};
        check(foamOpInfo(candidate,conversion));++numericWidenings;
        check(conversion.argumentCount()==1 && conversion.resultCount()==1);
        check(conversion.argument(0).scalar.code==(kind==0?16:24)+source);
        check(conversion.result(0).scalar.code==(kind==1?24:16)+destination);
        check(conversion.name()==std::string(sourceNames[kind])+std::to_string(1u<<source)+"To"+destinationNames[kind]+std::to_string(1u<<destination));
    }
    // B50 adds16 Bits carry/borrow hints and10 Chain64 hints, followed
    // by16 Bits and6 mathematically threaded Chain64 identified signatures.
    // This is distinct from the inherited nine-entry legacy inventory defect.
    check(extensions==56 && truncations==28 && numericWidenings==84 && registered==scalarRegistryCount);
    // Checked arithmetic uses (value, validity) and the established selector formula.
    unsigned checkedArithmetic=0;
    for(unsigned widthCode=4;widthCode<=7;++widthCode) {
        const unsigned width=1u<<widthCode;
        for(unsigned family:{2u,3u}) for(unsigned operation:{0u,1u,2u}) {
            FoamOp candidate;foamOpEncode(family,widthCode,2,operation,candidate);
            FoamOpInfo checked{};check(foamOpInfo(candidate,checked));++checkedArithmetic;
            check(checked.argumentCount()==2 && checked.resultCount()==2);
            check(checked.argument(0).scalar.code==(family==2?16:24)+widthCode);
            check(checked.result(0).scalar.code==(family==2?16:24)+widthCode);
            check(checked.result(1).type==FOAM_Bits1);
            check(checked.name()==std::string(family==2?"Int":"Nat")+std::to_string(width)+(operation==0?"_AddChk":operation==1?"_SubChk":"_MulChk"));
            check(candidate==(family==2?0x1000:0x1800)+(widthCode<<8)+0x80+operation);
            for(auto backend:{FoamOpBackend::Interpreter,FoamOpBackend::C99,FoamOpBackend::CommonLisp,FoamOpBackend::Scheme})
                check(checked.support(backend)==FoamOpSupport::Implemented);
        }
    }
    for(unsigned widthCode=4;widthCode<=7;++widthCode) for(unsigned operation:{4u,5u}) {
        FoamOp candidate;foamOpEncode(2,widthCode,2,operation,candidate);FoamOpInfo checked{};
        check(foamOpInfo(candidate,checked));++checkedArithmetic;
        check(checked.argumentCount()==1 && checked.resultCount()==2);
        check(checked.argument(0).scalar.code==16+widthCode && checked.result(0).scalar.code==16+widthCode);
        check(checked.result(1).type==FOAM_Bits1);
        check(checked.name()==std::string("Int")+std::to_string(1u<<widthCode)+(operation==4?"_NegChk":"_AbsChk"));
        for(auto backend:{FoamOpBackend::Interpreter,FoamOpBackend::C99,FoamOpBackend::CommonLisp,FoamOpBackend::Scheme})check(checked.support(backend)==FoamOpSupport::Implemented);
    }
    check(checkedArithmetic==32);
    const unsigned i2fops[]={62,63,56,57,58,59,60,61};
    const unsigned intcodes[]={20,28,21,29,22,30,23,31};
    const char *i2fnames[]={"Int16ToFlo128","Nat16ToFlo128","Int32ToFlo128","Nat32ToFlo128",
                            "Int64ToFlo128","Nat64ToFlo128","Int128ToFlo128","Nat128ToFlo128"};
    for(unsigned i=0;i<8;++i) {
        FoamOp selector;check(foamOpEncode(8,7,0,i2fops[i],selector));FoamOpInfo info{};
        check(foamOpInfo(selector,info) && info.name()==std::string(i2fnames[i]));
        check(info.argumentCount()==1 && info.resultCount()==1 && info.argument(0).scalar.code==intcodes[i] && info.result(0).scalar.code==39);
        for(auto backend:{FoamOpBackend::Interpreter,FoamOpBackend::C99,FoamOpBackend::CommonLisp,FoamOpBackend::Scheme})
            check(info.support(backend)==FoamOpSupport::Implemented);
    }
    for(unsigned i=0;i<8;++i) {
        FoamOp selector;check(foamOpEncode(4,7,0,24+i,selector));FoamOpInfo info{};
        check(foamOpInfo(selector,info) && info.name()==std::string("Flo128To")+flo128Destinations[i]);
        check(info.argumentCount()==1 && info.resultCount()==1 && info.argument(0).scalar.code==39 && info.result(0).scalar.code==intcodes[i]);
        for(auto backend:{FoamOpBackend::Interpreter,FoamOpBackend::C99,FoamOpBackend::CommonLisp,FoamOpBackend::Scheme})
            check(info.support(backend)==FoamOpSupport::Implemented);
    }
    constexpr unsigned expectedCounts[]={0,220,196,156,199,5,0,26,219};
    for(unsigned f=1;f<32;++f)check(familyCounts[f]==(f<9 ? expectedCounts[f] : 0));
    FoamOp op; FoamOpInfo info{};
    for(const char *name:{"Int1_Add","Int2_AddSat","Int4_Neg","Int32.Add","Int032_Add","Flo64_MulAddRnd","Bits128_Extract","Wide64_MulHiLo","Mod64_AddMod","Int32_IsEven","Int32_IsOdd"})check(!foamOpFromName(name,op));
    check(foamOpFromName("Int32_Cmp",op) && foamOpInfo(op,info)
          && info.argumentCount()==2 && info.resultCount()==1
          && info.result(0).type==FOAM_SInt);
    check(foamOpFromName("Convert32_IntToNatSat",op));check(foamOpInfo(op,info) && (info.argument(0).scalar.code>>3)==2 && (info.result(0).scalar.code>>3)==3);
    check(foamOpFromName("Convert32_NatToIntSat",op));
    check(foamOpFromName("Chain64_MulLoHI",op) && foamOpFamily(op)==7 && foamOpWidth(op)==6 && foamOpOperation(op)==2);
    check(foamOpInfo(op,info) && info.argumentCount()==2 && info.resultCount()==2
          && foamFixedBitWidth(info.argument(0).type)==64 && info.argument(0).scalar.code==14
          && info.result(0).scalar.code==14 && info.result(1).scalar.code==14);
    check(foamOpFromName("Chain64_MulAdd",op) && foamOpInfo(op,info)
          && info.argumentCount()==4 && info.resultCount()==2);
    check(foamOpFromName("Chain64_MulSub",op) && foamOpInfo(op,info)
          && info.argumentCount()==4 && info.resultCount()==2);
    check(!info.hasSideEffects() && info.exceptions()==FoamOpException::CannotRaise);
    check(foamOpFromName("Chain64_DivLoHI",op) && foamOpInfo(op,info)
          && info.argumentCount()==3 && info.resultCount()==3);
    check(foamOpFromName("Bits64_ShL",op) && foamOpInfo(op,info)
          && info.argument(1).scalar.code==30 && info.resultCount()==1);
    for(auto e:{Expected{"Int16ToFlo32",0x4532,1,1,20,37},
                Expected{"Nat16ToFlo32",0x4533,1,1,28,37},
                Expected{"Int16ToFlo64",0x4634,1,1,20,38},
                Expected{"Nat16ToFlo64",0x4635,1,1,28,38},
                Expected{"Int32ToFlo64",0x4636,1,1,21,38},
                Expected{"Nat32ToFlo64",0x4637,1,1,29,38}}) {
        FoamOp selector;FoamOpInfo conversion{};
        check(foamOpFromName(e.name,selector) && selector==e.selector && foamOpInfo(selector,conversion));
        check(conversion.argumentCount()==1 && conversion.resultCount()==1);
        check(conversion.argument(0).scalar.code==e.argType && conversion.result(0).scalar.code==e.resultType);
    }
    // Flo128 uses the portable Bits128 two-limb carrier and its constants
    // have zero arguments with exact IEEE interchange encodings.
    struct F128Expected {const char *name;uint64_t lo,hi;};
    const F128Expected f128Expected[]={
      {"Flo128_Zero",0,0},{"Flo128_One",0,UINT64_C(0x3fff000000000000)},
      {"Flo128_NegZero",0,UINT64_C(0x8000000000000000)},
      {"Flo128_NegOne",0,UINT64_C(0xbfff000000000000)},
      {"Flo128_MinVal",UINT64_MAX,UINT64_C(0xfffeffffffffffff)},
      {"Flo128_MaxVal",UINT64_MAX,UINT64_C(0x7ffeffffffffffff)},
      {"Flo128_Eps",0,UINT64_C(0x3f8f000000000000)},
      {"Flo128_MinNorm",0,UINT64_C(0x0001000000000000)},
      {"Flo128_MinSub",1,0},{"Flo128_PosInf",0,UINT64_C(0x7fff000000000000)},
      {"Flo128_NegInf",0,UINT64_C(0xffff000000000000)},
      {"Flo128_QNaN",0,UINT64_C(0x7fff800000000000)}};
    for(const auto &e:f128Expected) {
        FoamOp selector{};FoamOpInfo metadata{};foamc_result result{};
        check(foamOpFromName(e.name,selector) && foamOpInfo(selector,metadata));
        check(metadata.argumentCount()==0 && metadata.resultCount()==1
              && metadata.result(0).type==FOAM_Bits128
              && metadata.result(0).scalar.code==39);
        check(foamcScalarEvaluate(selector,nullptr,result)==FOAMC_OK && result.count==1
              && result.values[0].bits.lo==e.lo && result.values[0].bits.hi==e.hi);
    }
    // The result slot is IntW even though the selector's serialized identity
    // and the returned machine-word bit pattern remain unchanged.
    auto runCmp=[&](const char *name,foamc_value a,foamc_value b,uint64_t expected) {
        FoamOp selector{};FoamOpInfo metadata{};foamc_result result{};
        check(foamOpFromName(name,selector) && foamOpInfo(selector,metadata));
        check(metadata.result(0).type==FOAM_SInt);
        foamc_value args[]={a,b};
        check(foamcScalarEvaluate(selector,args,result)==FOAMC_OK && result.count==1);
        if(result.values[0].bits.lo!=expected || result.values[0].bits.hi!=0) fprintf(stderr,"Cmp mismatch %s expected=%llu actual=%llu hi=%llu\n",name,(unsigned long long)expected,(unsigned long long)result.values[0].bits.lo,(unsigned long long)result.values[0].bits.hi);
        check(result.values[0].bits.lo==expected && result.values[0].bits.hi==0);
    };
    for(unsigned width:{1u,2u,4u,8u,16u,32u,64u,128u}) {
        unsigned code=0;while((1u<<code)!=width)++code;
        foamc_value neg{},zero{},pos{},max{};
        if(width==128) {neg.bits=foamc_make(0,UINT64_C(0x8000000000000000));pos.bits=foamc_make(1,0);max.bits=foamc_make(UINT64_MAX,UINT64_MAX);}
        else {uint64_t mask=width==64 ? UINT64_MAX : (UINT64_C(1)<<width)-1;neg.bits=foamc_make(UINT64_C(1)<<(width-1),0);pos.bits=foamc_make(1,0);max.bits=foamc_make(mask,0);}
        char name[32];std::snprintf(name,sizeof(name),"Int%u_Cmp",width);
        runCmp(name,neg,zero,UINT64_MAX);runCmp(name,zero,zero,0);
        if(width==1) runCmp(name,zero,neg,1); else runCmp(name,pos,zero,1);
        std::snprintf(name,sizeof(name),"Nat%u_Cmp",width);
        runCmp(name,zero,max,UINT64_MAX);runCmp(name,max,max,0);runCmp(name,max,zero,1);
    }
    foamc_value f32a{},f32b{},f64a{},f64b{};foamc_result cmpResult{};FoamOp cmpOp{};
    check(foamOpFromName("Flo32_Cmp",cmpOp));
    f32a.f32=-INFINITY;f32b.f32=INFINITY;foamc_value f32args[]={f32a,f32b};
    check(foamcScalarEvaluate(cmpOp,f32args,cmpResult)==FOAMC_OK && cmpResult.values[0].bits.lo==UINT64_MAX);
    f32a.f32=-0.0f;f32b.f32=0.0f;f32args[0]=f32a;f32args[1]=f32b;
    check(foamcScalarEvaluate(cmpOp,f32args,cmpResult)==FOAMC_OK && cmpResult.values[0].bits.lo==0);
    f32a.f32=NAN;f32args[0]=f32a;
    check(foamcScalarEvaluate(cmpOp,f32args,cmpResult)==FOAMC_OK && cmpResult.values[0].bits.lo==0);
    check(foamOpFromName("Flo64_Cmp",cmpOp));
    f64a.f64=-INFINITY;f64b.f64=INFINITY;foamc_value f64args[]={f64a,f64b};
    check(foamcScalarEvaluate(cmpOp,f64args,cmpResult)==FOAMC_OK && cmpResult.values[0].bits.lo==UINT64_MAX);
    f64a.f64=NAN;f64args[0]=f64a;
    check(foamcScalarEvaluate(cmpOp,f64args,cmpResult)==FOAMC_OK && cmpResult.values[0].bits.lo==0);
    printf("%u %u\n",checks,registered);
}
