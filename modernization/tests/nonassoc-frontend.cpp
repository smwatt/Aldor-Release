// Explicit grouping survives AbNorm; only grammatical delimiters are consumed.
#include "axltop.h"
#include "abnorm.h"
#include "parseby.h"
#include "gf_add.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
static unsigned passed;
static void check(bool ok,const char *name) {
    if(!ok){fprintf(stderr,"FAIL %s\n",name);exit(1);}++passed;
}
static AbSyn id(const char *name) {return abNewId(SrcPos::none,Symbol::intern(name));}
static AbSyn group(AbSyn a) {return abNewParen(SrcPos::none,a);}
static AbSyn add() {return abNewApply2(SrcPos::none,id("+"),id("a"),id("b"));}
static unsigned parens(AbSyn a) {
    unsigned n=abTag(a)==AB_Paren;
    if(!abIsLeaf(a))for(unsigned i=0;i<abArgc(a);++i)n+=parens(abArgv(a)[i]);
    return n;
}
int main() {
    osInit();dbInit();sxiInit();ssymInit();keyInit();
    AbSyn typeId=id("T");
    AbSyn typeView=group(abNewPretendTo(SrcPos::none,group(typeId),id("Type")));
    check(gen0EqualMods(typeView)==typeId,"runtime-type-hash-transparent-grouping");
    check(abHasTag(typeView,AB_Paren) && parens(typeView)==2,"type-hash-view-keeps-source-tree");
    AbSyn mapSignature=abNormal(abNewApply2(SrcPos::none,id("->"),id("P"),
            group(abNewComma2(SrcPos::none,id("R"),id("Q")))),false);
    check(abHasTag(abMapRet(mapSignature),AB_Comma),"map-result-delimiter-is-grammar");
    AbSyn declaredMap=abNormal(abNewApply2(SrcPos::none,id("->"),
            group(abNewDeclare(SrcPos::none,id("x"),id("T"))),id("R")),false);
    check(abHasTag(abMapArg(declaredMap),AB_Declare),"single-declared-map-argument-is-grammar");
    AbSyn defaultMap=abNormal(abNewApply2(SrcPos::none,id("->"),
            group(abNewDefine(SrcPos::none,abNewDeclare(SrcPos::none,id("x"),id("T")),id("v"))),id("R")),false);
    check(abHasTag(abMapArg(defaultMap),AB_Define),"single-default-map-argument-is-grammar");
    AbSyn singleton=abNormal(abNewApply2(SrcPos::none,id("->"),id("P"),group(id("R"))),false);
    check(abHasTag(abMapRet(singleton),AB_Paren),"grouped-single-type-expression-retained");
    AbSyn modifier=abNewPretendTo(SrcPos::none,id("A"),id("B"));
    AbSyn wrappedModifier=group(abCopy(modifier));
    abSetDefineIdx(modifier->abPretendTo.type,42);
    abTransferSemantics(modifier,wrappedModifier);
    check(abDefineIdx(wrappedModifier->abParen.expr->abPretendTo.type)==42,
            "semantic-transfer-includes-grouped-cast-type");
    check(parens(wrappedModifier)==1,"semantic-transfer-retains-grouping");
    AbSyn plainNestedHash=abNewApply1(SrcPos::none,id("F"),add());
    AbSyn groupedNestedHash=abNewApply1(SrcPos::none,id("F"),group(add()));
    check(abEqualModDeclares(plainNestedHash,groupedNestedHash),"nested-group-semantic-equality");
    check(abHashModDeclares(plainNestedHash)==abHashModDeclares(groupedNestedHash),
            "nested-group-semantic-hash-identity");
    check(abHash(plainNestedHash)!=abHash(groupedNestedHash),"nested-group-structural-hash-distinct");
    AbSyn a=abNormal(group(id("a")),false);
    check(abHasTag(a,AB_Paren),"literal-boundary-survives");
    check(abIsTheId(a->abParen.expr,Symbol::intern("a")),"child-identity");
    AbSyn c=abCopy(a);check(abEqual(a,c),"structural-copy");
    check(abHash(a)==abHash(c),"copy-hash");
    check(!abEqual(a,a->abParen.expr),"structural-group-distinct");
    check(abEqualModDeclares(a,a->abParen.expr),"semantic-identity");
    check(abHashModDeclares(a)==abHashModDeclares(a->abParen.expr),"semantic-hash");
    check(abPretty(a)[0]=='(',"prettyprints-parenthesis");
    abPutUse(a,AB_Use_RetValue);
    check(abUse(a->abParen.expr)==AB_Use_RetValue,"usage-context-identity");
    AbSyn nested=abNormal(group(group(add())),false);
    check(parens(nested)==2,"nested-expression-boundaries");
    AbSyn plain=abNormal(add(),false);
    check(parens(plain)==0,"implicit-grouping-no-boundary");
    AbSyn unary=abNormal(abNewPrefix(SrcPos::none,id("-"),group(add())),false);
    check(parens(unary)==1,"unary-operator-group-preserved");
    AbSyn call=abNormal(parseMakeJuxtapose(id("f"),group(add())),false);
    check(abApplyArgc(call)==1,"call-argument-count");
    check(parens(call)==0,"call-delimiter-only");
    call=abNormal(parseMakeJuxtapose(id("f"),group(group(add()))),false);
    check(parens(call)==1,"nested-call-expression-boundary");
    AbSyn comma=abNewComma2(SrcPos::none,id("a"),id("b"));
    call=abNormal(parseMakeJuxtapose(id("f"),group(group(comma))),false);
    check(abApplyArgc(call)==2,"nested-comma-argument-list");
    check(parens(call)==0,"comma-delimiters-not-expression-boundaries");
    AbSyn param=abNewDeclare(SrcPos::none,id("x"),id("T"));
    // The parser encodes (x:T):T +-> body with the return declaration
    // around its parameter syntax and an initially absent rtype slot.
    AbSyn signature=abNewDeclare(SrcPos::none,group(param),id("T"));
    AbSyn lambda=abNormal(abNewLambda(SrcPos::none,signature,abNewNothing(SrcPos::none),group(id("x"))),false);
    check(abHasTag(lambda->abLambda.param,AB_Comma),"lambda-parameters-normalized");
    check(abHasTag(abArgv(lambda->abLambda.param)[0],AB_Declare),"lambda-declaration-shape");
    check(abHasTag(lambda->abLambda.body,AB_Paren),"lambda-body-group-preserved");
    AbSyn assign=abNormal(abNewAssign(SrcPos::none,group(id("x")),group(add())),false);
    check(abHasTag(assign->abAssign.lhs,AB_Id),"assignment-lhs-syntax");
    check(abHasTag(assign->abAssign.rhs,AB_Paren),"assignment-value-boundary");
    AbSyn unit=abNormal(parseMakeJuxtapose(id("f"),group(abNewComma0(SrcPos::none))),false);
    check(abApplyArgc(unit)==0,"empty-parameter-list");
    AbSyn unitLambda=abNormal(abNewLambda(SrcPos::none,group(abNewComma0(SrcPos::none)),
            abNewNothing(SrcPos::none),id("body")),false);
    check(abHasTag(unitLambda->abLambda.param,AB_Comma) && abArgc(unitLambda->abLambda.param)==0,
            "anonymous-unit-lambda-has-zero-parameters");
    AbSyn macroLambda=abNormal(abNewMLambda(SrcPos::none,
            group(abNewComma2(SrcPos::none,id("x"),id("y"))),group(add())),false);
    check(abArgc(macroLambda->abMLambda.param)==2,"macro-comma-parameter-list-not-nested");
    check(abHasTag(macroLambda->abMLambda.body,AB_Paren),"macro-value-grouping-retained");
    AbSyn category=abNormal(abNewWith(SrcPos::none,
            group(abNewWith(SrcPos::none,abNewNothing(SrcPos::none),abNewDeclare(SrcPos::none,id("f"),id("T")))),
            group(abNewWith(SrcPos::none,abNewNothing(SrcPos::none),abNewDeclare(SrcPos::none,id("g"),id("T"))))),false);
    check(abIsNothing(category->abWith.base),"grouped-with-base-flattened");
    check(abHasTag(category->abWith.within,AB_Sequence) && abArgc(category->abWith.within)==2,
            "grouped-with-declarations-preserved");
    printf("NonAssoc frontend: PASS=%u FAIL=0 SKIP=0\n",passed);
}
