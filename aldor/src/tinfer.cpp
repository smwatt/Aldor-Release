///////////////////////////////////////////////////////////////////////////////
//
// tinfer.cpp: Type inference.
//
///////////////////////////////////////////////////////////////////////////////

// This file is part of Aldor.
//
// Aldor is licensed under the Apache License, Version 2.0.
//
//
// See legal/LICENSE in the Aldor distribution for details.
//
// Copyright (C) 1990-2026 Stephen M. Watt.

#include "axlphase.h"

#include "ti_bup.h"
#include "ti_tdn.h"
#include "ti_sef.h"
#include "terror.h"

/*****************************************************************************
 *
 * :: Selective debug stuff
 *
 ****************************************************************************/

bool    tipAddDebug             = false;
bool    tipApplyDebug           = false;
bool    tipAssignDebug          = false;
bool    tipDeclareDebug         = false;
bool    tipDefineDebug          = false;
bool    tipFarDebug             = false;
bool    tipIdDebug              = false;
bool    tipLitDebug             = false;
bool    tipEmbedDebug           = false;
bool    tipExtendDebug          = false;

bool    titfDebug               = false;
bool    titfOneDebug            = false;
bool    titfStabDebug           = false;
bool    abExpandDebug           = false;

extern bool symeRefreshDebug;

#define titfDEBUG(s)            DEBUG_IF(titfDebug, s)
#define titfOneDEBUG(s)         DEBUG_IF(titfOneDebug, s)
#define titfStabDEBUG(s)        DEBUG_IF(titfStabDebug, s)
#define abExpandDEBUG(s)        DEBUG_IF(abExpandDebug, s)
#define symeRefreshDEBUG(s)     DEBUG_IF(symeRefreshDebug, s)

extern bool     tipExtendDebug;
#define tipExtendDEBUG(s)       DEBUG_IF(tipExtendDebug, s)

void
tiReportStore(MutString s)
{
        static ULong    obytes = 0;
        ULong           nbytes = stoBytesAlloc;

        if (nbytes > obytes) {
                if (s) fprintf(osStdout, "%s", s);
                fprintf(osStdout, "Store  %8ld B  delta  %8ld\n",
                        nbytes, nbytes - obytes);
                obytes = nbytes;
        }
}

/*****************************************************************************
 *
 * :: Local Declarations
 *
 ****************************************************************************/

/*
 * DefaultState
 */

enum def_state {
        DEF_State_No,           /* No special action for defaults. */
        DEF_State_NotYet,       /* Skip defaults when walking an absyn. */
        DEF_State_Yes,          /* Walk defaults when walking an absyn. */
        DEF_State_LIMIT
};

typedef enum def_state DefaultState;

/* typeInferTForms helper functions. */

local List<Symbol>        tiTfDeclarees           = 0;
local List<Symbol>        tiTfDefinees            = 0;
local DefaultState      tiTfDoingDefault        = DEF_State_No;

local List<Symbol>        tiTfGetDeclarees        (TFormUses);
local List<Symbol>        tiTfPushDeclarees       (List<Symbol>);
local void              tiTfPopDeclarees        (List<Symbol>);

local Symbol            tiTfUsesSymbol          (TFormUses);
local void              tiTfPushDefinee0        (Symbol);

local bool              tiTfIsBoundary          (TFormUses);

/* typeInferTForms cases. */

local void              tiTfOne                 (Stab, TFormUses, TForm);
local void              tiTfSort                (Stab, List<TFormUses>);
local void              tiTfCycle               (Stab, List<TFormUses>);
local void              tiTfDefault             (Stab, List<TFormUses>);
local bool              tiTfDefaultSyntax       (Stab, TForm);
local void              tiTfDefaultSyntaxMap    (Stab, TForm);
local bool              tiTfDefaultSyntaxDefine (Stab, TForm);

extern void             tiTfPrint               (FILE *, Stab, MutString,
                                                 List<TFormUses>);
extern void             tiTfEnter               (FILE *, MutString,
                                                 TFormUses, TForm);
extern void             tiTfExit                (FILE *, MutString,
                                                 TFormUses, TForm);

/* typeInferTForms phases. */

local List<TFormUses>     tiTfPartition           (Stab, List<TFormUses>);
local List<TFormUses>     tiTfSyntax              (Stab, List<TFormUses>);
local List<TFormUses>     tiTfSelect              (Stab, List<TFormUses>);

local bool              tiTfSyntax1             (Stab, TFormUses, TForm,
                                                 List<AbSyn>);
local bool              tiTfFloat1              (Stab, TForm);
local void              tiTfMap1                (Stab, TFormUses, TForm,
                                                 List<AbSyn>);
local bool              tiTfDefine1             (Stab, TFormUses, TForm,
                                                 List<AbSyn>);
local void              tiTfThird1              (Stab, TFormUses, TForm,
                                                 List<AbSyn>);
local void              tiTfCategory1           (Stab, TFormUses, TForm,
                                                 List<AbSyn>);
local void              tiTfUnknown1            (Stab, TFormUses, TForm,
                                                 List<AbSyn>);
local void              tiTfPending1            (Stab, TForm);
local void              tiTfBottomUp1           (Stab, TFormUses, TForm);
local void              tiTfAudit1              (Stab, TForm);
local void              tiTfTopDown1            (Stab, TForm);
local void              tiTfMeaning1            (Stab, TForm);
local void              tiTfExtend1             (Stab, TFormUses);
local void              tiTfImport1             (Stab, TFormUses);
local void              tiTfDefault1            (Stab, Sefo);

/* typeInferTForms topological sorting. */

local Table<Symbol, List<TFormUses>> tiTfGetDeclareeTable(List<TFormUses>);
local void tiTfFreeDeclareeTable(Table<Symbol, List<TFormUses>>);
local void              tiTfCollectHasDependees (List<TFormUses>, TFormUses);
local void tiTfCollectDependees(Table<Symbol, List<TFormUses>>, TFormUses, TForm);
local void tiTfCollectSefoDependees(Table<Symbol, List<TFormUses>>, TFormUses, Sefo);
local void tiTfCollectSymDependees(Table<Symbol, List<TFormUses>>, TFormUses, Symbol);
local void              tiTfAddDependee         (TFormUses, TFormUses);
local void              tiTfFreeDependees       (List<TFormUses>);
local void              tiTfFreeCDependees      (List<TFormUses>);

local List<TFormUses>     tiTopForward            (List<TFormUses>);
local List<TFormUses>     tiTopReverse            (List<TFormUses>);
local List<TFormUses>     tiTopCForward           (List<TFormUses>);
local List<TFormUses>     tiTopCReverse           (List<TFormUses>);
local List<TFormUses>     tiTopSort               (List<TFormUses>);
local List<TFormUses>     tiTopCycle              (List<TFormUses>);

/* tiTopClique helper functions. */

local List<TFormUses>     tiTopClique             (List<TFormUses>);
local TFormUses         tiTopCliqueUnion        (List<TFormUses>);
local TFormUses         tiTopCliqueRep          (TFormUses);
local void              tiTopCliqueMark         (List<TFormUses>, bool);
local void              tiTopCliqueAddVertex    (TFormUses);
local void              tiTopCliqueAddCVertex   (TFormUses);
local void              tiTopCliqueDelCVertex   (TFormUses);
local void              tiTopCliqueAddEdge      (TFormUses, TFormUses);
local void              tiTopCliqueDelEdge      (TFormUses, TFormUses);
local bool              tiTopEqual              (TFormUses, TFormUses);

/*****************************************************************************
 *
 * :: Main entry points for type inference
 *
 ****************************************************************************/

/*
 * Type inference consists of two passes:
 * 1) a bottom up pass which constructs a set of possible types for each node
 * 2) a top down pass which restricts each node to a unique type.
 */

TForm
typeInferAs(Stab stab, AbSyn absyn, TForm type)
{
        if (abState(absyn) != AB_State_HasUnique) {
                tiBottomUp    (stab, absyn, type);
                typeInferAudit(stab, absyn);
                tiTopDown     (stab, absyn, type);
        }
        return abTUnique(absyn);
}

/* A resolved source definition is sufficient for local operation admission.
 * Do not construct or serialize a second identity. Imported operations retain
 * their existing defining binding, selected signature and exporting domain. */
local AbSyn
tiPropertyDefinition(AbSyn tree, Syme binding)
{
        if (abHasTag(tree, AB_Define)) {
                AbSyn id = abDefineeIdOrElse(tree->abDefine.lhs, NULL);
                if (id && abSyme(id) &&
                    symeOriginal(abSyme(id)) == symeOriginal(binding))
                        return tree->abDefine.rhs;
        }
        if (!abIsLeaf(tree))
                for (Length i = 0; i < abArgc(tree); ++i)
                        if (AbSyn rhs = tiPropertyDefinition(abArgv(tree)[i],
                                                             binding))
                                return rhs;
        return NULL;
}

local bool
tiPropertyOperation(AbSyn unit, AbSyn argument)
{
        argument = abSkipParens(argument);
        while (abHasTag(argument, AB_Qualify))
                argument = abSkipParens(argument->abQualify.what);
        if (!abIsId(argument) || !abSyme(argument))
                return false;
        Syme binding = abSyme(argument);
        if (symeIsLexVar(binding) || symeIsFluid(binding))
                return false;
        if (symeIsParam(binding))
                return true; // symbolic dependent identity
        if (AbSyn rhs = tiPropertyDefinition(unit, binding))
                return abHasTag(rhs, AB_Lambda) || abHasTag(rhs, AB_PLambda);
        if (symeIsImport(binding)) {
                TForm owner = symeExporter(binding);
                if (tfIsLibrary(owner) || tfIsArchive(owner))
                        return true;
                if (!tfHasExpr(owner))
                        return false;
                AbSyn origin = abSkipParens(tfExpr(owner));
                if (!abIsId(origin) || !abSyme(origin))
                        return false;
                Syme meaning = abSyme(origin);
                return symeIsSelf(meaning) || symeIsParam(meaning) ||
                       symeIsLexConst(meaning) || symeIsImport(meaning) ||
                       symeIsExport(meaning);
        }
        return symeIsExport(binding) || symeIsBuiltin(binding) ||
               symeIsForeign(binding);
}

local void
tiCheckPropertyOperations(AbSyn unit, AbSyn value, bool propertyContext)
{
        if (abIsApply(value)) {
                AbSyn op = abApplyOp(value);
                TForm signature = abState(op) == AB_State_HasUnique
                                          ? tfDefineeType(abTUnique(op))
                                          : tfUnknown;
                if (tfIsAnyMap(signature) && tfSatCat(tfMapRet(signature)) &&
                    sefoHasOperationParameters(value))
                        propertyContext = true;
                if (tfIsAnyMap(signature) && propertyContext)
                        for (Length i = 0;
                             i < abApplyArgc(value) && i < tfMapArgc(signature);
                             ++i)
                                if (tfIsAnyMap(tfDefineeType(
                                            tfMapArgN(signature, i))) &&
                                    !tiPropertyOperation(unit,
                                                         abApplyArg(value, i)))
                                        comsgError(
                                                abApplyArg(value, i),
                                                ALDOR_E_ExplicitMsg,
                                                "Property argument requires a statically resolved operation");
        }
        if (!abIsLeaf(value))
                for (Length i = 0; i < abArgc(value); ++i)
                        tiCheckPropertyOperations(unit, abArgv(value)[i],
                                                  propertyContext);
}

TForm
typeInfer(Stab stab, AbSyn absyn)
{
        TForm   tf;

        tcInit();
        typeInferTForms(stab);
        tf = typeInferAs(stab, absyn, tfUnknown);
        tcFini();
        if (!comsgErrorCount()) tiCheckPropertyOperations(absyn, absyn, false);

        return tf;
}

bool
typeInferAudit(Stab stab, AbSyn absyn)
{
        return terrorAuditPoss(true, absyn);
}

void
typeInferCheck(Stab stab, AbSyn absyn, TForm type)
{
        Syme    syme = abSyme(absyn);
        TForm   tf;

        if (abIsNothing(absyn))
                return;

        if (type == tfDomain && syme &&
            (symeIsLibrary(syme) || symeIsArchive(syme)))
                return;

        if (abState(absyn) != AB_State_HasUnique)
                return;

        tf = abTUnique(absyn);
        if (!tfIsUnknown(tf) && !tfSatValues(tf, type)) {
                abSetState(absyn, AB_State_Error);
                abTPoss(absyn) = tpossSingleton(tf);
                tiTopDown(stab, absyn, type);
        }
}

void
tiTfSefo(Stab stab, TForm tf)
{
        Length  i;

        if (!tfNeedsSefo(tf))
                return;
        tfClrNeedsSefo(tf);

        if (tfIsAbSyn(tf) && tiCanSefo(tfGetExpr(tf)))
                tiSefo(stab, tfGetExpr(tf));

        if (tfIsNode(tf))
                for (i = 0; i < tfArgc(tf); i += 1)
                        tiTfSefo(stab, tfArgv(tf)[i]);

        if (tfTagHasSymes(tfTag(tf)) && tfSymes(tf) == listNil<Syme>) {
                tfGetSymes(stab, tf, tfExpr(tf));
        }
}

/*
 * Make sure that the category exports of context are visible in stab.
 */
