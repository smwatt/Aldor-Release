// Stage 4B: exercise the production emission decision and optimizer directly.
#include "axltop.h"
#include "compcfg.h"
#include "foamscalarsem.h"
#include "compcfg.h"
#include "foamop.h"
#include "foam-scalar-literals.hpp"
#include "optfoam.h"
#include "of_inlin.h"
#include "of_cfold.h"
#include "foam_c.h"
#include <climits>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <string>

static unsigned passed,failed;
static void check(const char *name,bool ok) {
    printf("CHECK %s %s\n",ok?"PASS":"FAIL",name);
    ok?++passed:++failed;
}
static std::map<unsigned,unsigned> selectors(Foam f) {
    std::map<unsigned,unsigned> n;
    if(foamIsNewBuiltin(f))++n[unsigned(foamArgv(f)[0].data)];
    foamIter(f,a,{auto m=selectors(*a);for(auto p:m)n[p.first]+=p.second;});
    return n;
}
static unsigned tagged(Foam f,FoamTag tag) {
    unsigned n=foamTag(f)==tag;foamIter(f,a,n+=tagged(*a,tag));return n;
}
static void entering(const char *pass,Foam u,void *) {
    printf("PASS %s %zu\n",pass,selectors(u).size());
}
static void setup(Foam u) {
    foamIter(u->foamUnit.defs,a,{
        Foam p=(*a)->foamDef.rhs;
        if(foamTag(p)==FOAM_Prog && !foamOptInfo(p))
            foamOptInfo(p)=inlInfoNew(nullptr,p,nullptr,false);
    });
}
static Foam innerScalar(Foam f) {
    while(foamTag(f)==FOAM_Cast)f=f->foamCast.expr;
    return foamIsNewBuiltin(f)?f:Foam(nullptr);
}
static unsigned pointerUses(Foam tree,Foam target) {
    unsigned n=tree==target;foamIter(tree,a,n+=pointerUses(*a,target));return n;
}
static Foam unary(FoamBValTag op,Foam a) {return foamNew(FOAM_BCall,2,op,a);}
static Foam binary(FoamBValTag op,Foam a,Foam b) {return foamNew(FOAM_BCall,3,op,a,b);}
static void expectMapping(const char *name,Foam input,const char *expected,FoamTag resultType,bool lp64Only=true) {
    Foam output=foamEmitScalarOps(input),scalar=innerScalar(output);FoamOpInfo info{};
    bool eligible=!lp64Only || (sizeof(FiSInt)*CHAR_BIT==64);
    bool ok=eligible ? scalar && foamOpInfo(unsigned(foamArgv(scalar)[0].data),info) && std::string(info.name())==expected
                     : foamTag(output)==FOAM_BCall;
    check(name,ok);
    if(eligible && scalar) {
        check((std::string(name)+"-result-carrier").c_str(),foamTag(output)==FOAM_Cast ? output->foamCast.type==resultType : info.result(0).type==resultType);
        auto before=selectors(output);Foam snapshot=foamCopy(output);
        Foam again=foamEmitScalarOps(output);
        check((std::string(name)+"-idempotent").c_str(),selectors(again)==before && foamEqual(again,snapshot));
    }
}
static void expectFallback(const char *name,Foam input) {
    auto oldTag=foamTag(input);AInt op=input->foamBCall.op;
    Foam output=foamEmitScalarOps(input);
    check(name,foamTag(output)==oldTag && output->foamBCall.op==op);
}
static void broadenedTests() {
    expectMapping("small-unsigned-add",binary(FOAM_BVal_SIntPlus,foamNewSInt(19),foamNewSInt(23)),"Nat64_Add",FOAM_SInt);
    expectMapping("small-signed-add",binary(FOAM_BVal_SIntPlus,foamNewSInt(-19),foamNewSInt(23)),"Int64_Add",FOAM_SInt);
    expectMapping("small-positive-sub",binary(FOAM_BVal_SIntMinus,foamNewSInt(23),foamNewSInt(19)),"Nat64_Sub",FOAM_SInt);
    expectMapping("small-negative-sub",binary(FOAM_BVal_SIntMinus,foamNewSInt(19),foamNewSInt(23)),"Int64_Sub",FOAM_SInt);
    expectMapping("small-unsigned-mul",binary(FOAM_BVal_SIntTimes,foamNewSInt(7),foamNewSInt(6)),"Nat64_Mul",FOAM_SInt);
    expectMapping("small-signed-mul",binary(FOAM_BVal_SIntTimes,foamNewSInt(-7),foamNewSInt(6)),"Int64_Mul",FOAM_SInt);
    struct Arithmetic {FoamBValTag op;const char *nat,*integer;};
    for(auto a:{Arithmetic{FOAM_BVal_SIntQuo,"Nat64_Quo","Int64_Quo"},Arithmetic{FOAM_BVal_SIntRem,"Nat64_Rem","Int64_Rem"},Arithmetic{FOAM_BVal_SIntMod,"Nat64_Mod","Int64_Mod"}}) {
        expectMapping(a.nat,binary(a.op,foamNewSInt(7),foamNewSInt(3)),a.nat,FOAM_SInt);
        expectMapping(a.integer,binary(a.op,foamNewSInt(-7),foamNewSInt(-3)),a.integer,FOAM_SInt);
        expectFallback((std::string(a.nat)+"-zero-divisor").c_str(),binary(a.op,foamNewSInt(7),foamNewSInt(0)));
        expectFallback((std::string(a.nat)+"-unknown-divisor").c_str(),binary(a.op,foamNewSInt(7),foamNewPar(0)));
        expectFallback((std::string(a.nat)+"-interval-includes-zero").c_str(),binary(a.op,foamNewSInt(7),unary(FOAM_BVal_HIntToSInt,unary(FOAM_BVal_SIntToHInt,foamNewPar(0)))));
    }
    struct Comparison {FoamBValTag op;const char *nat,*integer;};
    for(auto a:{Comparison{FOAM_BVal_SIntEQ,"Nat64_EQ","Int64_EQ"},Comparison{FOAM_BVal_SIntNE,"Nat64_NE","Int64_NE"},Comparison{FOAM_BVal_SIntLT,"Nat64_LT","Int64_LT"},Comparison{FOAM_BVal_SIntLE,"Nat64_LE","Int64_LE"}}) {
        expectMapping(a.nat,binary(a.op,foamNewSInt(0),foamNewSInt(32767)),a.nat,FOAM_Bool);
        expectMapping(a.integer,binary(a.op,foamNewSInt(-32768),foamNewSInt(32767)),a.integer,FOAM_Bool);
        expectFallback((std::string(a.nat)+"-unknown-range").c_str(),binary(a.op,foamNewPar(0),foamNewSInt(0)));
    }
    expectMapping("byte-proof-add",binary(FOAM_BVal_SIntPlus,unary(FOAM_BVal_ByteToSInt,foamNew(FOAM_Byte,1,255)),unary(FOAM_BVal_ByteToSInt,foamNew(FOAM_Byte,1,255))),"Nat64_Add",FOAM_SInt);
    expectMapping("hint-proof-sub",binary(FOAM_BVal_SIntMinus,unary(FOAM_BVal_HIntToSInt,foamNew(FOAM_HInt,1,-32768)),unary(FOAM_BVal_HIntToSInt,foamNew(FOAM_HInt,1,32767))),"Int64_Sub",FOAM_SInt);
    expectMapping("bits64-not-zero",unary(FOAM_BVal_SIntNot,foamNewSInt(0)),"Bits64_Not",FOAM_SInt);
    expectMapping("bits64-and-negative",binary(FOAM_BVal_SIntAnd,foamNewSInt(-1),foamNewSInt(42)),"Bits64_And",FOAM_SInt);
    expectMapping("bits64-or-negative",binary(FOAM_BVal_SIntOr,foamNewSInt(-1),foamNewSInt(0)),"Bits64_Or",FOAM_SInt);
    expectMapping("bits64-xor-negative",binary(FOAM_BVal_SIntXOr,foamNewSInt(-1),foamNewSInt(42)),"Bits64_Xor",FOAM_SInt);
    check("negative-bits64-to-SInt-bridge",sizeof(FiSInt)*CHAR_BIT!=64 || fiBitsToSInt(UINT64_MAX)==-1);
    struct BoolOp {FoamBValTag op;const char *selector;};
    expectMapping("boolean-not-generic",unary(FOAM_BVal_BoolNot,foamNewPar(0)),"Bits1_Not",FOAM_Bool,false);
    for(auto b:{BoolOp{FOAM_BVal_BoolAnd,"Bits1_And"},BoolOp{FOAM_BVal_BoolOr,"Bits1_Or"},BoolOp{FOAM_BVal_BoolEQ,"Bits1_EQ"},BoolOp{FOAM_BVal_BoolNE,"Bits1_NE"}}) {
        expectMapping(b.selector,binary(b.op,foamNew(FOAM_Bool,1,1),foamNew(FOAM_Bool,1,0)),b.selector,FOAM_Bool,false);
        expectFallback((std::string(b.selector)+"-raw-Boolean-fallback").c_str(),binary(b.op,foamNewPar(0),foamNewPar(1)));
    }
    expectFallback("out-of-proof-range-32768",binary(FOAM_BVal_SIntPlus,foamNewSInt(32768),foamNewSInt(1)));
    expectFallback("out-of-proof-range-minus32769",binary(FOAM_BVal_SIntPlus,foamNewSInt(-32769),foamNewSInt(1)));
    expectFallback("general-signed-add-fallback",binary(FOAM_BVal_SIntPlus,foamNewPar(0),foamNewSInt(1)));
    expectFallback("general-bitwise-fallback",unary(FOAM_BVal_SIntNot,foamNewPar(0)));
    // Retain one evaluation of each range-proving conversion, even when its
    // operand is a stateful source call rather than a literal.
    expectFallback("unbounded-byte-conversion-fallback",binary(FOAM_BVal_SIntPlus,unary(FOAM_BVal_ByteToSInt,unary(FOAM_BVal_SIntToByte,foamNewSInt(1048576))),foamNewSInt(1)));
    expectFallback("bare-byte-call-fallback",binary(FOAM_BVal_SIntPlus,unary(FOAM_BVal_ByteToSInt,foamNew(FOAM_CCall,2,FOAM_Byte,foamNewPar(0))),foamNewSInt(1)));
    expectFallback("bare-hint-variable-fallback",binary(FOAM_BVal_SIntPlus,unary(FOAM_BVal_HIntToSInt,foamNewPar(0)),foamNewSInt(1)));
    Foam left=unary(FOAM_BVal_HIntToSInt,unary(FOAM_BVal_SIntToHInt,foamNew(FOAM_CCall,2,FOAM_SInt,foamNewPar(0))));
    Foam right=unary(FOAM_BVal_HIntToSInt,unary(FOAM_BVal_SIntToHInt,foamNew(FOAM_CCall,2,FOAM_SInt,foamNewPar(1))));
    Foam output=foamEmitScalarOps(binary(FOAM_BVal_SIntPlus,left,right));
    check("range-proof-operands-single-evaluation",pointerUses(output,left)==1 && pointerUses(output,right)==1);
    if(Foam scalar=innerScalar(output)) {
        check("range-proof-operands-left-to-right",pointerUses(foamArgv(scalar)[1].code,left)==1 && pointerUses(foamArgv(scalar)[2].code,right)==1);
    }
}
// Legacy controls exercise the real folder without scalar emission. The
// source-mode comparison must not obtain a false PASS from a broken oracle.
static void legacyBooleanFolding() {
    struct Logical {const char *name;};
    for(auto operation:{Logical{"BoolAnd"},Logical{"BoolOr"},Logical{"BoolEQ"},Logical{"BoolNE"}}) {
        for(unsigned a=0;a<2;++a)for(unsigned b=0;b<2;++b) {
            std::string source="(Unit (DFmt "
                "(DDecl Globals (GDecl Clos \"smoke\" -1 4 0 Init) (GDecl Bool \"answer\" -1 4 0 Foam)) "
                "(DDecl Consts (Decl Prog \"smoke\" -1 4)) "
                "(DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv)) "
                "(DDef (Def (Const 0) (Prog 0 0 NOp 0 8192 0 0 0 "
                "(DDecl Params) (DDecl Locals) (DFluid) (DEnv 4) "
                "(Seq (Set (Glo 1) (BCall "+std::string(operation.name)+" (Bool "+std::to_string(a)+") (Bool "+std::to_string(b)+"))) "
                "(Return (Values))))) (Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (Bool 0))))";
            FILE *file=tmpfile();if(!file){check("legacy-boolean-fixture-open",false);continue;}
            fputs(source.c_str(),file);rewind(file);
            Foam unit=foamRdSExpr(file,nullptr,nullptr);fclose(file);
            bool valid=foamAudit(unit);setup(unit);
            cfoldUnit(unit,true,true);
            Foam prog=unit->foamUnit.defs->foamDDef.argv[0]->foamDef.rhs;
            Foam rhs=prog->foamProg.body->foamSeq.argv[0]->foamSet.rhs;
            bool expected=std::string(operation.name)=="BoolAnd" ? bool(a&&b)
                :std::string(operation.name)=="BoolOr" ? bool(a||b)
                :std::string(operation.name)=="BoolEQ" ? a==b : a!=b;
            check(("legacy-fold-"+std::string(operation.name)+"-"+std::to_string(a)+std::to_string(b)).c_str(),
                  valid && foamAudit(unit) && foamTag(rhs)==FOAM_Bool && rhs->foamBool.BoolData==expected);
        }
    }
}
static void selfTest() {
    for(int q=0;q<=9;++q) {
        std::string level=std::to_string(q);
        optSetInit();
        check(("default-Q"+level).c_str(),optIsScalarEmitWanted());
        check("level-option",optSetOptimization(level.c_str())==0);
        check("Q-level-keeps-default-on",optIsScalarEmitWanted());
        check("enable-option",optSetOptimization("scalar-emit")==0 && optIsScalarEmitWanted());
        check("level-after-enable",optSetOptimization(level.c_str())==0 && optIsScalarEmitWanted());
        check("disable-option",optSetOptimization("no-scalar-emit")==0 && !optIsScalarEmitWanted());
        check("level-after-disable",optSetOptimization(level.c_str())==0 && !optIsScalarEmitWanted());
        check("enable-after-level",optSetOptimization("scalar-emit")==0 && optIsScalarEmitWanted());
    }
    optSetInit();check("all-keeps-default-on",optSetOptimization("all")==0 && optIsScalarEmitWanted());
    check("explicit-enable",optSetOptimization("scalar-emit")==0 && optIsScalarEmitWanted());
    check("no-all-keeps-emission-choice",optSetOptimization("no-all")==0 && optIsScalarEmitWanted());
    optSetInit();check("new-option-session-default-on",optIsScalarEmitWanted());

    unsigned count=0,implemented[4]{},approximate[4]{},unsupported[4]{};
    for(unsigned op=2048;op<65536;++op) {
        FoamOpInfo i{};if(!foamOpInfo(op,i))continue;++count;
        bool valid=true;
        for(unsigned b=0;b<4;++b) {
            auto support=i.support(FoamOpBackend(b));
            implemented[b]+=support==FoamOpSupport::Implemented;
            approximate[b]+=support==FoamOpSupport::Approximate;
            unsupported[b]+=support==FoamOpSupport::Unsupported;
            valid&=support!=FoamOpSupport::Unknown;
        }
        check(("registered-"+std::to_string(op)).c_str(),valid);
    }
    check("complete-registered-count",count==scalarRegistryCount);
    for(unsigned b=0;b<4;++b) {
        check(("executable-profile-"+std::to_string(b)).c_str(),implemented[b]+approximate[b]==scalarRegistryCount && unsupported[b]==0);
        check(("conformance-profile-"+std::to_string(b)).c_str(),implemented[b]==scalarRegistryCount && approximate[b]==0);
    }
    for(unsigned op=FOAM_BVAL_START;op<FOAM_BVAL_LIMIT;++op) {
        FoamOpInfo i{};
        check(("legacy-ordinal-"+std::to_string(op)).c_str(),foamOpInfo(op,i) && i.legacy==&foamBValInfo(op) && !i.orthogonal);
    }
    Foam lhs=foamNewSFlo(1.25),rhs=foamNewSFlo(-0.0);
    Foam input=foamNew(FOAM_BCall,3,FOAM_BVal_SFloPlus,lhs,rhs);
    Foam output=foamEmitScalarOps(input);FoamOpInfo info{};
    check("SFloPlus-emitted",foamIsNewBuiltin(output) && foamOpInfo(unsigned(foamArgv(output)[0].data),info) && std::string(info.name())=="Flo32_Add");
    if(foamIsNewBuiltin(output)) {
        check("SFlo-operands-same-order-single-evaluation",foamArgv(output)[1].code==lhs && foamArgv(output)[2].code==rhs);
        check("SFlo-signature",info.argumentCount()==2 && info.resultCount()==1 && info.argument(0).type==FOAM_SFlo && info.argument(1).type==FOAM_SFlo && info.result(0).type==FOAM_SFlo);
    }
    struct Fallback {FoamBValTag tag;const char *name;};
    for(auto f:{Fallback{FOAM_BVal_SIntPlus,"SIntPlus"},Fallback{FOAM_BVal_SFloTimesPlus,"SFloTimesPlus"},Fallback{FOAM_BVal_DFloTimesPlus,"DFloTimesPlus"},Fallback{FOAM_BVal_SIntDivide,"SIntDivide"}}) {
        const auto &legacy=foamBValInfo(f.tag);Foam call=foamNewEmpty(FOAM_BCall,legacy.argCount+1);call->foamBCall.op=f.tag;
        for(int a=0;a<legacy.argCount;++a)call->foamBCall.argv[a]=legacy.argTypes[a]==FOAM_DFlo?foamNewDFlo(1):legacy.argTypes[a]==FOAM_SFlo?foamNewSFlo(1):foamNewSInt(1);
        if(f.tag==FOAM_BVal_SIntPlus)call->foamBCall.argv[0]=foamNewPar(0);
        Foam translated=foamEmitScalarOps(call);
        check((std::string("fallback-")+f.name).c_str(),foamTag(translated)==FOAM_BCall && translated->foamBCall.op==f.tag && foamArgc(translated)==legacy.argCount+1);
    }
    expectMapping("double-multiply",binary(FOAM_BVal_DFloTimes,foamNewDFlo(2),foamNewDFlo(3)),"Flo64_Mul",FOAM_DFlo);
    broadenedTests();
    legacyBooleanFolding();
    printf("SUMMARY %u %u\n",passed,failed);
}
int main(int argc,char **argv) {
    osInit();dbInit();sxiInit();foamInit();optSetInit();compCfgInit(std::getenv("ALDORROOT"));
    compCfgInit(std::getenv("ALDORROOT"));
    if(argc==2 && !strcmp(argv[1],"self-test")){selfTest();return failed?1:0;}
    if(argc!=5 || strcmp(argv[1],"pipeline"))return 2;
    // This witness tests retention through historical passes after explicit
    // emission. Modern folders intentionally fold some of its constant calls;
    // their behavior is covered by their own differential/semantic suites.
    optSetOptimization("no-scalar-emit");
    optSetOptimization("no-cfold-new");
    optSetOptimization("no-peep-new");
    FILE *in=fopen(argv[2],"r");if(!in)return 2;
    Foam u=foamRdSExpr(in,nullptr,nullptr);fclose(in);
    if(!foamAudit(u))return 3;
    u=foamEmitScalarOps(u);setup(u);
    auto before=selectors(u);
    printf("INPUT-SCALARS %zu\n",before.size());
    optSetOptimization(argv[4]);
    u=optimizeFoam(u,entering,nullptr);
    auto after=selectors(u);bool audited=foamAudit(u);
    FILE *out=fopen(argv[3],"w");if(!out)return 2;
    foamWrSExpr(out,u,0);fclose(out);
    printf("AUDIT %d\n",audited);
    for(auto p:before)printf("SELECTOR %u %u %u\n",p.first,p.second,after[p.first]);
    unsigned nonlegacyNodes=0;
    for(auto p:after) nonlegacyNodes+=p.second;
    printf("SCALAR-NODES %u\n",nonlegacyNodes);
    printf("CANONICAL %d\n",tagged(u,FOAM_ScalarOp)==0 && tagged(u,FOAM_BitsOp)==0);
    return audited?0:4;
}
