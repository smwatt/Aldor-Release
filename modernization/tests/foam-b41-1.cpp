// B41.1 — Scalar Semantic Foundation. Independent finite integer/bit oracles.
#include "axltop.h"
#include "foamscalarsem.h"
#include <bit>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <vector>
#include <string>
#include <map>
using namespace aldor::scalar;
static std::map<std::string,unsigned> counts;
static const char *group;
#define CHECK(x) do { if (!(x)) { std::fprintf(stderr,"%s:%d %s: %s\n",__FILE__,__LINE__,group,#x); std::exit(1); } ++counts[group]; } while(0)
static FoamOp op(const std::string &s) { FoamOp o{}; CHECK(foamOpFromName(s,o));return o; }
static Foam lit(unsigned w,std::uint64_t lo,std::uint64_t hi=0) {
    Foam f=materialize({FoamTag(FOAM_Bits1+std::countr_zero(w)),{lo,hi}});CHECK(f);return f;
}
static Constant value(Foam f,Target t={}) { Constant c;CHECK(readConstant(f,c,t)==Refusal::None);return c; }
static void release(Evaluation &r) { for (auto f:r.values()) foamFree(f); }
static Evaluation call(FoamOp o,std::initializer_list<Foam> a,Target t={}) { return evaluate(o,std::span<const Foam>(a.begin(),a.size()),t); }
static void expect(FoamOp o,std::initializer_list<Foam> a,FoamTag type,std::uint64_t lo,std::uint64_t hi=0,Target t={}) {
    auto r=call(o,a,t);CHECK(r.refusal==Refusal::None && r.values().size()==1);
    auto c=value(r.values()[0],t);CHECK(c.carrier==type && c.bits.lo==lo && c.bits.hi==hi);release(r);
}
int main(int argc,char **argv)
{
    osInit();dbInit();sxiInit();foamInit();
    if (argc==2 && std::string(argv[1])=="coverage") {
        std::puts("identity\tname\tclassification\tevaluator\tresults\tinterpreter_support");
        for(unsigned n=0;n<=UINT16_MAX;++n) {
            FoamOpInfo info{};if(!foamOpInfo(n,info))continue;
            std::printf("%u\t%s\t%u\t%s\t%u\t%u\n",n,info.name(),unsigned(operation(n)),hasEvaluator(n)?"audited-conditional":"refuse",info.resultCount(),unsigned(info.support(FoamOpBackend::Interpreter)));
        }
        return 0;
    }
    group="symbolic-width-and-types";
    for(unsigned w:{0u,16u,32u,64u}) {
        CHECK(foamRepresentationWidth(FOAM_Bool,{w})==w);
        CHECK(foamRepresentationWidth(FOAM_Box,{w})==0);
        CHECK(foamIsWordRepresentation(FOAM_Bool));CHECK(!foamIsWordRepresentation(FOAM_Bits64));
        auto b=foamNewBool(1);CHECK(value(b,{w,w}).carrier==FOAM_Bool);
        bool truth=false;CHECK(conditionValue(b,truth) && truth);foamFree(b);
        auto word=foamNew(FOAM_Word,1,1);Constant c;
        CHECK(readConstant(word,c,{w,w})==(w?Refusal::None:Refusal::UnknownWidth));foamFree(word);
    }
    Constant c;auto sint=foamNewSInt(1);CHECK(readConstant(sint,c)==Refusal::UnknownWidth);foamFree(sint);
    CHECK(!materialize({FOAM_Word,{1,0}}));
    auto bool2=foamNewBool(2);bool truth=true;
    CHECK(readConstant(bool2,c)==Refusal::NoncanonicalBool);CHECK(!conditionValue(bool2,truth) && truth);
    auto br=call(FOAM_BVal_BoolEQ,{bool2,bool2});CHECK(br.refusal==Refusal::NoncanonicalBool);foamFree(bool2);
    for (unsigned n:{0u,1u}) {
        auto b=foamNewBool(n),bit=lit(1,n);CHECK(value(bit).carrier!=value(b).carrier);
        auto cv=convert(FOAM_Bool,bit);CHECK(cv.refusal==Refusal::None);CHECK(conditionValue(cv.values()[0],truth) && truth==bool(n));release(cv);
        cv=convert(FOAM_Bits1,b);CHECK(cv.refusal==Refusal::None && value(cv.values()[0]).carrier==FOAM_Bits1);release(cv);
        cv=convert(FOAM_Word,b);CHECK(cv.refusal==Refusal::UnknownWidth);
        cv=convert(FOAM_Word,b,{32,32});CHECK(cv.refusal==Refusal::None && value(cv.values()[0],{32,32}).bits.lo==n);release(cv);
        auto cast=foamNewCast(FOAM_Bool,foamCopy(bit));CHECK(conditionValue(cast,truth) && truth==bool(n));foamFree(cast);
        CHECK(!conditionValue(bit,truth));foamFree(b);foamFree(bit);
    }
    group="small-bits-exhaustive";
    for(unsigned w:{1u,2u,4u}) {
        unsigned mask=(1u<<w)-1;auto tag=FoamTag(FOAM_Bits1+std::countr_zero(w));
        for(unsigned a=0;a<=mask;++a) {
            auto x=lit(w,a);expect(op("Bits"+std::to_string(w)+"_Not"),{x},tag,(~a)&mask);
            for(unsigned b=0;b<=mask;++b) {
                auto y=lit(w,b);
                for(auto name:{"And","Or","Xor","EQ","NE"}) {
                    unsigned expected=std::string(name)=="And"?(a&b):std::string(name)=="Or"?(a|b):std::string(name)=="Xor"?(a^b):std::string(name)=="EQ"?(a==b):(a!=b);
                    bool pred=std::string(name)=="EQ" || std::string(name)=="NE";
                    expect(op("Bits"+std::to_string(w)+"_"+name),{x,y},pred?FOAM_Bits1:tag,expected);
                }
                foamFree(y);
            }
            auto ext=op("Convert16_SignExtend"+std::to_string(w));
            expect(ext,{x},FOAM_Bits16,a&(1u<<(w-1))?(a|(~mask&65535)):a);
            expect(op("Convert16_ZeroExtend"+std::to_string(w)),{x},FOAM_Bits16,a);
            auto wide=lit(16,a+256);expect(op("Bits16_Trunc"+std::to_string(w)),{wide},tag,a);foamFree(wide);foamFree(x);
        }
    }
    group="integer-boundaries-and-tuples";
    for(unsigned w:{16u,32u,64u,128u}) {
        auto type=FoamTag(FOAM_Bits1+std::countr_zero(w));
        auto zero=lit(w,0),one=lit(w,1);
        auto mask=w==128?foamc_bits128{UINT64_MAX,UINT64_MAX}:foamc_bits128{w==64?UINT64_MAX:((UINT64_C(1)<<w)-1),0};
        auto max=materialize({type,mask});CHECK(max);
        std::string nat="Nat"+std::to_string(w),integer="Int"+std::to_string(w);
        expect(op(nat+"_Add"),{max,one},type,0);
        expect(op(nat+"_AddSat"),{max,one},type,mask.lo,mask.hi);
        auto r=call(op(nat+"_AddChk"),{max,one});CHECK(r.refusal==Refusal::None && r.values().size()==2);
        CHECK(value(r.values()[0]).bits.lo==0 && value(r.values()[1]).carrier==FOAM_Bits1 && value(r.values()[1]).bits.lo==0);release(r);
        auto sign=w==128?foamc_bits128{0,UINT64_C(1)<<63}:foamc_bits128{UINT64_C(1)<<(w-1),0};
        auto min=materialize({type,sign});CHECK(min);
        expect(op(integer+"_LT"),{min,zero},FOAM_Bits1,1);
        r=call(op(integer+"_NegChk"),{min});CHECK(r.refusal==Refusal::None && r.values().size()==2);
        CHECK(value(r.values()[0]).bits.lo==0 && value(r.values()[0]).bits.hi==0 && value(r.values()[1]).bits.lo==0);release(r);
        r=call(op(integer+"_Quo"),{one,zero});CHECK(r.refusal==Refusal::Preconditions && r.values().empty());
        r=call(op(integer+"_Quo"),{min,max});CHECK(r.refusal==Refusal::Preconditions && r.values().empty());
        expect(op(nat+"_LT"),{min,zero},FOAM_Bits1,0);
        r=call(op(integer+"_Quo"),{min,max});CHECK(r.refusal==Refusal::Preconditions && r.values().empty());
        r=call(op(integer+"_Div"),{one,zero});CHECK(r.refusal==Refusal::Preconditions && r.values().empty());
        r=call(op(integer+"_NegChk"),{min});CHECK(r.refusal==Refusal::None && r.values().size()==2 && value(r.values()[1]).bits.lo==0);release(r);
        auto seven=lit(w,7),three=lit(w,3);
        r=call(op(nat+"_Div"),{seven,three});CHECK(r.refusal==Refusal::None && r.values().size()==2);
        CHECK(value(r.values()[0]).bits.lo==2 && value(r.values()[1]).bits.lo==1);release(r);
        for(auto f:{zero,one,max,min,seven,three})foamFree(f);
    }
    // Small exact oracle uses C++ integers strictly within their safe range.
    for(int a=-20;a<=20;++a) for(int b=-20;b<=20;++b) {
        auto x=lit(16,unsigned(a)&65535),y=lit(16,unsigned(b)&65535);
        expect(op("Int16_Add"),{x,y},FOAM_Bits16,unsigned(a+b)&65535);
        expect(op("Int16_Mul"),{x,y},FOAM_Bits16,unsigned(a*b)&65535);
        expect(op("Int16_LT"),{x,y},FOAM_Bits1,a<b);
        if(b) {
            expect(op("Int16_Quo"),{x,y},FOAM_Bits16,unsigned(a/b)&65535);
            expect(op("Int16_Rem"),{x,y},FOAM_Bits16,unsigned(a%b)&65535);
        }
        foamFree(x);foamFree(y);
    }
    group="legacy-modern-correspondence";
    for(auto item:{std::pair{FOAM_BVal_CharEQ,0},std::pair{FOAM_BVal_CharNE,1},std::pair{FOAM_BVal_CharLT,1}}) {
        auto a=foamNewChar(65),b=foamNewChar(66);expect(item.first,{a,b},FOAM_Bool,item.second);foamFree(a);foamFree(b);
    }
    auto sa=foamNewSInt(40),sb=foamNewSInt(2);
    auto r=call(FOAM_BVal_SIntPlus,{sa,sb});CHECK(r.refusal==Refusal::UnknownWidth);
    expect(FOAM_BVal_SIntPlus,{sa,sb},FOAM_SInt,42,0,{32,32});
    auto overflow=foamNewSInt(2147483647);r=call(FOAM_BVal_SIntPlus,{overflow,sb},{32,32});CHECK(r.refusal==Refusal::Preconditions);foamFree(overflow);
    foamFree(sa);foamFree(sb);
    CHECK(operation(FOAM_BVal_DFloMin)==Operation::SmallestNormal);
    CHECK(operation(op("Flo64_MinVal"))==Operation::LowestFinite);
    expect(FOAM_BVal_DFloMin,{},FOAM_DFlo,UINT64_C(0x0010000000000000));
    expect(op("Flo64_MinVal"),{},FOAM_DFlo,UINT64_C(0xffefffffffffffff));
    expect(FOAM_BVal_SFloMin,{},FOAM_SFlo,0x00800000);
    expect(op("Flo32_MinVal"),{},FOAM_SFlo,0xff7fffff);
    CHECK(!isPredicate(op("Bits1_And")));CHECK(!isPredicate(op("Int1_MinVal")));CHECK(!isPredicate(op("Int32_Cmp")));CHECK(isPredicate(op("Int32_EQ")));
    group="strict-float-and-refusals";
    for(std::uint64_t bits:{UINT64_C(0),UINT64_C(0x8000000000000000),UINT64_C(0x7ff0000000000000),UINT64_C(0xfff0000000000000),UINT64_C(0x7ff8000000001234),UINT64_C(0x7ff0000000000001),UINT64_C(1)}) {
        auto x=materialize({FOAM_DFlo,{bits,0}});CHECK(x && value(x).bits.lo==bits);
        r=call(op("Flo64_Div"),{x,x});
        if(bits==1){CHECK(r.refusal==Refusal::None);CHECK(value(r.values()[0]).bits.lo==UINT64_C(0x3ff0000000000000));release(r);}
        else CHECK(r.refusal==Refusal::FloatingPoint && r.values().empty());
        CHECK(!selfDivisionIsOne(FOAM_BVal_DFloDivide,false,false,false));
        volatile double a=std::bit_cast<double>(bits);double quotient=a/a;
        if((bits&UINT64_C(0x7fffffffffffffff))==0 || (bits&UINT64_C(0x7ff0000000000000))==UINT64_C(0x7ff0000000000000))CHECK(std::isnan(quotient));
        foamFree(x);
    }
    CHECK(selfDivisionIsOne(FOAM_BVal_DFloDivide,true,true,true));
    CHECK(!selfDivisionIsOne(FOAM_BVal_DFloDivide,true,false,true));
    CHECK(!selfDivisionIsOne(FOAM_BVal_DFloDivide,true,true,false));
    auto narrow=lit(8,0);r=call(FoamOp(0x1300),{narrow,narrow});CHECK(r.refusal==Refusal::UnknownOperation);foamFree(narrow);
    auto x=lit(1,0);
    r=call(op("Int32_EQ"),{x,x});CHECK(r.refusal==Refusal::TypeMismatch);
    r=call(op("Bits1_Not"),{});CHECK(r.refusal==Refusal::Arity);
    r=call(65535,{});CHECK(r.refusal==Refusal::UnknownOperation);
    foamFree(x);
    group="condition-and-select-consumers";
    // Demonstrate folder-style evaluation -> typed result -> peephole-style read.
    auto a=lit(32,5),b=lit(32,6);
    for(auto name:{"Int32_EQ","Int32_NE"}) {
        r=call(op(name),{a,b});CHECK(r.refusal==Refusal::None && value(r.values()[0]).carrier==FOAM_Bits1);
        auto cv=convert(FOAM_Bool,r.values()[0]);CHECK(cv.refusal==Refusal::None);
        CHECK(conditionValue(cv.values()[0],truth) && truth==(std::string(name)=="Int32_NE"));release(cv);release(r);
    }
    foamFree(a);foamFree(b);
    for(int i:{-1,0,1,2}) {
        auto f=foamNewSInt(i);unsigned index=99;
        CHECK(selectIndex(f,2,index,{64,64})==(i>=0 && i<2));
        if(i>=0 && i<2)CHECK(index==unsigned(i));else CHECK(index==99);
        CHECK(!selectIndex(f,2,index));foamFree(f);
    }
    auto negative16=foamNewSInt(-1);unsigned untouched=99;
    CHECK(!selectIndex(negative16,100000,untouched,{16,16}) && untouched==99);foamFree(negative16);
    auto cast=foamNewCast(FOAM_SInt,lit(64,1));unsigned index=99;
    CHECK(selectIndex(cast,2,index,{64,64}) && index==1);CHECK(!selectIndex(cast,2,index));foamFree(cast);
    group="word-models-and-invalid-values";
    for(unsigned word:{0u,16u,32u,64u}) {
        FoamScalarInfo info{};CHECK(foamScalarInfo(foamScalarBoolType,info,word) && info.width==word);
        CHECK(foamScalarUsesWord(foamScalarBoolType));
        for(unsigned w:{1u,2u,4u,8u,16u,32u,64u,128u}) {
            auto f=lit(w,1);Constant c;
            CHECK(readConstant(f,c,{word,word})==Refusal::None && c.bits.lo==1);
            CHECK(foamIntrinsicWidth(c.carrier)==w);foamFree(f);
        }
        auto logical=foamNewBool(1);Constant c;
        CHECK(readConstant(logical,c,{word,word})==Refusal::None && c.carrier==FOAM_Bool);
        auto cv=convert(FOAM_Word,logical,{word,word});
        CHECK(cv.refusal==(word?Refusal::None:Refusal::UnknownWidth));release(cv);foamFree(logical);
    }
    Constant unchanged{FOAM_Char,{99,0}};
    auto bad=foamNewBool(2);CHECK(readConstant(bad,unchanged)==Refusal::NoncanonicalBool);
    CHECK(unchanged.carrier==FOAM_Char && unchanged.bits.lo==99);
    bool original=true;CHECK(!conditionValue(bad,original) && original);
    r=call(FOAM_BVal_BoolNot,{bad});CHECK(r.refusal==Refusal::NoncanonicalBool && r.values().empty());foamFree(bad);
    CHECK(!materialize({FOAM_Word,{1,0}},{128,128}));
    CHECK(!materialize({FOAM_SInt,{1,0}},{128,128}));
    auto logical=foamNewBool(1);r=convert(FOAM_Word,logical,{128,128});
    CHECK(r.refusal==Refusal::NotAudited && r.values().empty());foamFree(logical);
    r=call(FOAM_BVal_SInt0,{},{128,128});CHECK(r.refusal==Refusal::NotAudited);
    CHECK(!materialize({FOAM_Bits1,{2,0}}));CHECK(!materialize({FOAM_Bool,{2,0}}));
    bad=foamNewLoc(0);CHECK(readConstant(bad,unchanged)==Refusal::NotConstant);foamFree(bad);
    for(auto tag:{FOAM_SFlo,FOAM_DFlo}) {
        auto bits=tag==FOAM_SFlo?UINT64_C(0x80000000):UINT64_C(0x8000000000000000);
        auto f=materialize({tag,{bits,0}});CHECK(f && value(f).bits.lo==bits);foamFree(f);
    }
    for(unsigned w:{16u,128u}) {
        auto f=lit(w,1);r=call(op("Flo"+std::to_string(w)+"_Add"),{f,f});
        CHECK(r.refusal==Refusal::None && value(r.values()[0]).bits.lo==2);release(r);foamFree(f);
    }
    group="registry-whitelist-execution";
    for(unsigned id=0;id<=UINT16_MAX;++id) {
        if (!hasEvaluator(id)) continue;
        FoamOpInfo info{}; CHECK(foamOpInfo(id,info));
        std::vector<Foam> args;
        for(unsigned i=0;i<info.argumentCount();++i) {
            FoamTag type=info.argument(i).type;
            Foam f;
            if(type==FOAM_Arr) {
                CHECK(operation(id)==Operation::TextConversion);
                f=foamNewEmpty(FOAM_Arr,3);f->foamArr.baseType=FOAM_Char;
                f->foamArr.eltv[0]='1';f->foamArr.eltv[1]=0;
            }
            else f=type==FOAM_BInt?foamNewBInt(bintCopy(bint1)):type==FOAM_Ptr?foamNewNil():materialize({type,{1,0}},{64,64,true});
            CHECK(f);args.push_back(f);
        }
        auto result=evaluate(id,args,{64,64,true});
        std::printf("EVAL %u %s\n",id,refusalName(result.refusal));
        CHECK(result.refusal==Refusal::None || result.refusal==Refusal::FloatingPoint || result.refusal==Refusal::Preconditions);
        CHECK(operation(id)!=Operation::Unknown);
        if(result.refusal==Refusal::None) {
            CHECK(result.values().size()==info.resultCount());
            for(unsigned i=0;i<result.values().size();++i) {
                auto type=info.result(i).type;
                if(type==FOAM_BInt || type==FOAM_Ptr)
                    CHECK(foamTag(result.values()[i])==type || (type==FOAM_Ptr && foamTag(result.values()[i])==FOAM_Nil));
                else CHECK(value(result.values()[i],{64,64}).carrier==type);
            }
        }
        else CHECK(result.values().empty());
        release(result);for(auto f:args)foamFree(f);
    }
    for(auto [name,n]:counts)std::printf("GROUP %s %u\n",name.c_str(),n);
}