void
tiWithSymes(Stab stab, TForm context)
{
        List<Syme>        mods;
        List<Syme>        symes;
        List<Syme>        csymes = listNil<Syme>;
        Stab            wstab = stab;
        while (wstab && stabGetSelf(wstab) == NULL) wstab = cdr(wstab);
        tipAddDEBUG(fprintf(dbOut, ">>tiWithSymes:\n"));

        mods = listNConcat<Syme>(tfGetSelfFrStab(wstab),
                                 listCopy<Syme>(tfGetCatSelf(context)));

        symes = tfGetCatExports(context);

        for (; symes; symes = cdr(symes)) {
                Syme            syme = car(symes), xsyme = NULL;
                Symbol          sym  = symeId(syme);
                TForm           tf   = symeType(syme);

                tipAddDEBUG({
                        fprintf(dbOut, "  looking for: ");
                        symePrint(dbOut, syme);
                        fnewline(dbOut);
                });

                /* Look for syme in the capsule. */
                if ((xsyme = stabGetExportMod(wstab, mods, sym, tf)) != NULL) {
                        tipAddDEBUG(fprintf(dbOut, "  [export]\n"));
                }

                else {
                        tipAddDEBUG(fprintf(dbOut, "  [category]\n"));
                        csymes = listCons<Syme>(syme, csymes);
                }
        }

        symes = symeListSubstCat(wstab, mods, context, csymes);

        symes = symeListCheckWithCondition(symes);
        symes = symeListMakeLazyConditions(symes);

        stabPutMeanings(stab, symes);

        /*!! listFree<Syme>(mods); */
        listFree<Syme>(symes);
        listFree<Syme>(csymes);

        tipAddDEBUG(fprintf(dbOut, "<<tiWithSymes:\n"));
}

/* FIXME: */
extern void symeImplAddInherit(Syme, TForm, Syme);

local List<Syme>
symeListSetImplicit(Stab stab, List<Syme> symes)
{
        List<Syme>        result = listNil<Syme>;

        for (;symes;symes = cdr(symes))
        {
                Syme    syme    = car(symes);
                Symbol  id      = symeId(syme);
                TForm   tf      = symeType(syme);


                /* Look for this syme in the stab */
                syme = stabDefExport(stab, id, tf, Doc::none);


                /* Syme must not have a const lib: it's local */
                if (symeConstLib(syme)) symeSetConstLib(syme, (Lib)0);


                /* Mark as implicit */
                symeSetImplicit(syme);


                /* Add to the list of results */
                result = listCons<Syme>(syme, result);
        }

        return result;
}

/*
 * Make sure that the category exports of context are visible in capsule.
 * Return the symes which could not be found in the add. Tell the caller
 * about symes we've added to the stab.
 */
List<Syme>
tiAddSymes(Stab astab, AbSyn capsule, TForm base, TForm context, List<Syme> *p)
{
        bool            hasImplicit;
        List<Syme>        mods;
        List<Syme>        symes;
        List<Syme>        isymes = listNil<Syme>;
        List<Syme>        asymes = listNil<Syme>;
        List<Syme>        csymes = listNil<Syme>;
        List<Syme>        dsymes = listNil<Syme>;
        List<Syme>        usymes = listNil<Syme>;
        List<Syme>        aself  = tfGetSelfFrStab(astab);
        Syme            asyme  = (aself ? car(aself) : NULL);

        tipAddDEBUG(fprintf(dbOut, ">>tiAddSymes:\n"));


        /*
         * If the caller wants to know which symes we have added to
         * the stab then we MUST initialise our workspace now.
         */
        if (p) *p = listNil<Syme>;


        /* We can't do anything with unknown contexts */
        tfFollow(context);
        if (tfIsUnknown(context))
                return dsymes;

        /* Does the context satisfy DenseStorageCategory? */
        hasImplicit = tfCatHasImplicit(context);


        mods = listNConcat<Syme>(listCopy<Syme>(tfGetDomSelf(base)),
                                 listCopy<Syme>(tfGetCatSelf(context)));
        mods = listNConcat<Syme>(aself, mods);

        symes = tfGetCatExports(context);
        for ( ; symes; symes = cdr(symes)) {
                Syme            syme = car(symes), xsyme = NULL;
                Symbol          sym  = symeId(syme);
                TForm           tf   = symeType(syme);

                tipAddDEBUG({
                        fprintf(dbOut, "  looking for: ");
                        symePrint(dbOut, syme);
                        fnewline(dbOut);
                });

                /* Look for syme in the capsule. */
                if ((xsyme = stabGetExportMod(astab, mods, sym, tf)) != NULL) {
                        tipAddDEBUG(fprintf(dbOut, "  [export]\n"));
                        symeImplAddInherit(xsyme, base, syme);
                }

                /* Look for syme in the base. */
                else if ((xsyme = tfHasDomExportMod(base, mods, sym, tf))
                         != NULL) {
                        tipAddDEBUG(fprintf(dbOut, "  [add chain]\n"));
                        /*!! if (!symeIsSelfSelf(xsyme)) */
                                asymes = listCons<Syme>(xsyme, asymes);
                }

                /* Look for syme in the defaults. */
                else if (symeHasDefault(syme)) {
                        tipAddDEBUG(fprintf(dbOut, "  [default]\n"));
                        /*!! if (!symeIsSelfSelf(syme)) */
                                csymes = listCons<Syme>(syme, csymes);
                }

                /* Look for syme in the conditional symes. */
                else if (symeCondition(syme)) {
                        tipAddDEBUG(fprintf(dbOut, "  [conditional]\n"));
                        /*!! if (!symeIsSelfSelf(syme)) */
                                usymes = listCons<Syme>(syme, usymes);
                }

                /* Look for the syme in the implicits */
                else if (hasImplicit &&
                        ((xsyme = tfImplicitExport(astab,mods,syme))!=NULL)) {
                        tipAddDEBUG(fprintf(dbOut, "  [implicit]\n"));
                        isymes = listCons<Syme>(xsyme, isymes);
                }

                /* The add doesn't satisfy its context. */
                else {
                        tipAddDEBUG(fprintf(dbOut, "  [missing]\n"));
                        dsymes = listCons<Syme>(syme, dsymes);
                }
        }

        if (asymes != listNil<Syme>) {
                symes = symeListSubstCat(astab, mods, tfUnknown, asymes);
                stabPutMeanings(astab, symes);
                if (p) *p = listNConcat<Syme>(*p, listCopy<Syme>(symes));
                listFree<Syme>(symes);
        }

        if (isymes != listNil<Syme>) { /* IMPLICIT */
                List<Syme> symes;
                symes = symeListSubstCat(astab, mods, tfUnknown, isymes);
                symes = symeListSetImplicit(astab, symes);
                /* ******************** CHECK THIS ******************** */
                /* No need to stabPutMeanings as they ought to be there */
                /* ******************** CHECK THIS ******************** */
                if (p) *p = listNConcat<Syme>(*p, listCopy<Syme>(symes));
                listFree<Syme>(symes);
        }

        if (csymes != listNil<Syme>) {
                List<Syme> symes;
                csymes = symeListSubstCat(astab, mods, context, csymes);
                symes = symeListCheckAddConditions(csymes);
                stabPutMeanings(astab, symes);
                if (p) *p = listNConcat<Syme>(*p, listCopy<Syme>(symes));
                listFree<Syme>(symes);
        }

        if (usymes != listNil<Syme>) {
                List<Syme> symes;
                symes = symeListSubstCat(astab, mods, context, usymes);
                symes = symeListCheckAddConditions(symes);
                dsymes = listNConcat<Syme>(symes, dsymes);
        }
        if (asyme && (asymes || csymes || dsymes || isymes)
                  && !symeIsExtend(asyme))
        {
                Syme    xself = stabDefExtend(astab, ssymSelf, context);
                symeAddExtendee(xself, asyme);
                symeSetExtension(asyme, xself);
                stabExtendMeanings(astab, xself);
        }

        /*!! listFree<Syme>(mods); */
        listFree<Syme>(asymes);
        /*!! listFree<Syme>(isymes); */

        tipAddDEBUG(fprintf(dbOut, "<<tiAddSymes:\n"));

        dsymes = listNReverse<Syme>(dsymes);
        return dsymes;
}

/*
 *  Get a cached or create and cache a new type form for the expression.
 *  It is most likely placed there by scobind.
 */
// TypeOf and typed-pair arguments denote a single value type. Use the same
// unary/Cross embedding already provided by ordinary multiple-value transport;
// a singleton comma does not introduce a different mathematical domain.
// A typed pair carries a domain witness for dependent arguments. Its
// ordinary value type must be expressible without a definition in the
// first field. Leave explicitly declared dependent products intact.
static TForm
tiPairCarrier(TForm type)
{
        if (tfIsCross(type) && tfCrossArgc(type) == 2) {
                TForm first = tfCrossArgN(type, 0);
                if (tfIsDefine(first) && !tfIsDeclare(tfDefineDecl(first)))
                        return tfCross(2, tfType, tfCrossArgN(type, 1));
        }
        return type;
}

TForm
tiOperandValueType(TForm type)
{
        type = tfDefineeType(type);
        if (!tfIsMulti(type))
                return tiPairCarrier(type);
        if (tfMultiArgc(type) == 1)
                return tiPairCarrier(tfMultiArgN(type, 0));
        TForm product = tfCrossFrMulti(type);
        for (int i = 0; i < tfMultiArgc(type); ++i)
                tfArgv(product)[i] = tiPairCarrier(tfMultiArgN(type, i));
        return product;
}

static TPoss
tiPreferredProduct(void *argv, Length i)
{
        return tiPreferredTPoss(static_cast<AbSyn *>(argv)[i]);
}

// Build the product before splicing, preserving the correlation between
// the results of each producer. In the reverse direction, return only
// the partitions which give the selected result type.
TPoss
tiProductTPoss(AbSyn list, bool preferred, TForm selected)
{
        auto raw = [](void *args, Length i) {
                return abReferTPoss(static_cast<AbSyn *>(args)[i]);
        };
        TPoss groups = tpossMulti(abArgc(list), abArgv(list),
                                  preferred ? tiPreferredProduct : +raw);
        bool splice = false;
        for (int i = 0; i < abArgc(list); ++i)
                if (abHasTag(abArgv(list)[i], AB_Splice)) {
                        splice = true;
                        break;
                }
        if (!splice)
                return groups;

        TPoss         result = tpossEmpty();
        TPossIterator it;
        for (tpossITER(it, groups); tpossMORE(it); tpossSTEP(it)) {
                TForm group = tpossELT(it);
                TForm flat = tfSpliceMulti(list, group);
                if (!selected)
                        result = tpossAdd1(result, flat);
                else if (tfEqual(flat, selected))
                        result = tpossAdd1(result, group);
        }
        tpossFree(groups);
        return result;
}

// An unknown context must see the preferred interpretation through ordinary
// grouping and products, before unique-result checks or inferred bindings.
// Keep the full bottom-up sets for an explicit later context that requires
// binary fallback. This is a view of existing application candidates, not a
// second overload resolver; ambiguity within the preferred set is preserved.
TPoss
tiPreferredTPoss(AbSyn ab)
{
        if (abState(ab) == AB_State_HasUnique)
                return abReferTPoss(ab);
        AbSyn preferred = abPreferred(ab);
        if (preferred && abState(preferred) != AB_State_Error) {
                TPoss tp = tiPreferredTPoss(preferred);
                if (tpossCount(tp))
                        return tp;
                tpossFree(tp);
        }
        if (abHasTag(ab, AB_TypedPair) && abElaboration(ab)) {
                // In old source an explicitly supplied pair operation can
                // determine an inferred result. Keep that preference only
                // when no surrounding type selects the built-in product.
                AbSyn apps = abElaboration(ab);
                TPoss hooks = tpossEmpty();
                for (int i = 0; i < abArgc(apps); ++i) {
                        AbSyn app = abArgv(apps)[i];
                        if (!abIsApply(app) || abState(app) == AB_State_Error)
                                continue;
                        TPoss tp = abReferTPoss(app),
                              next = tpossUnion(hooks, tp);
                        tpossFree(hooks);
                        tpossFree(tp);
                        hooks = next;
                }
                if (tpossCount(hooks))
                        return hooks;
                tpossFree(hooks);
        }
        if (abHasTag(ab, AB_Splice))
                return tiPreferredTPoss(abArgv(ab)[0]);
        if (abHasTag(ab, AB_Paren))
                return tiPreferredTPoss(ab->abParen.expr);
        if (abHasTag(ab, AB_Comma) && abUse(ab) != AB_Use_Declaration &&
            abUse(ab) != AB_Use_Default && abUse(ab) != AB_Use_Type)
                return tiProductTPoss(ab, true);
        return abReferTPoss(ab);
}

