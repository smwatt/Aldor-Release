/*****************************************************************************
 *
 * tinfer.h: Type inference.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 1990-2026 Stephen M. Watt.
 */

#ifndef _TINFER_H_
#define _TINFER_H_

#include "axlobs.h"

extern TForm    typeInferAs(Stab, AbSyn, TForm);
extern TPoss tiMapConstructorCandidates(Stab, AbSyn, AbSyn, Length, AbSynGetter,
                                        TPoss);
extern TPoss tiApplicationCandidates(Stab, AbSyn, AbSyn, Length, AbSynGetter,
                                     TPoss, TForm * = nullptr);
extern int      tiMapConstructorKind(TForm);
                        /*
                         * Infer the type of the given abstract syntax tree, in
                         * a context which requires a value of the given type.
                         */

extern TForm    typeInfer(Stab, AbSyn);
                        /*
                         * Infer the type of the given abstract syntax tree.
                         * The resulting type of the expression is returned.
                         *
                         * On input, the abstract syntax tree must satisfy:
                         * 1) all scope nodes have abStab(ab).
                         * 2) all type context nodes have abTForm(ab).
                         * 3) all nodes have abUse(ab).
                         *
                         * On output the tree is annotated with:
                         * 1) all Id nodes have abSyme(ab).
                         * 2) all nodes have abTUnique(ab).
                         */

extern bool     typeInferAudit(Stab, AbSyn);
                        /*
                         * Verify the abstract syntax tree has consistent
                         * information after type inference.
                         */

extern void     typeInferCheck(Stab, AbSyn, TForm);
                        /*
                         * Verify uses of types as domains and categories.
                         */

extern void     typeInferTForms(Stab);
                        /*
                         * Type infer all type forms used in stab.
                         */

extern TForm    typeInferTForm(Stab, TForm);
                        /*
                         * Add semantics to a type form.
                         */

extern AbSyn    abExpandDefs(Stab, AbSyn);
                        /*
                        * Expand any constant definitions.
                        */


/*
 * Internal functions used by ti_bup.c, ti_tdn.c and ti_sef.c.
 */

extern void             tiTfSefo                (Stab, TForm);
extern void             tiTfPushDefinee         (AbSyn);
extern void             tiTfPopDefinee          (void);
extern bool             tiTfDoDefault           (Sefo);
extern SymeList         tiAddSymes              (Stab, AbSyn, TForm, TForm, SymeList *);
extern TForm            tiGetTForm              (Stab, AbSyn);
extern TForm            tiOperandValueType      (TForm);
extern TPoss            tiPreferredTPoss        (AbSyn);
extern TPoss            tiProductTPoss          (AbSyn, bool, TForm = nullptr);
extern Syme             tiGetMeaning            (Stab, AbSyn, TForm);
extern Syme             tiGetExtendee           (Stab, AbSyn, TForm);
extern TForm            tiIdType                (AbSyn, Syme);
extern bool             tiUnaryToRaw            (Stab, AbSyn, TForm);
extern bool             tiRawToUnary            (Stab, AbSyn, TForm);
extern TForm            tiDefineFilter          (AbSyn, TForm);
extern TPoss            tiDefineTPoss           (AbSyn);

extern void             tiSetSoftMissing        (bool);
extern bool             tiIsSoftMissing         (void);

/*
 * Common things for ti_bup, ti_tdn, and ti_sef.
 */

#define                 tfIsForeign(tf)         \
        (tfIsTheId(tf, ssymForeign) ||          \
         (tfIsApply(tf) && tfApplyOp(tf)->abId.sym == ssymForeign))

extern bool     tiCheckLambdaType (TForm);
extern bool     tiMergeSyme(Syme syme, SymeList symes);

extern bool     tipAddDebug;
extern bool     tipApplyDebug;
extern bool     tipAssignDebug;
extern bool     tipDeclareDebug;
extern bool     tipDefineDebug;
extern bool     tipFarDebug;
extern bool     tipIdDebug;
extern bool     tipLitDebug;
extern bool     tipEmbedDebug;

#define tipAddDEBUG(s)          DEBUG_IF(tipAddDebug, s)
#define tipApplyDEBUG(s)        DEBUG_IF(tipApplyDebug, s)
#define tipAssignDEBUG(s)       DEBUG_IF(tipAssignDebug, s)
#define tipDeclareDEBUG(s)      DEBUG_IF(tipDeclareDebug, s)
#define tipDefineDEBUG(s)       DEBUG_IF(tipDefineDebug, s)
#define tipFarDEBUG(s)          DEBUG_IF(tipFarDebug, s)
#define tipIdDEBUG(s)           DEBUG_IF(tipIdDebug, s)
#define tipLitDEBUG(s)          DEBUG_IF(tipLitDebug, s)
#define tipEmbedDEBUG(s)        DEBUG_IF(tipEmbedDebug, s)

#endif /* !_TINFER_H_ */