TForm
tiGetTForm(Stab stab, AbSyn type)
{
        // The cached TForm describes the enclosed type. Its wrapper must also
        // receive the inferred state; semantic transfer aligns past grouping.
        if (abHasTag(type, AB_Paren)) {
                TForm tf = tiGetTForm(stab, type->abParen.expr);
                abSetState(type, AB_State_HasUnique);
                abTUnique(type) = abTUnique(type->abParen.expr);
                return abSetTForm(type, tf);
        }
        TForm   tf, ntf;

        tf  = abTForm(type) ? abTForm(type) : tfSyntaxFrAbSyn(stab, type);

        /* Transfer semantics from type to tf. */
        if (abIsSefo(type) && !abIsSefo(tfGetExpr(tf)))
                abTransferSemantics(type, tfGetExpr(tf));

        ntf = typeInferTForm(stab, tf);
        tfTransferSemantics(ntf, tf);

        /* Transfer semantics from tf to type. */
        if (type != tfGetExpr(tf))
                if (!abIsSefo(type) &&
                    abIsSefo(tfGetExpr(ntf)) && !tfIsUnknown(tfTUnique(ntf)))
                        abTransferSemantics(tfGetExpr(ntf), type);

        if (!abIsSefo(type)) {
                abSetState(type, AB_State_HasUnique);
                abTUnique(type) = tfUnknown;
        }

        tfFollow(tf);
        return abSetTForm(type, tf);
}

/* The DataType extension of the language map constructor must not make an
 * existing ordinary mapping ambiguous or change its constructor identity.
 * This preference applies only to the two canonical arrow signatures. */
int
tiMapConstructorKind(TForm sig)
{
        sig = tfKindConstraint(sig);
        if (!tfIsMap(sig) || tfMapArgc(sig) != 2) return 0;
        int kind = 0;
        for (int i = 0; i < 2; ++i) {
                TForm arg = tfKindConstraint(tfMapArgN(sig, i));
                int next = tfIsTypeTuple(arg) ? 1 : tfIsDataTypeTuple(arg) ? 2 : 0;
                if (!next && tfIsSyntax(arg)) {
                        AbSyn ab = abSkipParens(tfGetExpr(arg));
                        ab = abDefineeTypeOrElse(ab, ab);
                        if (abHasTag(ab, AB_Apply) && abApplyArgc(ab) == 1 &&
                            abIsTheId(abApplyOp(ab), ssymTuple)) {
                                AbSyn universe = abApplyArg(ab, 0);
                                next = abIsTheId(universe, ssymType) ? 1 :
                                       abIsTheId(universe, ssymDataType) ? 2 : 0;
                        }
                }
                if (!next || (kind && next != kind)) return 0;
                kind = next;
        }
        return kind;
}

/* Read public kind constraints without asking recursive category exports to
 * finish. A Category definition exposes its kind through its value restriction,
 * even when that restriction mentions the category itself (topsort0/1). */
local int
tiTypeObjectArgumentKind(Stab stab, TForm type, unsigned depth = 0)
{
        if (depth > 32) return 0;
        type = tfKindConstraint(type);
        if (tfIsDataCategory(type)) return 2;
        if (tfIsType(type) || tfIsTypeSyntax(type) || tfIsCategory(type) ||
            tfIsCategorySyntax(type) || tfIsThird(type))
                return 1;
        if (tfIsWith(type) || tfIsWithSyntax(type)) return 1;
        if (tfIsTuple(type))
                return tiTypeObjectArgumentKind(stab, tfArgv(type)[0], depth + 1);
        if (tfIsMulti(type) || tfIsCross(type)) {
                int result = 1;
                for (Length i = 0; i < tfArgc(type); ++i) {
                        int next = tiTypeObjectArgumentKind(stab, tfArgv(type)[i], depth + 1);
                        if (next == 2) return 2;
                        if (!next) result = 0;
                }
                return result;
        }
        if (tfIsAbSyn(type) && abIsId(tfGetExpr(type))) {
                Symbol name = tfGetExpr(type)->abId.sym;
                int result = 0;
                bool found = false;
                for (List<Syme> sl = stabGetMeanings(stab, abCondKnown, name);
                     sl; sl = cdr(sl)) {
                        TForm declared = car(sl)->type;
                        if (!declared) return 0;
                        int next = 0;
                        if (tfIsDefine(declared)) {
                                TForm kind = tfKindConstraint(tfArgv(declared)[0]);
                                if (tfIsCategory(kind) || tfIsCategorySyntax(kind))
                                        next = tiTypeObjectArgumentKind(stab, tfArgv(declared)[1], depth + 1);
                        }
                        TForm kind = tfKindConstraint(declared);
                        if (tfIsThird(kind))
                                next = tfIsDataCategory(tfArgv(kind)[0]) ? 2 : 1;
                        if (!next || (found && next != result)) return 0;
                        found = true;
                        result = next;
                }
                return result;
        }
        return 0;
}

TPoss
tiMapConstructorCandidates(Stab stab, AbSyn op, AbSyn call, Length argc,
                           AbSynGetter argf, TPoss choices)
{
        if (!abIsTheId(op, ssymArrow) || argc != 2 || tpossCount(choices) < 2)
                return tpossRefer(choices);
        bool ordinary = false, intrinsic = false, generalized = false;
        TPossIterator it;
        for (tpossITER(it, choices); tpossMORE(it); tpossSTEP(it)) {
                int kind = tiMapConstructorKind(tpossELT(it));
                if (kind == 1) ordinary = true;
                if (kind == 2) generalized = true;
        }
        for (Length i = 0; generalized && i < argc; ++i) {
                TPoss types = abReferTPoss(argf(call, i));
                if (tpossIsUnique(types) && tiTypeObjectArgumentKind(stab, tpossUnique(types)) == 2)
                        intrinsic = true;
                tpossFree(types);
        }
        /* Test the canonical argument kinds directly. During language bootstrap
         * the constructors' own dependent parameter forms are still pending. */
        for (Length i = 0; !intrinsic && ordinary && i < argc; ++i) {
                ordinary = false;
                AbSyn arg = argf(call, i);
                TPoss types = abReferTPoss(arg);
                TPossIterator ai;
                for (tpossITER(ai, types); tpossMORE(ai); tpossSTEP(ai)) {
                        if (tiTypeObjectArgumentKind(stab, tpossELT(ai)) == 1) {
                                ordinary = true;
                                break;
                        }
                        SatMask match = tfSat(tfSatBupMask(), tpossELT(ai), tfTypeTuple);
                        if (tfSatSucceed(match) && !tfSatPending(match)) {
                                ordinary = true;
                                break;
                        }
                }
                tpossFree(types);
        }
        if (!intrinsic && !ordinary) return tpossRefer(choices);
        TPoss kept = tpossEmpty();
        for (tpossITER(it, choices); tpossMORE(it); tpossSTEP(it)) {
                int kind = tiMapConstructorKind(tpossELT(it));
                if (kind == (intrinsic ? 1 : 2)) continue;
                kept = tpossAdd1(kept, tpossELT(it));
        }
        return kept;
}

local SatMask
tiProbeApplication(Stab stab, TForm sig, AbSyn call, Length argc,
                   AbSynGetter argf, SatMask mask)
{
        AbSub   sigma = absNew(stab);
        SatMask match;

        match = tfSatMapArgs(mask, sigma, sig, call, argc, argf);
        absFreeDeeply(sigma);
        return match;
}

/* A direct fixed-arity match precedes a singleton conversion. Keep ties and
 * pending alternatives: neither argument position nor result type breaks a
 * tie between two applicable converted mappings. */
local TPoss
tiSingletonApplicationCandidates(Stab stab, AbSyn call, Length argc,
                                 AbSynGetter argf, TPoss choices)
{
        TPossIterator   it;
        SatMask         mask = tfSatSingletonFreeMask();
        bool            direct = false;
        TPoss           kept;

        if (tpossCount(choices) < 2)
                return choices;

        for (tpossITER(it, choices); tpossMORE(it); tpossSTEP(it)) {
                TForm   sig = tfDefineeType(tpossELT(it));
                SatMask match;

                if (!tfIsAnyMap(sig) || tfIsTuple(tfDefineeType(tfMapArg(sig))))
                        continue;
                match = tiProbeApplication(stab, sig, call, argc, argf, mask);
                if (tfSatSucceed(match) && !tfSatPending(match)) {
                        direct = true;
                        break;
                }
        }
        if (!direct)
                return choices;

        kept = tpossEmpty();
        for (tpossITER(it, choices); tpossMORE(it); tpossSTEP(it)) {
                TForm   sig = tfDefineeType(tpossELT(it));
                SatMask match;

                if (!tfIsAnyMap(sig)) {
                        kept = tpossAdd1(kept, tpossELT(it));
                        continue;
                }
                match = tiProbeApplication(stab, sig, call, argc, argf, mask);
                if (tfSatSucceed(match)) {
                        kept = tpossAdd1(kept, tpossELT(it));
                        continue;
                }
                match = tiProbeApplication(stab, sig, call, argc, argf,
                                           tfSatBupMask());
                if (tfSatPending(match))
                        kept = tpossAdd1(kept, tpossELT(it));
        }
        tpossFree(choices);
        return kept;
}

/* Fixed arity owns an argument list before result-context filtering. This is
 * deliberately stronger than selecting a fixed map only when its result fits:
 * an expected result must not resurrect a losing Tuple interpretation. The
 * ordinary argument satisfier handles arity, defaults and dependencies. A
 * pending argument match is not a proof of ownership; retain its alternatives
 * and let top-down inference diagnose unresolved ownership rather than commit
 * an otherwise apparently unique Tuple result. */
TPoss
tiApplicationCandidates(Stab stab, AbSyn op, AbSyn call, Length argc,
                        AbSynGetter argf, TPoss choices, TForm *pendingFixed)
{
        if (pendingFixed) *pendingFixed = nullptr;
        TPoss selected = tiMapConstructorCandidates(stab, op, call, argc, argf, choices);
        bool tuple = false, fixed = false;
        TPossIterator it;
        for (tpossITER(it, selected); tpossMORE(it); tpossSTEP(it)) {
                TForm sig = tfDefineeType(tpossELT(it));
                if (tfIsAnyMap(sig) && tfIsTuple(tfDefineeType(tfMapArg(sig)))) tuple = true;
        }
        if (!tuple)
                return tiSingletonApplicationCandidates(stab, call, argc,
                                                        argf, selected);
        for (tpossITER(it, selected); tpossMORE(it); tpossSTEP(it)) {
                TForm sig = tfDefineeType(tpossELT(it));
                if (tfIsAnyMap(sig) && !tfIsTuple(tfDefineeType(tfMapArg(sig)))) {
                        AbSub sigma = absNew(stab);
                        SatMask match = tfSatMapArgs(tfSatBupMask(), sigma, sig, call, argc, argf);
                        absFreeDeeply(sigma);
                        if (tfSatSucceed(match)) {
                                if (!tfSatPending(match)) {
                                        fixed = true;
                                        break;
                                }
                                if (pendingFixed) *pendingFixed = sig;
                        }
                }
        }
        if (!fixed) return selected;
        if (pendingFixed) *pendingFixed = nullptr;
        TPoss kept = tpossEmpty();
        for (tpossITER(it, selected); tpossMORE(it); tpossSTEP(it)) {
                TForm sig = tfDefineeType(tpossELT(it));
                if (tfIsAnyMap(sig) && !tfIsTuple(tfDefineeType(tfMapArg(sig))))
                        kept = tpossAdd1(kept, tpossELT(it));
        }
        tpossFree(selected);
        return tiSingletonApplicationCandidates(stab, call, argc, argf, kept);
}

bool
tiMergeSyme(Syme syme, List<Syme> symes)
{
        List<Syme> sl = symes;

        while (sl != listNil<Syme>) {
                if (symeEqualModConditions(listNil<Syme>, syme, car(sl)))
                        return false;
                sl = cdr(sl);
        }
        return true;
}

Syme
tiGetMeaning(Stab stab, AbSyn absyn, TForm type)
{
        SatMask         mask = tfSatBupMask();
        Length          nsymec, psymec;
        Syme            nsyme, psyme, syme;
        List<Syme>        symes, nsymes, sl;

        symes = stabGetMeanings(stab, abCondKnown, abIdSym(absyn));
        nsymes = listNil<Syme>;         /* Possible (non-pending) meanings */
        nsymec = 0;                     /* Number of non-pending matches */
        psymec = 0;                     /* Number of all possible matches */
        nsyme = NULL;
        psyme = NULL;

        for (sl = symes; sl; sl = cdr(sl)) {
                Syme    syme = car(sl);
                TForm   mtype = symeType(syme);
                SatMask result;

                result = tfSat(mask, mtype, type);
                if (tfSatSucceed(result)) {
                        if (!tfSatPending(result)
                            && symeUseIdentifier(absyn, syme)
                            && tiMergeSyme(syme, nsymes)) {
                                nsymec += 1;
                                nsyme = syme;
                                nsymes = listCons<Syme>(syme, nsymes);
                        }
                        psymec += 1;
                        psyme = syme;
                }

        }

        syme = NULL;
        if (psymec == 1 && !tfIsUnknown(symeType(psyme)))
                syme = psyme;

        else if (nsymec == 1 && !tfIsUnknown(symeType(nsyme)))
                syme = nsyme;

        else if (nsymec == 0 && psymec > 0)
                terrorApplyNotAnalyzed(absyn, absyn, type);

        else
                terrorNotUniqueMeaning(ALDOR_E_TinNMeanings, absyn, nsymes,
                                       symes, (abIdSym(absyn)).string(), type);

        listFree<Syme>(nsymes);

        return syme;
}

Syme
tiGetExtendee(Stab stab, AbSyn absyn, TForm type)
{
        Symbol          sym = absyn->abId.sym;
        int             n;
        List<Syme>        ml0, ml, okSymes = listNil<Syme>;
        Syme            syme = NULL;

        ml0 = stabGetMeanings(stab, abCondKnown, sym);

        for (n = 0, ml = ml0; ml; ml = cdr(ml)) {
                Syme    msyme = car(ml);
                TForm   mtype;

                if (symeIsRetired(msyme) ||
                    (symeIsImportOfExtend(msyme) &&
                     symeIsRetired(symeOriginal(msyme))))
                        continue;
                mtype = symeType(msyme);
                if (tfCanExtend(mtype, type)) {
                        if (n > 0) okSymes = listCons<Syme>(syme, okSymes);
                        syme = msyme;
                        n += 1;
                }
        }

        if (n != 1 || tfIsUnknown(symeType(syme))) {
                if (n > 0) okSymes = listCons<Syme>(syme, okSymes);
                terrorNotUniqueMeaning(ALDOR_E_TinNMeanings, absyn, okSymes, ml0,
                                       (sym).string(), type);

                syme = NULL;
        }

        listFree<Syme>(okSymes);

        return syme;
}

local bool tiCheckLambda0(TForm tf);

bool
tiCheckLambdaType(TForm tf)
{
        if (tfIsDomainMap(tf) || tfIsCategoryMap(tf))
                return false;

        return tiCheckLambda0(tf);
}

local bool
tiCheckLambda0(TForm tf)
{
        if (tfIsAnyMap(tf))
                tiCheckLambda0(tfMapRet(tf));

        return !(tfSatDom(tf) || tfSatCat(tf));
}


/*****************************************************************************
 *
 * :: Packed map embeddings
 *
 ****************************************************************************/

local AbSyn
abNewRawOf(AbSyn arg)
{
        AbSyn   op = abNewId(abPos(arg), Symbol::intern("raw"));
        AbSyn   ab = abNewApply1(abPos(arg), op, arg);

        return ab;
}

local AbSyn
abNewBoxOf(AbSyn arg)
{
        AbSyn   op = abNewId(abPos(arg), Symbol::intern("box"));
        AbSyn   ab = abNewApply1(abPos(arg), op, arg);

        return ab;
}

bool
tiUnaryToRaw(Stab stab, AbSyn ab, TForm tf)
{
        AbSyn   imp = abPackedRaw(ab);

        if (!imp) {
                imp = sefoCopy(ab);
                if (abState(imp) != AB_State_HasUnique) {
                        abSetState(imp, AB_State_HasUnique);
                        abTUnique(imp) = tf;
                }
                imp = abNewRawOf(imp);
        }

        tiBottomUp(stab, imp, tfUnknown);
        tiTopDown (stab, imp, tfUnknown);
        if (abState(imp) == AB_State_HasUnique) {
                abSetPackedCallbacks(ab, abPackedBox(ab), imp);
                return true;
        }
        else
                return false;
}

bool
tiRawToUnary(Stab stab, AbSyn ab, TForm tf)
{
        AbSyn   imp = abPackedBox(ab);

        if (!imp) {
                imp = sefoCopy(ab);
                if (abState(imp) != AB_State_HasUnique) {
                        abSetState(imp, AB_State_HasUnique);
                        abTUnique(imp) = tf;
                }
                imp = abNewBoxOf(abNewRawOf(imp));
        }

        tiBottomUp(stab, imp, tf);
        tiTopDown (stab, imp, tf);
        if (abState(imp) == AB_State_HasUnique) {
                abSetPackedCallbacks(ab, imp, abPackedRaw(ab));
                return true;
        }
        else
                return false;
}

/*****************************************************************************
 *
 * :: tiDefine
 *
 ****************************************************************************/

TForm
tiDefineFilter(AbSyn absyn, TForm type)
{
        AbSyn           lhs = absyn->abDefine.lhs;
        if (abHasTag(lhs, AB_Declare))
                return abTForm(lhs->abDeclare.type);
        else
                return type;
}

TForm
tiIdType(AbSyn id, Syme syme)
{
        Syme extension = symeExtension(syme);
        // An extension definition implements its own declared component,
        // not an assignment of the combined Meet/conditional-Join mapping.
        if (!extension || abUse(id) != AB_Use_Define ||
            !tfIsAnyMap(symeType(extension)))
                return symeType(syme);
        symeSetExtension(syme, NULL);
        TForm type = symeType(syme);
        symeSetExtension(syme, extension);
        return type;
}

TPoss
tiDefineTPoss(AbSyn absyn)
{
        AbSyn           lhs = absyn->abDefine.lhs;
        if (abHasTag(lhs, AB_Declare))
                return abReferTPoss(lhs);
        else
                return abReferTPoss(absyn);
}

/*****************************************************************************
 *
 * :: typeInferTForms
 *
 ****************************************************************************/

TForm
typeInferTForm(Stab stab, TForm tf)
{
        DefaultState    wasDoingDefaults = tiTfDoingDefault;

        tfFollow(tf);

        tiTfDoingDefault = DEF_State_Yes;
        tiTfOne(stab, NULL, tf);
        tiTfDoingDefault = wasDoingDefaults;

        return tf;
}

void
typeInferTForms(Stab stab)
{
        List<TFormUses>   tful0, tful1, tful2, tful;
        static ULong    serialNo = 0, depthNo = 0, serialMax = 0;
        ULong           serialThis;

        /* Maybe should check cdr(stab), and use extreme caution */


        if (car(stab)->isChecked) return;
        car(stab)->isChecked = true;

        tful0 = listReverse<TFormUses>(car(stab)->tformsUsed.list);

        serialNo += 1;
        depthNo  += 1;
        serialThis = serialNo;
        if (serialMax == 0) serialMax = stabMaxSerialNo();
        titfDEBUG(tiTfPrint(dbOut, stab, ">>typeInferTForms:", tful0));
        titfStabDEBUG({
                fprintf(dbOut, "->Titf: %*s%ld/%ld\n", (int)depthNo, "",
                        serialThis, serialMax);
        });

        for (tful = tful0; tful; tful = tful1) {
                DefaultState    wasDoingDefaults = tiTfDoingDefault;

                if (cdr(tful) == NULL || tiTfIsBoundary(car(tful))) {
                        tiTfDoingDefault = DEF_State_Yes;
                        tful1 = cdr(tful);
                        tiTfOne(stab, car(tful), car(tful)->tf);
                }
                else {
                        tful1 = tiTfPartition(stab, tful);
                        tful2 = listCopyTo<TFormUses>(tful, tful1);

                        tiTfDoingDefault = DEF_State_NotYet;
                        tiTfSort(stab, tful2);
                        tiTfDoingDefault = DEF_State_Yes;
                        tiTfDefault(stab, tful2);
                        listFree<TFormUses>(tful2);
                }
                tiTfDoingDefault = wasDoingDefaults;
        }

        titfStabDEBUG({
                fprintf(dbOut, "<-Titf: %*s%ld/%ld\n", (int)depthNo, "",
                        serialThis, serialMax);
        });
        titfDEBUG(tiTfPrint(dbOut, stab, "<<typeInferTForms:", tful0));
        depthNo -=1;

        listFree<TFormUses>(tful0);
}

local void
tiTfSort(Stab stab, List<TFormUses> tful0)
{
        Table<Symbol, List<TFormUses>> tbl;
        List<TFormUses>   tful, before, cycle, after;
#ifndef NDEBUG
        bool            allBefore = false;
#endif
        titfStabDEBUG({
                fprintf(dbOut, "[sorting %d tfus]\n",
                        (int) listLength<TFormUses>(tful0));
        });

        /* Collect the type forms used to declare each symbol. */
        tbl = tiTfGetDeclareeTable(tful0);

        /* Collect the type forms used to declare symbols in each type form. */
        for (tful = tful0; tful; tful = cdr(tful))
                tiTfCollectDependees(tbl, car(tful), car(tful)->tf);

        /* Collect the dependencies which arise from has questions. */
        for (tful = tful0; tful; tful = cdr(tful))
                tiTfCollectHasDependees(tful0, car(tful));

        /* Free the table of type forms used to declare each symbol. */
        tiTfFreeDeclareeTable(tbl);

        /* Perform a topological sort on the type forms. */
        before = tiTopForward   (tful0);
        after  = tiTopReverse   (tful0);
        cycle  = tiTopCycle     (tful0);

        titfDEBUG({
                tiTfPrint(dbOut, stab, ">>tiTfSort[before]:", before);
                tiTfPrint(dbOut, stab, ">>tiTfSort[after ]:", after);
                tiTfPrint(dbOut, stab, ">>tiTfSort[cycle ]:", cycle);
        });
        titfStabDEBUG({
                allBefore = (!cycle && !after);
                if (allBefore) fprintf(dbOut, "[all before]\n");
        });

        /* Process the type forms in before. */
        titfStabDEBUG({
                if (!allBefore)
                        fprintf(dbOut, "[%d before]",
                                (int) listLength<TFormUses>(before));
        });
        for (tful = before; tful; tful = cdr(tful)) {
                titfStabDEBUG(if (!allBefore) fprintf(dbOut, "."));
                tiTfOne(stab, car(tful), car(tful)->tf);
        }
        titfStabDEBUG(if (!allBefore) fnewline(dbOut));

        /* Process the type forms in cycle. */
        if (cycle) {
                List<TFormUses>   clique = tiTopClique(cycle);
                titfStabDEBUG({
                        fprintf(dbOut, "[%d cliques]\n",
                                (int) listLength<TFormUses>(clique));
                });
                for (tful = clique; tful; tful = cdr(tful)) {
                        List<TFormUses>   clq = car(tful)->cdependents;
                        titfStabDEBUG(fprintf(dbOut, "[clique]\n"));
                        tiTfCycle(stab, clq);
                }
                tiTfFreeCDependees(clique);
                listFree<TFormUses>(clique);
        }

        /* Process the type forms in after. */
        titfStabDEBUG({
                if (!allBefore)
                        fprintf(dbOut, "[%d after]",
                                (int) listLength<TFormUses>(after));
        });
        for (tful = after; tful; tful = cdr(tful)) {
                titfStabDEBUG(fprintf(dbOut, "."));
                tiTfOne(stab, car(tful), car(tful)->tf);
        }
        titfStabDEBUG(if (!allBefore) fnewline(dbOut));

        /* Free the lists of dependencies between type forms. */
        tiTfFreeDependees(tful0);

        listFree<TFormUses>(before);
        listFree<TFormUses>(after);
        listFree<TFormUses>(cycle);
}

local void
tiTfOne(Stab stab, TFormUses tfu, TForm tf)
{
        titfDEBUG(tiTfEnter(dbOut, "tiTfOne", tfu, tf));

        /* tfu == NULL just means that typeInferTForm doesn't have a tfu. */

        if (tiTfSyntax1(stab, tfu, tf, listNil<AbSyn>)) {
                if (tfu == NULL) return;
        }

        if (tfIsSyntax(tf) || tfIsPending(tf) || tfu == NULL) {
                tiTfPending1    (stab, tf);
                tiTfBottomUp1   (stab, tfu, tf);
                tiTfAudit1      (stab, tf);
                tiTfTopDown1    (stab, tf);
                tiTfMeaning1    (stab, tf);
        }

        if (tfu) {
                tiTfExtend1(stab, tfu);
                tiTfImport1(stab, tfu);
        }

        titfDEBUG(tiTfExit(dbOut, "tiTfOne", tfu, tf));
}

local void
tiTfCycle(Stab stab, List<TFormUses> tful)
{
        List<TFormUses>   tful0, tfl;

        titfDEBUG(tiTfPrint(dbOut, stab, ">>tiTfCycle:", tful));

        titfStabDEBUG(fprintf(dbOut, "[syntax]\n"));
        tful  = tiTfSyntax      (stab, tful);

        titfStabDEBUG(fprintf(dbOut, "[select]\n"));
        tful0 = tiTfSelect      (stab, tful);

        titfStabDEBUG(fprintf(dbOut, "[pending]\n"));
        for (tfl=tful0; tfl; tfl=cdr(tfl))
                tiTfPending1(stab, car(tfl)->tf);

        titfStabDEBUG(fprintf(dbOut, "[bottom up]\n"));
        for (tfl=tful0; tfl; tfl=cdr(tfl))
                tiTfBottomUp1(stab, car(tfl), car(tfl)->tf);

        titfStabDEBUG(fprintf(dbOut, "[audit]\n"));
        for (tfl=tful0; tfl; tfl=cdr(tfl))
                tiTfAudit1(stab, car(tfl)->tf);

        titfStabDEBUG(fprintf(dbOut, "[top down]\n"));
        for (tfl=tful0; tfl; tfl=cdr(tfl))
                tiTfTopDown1(stab, car(tfl)->tf);

        titfStabDEBUG(fprintf(dbOut, "[meaning]\n"));
        for (tfl=tful0; tfl; tfl=cdr(tfl))
                tiTfMeaning1(stab, car(tfl)->tf);

        titfStabDEBUG(fprintf(dbOut, "[extend]\n"));
        for (tfl=tful;  tfl; tfl=cdr(tfl))
                tiTfExtend1(stab, car(tfl));

        titfStabDEBUG(fprintf(dbOut, "[import]\n"));
        for (tfl=tful;  tfl; tfl=cdr(tfl))
                tiTfImport1(stab, car(tfl));

        titfDEBUG(tiTfPrint(dbOut, stab, "<<titfCycle:", tful));

        listFree<TFormUses>(tful0);
}

local void
tiTfDefault(Stab stab, List<TFormUses> tful0)
{
        List<TFormUses>   tful;

        for (tful = tful0; tful; tful = cdr(tful)) {
                TForm           tf = car(tful)->tf;

                if (!tiTfDefaultSyntax(stab, tf))
                        tiTfDefault1(stab, tfGetExpr(tf));
        }

        for (tful = tful0; tful; tful = cdr(tful))
                tiTfImport1(stab, car(tful));
}

local bool
tiTfDefaultSyntax(Stab stab, TForm tf)
{
        bool    result = true;

        if (tfIsAnyMap(tf))
                tiTfDefaultSyntaxMap(stab, tf);

        else if (tfIsDefine(tf))
                result = tiTfDefaultSyntaxDefine(stab, tf);

        else
                result = false;

        return result;
}

local void
tiTfDefaultSyntaxMap(Stab stab, TForm tf)
{
        AbSyn   ab = tfGetExpr(tf);
        Stab    nstab = (abStab(ab) ? abStab(ab) : stab);
        TForm   tfarg = tfMapArg(tf);
        TForm   tfret = tfMapRet(tf);

        tiTfDefault1(nstab, tfGetExpr(tfarg));
        if (!tiTfDefaultSyntax(nstab, tfret))
                tiTfDefault1(nstab, tfGetExpr(tfret));
}

local bool
tiTfDefaultSyntaxDefine(Stab stab, TForm tf)
{
        TForm   tfd = tfDefineDecl(tf);
        AbSyn   abd = tfGetExpr(tfd);
        bool    result = true;

        if (abd && abHasTag(abd, AB_Declare))
                abd = abd->abDeclare.type;
        else
                return false;

        if (!abd)
                result = false;

        else if (abIsTheId(abd, ssymCategory)) {
                tiTfDefault1(stab, abd);
                tiTfDefault1(stab, tfGetExpr(tfDefineVal(tf)));
        }

        else if (abHasTag(abd, AB_With)) {
                tiTfDefault1(stab, abd);
                /* default inside an add means something else */
        }

        else
                result = false;

        return result;
}

void
tiTfPrint(FILE *fout, Stab stab, MutString str, List<TFormUses> tful0)
{
        List<TFormUses>   tful;
        Length          i;

        fprintf(dbOut, "%s\n", str);
        if (stab) {
                fprintf(dbOut, "Symbol Table Level %ld.",
                        car(stab)->lexicalLevel);
                findent += 2;
                fnewline(dbOut);
                fprintf(dbOut, "Declaree stack is: ");
                listPrint<Symbol>(dbOut, tiTfDeclarees, symPrint);
                fnewline(dbOut);
                fprintf(dbOut, "Definee stack is: ");
                listPrint<Symbol>(dbOut, tiTfDefinees, symPrint);
                fnewline(dbOut);
                fprintf(dbOut, "Pending type forms:");
                if (tful0) fnewline(dbOut);
        }

        for (i = 0, tful = tful0; tful; i += 1, tful = cdr(tful)) {
                fnewline(dbOut);
#if EDIT_1_0_n1_07
                fprintf(dbOut, "%d. ", (int) i);
#else
                fprintf(dbOut, "%d. ", i);
#endif
                tfuPrint(dbOut, car(tful));
        }

        findent -= 2;
        fnewline(dbOut);
}

void
tiTfEnter(FILE *fout, MutString str, TFormUses tfu, TForm tf)
{
        fprintf(fout, ">>%s:\n", str);
        findent += 2;
        fnewline(fout);
        if (tfu) tfuPrint(fout, tfu); else tfPrint(fout, tf);
        findent -= 2;
        fnewline(fout);
}

void
tiTfExit(FILE *fout, MutString str, TFormUses tfu, TForm tf)
{
        fprintf(fout, "<<%s:\n", str);
        findent += 2;
        fnewline(fout);
        if (tfu) tfuPrint(fout, tfu); else tfPrint(fout, tf);
        findent -= 2;
        fnewline(fout);
}

/*****************************************************************************
 *
 * :: typeInferTForms helper functions
 *
 ****************************************************************************/

local List<Symbol>
tiTfGetDeclarees(TFormUses tfu)
{
        TForm   tf;

        if (tfu == 0) return listNil<Symbol>;

        tf = tfu->tf;
        tfFollow(tf);

        if (tfIsWith(tf) || (tfIsAnyMap(tf) && tfIsWith(tfMapRet(tf))))
                return tfu->declarees;
        else
                return listNil<Symbol>;
}

local List<Symbol>
tiTfPushDeclarees(List<Symbol> sl)
{
        List<Symbol>      ol = tiTfDeclarees;
        tiTfDeclarees = listNConcat<Symbol>(listCopy<Symbol>(sl),
                                            tiTfDeclarees);
        return ol;
}

local void
tiTfPopDeclarees(List<Symbol> ol)
{
        tiTfDeclarees = listFreeTo<Symbol>(tiTfDeclarees, ol);
}

local Symbol
tiTfUsesSymbol(TFormUses tfu)
{
        Symbol  sym = NULL;

        if (tfu && tfu->declarees && cdr(tfu->declarees) == listNil<Symbol>)
                sym = car(tfu->declarees);
        return sym;
}

local void
tiTfPushDefinee0(Symbol sym)
{
        tiTfDefinees = listCons<Symbol>(sym, tiTfDefinees);
}

void
tiTfPushDefinee(AbSyn lhs)
{
        Symbol  sym;

        lhs = abDefineeIdOrElse(lhs, NULL);
        sym = lhs ? lhs->abId.sym : NULL;
        tiTfPushDefinee0(sym);
}

void
tiTfPopDefinee(void)
{
        tiTfDefinees = listFreeCons<Symbol>(tiTfDefinees);
}

bool
tiTfDoDefault(Sefo sefo)
{
        /* Skip AB_Default trees if we will traverse them later. */
        if (abTag(sefo) != AB_Default)
                return true;
        if (tiTfDoingDefault == DEF_State_NotYet)
                return false;
        return true;
}

local bool
tiTfIsBoundary(TFormUses tfu)
{
        return tfu->isExplicitImport || tfu->isParamImport;
}

bool
tqShouldImport(TQual tq)
{
        TForm   tf;
        Symbol  sym = NULL;

        if (tq == NULL)
                return false;

        tf = tqBase(tq);

        tfFollow(tf);
        if (tfIsNotDomain(tf) || tfSatDom(tf) || tfSatCat(tf))
                return false;

        if (tfIsVariable(tf) || tfIsAnyMap(tf) || tfIsMulti(tf))
                return false;

        if (tfIsId(tf))
                sym = tfIdSym(tf);
        else if (tfIsApply(tf) && abTag(tfApplyOp(tf)) == AB_Id)
                sym = tfApplyOp(tf)->abId.sym;
        else
                return true;

        if (sym == ssymSelf ||
            listMemq<Symbol>(tiTfDeclarees, sym) ||
            listMemq<Symbol>(tiTfDefinees,  sym))
                return false;

        return true;
}

/*****************************************************************************
 *
 * :: typeInferTForms phases
 *
 ****************************************************************************/

/* Return the first group of tforms from tful which s/b inferred as a group. */
local List<TFormUses>
tiTfPartition(Stab stab, List<TFormUses> tful0)
{
        List<TFormUses>   tful;

        for (tful = cdr(tful0); tful; tful = cdr(tful))
                if (tiTfIsBoundary(car(tful)))
                        break;

        return tful;
}

/* Fill in syntax type forms which appear as type form components. */
local List<TFormUses>
tiTfSyntax(Stab stab, List<TFormUses> tful0)
{
        List<TFormUses>   tful;

        for (tful = tful0; tful; tful = cdr(tful))
                tiTfSyntax1(stab, car(tful), car(tful)->tf, listNil<AbSyn>);

        return tful0;
}

/* Select the syntax type forms. */
local List<TFormUses>
tiTfSelect(Stab stab, List<TFormUses> tful)
{
        List<TFormUses>   tful0 = listNil<TFormUses>;

        titfDEBUG(tiTfPrint(dbOut, stab, ">>tiTfSelect:", tful));

        for (; tful; tful = cdr(tful)) {
                TFormUses       tfu = car(tful);

                if (tfIsSyntax(tfu->tf))
                        tful0 = listCons<TFormUses>(tfu, tful0);
        }

        tful0 = listNReverse<TFormUses>(tful0);

        titfDEBUG(tiTfPrint(dbOut, stab, "<<tiTfSelect:", tful0));

        return tful0;
}

local bool
tiTfSyntax1(Stab stab, TFormUses tfu, TForm tf, List<AbSyn> params)
{
        bool    result = true;

        if (!tfIsPending(tf))
                result = false;

        else if (tfIsSyntax(tf))
                result = tiTfFloat1(stab, tf);

        else if (tfIsAnyMap(tf))
                tiTfMap1(stab, tfu, tf, params);

        else if (tfIsDefine(tf))
                result = tiTfDefine1(stab, tfu, tf, params);

        else
                result = false;

        return result;
}

local bool
tiTfFloat1(Stab stab, TForm tf)
{
        TForm   ntf;
        Stab    nstab;

        nstab = tfFloat(stab, tf);
        if (nstab == NULL)
                return false;

        titfOneDEBUG(tiTfEnter(dbOut, "tiTfFloat1", NULL, tf));

        ntf = typeInferTForm(nstab, tf);
        tfTransferSemantics(ntf, tf);

        titfOneDEBUG(tiTfExit(dbOut, "tiTfFloat1", NULL, tf));

        return true;
}

local void
tiTfMap1(Stab stab, TFormUses tfu, TForm tf, List<AbSyn> params)
{
        AbSyn   ab = tfGetExpr(tf);
        Stab    nstab = (abStab(ab) ? abStab(ab) : stab);
        TForm   tfarg = tfMapArg(tf);
        TForm   tfret = tfMapRet(tf);
        Length  i;

        titfOneDEBUG(tiTfEnter(dbOut, "tiTfMap1", NULL, tf));

        if (nstab != stab) {
                stabSeeOuterImports(nstab);
                stabGetSubstable(nstab);
                typeInferTForms(nstab);
        }

        if (tfIsMulti(tfarg))
                for (i = 0; i < tfArgc(tfarg); i += 1)
                        typeInferTForm(nstab, tfFollowArg(tfarg, i));
        typeInferTForm(nstab, tfarg);

        params = listCons<AbSyn>(abMapArg(ab), params);
        if (!tiTfSyntax1(nstab, tfu, tfret, params))
                typeInferTForm(nstab, tfret);
        listFreeCons<AbSyn>(params);

        tiTfBottomUp1   (stab, tfu, tf);
        tiTfAudit1      (stab, tf);
        tiTfTopDown1    (stab, tf);
        tiTfMeaning1    (stab, tf);

        titfOneDEBUG(tiTfExit(dbOut, "tiTfMap1", NULL, tf));
}

local bool
tiTfDefine1(Stab stab, TFormUses tfu, TForm tf, List<AbSyn> params)
{
        TForm   tfd = tfDefineDecl(tf);
        AbSyn   abd = tfGetExpr(tfd);
        bool    result = true;

        if (abd && abHasTag(abd, AB_Declare))
                abd = abd->abDeclare.type;
        else
                return false;

        if (!abd)
                result = false;

        else if (abIsUnknown(abd))
                tiTfUnknown1(stab, tfu, tf, params);

        else if (abIsTheId(abd, ssymCategory))
                tiTfThird1(stab, tfu, tf, params);

        else /* if (abHasTag(abd, AB_With)) */
                tiTfCategory1(stab, tfu, tf, params);

        return result;
}

local void
tiTfThird1(Stab stab, TFormUses tfu, TForm tf, List<AbSyn> params)
{
        TForm   tfc = tfDeclareType(tfDefineDecl(tf));
        TForm   tfw = tfDefineVal(tf);
        Symbol  sym = tiTfUsesSymbol(tfu);
        AbSyn   ab, abc, abw;

        titfOneDEBUG(tiTfEnter(dbOut, "tiTfThird1", tfu, tf));

        tiTfPushDefinee0(sym);

        abw = tfExpr(tfw);

        typeInferAs(stab, abw, tfCategory);

        tiTfOne(stab, NULL, tfw);
        /* typeInferTForm(stab, tfw); */
        if (tfIsSyntax(tfc))
                tfForwardFrSyntax(tfc, tfThirdFrTForm(tfw));
        tiTfPopDefinee();

        ab  = tfExpr(tf);
        abc = abDefineDecl(ab)->abDeclare.type;
        abw = abDefineVal(ab);

        abTransferSemantics(tfGetExpr(tfc), abc);
        abTransferSemantics(tfGetExpr(tfw), abw);

        abSetPos(abc, abPos(tfGetExpr(tfc)));
        abSetPos(abw, abPos(tfGetExpr(tfw)));

        if (abState(ab) != AB_State_HasUnique) {
                abTUnique(ab) = tfType;
                abSetState(ab, AB_State_HasUnique);
        }

        tfFollow(tfc);
        tfSetPending(tfc);
        tfSetPending(tf);

        if (sym && sym != ssymJoin) {
                AbSyn           abd;
                TForm           tfd;
                Syme            pp;
                List<AbSyn>       pl;
                Stab            nstab = (abStab(abw) ? abStab(abw) : stab);

                abd = abNewId(SrcPos::none, sym);
                params = listNReverse<AbSyn>(params);
                for (pl = params; pl; pl = cdr(pl))
                        abd = abNewApplyOfComma(abd, car(pl));
                params = listNReverse<AbSyn>(params);
                tfd = tiGetTForm(stab, abd);
                pp = symeNewExport(ssymSelfSelf, tfd, car(nstab));
                symeSetDefault(pp);
                tfSetSymes(tfc, listCons<Syme>(pp, listNil<Syme>));
        }

        tfSetMeaning(tfc);
        tfCheckConsts(tfc);

        tfSetMeaning(tf);
        tfCheckConsts(tf);
        tiTfMeaning1(stab, tf);

        titfOneDEBUG(tiTfExit(dbOut, "tiTfThird1", tfu, tf));
}

/*
 * This function adds as many symes from the specified list to
 * the symes of tf as possible. We leave out %% symes because
 * they cause too many problems and probably ought not to be
 * seen in tfSymes() for add bodies. Hopefully this function
 * won't be invoked too many times (just once for each add in
 * a program) so its O(N^2) cost won't hurt too much.
 */
local void
tiAppendSymes(TForm tf, List<Syme> symes)
{
        List<Syme> originals = tfSymes(tf);
        List<Syme> additions = listNil<Syme>;


        /* Check each syme in symes */
        for (;symes;symes = cdr(symes))
        {
                Syme syme = car(symes);


                /* Skip %% */
                if (symeIsSelfSelf(syme)) continue;


                /* Skip symes already in tfSymes(tf) */
                if (symeListMember(syme, originals, symeEqual)) continue;


                /* Remember this additional syme */
                additions = listCons<Syme>(syme, additions);
        }


        /* Do nothing if nothing to add */
        if (!additions) return;


        /* Reverse the new list */
        additions = listNReverse<Syme>(additions);


        /* Debugging */
        symeRefreshDEBUG({
                (void)fprintf(dbOut, "-----------> (extra)\n");
                symeListPrintDb(additions);
                (void)fprintf(dbOut, "\n\n");
        });


        /* Append onto tfSymes(tf) */
        originals = listNConcat<Syme>(originals, additions);


        /* Unnecessary, but makes things obvious */
        tfSetSymes(tf, originals);
}


local void
tiTfCategory1(Stab stab, TFormUses tfu, TForm tf, List<AbSyn> params)
{
        TForm   tfw = tfDeclareType(tfDefineDecl(tf));
        TForm   tfa = tfDefineVal(tf);
        Symbol  sym = tiTfUsesSymbol(tfu);
        AbSyn   ab, abw, aba, abt = NULL;
        Stab    nstab;

        titfOneDEBUG(tiTfEnter(dbOut, "tiTfCategory1", NULL, tf));

        tiTfPushDefinee0(sym);

        typeInferTForm(stab, tfw);

        /* Process the add tform (tfa) to get the add symes, but
         * without analyzing the add body, to avoid unnecessary
         * dependencies between type forms.
         * The add body will be analyzed in its normal sequence.
         */
        aba = tfGetExpr(tfa);
        if (tfIsSyntax(tfa))
                tfForwardFrSyntax(tfa, tfPending(stab, aba));
        tfFollow(tfa);

        /* Identify % in the add body (aba) with the definee. */
        if (abTag(aba) == AB_Sequence && abArgc(aba) > 0)
                aba = abArgv(aba)[abArgc(aba) - 1];
        nstab = abStab(aba);
        if (nstab == NULL) nstab = stab;

        if (sym) {
                List<Syme>        aself  = tfGetSelfFrStab(nstab);
                Syme            asyme  = (aself ? car(aself) : NULL);
                Syme            xsyme;
                AbSyn           abd;
                List<AbSyn>       pl;
                TForm           tfd, val;

                if (asyme) {
                        Stab    istab = (params ? stab : nstab);
                        abd = abNewId(SrcPos::none, sym);
                        params = listNReverse<AbSyn>(params);
                        for (pl = params; pl; pl = cdr(pl))
                                abd = abNewApplyOfComma(abd, car(pl));
                        params = listNReverse<AbSyn>(params);
                        tfd = tfSyntaxFrAbSyn(istab, abd);
                        tfd = tfDefineOfType(tfd,
                                            tfIsDataCategory(tfw) ? tfDataType : tfType);
                        xsyme = stabDefExtend(nstab, ssymSelf, tfd);
                        symeAddExtendee(xsyme, asyme);
                        symeSetExtension(asyme, xsyme);
                        stabExtendMeanings(nstab, xsyme);

                        if (nstab != stab) {
                                stabSeeOuterImports(nstab);
                                stabGetSubstable(nstab);
                        }

                        typeInferAs(istab, abd,
                                    tfIsDataCategory(tfw) ? tfDataType
                                                          : tfType);
                        val = tfDefineVal(tfd);
                        if (tfIsSyntax(val)) {
                                tfMeaningFrSyntax(istab, abd, val);
                                tfSetMeaningArgs(tfd);
                        }
                        abt = abd;
                }
        }

        if (nstab != stab) {
                stabSeeOuterImports(nstab);
                stabGetSubstable(nstab);
        }

        if (nstab != stab) {
                /*!! Try to fill the types for parameterized add symes. */
                if (params) typeInferTForms(nstab);
                tfSetSymes(tfa, stabGetExportedSymes(nstab));
                tfGetSelf(nstab, tfa);
        }
        tfSetMeaning(tfa);
        tfCheckConsts(tfa);

        tfSetMeaning(tf);
        tfCheckConsts(tf);

        if (abTag(aba) == AB_Add) {
                AbSyn           base    = aba->abAdd.base;
                AbSyn           capsule = aba->abAdd.capsule;
                List<AbSyn>       extl = tfu ? tfu->extension : NULL;
                List<Syme>        extras;

                tiGetTForm(nstab, base);
                for (; extl; extl = cdr(extl)) {
                        AbSyn   ab0 = car(extl);
                        Syme    syme = abSyme(ab0);
                        Syme    extension = symeExtension(syme);
                        TForm   tf = symeType(extension);
                        Syme    osyme;

                        assert(ab0 && abHasTag(ab0, AB_Id));
                        assert(syme && symeIsExport(syme));
                        assert(extension && symeIsExtend(extension));
                        assert(listMemq<Syme>(symeExtendee(extension), syme));

                        osyme = tiGetExtendee(stab, ab0, tf);
                        if (osyme) {
                                TForm   otf = symeType(osyme);
                                if (tfIsAnyMap(otf))
                                        otf = tfExtendeeSubst(nstab, otf, tf);
                                tiWithSymes(nstab, otf);
                        }
                }
/*
 * The following edit goes a little way to resolving the issue raised by
 * bug 1274. Namely, given domains D1 and D2, the expression "D1 add D2"
 * ought to yield a valid domain consisting of all the exports of D1 and
 * all the exports of D2. This edit enables the compiler to find the
 * exports of D2 but allowing bug 1274 to compile. However, there is no
 * code in gen0AddBody1 or gen0DefTypeSequence to allow exports of D2 to
 * be found at runtime. Thus bug 1274 will only run if it is compiled with
 * inlining and all D2 lookups eliminated.
 */
#if AXL_EDIT_1_1_13_20
                /* The capsule isn't always a set of definitions */
                if (!abHasTag(capsule, AB_Define) &&
                        !abHasTag(capsule, AB_Sequence))
                {
                        List<Syme> mods, dmods, cmods, exps;
                        TForm tfb = abTForm(base);
                        /* The capsule MUST be domain valued */
                        tiGetTForm(nstab, capsule);

                        /* Get the capsule exports */
                        exps = tfGetDomExports(abTForm(capsule));

                        /* Insert exports of capsule into stab */
                        dmods = listCopy<Syme>(tfGetDomSelf(tfb));
                        cmods = listCopy<Syme>(tfGetCatSelf(tfw));
                        mods  = listNConcat<Syme>(dmods,cmods);
                        mods  = listNConcat<Syme>(tfGetSelfFrStab(stab), mods);
                        exps  = symeListSubstCat(nstab, mods, tfUnknown, exps);
                        stabPutMeanings(nstab, exps);

                        /* Now look for add symes */
                        (void)tiAddSymes(nstab, capsule, tfb, tfw, &extras);
                        extras = listNConcat<Syme>(exps, extras);
                }
                else {
                        TForm tfb = abTForm(base);
                        (void)tiAddSymes(nstab, capsule, tfb, tfw, &extras);
                }
#else
                tiAddSymes(nstab, capsule, abTForm(base), tfw, &extras);
#endif

#if AXL_EDIT_1_1_12p6_05
                /* When is tfu allowed to be NULL? */
                if (tfu) {
                        listFree<AbSyn>(tfu->extension);
                        tfu->extension = NULL;
                }
#else
                listFree<AbSyn>(tfu->extension);
                tfu->extension = NULL;
#endif


#if AXL_EDIT_1_1_12p6_06
                /* Add the new symes to tfSymes for the add */
                tiAppendSymes(tfa, extras);
#endif
        }
        if (abt && tfu)
                tfu->extension = listCons<AbSyn>(abt, listNil<AbSyn>);

        tiTfPopDefinee();

        ab  = tfExpr(tf);
        abw = abDefineDecl(ab)->abDeclare.type;
        aba = abDefineVal(ab);

        abTransferSemantics(tfGetExpr(tfw), abw);
        abTransferSemantics(tfGetExpr(tfa), aba);

        abSetPos(abw, abPos(tfGetExpr(tfw)));
        abSetPos(aba, abPos(tfGetExpr(tfa)));

        if (abState(ab) != AB_State_HasUnique) {
                abTUnique(ab) = tfType;
                abSetState(ab, AB_State_HasUnique);
        }
        tiTfMeaning1(stab, tfDefineDecl(tf));
        tiTfMeaning1(stab, tf);

        titfOneDEBUG(tiTfExit(dbOut, "tiTfCategory1", NULL, tf));
}

local void
tiTfUnknown1(Stab stab, TFormUses tfu, TForm tf, List<AbSyn> params)
{
        TForm   tfl = tfDeclareType(tfDefineDecl(tf));
        TForm   tfr = tfDefineVal(tf);
        Symbol  sym = tiTfUsesSymbol(tfu);
        AbSyn   ab, abl, abr;

        titfOneDEBUG(tiTfEnter(dbOut, "tiTfUnknown1", NULL, tf));

        tiTfPushDefinee0(sym);

        typeInferAs(stab, tfExpr(tfr), tfUnknown);
        if (tfIsSyntax(tfr))
                tfMeaningFrSyntax(stab, tfGetExpr(tfr), tfr);
        tfFollow(tfr);

        typeInferTForm(stab, tfl);

        tfSetMeaning(tf);
        tfCheckConsts(tf);

        tiTfPopDefinee();

        ab  = tfExpr(tf);
        abl = abDefineDecl(ab)->abDeclare.type;
        abr = abDefineVal(ab);

        abTransferSemantics(tfGetExpr(tfl), abl);
        abTransferSemantics(tfGetExpr(tfr), abr);

        abSetPos(abl, abPos(tfGetExpr(tfl)));
        abSetPos(abr, abPos(tfGetExpr(tfr)));

        if (abState(ab) != AB_State_HasUnique) {
                abTUnique(ab) = tfType;
                abSetState(ab, AB_State_HasUnique);
        }
        tiTfMeaning1(stab, tf);

        titfOneDEBUG(tiTfExit(dbOut, "tiTfUnknown1", NULL, tf));
}

/* Convert syntax tforms to pending tforms. */
local void
tiTfPending1(Stab stab, TForm tf)
{
        titfOneDEBUG(tiTfEnter(dbOut, "tiTfPending1", NULL, tf));
        tfPendingFrSyntax(stab, tfGetExpr(tf), tf);
        titfOneDEBUG(tiTfExit(dbOut, "tiTfPending1", NULL, tf));
}

/* Perform bottom-up analysis to generate tposs sets. */
local void
tiTfBottomUp1(Stab stab, TFormUses tfu, TForm tf)
{
        List<Symbol>      ol = listNil<Symbol>;
        AbSyn           absyn = tfGetExpr(tf);
        TForm           type = tfTuple(tfDataType);

        if (abUse(absyn) == AB_Use_Define || abUse(absyn) == AB_Use_Assign)
                type = tfUnknown;
        else if (abUse(absyn) == AB_Use_Except)
                type = tfTuple(tfCategory);

        titfOneDEBUG(tiTfEnter(dbOut, "tiTfBottomUp1", tfu, tf));
        ol = tiTfPushDeclarees(tiTfGetDeclarees(tfu));
        tiBottomUp(stab, absyn, type);
        tiTfPopDeclarees(ol);
        titfOneDEBUG(tiTfExit(dbOut, "tiTfBottomUp1", tfu, tf));
}

/* Audit the bottom-up type analysis phase. */
local void
tiTfAudit1(Stab stab, TForm tf)
{
        titfOneDEBUG(tiTfEnter(dbOut, "tiTfAudit1", NULL, tf));
        typeInferAudit(stab, tfGetExpr(tf));
        titfOneDEBUG(tiTfExit(dbOut, "tiTfAudit1", NULL, tf));
}

/* Perform top-down analysis to generate semantics for each AbSyn. */
local void
tiTfTopDown1(Stab stab, TForm tf)
{
        AbSyn           absyn = tfGetExpr(tf);
        TForm           type = tfTuple(tfDataType);

        if (abUse(absyn) == AB_Use_Define || abUse(absyn) == AB_Use_Assign)
                type = tfUnknown;
        else if (abUse(absyn) == AB_Use_Except)
                type = tfTuple(tfCategory);

        titfOneDEBUG(tiTfEnter(dbOut, "tiTfTopDown1", NULL, tf));
        tiTopDown(stab, absyn, type);
        titfOneDEBUG(tiTfExit(dbOut, "tiTfTopDown1", NULL, tf));
}

/* Convert the pending type forms to full type forms. */
local void
tiTfMeaning1(Stab stab, TForm tf)
{
        titfOneDEBUG(tiTfEnter(dbOut, "tiTfMeaning1", NULL, tf));
        tfMeaning(stab, tfGetExpr(tf), tf);
        titfOneDEBUG(tiTfExit(dbOut, "tiTfMeaning1", NULL, tf));
}

/* Fill the extension type using the type form as the type of an extendee. */
local void
tiTfExtend1(Stab stab, TFormUses tfu)
{
        List<AbSyn>       alist;

        titfOneDEBUG(tiTfEnter(dbOut, "tiTfExtend1", tfu, tfu->tf));

        for (alist = tfu->extendees; alist; alist = cdr(alist)) {
                AbSyn   ab = car(alist), abt;
                Syme    syme = abSyme(ab), osyme = NULL;
                Syme    extension = symeExtension(syme);
                TForm   tf = symeType(extension);
                TFormUses tu0;

                assert(ab && abHasTag(ab, AB_Id));
                assert(syme && symeIsExport(syme));
                assert(extension && symeIsExtend(extension));
                assert(listMemq<Syme>(symeExtendee(extension), syme));

                if (tfIsExtendTemplate(tf)) {
                        List<Syme>        extendee = symeExtendee(extension);
                        Length          argc = listLength<Syme>(extendee);

                        osyme = tiGetExtendee(stab, ab, tf);
                        if (osyme == NULL) continue;

                        tf = tfExtendEmpty(tf, argc + 1);
                        symeSetType(extension, tf);

                        tfExtendFill(tf, tfExtendNext(tf), symeType(osyme));
                        symeAddExtendee(extension, osyme);
                        symeSetExtension(osyme, extension);
                }

                symeSetExtension(syme, NULL);

                tfExtendFill(tf, tfExtendNext(tf), symeType(syme));

                abt = tfGetExpr(symeType(syme));
                tu0 = stabFindTFormUses(stab, abt);
                abt = tu0 && tu0->extension ? car(tu0->extension) : NULL;
                if (abt && osyme && abIsId(abt) && abSyme(abt) == osyme) {
                        abSetState(abt, AB_State_AbSyn);
                        typeInferAs(stab, abt, tfType);
                }

                symeSetExtension(syme, extension);

                if (tfExtendDone(tf)) {
                        tipExtendDEBUG({
                                fprintf(dbOut, "titfExtend1:\n");
                                symePrint(dbOut, extension);
                                fnewline(dbOut);
                        });
                        tfExtendSubst(stab, tf);
                        tfExtendFinish(tf);
                        stabExtendMeanings(stab, extension);
                }
        }

        titfOneDEBUG(tiTfExit(dbOut, "tiTfExtend1", tfu, tfu->tf));
}

local void
typeInferTFormList(Stab stab, List<TForm> tfl)
{
        for (; tfl; tfl = cdr(tfl)) {
                TForm   tf = car(tfl);
                if (tfIsJoin(tf)) {
                        Length  i;
                        for (i = 0; i < tfJoinArgc(tf); i += 1)
                                typeInferTForm(stab, tfJoinArgN(tf, i));
                        tfSetMeaningArgs(tf);
                        assert(tfIsMeaning(tf));
                }
                else
                        typeInferTForm(stab, tf);
        }
}

/* Import the exports from each type form. */
local void
tiTfImport1(Stab stab, TFormUses tfu)
{
        TForm   tf = tfFollow(tfu->tf);

        titfOneDEBUG(tiTfEnter(dbOut, "tiTfImport1", tfu, tf));

        if (tiTfDoingDefault == DEF_State_NotYet )
                return;

        if (tfu->exports)
                typeInferTFormList(stab, tqQual(tfu->exports));

        if (tqShouldImport(tfu->imports)) {
                typeInferTFormList(stab, tqQual(tfu->imports));

                if (tfQueries(tf))
                        typeInferTFormList(stab, tfQueries(tf));

                stabImportFrom(stab, tfu->imports);
        }

        else if (tfu->isCategoryImport)
                tiWithSymes(stab, tf);
        else if (tfu->isCatConditionImport) {
                Syme self;
                Stab sstab = stab;
                TForm cond;
                assert(sstab); /* -- MND -- */
#if EDIT_1_0_n1_07
                self = NULL;   /* Avoid uninitialized msg */
#endif
                while ( sstab && (self = stabGetSelf(sstab)) == NULL)
                        sstab = cdr(sstab);
                cond = tfIf(tfHas(self, tf), tf, tfNone());
                tfSetMeaning(cond);
                tiWithSymes(stab, cond);
        }
        else if (tfu->isExplicitImport) {
                MutString s = tfPretty(tf);
                comsgWarning(abNewNothing(car(stab)->spos), ALDOR_W_StabNotImporting, s);
                strFree(s);
        }

        titfOneDEBUG(tiTfExit(dbOut, "tiTfImport1", tfu, tf));
}

/* Type infer the default clauses for each type form. */
local void
tiTfDefault1(Stab stab, Sefo sefo)
{
        if (abStab(sefo))
                stab = abStab(sefo);

        if (abTag(sefo) == AB_Default) {
                abSetState(sefo, AB_State_AbSyn);
                typeInferAs(stab, sefo, tfUnknown);
        }
        else if (!abIsLeaf(sefo)) {
                Length i;
                for (i = 0; i < abArgc(sefo); i += 1)
                        tiTfDefault1(stab, abArgv(sefo)[i]);
        }
}

/*****************************************************************************
 *
 * :: typeInferTForms topological sorting
 *
 ****************************************************************************/

local Table<Symbol, List<TFormUses>>
tiTfGetDeclareeTable(List<TFormUses> tful0)
{
        auto tbl = Table<Symbol, List<TFormUses>>::create();
        List<TFormUses>   tful, tfl;

        for (tful = tful0; tful; tful = cdr(tful)) {
                TFormUses       tfu = car(tful);
                List<Symbol>      dl = tfu->declarees;

                for (; dl; dl = cdr(dl)) {
                        tfl = tbl.get(car(dl), listNil<TFormUses>);
                        tbl.set(car(dl), listCons<TFormUses>(tfu, tfl));
                }
        }

        titfDEBUG({
                fprintf(dbOut, ">>tiTfGetDeclareeTable:\n");
                (void) (tbl.print<symPrint, tfulPrint>(dbOut));
                fnewline(dbOut);
        });

        return tbl;
}

local void
tiTfFreeDeclareeTable(Table<Symbol, List<TFormUses>> tbl)
{
        tbl.freeDeeply<nullptr, listFree<TFormUses>>();
}

local void
tiTfCollectHasDependees(List<TFormUses> tful, TFormUses S)
{
        List<TForm>       hl;

        for (hl = tfQueries(S->tf); hl; hl = cdr(hl)) {
                TForm           cat = car(hl);
                List<TFormUses>   tfl;
                for (tfl = tful; tfl; tfl = cdr(tfl))
                        if (cat == car(tfl)->tf)
                                tiTfAddDependee(S, car(tfl));
        }
}

local void
tiTfCollectDependees(Table<Symbol, List<TFormUses>> tbl, TFormUses S, TForm tf)
{
        Symbol          sym = tiTfUsesSymbol(S);
        List<AbSyn>       al;

        if (sym && tfIsCategoryMap(tf))
                tiTfCollectSymDependees(tbl, S, sym);

        /*
         * An extension category is interpreted in the context of the
         * meaning being extended, so that meaning must be ready first.
         */
        for (al = S->extension; al; al = cdr(al))
                tiTfCollectSefoDependees(tbl, S, car(al));

        for (al = S->extendees; al; al = cdr(al))
                tiTfCollectSefoDependees(tbl, S, car(al));
        tiTfCollectSefoDependees(tbl, S, tfGetExpr(tf));
}

local void
tiTfCollectSefoDependees(Table<Symbol, List<TFormUses>> tbl, TFormUses S, Sefo sefo)
{
        if (abIsStrTag(abTag(sefo))) {
                Symbol          sym = NULL;

                if (abTag(sefo) == AB_LitInteger)
                        sym = ssymTheInteger;
                else if (abTag(sefo) == AB_LitString)
                        sym = ssymTheString;
                else if (abTag(sefo) == AB_LitFloat)
                        sym = ssymTheFloat;

                assert(sym);
                tiTfCollectSymDependees(tbl, S, sym);
        }

        else if (abIsSymTag(abTag(sefo)))
                tiTfCollectSymDependees(tbl, S, abLeafSym(sefo));

        else if (tiTfDoDefault(sefo)) {
                Length  i;
                for (i = 0; i < abArgc(sefo); i += 1)
                        tiTfCollectSefoDependees(tbl, S, abArgv(sefo)[i]);
        }
}

local void
tiTfCollectSymDependees(Table<Symbol, List<TFormUses>> tbl, TFormUses S, Symbol sym)
{
        List<TFormUses>   tfl;

        tfl = tbl.get(sym, listNil<TFormUses>);
        for (; tfl; tfl = cdr(tfl))
                tiTfAddDependee(S, car(tfl));
}

local void
tiTfAddDependee(TFormUses S, TFormUses T)
{
        /* T must be type analyzed before S. */
        if (S != T && !listMemq<TFormUses>(S->dependees, T)) {
                listPush(TFormUses, T, S->dependees);
                listPush(TFormUses, S, T->dependents);
                T->nafter  += 1;
                S->nbefore += 1;
        }
}

local void
tiTfFreeDependees(List<TFormUses> tful0)
{
        List<TFormUses>   tful;

        for (tful = tful0; tful; tful = cdr(tful)) {
                TFormUses       tfu = car(tful);

                listFree<TFormUses>(tfu->dependents);
                listFree<TFormUses>(tfu->dependees);

                tfu->nbefore    = 0;
                tfu->nafter     = 0;
                tfu->dependents = listNil<TFormUses>;
                tfu->dependees  = listNil<TFormUses>;
        }
}

local void
tiTfFreeCDependees(List<TFormUses> tful0)
{
        List<TFormUses>   tful;

        for (tful = tful0; tful; tful = cdr(tful)) {
                TFormUses       tfu = car(tful);

                listFree<TFormUses>(tfu->cdependents);
                listFree<TFormUses>(tfu->cdependees);

                tfu->ncbefore   = 0;
                tfu->ncafter    = 0;
                tfu->cdependents= listNil<TFormUses>;
                tfu->cdependees = listNil<TFormUses>;
        }
}

local List<TFormUses>
tiTopForward(List<TFormUses> tful0)
{
        List<TFormUses>   tful;

        for (tful = tful0; tful; tful = cdr(tful)) {
                TFormUses       tfu = car(tful);
                tfu->inDegree = tfu->nbefore;
                tfu->outEdges = tfu->dependents;
                assert(tfu->nbefore == listLength<TFormUses>(tfu->dependees));
                assert(tfu->nafter == listLength<TFormUses>(tfu->dependents));
        }

        return tiTopSort(tful0);
}

local List<TFormUses>
tiTopReverse(List<TFormUses> tful0)
{
        List<TFormUses>   tful;

        for (tful = tful0; tful; tful = cdr(tful)) {
                TFormUses       tfu = car(tful);
                tfu->inDegree = tfu->nafter;
                tfu->outEdges = tfu->dependees;
                assert(tfu->nbefore == listLength<TFormUses>(tfu->dependees));
                assert(tfu->nafter == listLength<TFormUses>(tfu->dependents));
        }

        return listNReverse<TFormUses>(tiTopSort(tful0));
}

local List<TFormUses>
tiTopCForward(List<TFormUses> tful0)
{
        List<TFormUses>   tful;

        for (tful = tful0; tful; tful = cdr(tful)) {
                TFormUses       tfu = car(tful);
                tfu->inDegree = tfu->ncbefore;
                tfu->outEdges = tfu->cdependents;
                assert(tfu->ncbefore==listLength<TFormUses>(tfu->cdependees));
                assert(tfu->ncafter==listLength<TFormUses>(tfu->cdependents));
        }

        return tiTopSort(tful0);
}

local List<TFormUses>
tiTopCReverse(List<TFormUses> tful0)
{
        List<TFormUses>   tful;

        for (tful = tful0; tful; tful = cdr(tful)) {
                TFormUses       tfu = car(tful);
                tfu->inDegree = tfu->ncafter;
                tfu->outEdges = tfu->cdependees;
                assert(tfu->ncbefore==listLength<TFormUses>(tfu->cdependees));
                assert(tfu->ncafter==listLength<TFormUses>(tfu->cdependents));
        }

        return tiTopSort(tful0);
}

/* Use tfu->inDegree and tfu->outEdges to perform a topological sort. */
local List<TFormUses>
tiTopSort(List<TFormUses> tful0)
{
        List<TFormUses>   tful, stack, result;

        /* tful collects the type forms which can now be first. */
        stack = listNil<TFormUses>;
        for (tful = tful0; tful; tful = cdr(tful))
                if (car(tful)->inDegree == 0)
                        stack = listCons<TFormUses>(car(tful), stack);

        result = listNil<TFormUses>;
        while (stack) {
                /* Pop the next type form to be processed. */
                TFormUses       next = car(stack);
                stack = listFreeCons<TFormUses>(stack);

                assert(next->inDegree == 0);
                if (next->sortMark == false) {
                        result = listCons<TFormUses>(next, result);
                        next->sortMark = true;
                }

                /* Unmark the type forms which depend on next. */
                for (tful = next->outEdges; tful; tful = cdr(tful)) {
                        TFormUses       tfu = car(tful);

                        /* Assert that tfu is not yet on the list. */
                        assert (tfu->inDegree > 0);

                        /* If all of the type forms on which tfu depends
                         * have been processed, then tfu can be next.
                         */
                        if ((tfu->inDegree -= 1) == 0)
                                stack = listCons<TFormUses>(tfu, stack);
                }
        }

        result = listNReverse<TFormUses>(result);
        return result;
}

local List<TFormUses>
tiTopCycle(List<TFormUses> tful0)
{
        List<TFormUses>   tful, cycle;

        /* Collect any type forms which participate in a cycle. */
        cycle = listNil<TFormUses>;
        for (tful = tful0; tful; tful = cdr(tful)) {
                TFormUses       tfu = car(tful);
                if (tfu->sortMark == false)
                        cycle = listCons<TFormUses>(tfu, cycle);

                tfu->sortMark = false;
                tfu->inDegree = 0;
                tfu->outEdges = listNil<TFormUses>;
        }

        cycle = listNReverse<TFormUses>(cycle);
        return cycle;
}

/*****************************************************************************
 *
 * :: tiTopClique
 *
 ****************************************************************************/

/* Topologically sort the cliques in the graph. */
local List<TFormUses>
tiTopClique(List<TFormUses> tful0)
{
        List<TFormUses>   tful, tfl, graph, result;

        titfDEBUG(tiTfPrint(dbOut, NULL, ">>tiTopClique:", tful0));

        /* Mark the nodes in the clique graph without adding their edges. */
        tiTopCliqueMark(tful0, true);

        /* For each vertex, add the edges and sort to find the cliques. */
        graph = listCopy<TFormUses>(tful0);
        for (tful = tful0; tful; tful = cdr(tful)) {
                TFormUses       tfu = car(tful), crep;
                List<TFormUses>   before, after, cycle;

                /* Add the edges of V to the clique graph. */
                tiTopCliqueAddVertex(tfu);

                /* Perform a topological sort on the graph. */
                before = tiTopCForward  (graph);
                after  = tiTopCReverse  (graph);
                cycle  = tiTopCycle     (graph);

                if (cycle) {
                        /* Remove the cycle from the graph. */
                        for (tfl = cycle; tfl; tfl = cdr(tfl))
                                listPop(TFormUses,car(tfl),graph,tiTopEqual);

                        /* Mark the cycle as part of the same clique. */
                        crep = tiTopCliqueUnion(cycle);
                        listPush(TFormUses, crep, graph);
                }

                listFree<TFormUses>(before);
                listFree<TFormUses>(after);
                listFree<TFormUses>(cycle);
        }

        /* Topologically sort the final clique graph. */
        result = tiTopCForward(graph);

        /* Free the clique graph. */
        tiTfFreeCDependees(tful0);

        /* Collect the cliques on their canonical representative. */
        for (tful = tful0; tful; tful = cdr(tful)) {
                TFormUses       tfu = car(tful);
                TFormUses       crep = tiTopCliqueRep(tfu);
                listPush(TFormUses, tfu, crep->cdependents);
        }
        for (tful = result; tful; tful = cdr(tful)) {
                TFormUses       tfu = car(tful);
                tfu->cdependents = listNReverse<TFormUses>(tfu->cdependents);
        }
        tiTopCliqueMark(tful0, false);

        titfDEBUG(tiTfPrint(dbOut, NULL, "<<tiTopClique:", result));

        return result;
}

local TFormUses
tiTopCliqueUnion(List<TFormUses> cycle)
{
        List<TFormUses>   tful;
        TFormUses       nrep = car(cycle);

        /* Mark the nodes in the cycle with a new canonical representative. */
        for (tful = cdr(cycle); tful; tful = cdr(tful)) {
                TFormUses       tfu = car(tful);
                assert(tfu->crep == NULL);
                tfu->crep = nrep;
        }

        /* Move edges to the new canonical representative. */
        for (tful = cdr(cycle); tful; tful = cdr(tful))
                tiTopCliqueAddCVertex(car(tful));

        /* Delete edges to non-canonical nodes. */
        for (tful = cycle; tful; tful = cdr(tful))
                tiTopCliqueDelCVertex(car(tful));

        return nrep;
}

local TFormUses
tiTopCliqueRep(TFormUses S)
{
        if (S->crep) {
                S->crep = tiTopCliqueRep(S->crep);
                return S->crep;
        }
        else
                return S;
}

local void
tiTopCliqueMark(List<TFormUses> tful0, bool mark)
{
        List<TFormUses>   tful;

        for (tful = tful0; tful; tful = cdr(tful)) {
                TFormUses       tfu = car(tful);
                tfu->sortMark   = false;
                tfu->cmarked    = true;
                tfu->crep       = NULL;
        }
}

local void
tiTopCliqueAddVertex(TFormUses S)
{
        List<TFormUses>   tful;

        for (tful = S->dependees; tful; tful = cdr(tful))
                tiTopCliqueAddEdge(car(tful), S);

        for (tful = S->dependents; tful; tful = cdr(tful))
                tiTopCliqueAddEdge(S, car(tful));
}

local void
tiTopCliqueAddCVertex(TFormUses S)
{
        List<TFormUses>   tful;

        for (tful = S->cdependees; tful; tful = cdr(tful))
                tiTopCliqueAddEdge(car(tful), S);

        for (tful = S->cdependents; tful; tful = cdr(tful))
                tiTopCliqueAddEdge(S, car(tful));
}

local void
tiTopCliqueDelCVertex(TFormUses S)
{
        List<TFormUses>   tful;

        for (tful = S->cdependees; tful; ) {
                TFormUses       tfu = car(tful);
                tful = cdr(tful);               /* cdr before delete */
                tiTopCliqueDelEdge(tfu, S);
        }

        for (tful = S->cdependents; tful; ) {
                TFormUses       tfu = car(tful);
                tful = cdr(tful);               /* cdr before delete */
                tiTopCliqueDelEdge(S, tfu);
        }
}

/* Add an edge from S to T to the clique graph. */
local void
tiTopCliqueAddEdge(TFormUses S, TFormUses T)
{
        S = tiTopCliqueRep(S);
        T = tiTopCliqueRep(T);

        if (S == T) return;
        if (S->cmarked == false || T->cmarked == false) return;
        if (listMemq<TFormUses>(S->cdependents, T)) return;
        assert(!listMemq<TFormUses>(T->cdependees, S));

        listPush(TFormUses, T, S->cdependents);
        listPush(TFormUses, S, T->cdependees);
        T->ncbefore += 1;
        S->ncafter  += 1;

        assert(T->ncbefore == listLength<TFormUses>(T->cdependees));
        assert(S->ncafter  == listLength<TFormUses>(S->cdependents));
}

local void
tiTopCliqueDelEdge(TFormUses S, TFormUses T)
{
        if (S == tiTopCliqueRep(S) && T == tiTopCliqueRep(T)) return;
        assert(listMemq<TFormUses>(S->cdependents, T));
        assert(listMemq<TFormUses>(T->cdependees,  S));

        listPop(TFormUses, T, S->cdependents, tiTopEqual);
        listPop(TFormUses, S, T->cdependees,  tiTopEqual);
        T->ncbefore -= 1;
        S->ncafter  -= 1;

        assert(!listMemq<TFormUses>(S->cdependents, T));
        assert(!listMemq<TFormUses>(T->cdependees,  S));

        assert(T->ncbefore == listLength<TFormUses>(T->cdependees));
        assert(S->ncafter  == listLength<TFormUses>(S->cdependents));
}

local bool
tiTopEqual(TFormUses tfu0, TFormUses tfu1)
{
        return tfu0 == tfu1;
}

/******************************************************************************
 *
 * :: SetSoftMissing, GetSoftMissing
 *
 *****************************************************************************/

/* When tiSoftMissing is `on', then the compiler will give a warning msg
 * (instead of an error msg) when a domain implementation is missing some
 * exports.
 */
static bool tiSoftMissing = false;

void
tiSetSoftMissing(bool state)
{
        tiSoftMissing = state;
}

bool
tiIsSoftMissing() { return tiSoftMissing; }

/******************************************************************************
 *
 * :: abExpandDefs (normalise a piece of absyn)
 *
 *****************************************************************************/

AbSyn
abExpandDefs(Stab stab, AbSyn ab)
{
        TForm   tf = (TForm) NULL;
        int     i;
        AbSyn   newAb, tmpAb, def;
        TPoss tp;

        /* Safety check */
        assert(ab != 0);


        /* Deal with the simple cases. */
        if (abIsNothing(ab)) return ab;


        /* Bad absyn gets thrown back immediately */
        if (abState(ab) == AB_State_Error) return ab;


        /* Local copy of the abstract syntax node. */
        newAb = (AbSyn)sefoCopy((Sefo)ab);


        /*
         * We MUST have a unique type for this to work. Type
         * inferring at this level is dangerous and may blow
         * up in our face (eg if still in tibupSelect).
         */
        if (abState(newAb) == AB_State_HasPoss)
        {
                TPoss tp = abTPoss(newAb);

                /* Ensure that type inference is complete */
                if (!tpossIsUnique(tp))
                        typeInferAs(stab, newAb, tfUnknown);
        }
        else if (abState(newAb) == AB_State_AbSyn)
                typeInferAs(stab, newAb, tfUnknown);


        /* Hopefully we have a unique type or singleton tposs */
        switch (abState(newAb))
        {
           case AB_State_HasUnique:
                tf = abTUnique(newAb);
                break;
           case AB_State_HasPoss:
                tp = abTPoss(newAb);
                if (tpossIsUnique(tp))
                        tf = tpossUnique(tp);
                break;
           default:
                break;
        }


        /* If we still don't have a unique type then give up */
        if (!tf) return ab;


        /* Recursively expand the definition */
        switch (abTag(newAb)) {
        case AB_Paren:
                // Boolean test inference may have filtered the wrapper's
                // possibilities without changing its child. Expand the copy
                // under that same selected natural type, rather than asking
                // an overloaded child to infer itself in an unknown context.
                if (abState(newAb->abParen.expr) == AB_State_HasPoss)
                        abResetTPoss(newAb->abParen.expr, tpossSingleton(tf));
                newAb->abParen.expr = abExpandDefs(stab, newAb->abParen.expr);
                break;
           case AB_Not:
                tmpAb = newAb->abNot.expr;
                tmpAb = abExpandDefs(stab, tmpAb);
                newAb->abNot.expr = tmpAb;
                break;
           case AB_And:
                if (abArgc(newAb) != 0) {
                        for (i = 0; i < abArgc(newAb); i++) {
                                tmpAb = newAb->abAnd.argv[i];
                                tmpAb = abExpandDefs(stab, tmpAb);
                                newAb->abAnd.argv[i] = tmpAb;
                        }
                }
                break;
           case AB_Or:
                if (abArgc(newAb) != 0) {
                        for (i = 0; i < abArgc(newAb); i++) {
                                tmpAb = newAb->abOr.argv[i];
                                tmpAb = abExpandDefs(stab, tmpAb);
                                newAb->abOr.argv[i] = tmpAb;
                        }
                }
                break;
           case AB_Id:
                /*
                 * If this symbol is a constant definition then we want
                 * to replace it with the definition body. This assumes
                 * that the correct RHS of a definition can always be obtained
                 * and therefore requires that the definition has lexical
                 * scoping. Dynamically scoped constants (fluids) are
                 * hopefully impossible.
                 *
                 * Only perform substitutions on definitions
                 */
                if (!((tfTag(tf) == TF_Define) && tfHasExpr(tf)))
                        break;


                /* Get the absyn for the definition */
                def = tfGetExpr(tf);


                /* Safety check: I'm paranoid */
                if (abTag(def) != AB_Define)
                        break;


                /* Use the expanded RHS of the definition */
                def = def->abDefine.rhs;


                /* A little bit of debugging info */
                abExpandDEBUG({
                        (void)fprintf(
                                dbOut,
                                "abExpand: %s --> %s",
                                abPretty(newAb),
                                abPretty(def)
                        );
                        fnewline(dbOut);
                });


                /* I really hope this can't loop */
                newAb = abExpandDefs(stab, def);
                break;
           case AB_Test:
                tmpAb = newAb->abTest.cond;
                tmpAb = abExpandDefs(stab, tmpAb);
                newAb->abTest.cond = tmpAb;
                break;
           default:
                ab = newAb;
                break;
        }

        return newAb;
}


