///////////////////////////////////////////////////////////////////////////////
//
// absyn.cpp: Abstract syntax construction and manipulation.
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

# include "axlobs.h"

bool    abDebug         = false;
#define abDEBUG(s)      DEBUG_IF(abDebug, s)

local void      abPosNodeSpan0  (AbSyn X, AbSyn *pA, AbSyn *pB);
local SrcPos    abLeafEnd       (AbSyn ab);

local void
abBugPrelude(AbSyn ab)
{
        (abPos(ab)).print(osStdout);
        if (abTag(ab) == AB_Id)
                printf(" Identifier %s:\n", (ab->abId.sym).string());
}

static bool  abIsInit = false;

#undef  Complain

void
abInit(void)
{
        AbSynTag        i;
        Symbol          sym;

        sxiInit();
        for (i = AB_START; i < AB_LIMIT; i = (AbSynTag)(i + 1)) {
                sym = Symbol::internConst(abInfo(i).str);
                //printf("Here1 sym->val=%s, sym->info=%x, %p\n", (sym).string(), (sym).info(), symCoInfo(sym));fflush(stdout);

#if EDIT_1_0_n2_07
                if (symCoInfo(sym) == NULL) {
#else
                if (!symCoInfo(sym)) {
#endif
                        //printf("Here1.5\n"); fflush(stdout);
                        symCoInfoInit(sym);
                }
                //printf("Here2\n"); fflush(stdout);
                symCoInfo(sym)->abTagVal  = i;
                abInfo(i).sxsym           = sxiFrSymbol(sym);

                abInfo(i).hash            = strHash(abInfo(i).str);
        }
        abIsInit = true;
}

AbSyn
abNewEmpty(AbSynTag abtag, Length argc)
{
        AbSyn   ab;
        Length  i;

        if (!abIsInit) abInit();

        ab = (AbSyn) stoAlloc((int) OB_AbSyn,
                              fullsizeof(struct abGen, argc, AbSyn));

        ab->abGen.hdr.tag       = abtag;
        ab->abGen.hdr.argc      = argc;

        ab->abGen.hdr.pos       = spstackEmpty;
        ab->abGen.hdr.state     = AB_State_AbSyn;
        ab->abGen.hdr.infix     = false;
        ab->abGen.hdr.infixInterior = false;
        ab->abGen.hdr.elaborated = false;

        ab->abGen.hdr.use       = AB_Use_LIMIT;

        ab->abGen.hdr.seman     = 0;
        ab->abGen.hdr.type.poss = 0;

        for (i = 0; i < argc; i++) ab->abGen.data.argv[i] = 0;

        return ab;
}

AbSyn
abNew(AbSynTag abtag, SrcPos pos, Length argc, ...)
{
        AbSyn   ab;
        Length  i;
        va_list argp;

        ab = abNewEmpty(abtag, argc);

        abSetPos(ab, pos);

        va_start(argp, argc);

        if (abIsSymTag(abtag))
                abLeafSym(ab) = va_arg(argp, Symbol);
        else if (abIsDocTag(abtag))
                abLeafDoc(ab) = va_arg(argp, Doc);
        else if (abIsStrTag(abtag))
                abLeafStr(ab) = strCopy(va_arg(argp, MutString));
        else {
                for (i = 0; i < argc; i++)
                        abArgv(ab)[i] = va_arg(argp, AbSyn);
                if (argc > 0) abSetEnd(ab, abEnd(abArgv(ab)[argc-1]));
        }

        va_end(argp);

        return ab;
}

AbSyn
abNewOfToken(AbSynTag abtag, Token tok)
{
        AbSyn    ab;

        ab = abNewEmpty(abtag, 1);

        abSetPos(ab, tok.position());

        if (abIsSymTag(abtag)) {
                if (tok.hasString())
                        abLeafSym(ab) = Symbol::intern(tok.stringValue());
                else
                        abLeafSym(ab) = tok.symbolValue();
        }
        else if (abIsStrTag(abtag)) {
                if (tok.hasString())
                        abLeafStr(ab) = strCopy(tok.stringValue());
                else
                        abLeafStr(ab) = strCopy((tok.symbolValue()).string());
        }
        else {
                AbSyn   ab = abNewNothing(tok.position());
                String msg = "cannot make this kind of absyn from a token.";
                comsgFatal(ab, ALDOR_F_Bug, msg);
                /*bug("Cannot make this kind of abstract syntax from a token.");*/
        }

        if (!tok.hasString()) {
                if (((tok.position()).character() + strlen((tok.symbolValue()).string())) < ((tok.end()).character()))
                        abSetEnd(ab, tok.end().offset(-1));
        }
        else {
                if (((tok.position()).character() + strlen(tok.stringValue())) < ((tok.end()).character()))
                        abSetEnd(ab, tok.end().offset(-1));
        }
        return ab;
}

AbSyn
abNewOfList(AbSynTag abtag, SrcPos pos, List<AbSyn> args)
{
        AbSyn   ab;
        Length  i, argc;

        argc = listLength<AbSyn>(args);

        ab = abNewEmpty(abtag, argc);
        abSetPos(ab, pos);

        for (i = 0; i < argc; i++, args = cdr(args))
                abArgv(ab)[i] = car(args);
        if (argc > 0) abSetEnd(ab, abEnd(abArgv(ab)[argc-1]));

        return ab;
}

AbSyn
abNewOfOpAndList(AbSynTag abtag, SrcPos pos, AbSyn op, List<AbSyn> args)
{
        AbSyn   ab;
        Length  i, argc;

        argc = listLength<AbSyn>(args) + 1;

        ab = abNewEmpty(abtag, argc);
        abSetPos(ab, pos);

        abArgv(ab)[0] = op;

        for (i = 1; i < argc; i++, args = cdr(args))
                abArgv(ab)[i] = car(args);
        if (argc > 0) abSetEnd(ab, abEnd(abArgv(ab)[argc-1]));

        return ab;
}

void
abFree(AbSyn ab)
{
        int     i;

        if (!ab) return;

        if (abIsSymTag(abTag(ab)))
                ; /* Nothing */
        else if (abIsDocTag(abTag(ab)))
                abLeafDoc(ab).free();
        else if (abIsStrTag(abTag(ab)))
                strFree(abLeafStr(ab));
        else
                for (i = 0; i < abArgc(ab); i++) abFree(abArgv(ab)[i]);

        if (abTForm(ab))
                tfReleaseExpr(abTForm(ab), ab);

        if (ab->abHdr.seman)
        {
                if (abElaboration(ab)) abFree(abElaboration(ab));
                stoFree((void *) ab->abHdr.seman);
        }

        stoFree((void *) ab);
}

void
abFreeNode(AbSyn ab)
{
        if (!ab) return;

        stoFree((void *) ab);
}

bool
abHasSymbol(AbSyn ab, Symbol sym)
{
        int     i;

        if (!ab) return false;

        if (abTag(ab) == AB_Id) {
                return ab->abId.sym == sym;
        }
        else if (abIsLeaf(ab)) {
                return false;
        }
        else {
                for (i = 0; i < abArgc(ab); i++)
                        if (abHasSymbol(abArgv(ab)[i], sym)) return true;
                return false;
        }
}

AbSyn
abCopy(AbSyn ab)
{
        AbSyn   abnew;
        int     i;

        if (! ab)
                return ab;

        abnew = abNewEmpty(abTag(ab), abArgc(ab));

        if (abIsSymTag(abTag(ab)))
                abLeafSym(abnew) = abLeafSym(ab);
        else if (abIsDocTag(abTag(ab)))
                abLeafDoc(abnew) = abLeafDoc(ab).copy();
        else if (abIsStrTag(abTag(ab)))
                abLeafStr(abnew) = strCopy(abLeafStr(ab));
        else
                for (i = 0; i < abArgc(ab); i++)
                        abArgv(abnew)[i] = abCopy(abArgv(ab)[i]);

        abnew->abHdr.pos = spstackCopy(ab->abHdr.pos);
        abnew->abHdr.infix = ab->abHdr.infix;
        abnew->abHdr.infixInterior = ab->abHdr.infixInterior;
        abnew->abHdr.elaborated = ab->abHdr.elaborated;

        if (abHasTag(ab, AB_Id) && abComment(ab))
                abSetComment(abnew, abComment(ab).copy());

        return abnew;
}

AbSyn
abReposition(AbSyn ab, SrcPos pos, SrcPos end)
{
        if (ab) {
                abSetPos(ab, pos);
                abSetEnd(ab, end);
                if (! abIsLeaf(ab)) {
                        int i;
                        for (i = 0; i < abArgc(ab); i++)
                                abReposition(abArgv(ab)[i], pos, end);
                }
        }
        return ab;
}

AbSyn
abMarkAsMacroExpanded(AbSyn ab)
{
        if (ab) {
                abSetPos(ab, (abPos(ab)).macroExpanded());
                abSetEnd(ab, (abEnd(ab)).macroExpanded());
                if (!abIsLeaf(ab)) {
                        int i;
                        for (i = 0; i < abArgc(ab); i++)
                                abMarkAsMacroExpanded(abArgv(ab)[i]);
                }
        }
        return ab;
}

Length
abTreeHeight(AbSyn ab)
{
        int     i, n;
        Length  hi, hn;

        if (!ab)  return 0;
        if (abIsLeaf(ab)) return 1;

        n  = abArgc(ab);
        hn = 0;

        for (i = 0; i < n; i++) {
                hi = abTreeHeight(abArgv(ab)[i]);
                if (hi > hn) hn = hi;
        }
        return hn + 1;
}

/*
 * To find a node in a given tree:  path = abPathToNode(r,n, eql, &len, 0);
 * If the equality tester "eql" is 0, then "==" is used.
 * If len >= 0, then the node was found.
 */
List<AInt>
abPathToNode(AbSyn root, AbSyn node, bool (*eql)(AbSyn, AbSyn),
             int *plen, List<AInt> rpathsofar)
{
        ListCons<AInt>            succell;
        int                     i;
        List<AInt>                path;

        if ((!eql && node == root) || (eql && eql(node, root))) {
                if ((abPos(root)).compare(abPos(node)) == 0) {
                        *plen = listLength<AInt>(rpathsofar);
                        return listReverse<AInt>(rpathsofar);
                }
        }

        if (!root || abIsLeaf(root)) {
                *plen = -1;
                return 0;
        }

        setcdr(&succell, rpathsofar);

        for (i = 0; i < abArgc(root); i++) {
                setcar(&succell, i);
                path = abPathToNode(abArgv(root)[i],node,eql,plen,&succell);
                if (*plen >= 0) return path;
        }

        *plen = -1;
        return 0;
}

/*
 * Find leftmost smallest subtree with positions spanning pos.
 * The psubtree argument is updated with the smallest containing tree.
 */
#define         AbContToLeft    0
#define         AbContToRight   1
#define         AbContInside    2
#define         AbContCantTell  3

local int
abContainer0(AbSyn root, SrcPos pos, AbSyn *psubtree)
{
        if (abIsLeaf(root)) {
                SrcPos  posS = abPos(root);
                SrcPos  posE = abEnd(root);

                if (psubtree) *psubtree = 0;

                if ((posS).isSpecial()) return AbContCantTell;

                if (psubtree) *psubtree = root;

                if ((posE).compare(pos) < 0) return AbContToRight;
                if ((pos).compare(posS) > 0) return AbContToLeft;

                return AbContInside;
        }
        else {
                int     i, n, rc;
                bool    anyToLeft, anyToRight;

                n = abArgc(root);

                anyToLeft  = false;
                anyToRight = false;

                for (i = 0; i < n; i++) {
                        rc = abContainer0(abArgv(root)[i], pos, psubtree);
                        switch (rc) {
                        case AbContInside:      return AbContInside;
                        case AbContToLeft:      anyToLeft  = true; break;
                        case AbContToRight:     anyToRight = true; break;
                        }
                }
                if (anyToLeft && anyToRight) {
                        if (psubtree) *psubtree = root;
                        return AbContInside;
                }
                if (anyToLeft)  return AbContToLeft;
                if (anyToRight) return AbContToRight;
                return AbContCantTell;
        }
}

AbSyn
abContainer(AbSyn root, SrcPos pos)
{
        AbSyn   subtree;
        abContainer0(root, pos, &subtree);
        return subtree;
}

/*
 * Find the leftmost smallest subtree containing both a and b.
 * If eql is 0 then `==' is used as the comparison.
 */

AbSyn
abSupremum(AbSyn root, AbSyn a, AbSyn b, bool (*eql)(AbSyn, AbSyn))
{
        int     la, lb;
        List<AInt> pa, pb, ta, tb;

        pa = abPathToNode(root, a, eql, &la, (List<AInt>) NULL);
        pb = abPathToNode(root, b, eql, &lb, (List<AInt>) NULL);

        if (la == -1 || lb == -1) return 0;

        for (ta = pa, tb = pb; ta && tb; ta = cdr(ta), tb = cdr(tb)) {
                if (car(ta) != car(tb))  break;
                if (car(ta)) root = abArgv(root)[car(ta)];
        }
        listFree<AInt>(pa);
        listFree<AInt>(pb);

        return root;
}


/*
 * Print a piece of abstract syntax, limitting the number of nodes shown.
 */

local int
abPrintClipped0(FILE *fout, AbSyn ab, int *pMaxNodes)
{
        int     cc;
        Length  i;

        if (!ab) return 0;

        if (*pMaxNodes == 0) return fprintf(fout, "...");

        (*pMaxNodes)--;

        switch (abTag(ab)) {
        case AB_Nothing:
                cc = fprintf(fout, "_");
                break;

        case AB_Blank:
        case AB_IdSy:
        case AB_Id:
                if (abPrintQualified) {
                    Syme syme = abSyme(ab);
                    if (!syme)
                        cc = fprintf(fout, "|%s|",  (abLeafSym(ab)).string());
                    else {
                        cc = fprintf(fout, "(|Id| |%s| |%s|)",
                                (symeId(syme)).string(),
                                symeInfo[symeKind(syme)].str + sizeof("SYME_")-1);
                    }
                }
                else
                        cc = fprintf(fout, "%s", (abLeafSym(ab)).string());
                break;
        case AB_DocText:
                findent += 2;
                cc = fprintf(fout, "++%s", (ab->abDocText.doc).string());
                findent -= 2;
                break;
        case AB_LitInteger:
        case AB_LitString:
        case AB_LitFloat:
                cc = fprintf(fout, "%.3s: %s",
                            abInfo(abTag(ab)).str,
                            abLeafStr(ab));
                break;
        case AB_Sequence:
                findent += 2;
                cc = fprintf(fout, "[%.4s: ", abInfo(abTag(ab)).str);
                cc += fnewline(fout);
                for (i = 0; i < ab->abHdr.argc; i++) {
                        cc += abPrintClipped0(fout,
                                ab->abSequence.argv[i], pMaxNodes);
                        cc += fnewline(fout);
                        if (*pMaxNodes == 0) {
                                cc += fprintf(fout, "...");
                                break;
                        }
                }
                cc += fprintf(fout, "]");
                cc += fnewline(fout);
                findent -= 2;
                break;
        default:
                cc = fprintf(fout, "[%s%.4s: ",
                  ((AB_Apply == abTag(ab)) && abStab(ab)) ? "*" : "",
                  abInfo(abTag(ab)).str);
                for (i = 0; i < ab->abHdr.argc; i++) {
                        cc += abPrintClipped0(fout,
                                abArgv(ab)[i], pMaxNodes);
                        if (i < ab->abHdr.argc-1) cc += fprintf(fout, " ");
                        if (*pMaxNodes == 0) {
                                cc += fprintf(fout, "...");
                                break;
                        }
                }
                cc += fprintf(fout, "]");
        }
        return cc;
}

int
abPrintClipped(FILE *fout, AbSyn ab, int maxNodes)
{
        return abPrintClipped0(fout, ab, &maxNodes);
}

int
abPrintClippedDb(AbSyn ab, int maxNodes)
{
        int rc = abPrintClipped0(dbOut, ab, &maxNodes);
        fnewline(dbOut);
        return rc;
}

bool abPrintQualified = false;  /* Print symbols as qualified. */

int
abPrint(FILE *fout, AbSyn ab)
{
        return abPrintClipped(fout, ab, -1);
}

int
abPrintDb(AbSyn ab)
{
        int rc = abPrintClipped(dbOut, ab, -1);
        fnewline(dbOut);
        return rc;
}

/*
 * Syntactic comparison.
 */

bool
abEqual(AbSyn a, AbSyn b)
{
        Length i;

        if (!a || !b) return a == b;

        if (abTag(a) != abTag(b) || abArgc(a) != abArgc(b))
                return false;
        // Prefix and infix syntax can choose different arities before typing.
        // Semantic equality below uses selected meanings instead of this bit.
        if (a->abHdr.infix != b->abHdr.infix) return false;

        if (abIsLeaf(a)) {
                switch (abTag(a)) {
                case AB_Id:
                case AB_IdSy:
                case AB_Blank:
                        return abLeafSym(a) == abLeafSym(b);
                case AB_LitInteger:
                case AB_LitString:
                case AB_LitFloat:
                        return strEqual(abLeafStr(a), abLeafStr(b));
                default:
                        for (i = 0; i < abArgc(a); i++)
                                if (!strEqual((MutString) abArgv(a)[i],
                                              (MutString) abArgv(b)[i]))
                                {
                                        return false;
                                }
                }
        }
        else {
                for (i = 0; i < abArgc(a); i++)
                    if (!abEqual(abArgv(a)[i], abArgv(b)[i]))
                                return false;
        }
        return true;
}

local AbSyn
abEqualDeclMods(AbSyn ab, bool decls)
{
        bool    changed = (ab != NULL);

        while (changed)
                switch (abTag(ab)) {
                case AB_Paren:
                        ab = ab->abParen.expr;
                        break;
                case AB_Declare:
                        if (decls)
                                ab = ab->abDeclare.type;
                        else
                                changed = false;
                        break;
                case AB_Qualify:
                        ab = ab->abQualify.what;
                        break;
                case AB_PretendTo:
                        ab = ab->abPretendTo.expr;
                        break;
                default:
                        changed = false;
                        break;
                }

        return ab;
}

local bool
abEqualModDeclares0(AbSyn ab1, AbSyn ab2, bool decls)
{
        if (ab1 == ab2)
                return true;

        ab1 = abEqualDeclMods(ab1, decls);
        ab2 = abEqualDeclMods(ab2, decls);

        if (abTag(ab1) != abTag(ab2) || abArgc(ab1) != abArgc(ab2))
                return false;

        // Pending type expressions have not selected an application yet.
        // Prefix provenance and grouping of same-infix children can change
        // that selection; do not equate those expressions by stripping it.
        // Mapping syntax has its own normalization and never participates in
        // n-ary application. A generated map and its written declaration must
        // still denote the same signature (including category defaults).
        bool pending = (abState(ab1) != AB_State_HasUnique ||
                        abState(ab2) != AB_State_HasUnique) &&
                       !abIsAnyMap(ab1) && !abIsAnyMap(ab2);
        if (pending && ab1->abHdr.infix != ab2->abHdr.infix)
                return false;

        else if (abIsLeaf(ab1))
                return abEqual(ab1, ab2);

        else if (abHasTag(ab1, AB_Define))
                return abEqualModDeclares0(ab1->abDefine.lhs,
                                           ab2->abDefine.lhs, decls) &&
                       abEqualModDeclares0(ab1->abDefine.rhs,
                                           ab2->abDefine.rhs, false);

        else {
                Length  i;
                decls &= abHasTag(ab1, AB_Comma) || abIsAnyMap(ab1);
                for (i = 0; i < abArgc(ab1); i += 1) {
                        if (pending && i > 0 && abIsApply(ab1) && ab1->abHdr.infix) {
                                auto boundary = [](AbSyn parent, AbSyn child) {
                                        if (!abHasTag(child, AB_Paren)) return false;
                                        child = abSkipParens(child);
                                        return abIsApply(child) && child->abHdr.infix &&
                                               abEqual(abApplyOp(parent), abApplyOp(child));
                                };
                                if (boundary(ab1, abArgv(ab1)[i]) != boundary(ab2, abArgv(ab2)[i]))
                                        return false;
                        }
                        if (!abEqualModDeclares0(abArgv(ab1)[i],
                                                 abArgv(ab2)[i], decls))
                                return false;
                }
                return true;
        }
}

bool
abEqualModDeclares(AbSyn ab1, AbSyn ab2)
{
        return abEqualModDeclares0(ab1, ab2, true);
}

/*
 * Hash code.
 */

#define         abHashArg(h, hi) {      \
        h ^= (h << 8);                  \
        h += (hi) + 200041;             \
        h &= 0x3FFFFFFF;                \
}

// Structural hashes distinguish grouping. Semantic type hashes use the same
// historical recurrence while ignoring grouping at every nested child.
local Hash
abHash0(AbSyn ab, bool skipParens)
{
        Hash    h = 0;
        Length  i;

        if (skipParens && abHasTag(ab, AB_Paren))
                return abHash0(ab->abParen.expr, true);

        if (abIsSymTag(abTag(ab)))
                h = strHash((abLeafSym(ab)).string());
        else if (abIsDocTag(abTag(ab)))
                h = strHash(abLeafDoc(ab).string());
        else if (abIsStrTag(abTag(ab)))
                h = strHash(abLeafStr(ab));
        else if (abTag(ab) == AB_Lambda) {
                abHashArg(h, abHash0(ab->abLambda.param, skipParens));
                abHashArg(h, abHash0(ab->abLambda.rtype, skipParens));
        }
        else
                for (i = 0; i < abArgc(ab); i++)
                        abHashArg(h, abHash0(abArgv(ab)[i], skipParens));

        h += abInfo(abTag(ab)).hash;
        if (!skipParens && ab->abHdr.infix) abHashArg(h, 1);
        h &= 0x3FFFFFFF;
        return h;
}

Hash
abHash(AbSyn ab)
{
        return abHash0(ab, false);
}

Hash
abHashList(List<AbSyn> abl)
{
        AbSyn   ab = car(abl);
        Hash    h = 0;

        if (!abHasTag(ab, AB_Apply)) abl = cdr(abl);

        for (; abl; abl = cdr(abl))
                abHashArg(h, abHash(car(abl)));

        h += abInfo(abTag(ab)).hash;
        h &= 0x3FFFFFFF;
        return h;
}

Hash
abHashModDeclares(AbSyn ab)
{
        Hash    h = 0;
        Length  i;

        if (abHasTag(ab, AB_Paren))
                return abHashModDeclares(ab->abParen.expr);
        if (abHasTag(ab, AB_Declare))
                return abHashModDeclares(ab->abDeclare.type);
        if (abHasTag(ab, AB_Qualify))
                return abHashModDeclares(ab->abQualify.what);

        if (abIsSymTag(abTag(ab)))
                h = strHash((abLeafSym(ab)).string());
        else if (abIsDocTag(abTag(ab)))
                h = strHash(abLeafDoc(ab).string());
        else if (abIsStrTag(abTag(ab)))
                h = strHash(abLeafStr(ab));
        else if (abHasTag(ab, AB_Define)) {
                abHashArg(h, abHashModDeclares(ab->abDefine.lhs));
                abHashArg(h, abHash0(ab->abDefine.rhs, true));
        }
        else if (abHasTag(ab, AB_Comma)) {
                for (i = 0; i < abArgc(ab); i++)
                        abHashArg(h, abHashModDeclares(abArgv(ab)[i]));
        }
        else
                for (i = 0; i < abArgc(ab); i++)
                        abHashArg(h, abHash0(abArgv(ab)[i], true));

        h += abInfo(abTag(ab)).hash;
        h &= 0x3FFFFFFF;
        return h;
}

/*
 * Destructively replace oldSym by newSym in all abIds in ab
 */

void
abSubSymbol(AbSyn ab, Symbol oldSym, Symbol newSym)
{
        if (! ab)
                ;
        else if (abHasTag(ab, AB_Id)) {
            if (ab->abId.sym == oldSym)
                    ab->abId.sym = newSym;
        }
        else if (! abIsLeaf(ab)) {
                int i;
                for (i = 0; i < abArgc(ab); i++)
                        abSubSymbol(abArgv(ab)[i], oldSym, newSym);
        }
}

/*
 * Construct a new identifier from a symbol meaning.
 */
AbSyn
abFrSyme(Syme syme)
{
        AbSyn   ab = abNewId(SrcPos::none, symeId(syme));

        abSetSyme(ab, syme);
        abSetState(ab, AB_State_HasUnique);
        abTUnique(ab) = symeType(syme);

        return ab;
}

/*
 * abNew{No,In,Pre,Post,Match}fix   form [Apply f, a, b, c]
 */

AbSyn
abNewNofix(SrcPos pos, AbSyn op)
{
        return abNew(AB_Apply, pos, 1, op);
}

AbSyn
abNewInfix(SrcPos pos, AbSyn op, AbSyn a, AbSyn b)
{
        AbSyn ab = abNew(AB_Apply, pos, 3, op, a, b);
        // Mapping syntax is a special form, not a candidate application.
        // Its written and compiler-constructed signatures retain the same
        // structural identity used by default declarations and binders.
        ab->abHdr.infix = !abIsAnyMap(ab);
        return ab;
}

/*
 * Preserve the parser's binary tree as the fallback. Only edges made by the
 * same syntactic infix operator are traversed: Paren and prefix Apply nodes
 * are boundaries, even when their operators have the same meaning. Interior
 * nodes belong to this entire chain and must not independently try a shorter
 * n-ary application if the whole-chain application is unavailable.
 *
 * The alternative is an ordinary application, with the already bound lexical
 * scopes copied by sefoCopy. It is inferred by the existing map/Tuple rules;
 * it is neither a second execution nor a separate binding of source variables.
 */
static void
abCollectInfix(AbSyn ab, AbSyn op, std::vector<AbSyn>& args, bool interior)
{
        if (abHasTag(ab, AB_Apply) && ab->abHdr.infix &&
            abApplyArgc(ab) == 2 && abEqual(abApplyOp(ab), op)) {
                ab->abHdr.infixInterior = interior;
                abCollectInfix(abApplyArg(ab, 0), op, args, true);
                abCollectInfix(abApplyArg(ab, 1), op, args, true);
        }
        else args.push_back(ab);
}

AbSyn
abNaryApplication(AbSyn ab)
{
        if (!ab->abHdr.infix || ab->abHdr.infixInterior || abIsAnyMap(ab))
                return NULL;
        std::vector<AbSyn> args;
        abCollectInfix(ab, abApplyOp(ab), args, false);
        if (args.size() < 3) return NULL;
        AbSyn app = abNewEmpty(AB_Apply, args.size() + 1);
        abSetPos(app, abPos(ab));
        abSetEnd(app, abEnd(ab));
        abUse(app) = abUse(ab);
        abApplyOp(app) = sefoCopy(abApplyOp(ab));
        for (size_t i = 0; i < args.size(); ++i)
                abApplyArg(app, i) = sefoCopy(args[i]);
        return app;
}

AbSyn abElaboration(AbSyn ab) { return ab->abHdr.seman ? ab->abHdr.seman->elaboration : NULL; }
bool
abIsTypeOfSyntax(AbSyn ab)
{
        return abHasTag(ab, AB_TypeOf) ||
               (abIsApplyOf(ab, Symbol::internConst("TypeOf")) && abApplyArgc(ab) == 1);
}

bool
abNeedsExtendedSyntaxReader(AbSyn ab)
{
        // Exported macros may still contain an unnormalized TypeOf Apply.
        if (abIsTypeOfSyntax(ab) || abHasTag(ab, AB_TypedPair) ||
            abHasTag(ab, AB_Splice) || (abIsApply(ab) && ab->abHdr.infix))
                return true;
        if (!abIsLeaf(ab))
                for (int i = 0; i < abArgc(ab); ++i)
                        if (abNeedsExtendedSyntaxReader(abArgv(ab)[i])) return true;
        return false;
}
AbSyn
abPreferred(AbSyn ab)
{
        AbSyn alternatives = abElaboration(ab);
        if (abIsApply(ab) || abHasTag(ab, AB_TypeOf)) return alternatives;
        if (abHasTag(ab, AB_TypedPair) && alternatives && abArgc(alternatives) &&
            abHasTag(abArgv(alternatives)[0], AB_TypedPair))
                return abArgv(alternatives)[0];
        return nullptr;
}
void abSetElaboration(AbSyn ab, AbSyn app)
{
        if (!ab->abHdr.seman) ab->abHdr.seman = abNewSemantics();
        ab->abHdr.seman->elaboration = app;
}

void
abElaborate(AbSyn source, AbSyn selected)
{
        // Inferred trees may also be retained by TForms, so they must not be
        // recursively freed here. Detach losing alternatives and clear every
        // inactive flexible-array slot: the managed object scanner sees its
        // physical allocation, not only its new logical argc. Unreferenced
        // trees become collectible; legitimate type-form references survive.
        assert(abArgc(source) >= 1 && abState(selected) == AB_State_HasUnique);
        if (abState(source) == AB_State_HasPoss) tpossFree(abTPoss(source));
        for (int i = 0; i < abArgc(source); ++i)
                abArgv(source)[i] = nullptr;
        abSetElaboration(source, nullptr);
        abSetTag(source, AB_Paren);
        source->abHdr.argc = 1;
        source->abHdr.infix = source->abHdr.infixInterior = false;
        source->abHdr.elaborated = true;
        abArgv(source)[0] = selected;
        abTUnique(source) = abTUnique(selected);
        abSetState(source, AB_State_HasUnique);
        // Match ordinary Paren inference: a contextual value embedding belongs
        // to the wrapper, while the call's argument embedding stays on the call.
        abCopyValueContext(selected, source);
        if (abEmbedArg(selected) & (AB_Embed_RawToUnary | AB_Embed_UnaryToRaw))
                abSetImplicit(selected, NULL);
        abSetTContext(selected, abEmbedApply(selected));
}

AbSyn
abNewPrefix(SrcPos pos, AbSyn op, AbSyn a)
{
        AbSyn   ab;
        int     i;

        if (abTag(a) != AB_Comma) return abNew(AB_Apply, pos, 2, op, a);

        ab = abNewEmpty(AB_Apply, 1 + abArgc(a));
        abArgv(ab)[0] = op;
        for (i = 0; i < abArgc(a); i++) abArgv(ab)[i+1] = abArgv(a)[i];
        abFreeNode(a);

        abSetPos(ab, pos);
        return ab;
}

AbSyn
abNewPostfix(SrcPos pos, AbSyn op, AbSyn a)
{
        return abNewPrefix(pos, op, a);         /* All the same processing */
}

AbSyn
abNewMatchfix(SrcPos pos, AbSyn op, AbSyn a)
{
        return a ? abNewPrefix(pos, op, a) : abNewNofix(pos, op);
}

/*
 * Used as a functional argument.
 */
// Semantic queries may look through grouping without changing the source tree.
AbSyn
abSkipParens(AbSyn ab)
{
        while (ab && abTag(ab) == AB_Paren)
                ab = ab->abParen.expr;
        return ab;
}

AbSyn
abArgf(AbSyn ab, Length i)
{
        return abArgv(ab)[i];
}

/*
 * Used as a functional argument.
 */
AbSyn
abThisArgf(AbSyn ab, Length i)
{
        assert(i == 0);
        return ab;
}

/*
 * Used as a functional argument.
 */
AbSyn
abApplyArgf(AbSyn ab, Length i)
{
        return abApplyArg(ab, i);
}

/*
 * Used as a functional argument.
 */
AbSyn
abForIterArgf(AbSyn ab, Length i)
{
        assert(i == 0);
        return ab->abFor.whole;
}

/*
 * Used as a functional argument.
 */
AbSyn
abSetArgf(AbSyn ab, Length i)
{
        AbSyn   lhs, rhs;
        Length  n;

        assert(abTag(ab) == AB_Assign);

        lhs = ab->abAssign.lhs;
        rhs = ab->abAssign.rhs;

        assert(abTag(lhs) == AB_Apply);
        n = abApplyArgc(lhs);

        /* 0 is the lhs operator */
        if (i == 0) return abApplyOp(lhs);

        /* 1..n are the lhs arg[0]...arg[n-1] */
        if (i-1 < n) return abApplyArg(lhs, i-1);

        /* n+1 is the rhs */
        if (i == n+1) return rhs;

        bugBadCase(i);
        NotReached(return 0);
}

/*
 * Allocate a new application for the arguments of the comma.
 */
AbSyn
abNewApplyOfComma(AbSyn op, AbSyn arg)
{
        Length  i, argc;
        AbSyn   *argv;
        AbSyn   ab;

        switch (abTag(arg)) {
        case AB_Nothing:
                argc = 0;
                argv = 0;
                break;
        case AB_Comma:
                argc = abArgc(arg);
                argv = abArgv(arg);
                break;
        default:
                argc = 1;
                argv = &arg;
                break;
        }

        ab = abNewEmpty(AB_Apply, argc + 1);

        if (argc > 0) {
                abSetPos(ab, abPos(argv[0]));
                abSetEnd(ab, abEnd(argv[argc-1]));
        }

        abApplyOp(ab) = op;
        for (i = 0; i < argc; i += 1)
                abApplyArg(ab, i) = abDefineeId(argv[i]);

        return ab;
}

/*
 * Allocate a new comma for the original arguments of an application.
 */
AbSyn
abNewApplyArg(AbSyn app)
{
        AbSyn   a, *v;
        int     i, n;

        assert(app && abTag(app) == AB_Apply);

        n = abApplyArgc(app);
        v = abApplyArgv(app);

        if (n == 1 && v[0] && abTag(v[0]) == AB_Comma) {
                n = abArgc(v[0]);
                v = abArgv(v[0]);
        }

        a        = abNewEmpty(AB_Comma, n);
        abSetPos(a, ((n == 0) ? abPos(app) : abPos(v[0])));

        for (i = 0; i < n; i++) abArgv(a)[i] = v[i];
        abSetEnd(a, ((n == 0) ? abEnd(app) : abEnd(v[n-1])));

        return a;
}

/*
 * Allocate a new comma for the original arguments of an application.
 * Args that are ids have declarations created.
 */
AbSyn
abNewApplyDeclaredArg(AbSyn app)
{
      AbSyn   a, *v;
      int     i, n;

      assert(app && abTag(app) == AB_Apply);

      n = abApplyArgc(app);
      v = abApplyArgv(app);

      if (n == 1 && v[0] && abTag(v[0]) == AB_Comma) {
              n = abArgc(v[0]);
              v = abArgv(v[0]);
      }

      a        = abNewEmpty(AB_Comma, n);
      abSetPos(a, ((n == 0) ? abPos(app) : abPos(v[0])));

      for (i = 0; i < n; i++) {
           // This helper constructs formal parameters, not expression values.
           while(abHasTag(v[i],AB_Paren)) {
                AbSyn delimiter = v[i];
                v[i] = v[i]->abParen.expr;
                abFreeNode(delimiter);
           }
           abArgv(a)[i] = abHasTag(v[i], AB_Id)
                  ? abNewDeclare(abPos(v[i]),v[i], abNewNothing(abPos(v[i])))
                  : v[i];
      }
      abSetEnd(a, ((n == 0) ? abEnd(app) : abEnd(v[n-1])));

      return a;
}

/*
 * Allocate a new comma for copied arguments of an application.
 */
AbSyn
abCopyApplyArg(AbSyn ab)
{
        int     i, n;
        ab = abNewApplyArg(ab);
        n  = abApplyArgc(ab);
        for (i = 0; i < n; i++) abArgv(ab)[i] = abCopy(abArgv(ab)[i]);
        return ab;
}

/*
 * Return a singleton, otherwise alloc node and fill.
 */
AbSyn
abOneOrNewOfList(AbSynTag tag, List<AbSyn> l)
{
        AbSyn   ab;
        Length  n, n0;

        if (l && !cdr(l)) return car(l);

        n0 = n  = listLength<AbSyn>(l);
        ab = abNewEmpty(tag, n);

        for ( ; l; l = cdr(l) )
                abArgv(ab)[--n] = car(l);
        if (n0 > 0) {
                abSetPos(ab, abPos(abArgv(ab)[0]));
                abSetEnd(ab, abEnd(abArgv(ab)[n0-1]));
        }

        return ab;
}

/*
 * Allocate a new abDocText node from a list of doc tokens.
 */
AbSyn
abNewDocTextOfList(List<Token> tl)
{
        return (tl ? abNewDocText(car(tl).position(), Doc::fromTokens(tl)) : 0);
}

/*
 * Find the nodes with the minimum and maximum positions.
 * In case of ties, the node closer to the frontier is selected
 */
local void
abPosNodeSpan0(AbSyn X, AbSyn *pA, AbSyn *pB)
{
        Length  i, n;
        SrcPos  sposA, sposB, sposX, sposE;

        sposX = abPos(X);
        sposE = abEnd(X);
        sposA = abPos(*pA);
        sposB = abEnd(*pB);

        if (!(sposX).isSpecial())
                if ((sposA).isSpecial() || (sposX).compare(sposA)<=0) *pA = X;
        if (!(sposE).isSpecial())
                if ((sposB).isSpecial() || (sposE).compare(sposB)>=0) *pB = X;

        if (!abIsLeaf(X)) {
                n = abArgc(X);
                for (i = 0; i < n; i++) abPosNodeSpan0(abArgv(X)[i], pA, pB);
        }
}

SrcPos
abEnd(AbSyn ab)
{
        SrcPos  sp;

        if (abInfo(abTag(ab)).tokenTag < TK_GEN_LIMIT)
                sp = abLeafEnd(ab);
        else
                sp = spstackFirst(spstackRest(ab->abHdr.pos));
        return sp;
}

void
abSetEnd(AbSyn ab, SrcPos sp)
{
        ab->abHdr.pos = spstackSetSecond(ab->abHdr.pos, sp);
}

/*
 * Find the end position of a leaf node.
 *!! This is approximate, assuming no escapes.
 */
local SrcPos
abLeafEnd(AbSyn ab)
{
        int     off;

        if ((spstackFirst(spstackRest(ab->abHdr.pos))).character() > 0)
                return spstackFirst(spstackRest(ab->abHdr.pos));

        switch (abTag(ab)) {
        case AB_Blank:
                off = strlen((ab->abBlank.sym).string());
                break;
        case AB_Id:
                off = strlen((ab->abId.sym).string());
                break;
        case AB_IdSy:
                off = strlen((ab->abIdSy.sym).string());
                break;
        case AB_DocText:
                /*!! Assuming single line ++ */
                off = (ab->abDocText.doc).length();
                break;
        case AB_LitInteger:
                off = strlen(ab->abLitInteger.str); break;
        case AB_LitFloat:
                off = strlen(ab->abLitFloat.str); break;
        case AB_LitString:
                /* Add 2 for quotes. */
                off = strlen(ab->abLitString.str) + 2; break;
        default:
                off = 0;
        }
        return (abPos(ab)).offset(off-1);
}

void
abPosNodeSpan(AbSyn ab, AbSyn *pMinNode, AbSyn *pMaxNode)
{
        AbSyn   A, B;

        A = ab;
        B = ab;

        abPosNodeSpan0(ab, &A, &B);

        if (pMinNode) *pMinNode = A;
        if (pMaxNode) *pMaxNode = B;
}

void
abPosSpan(AbSyn ab, SrcPos *pmin, SrcPos *pmax)
{
        AbSyn   A, B;

        if (!ab) return;

        A = ab;
        B = ab;

        abPosNodeSpan0(ab, &A, &B);

        if (pmin) *pmin = abPos(A);
        if (pmax) *pmax = abEnd(B);
}

/******************************************************************************
 *
 * :: AbSyn/SExpr conversion
 *
 *****************************************************************************/

SExpr
abToSExpr(AbSyn ab)
{
        Length  ai;
        SExpr   sx;

        if (!abIsInit) abInit();

        if (!ab) return sxNil;

        switch (abTag(ab)) {
          case AB_Nothing:
                sx = sxNil;
                break;
          case AB_Blank:
          case AB_IdSy:
                sx  = sxiList(2,
                        abInfo(abTag(ab)).sxsym,
                        sxiFrSymbol(ab->abId.sym));
                break;
          case AB_Id:
                sx  = sxiFrSymbol(ab->abId.sym);
                break;
          case AB_DocText:
                sx  = sxiList(2,
                        abInfo(abTag(ab)).sxsym,
                        sxiFrString((ab->abDocText.doc).string())
                );
                break;
          case AB_LitInteger:
          case AB_LitString:
          case AB_LitFloat:
                sx  = sxiList(2,
                        abInfo(abTag(ab)).sxsym,
                        sxiFrString(ab->abLitString.str)
                );
                break;
          case AB_Declare: {
                Syme    syme = abSyme(ab->abDeclare.id);

                sx  = sxCons(abInfo(abTag(ab)).sxsym, sxNil);
                for (ai = 0; ai < abArgc(ab); ai++)
                        sx = sxCons(abToSExpr(abArgv(ab)[ai]), sx);
                if (syme)
                        sx = sxCons(symeSExprAList(syme), sx);

                sx = sxNReverse(sx);
                break;
                }
          default:
                sx  = sxCons(abInfo(abIsApply(ab) && ab->abHdr.infix ? AB_Infix : abTag(ab)).sxsym, sxNil);
                for (ai = 0; ai < abArgc(ab); ai++)
                        sx = sxCons(abToSExpr(abArgv(ab)[ai]), sx);
                sx = sxNReverse(sx);
        }

        sx = sxiRepos(abPos(ab), sx);
        return sx;
}

#define croak(sx,msg)   comsgFatal(abNewNothing(sxiPos(sx)), msg)

AbSyn
abFrSExpr(SExpr sx)
{
        AbSyn   ab;
        Symbol  op;
        AbSynTag tag;
        Length  argc, ai;
        SExpr   ss;

        if (!abIsInit)    abInit();

        /*
         * Special cases
         */
        if (sxiNull(sx)) {
                ab = abNewNothing(sxiPos(sx));
                return ab;
        }
        if (sxiSymbolP(sx)) {
                ab = abNewId(sxiPos(sx), sxiToSymbol(sx));
                return ab;
        }

        /*
         * General case
         */
        if (!sxiConsP(sx))
                croak(sx, ALDOR_F_LoadNotList);
        if (!sxiSymbolP(ss = sxCar(sx)) || !symCoInfo(sxiToSymbol(ss)))
                croak(ss, ALDOR_F_LoadNotAbSyn);

        op   = sxiToSymbol(ss);
        argc = sxiLength(sx) - 1;               /* -1 for tag */
        tag  = (AbSynTag) symCoInfo(op)->abTagVal;
        bool infix = tag == AB_Infix;
        if (infix) tag = AB_Apply;

        switch (tag) {
          case AB_Blank:
          case AB_IdSy:
                if (argc != 1)  croak(sx, ALDOR_F_LoadNotUnary);
                if (!sxiSymbolP(ss = sxSecond(sx))) croak(ss, ALDOR_F_LoadNotSymbol);
                ab = abNew(tag, SrcPos::none, 1, sxiToSymbol(ss));
                break;
          case AB_DocText:
                ab = abNewDocText(SrcPos::none,
                                  Doc::fromString(sxiToString(sxSecond(sx))));
                break;
          case AB_LitInteger:
          case AB_LitString:
          case AB_LitFloat:
                if (argc != 1)  croak(sx, ALDOR_F_LoadNotUnary);
                if (!sxiStringP(ss = sxSecond(sx))) croak(ss, ALDOR_F_LoadNotString);
                ab = abNew(tag, SrcPos::none, 1, sxiToString(ss));
                break;
          default:
                ab = abNewEmpty(tag, argc);
                for (ai = 0, sx = sxCdr(sx); ai < argc; ai++, sx = sxCdr(sx))
                        abArgv(ab)[ai] = abFrSExpr(sxCar(sx));
                break;
        }

        abSetPos(ab, sxiPos(sx));
        ab->abHdr.infix = infix;
        return ab;
}


int
abWrSExpr(FILE *file, AbSyn ab, ULong sxioMode)
{
        SExpr   sx;
        int     cc;

        sx = abToSExpr(ab);
        cc = sxiWrite(file, sx, SXRW_MixedCase | sxioMode);
        sxiFree(sx);

        return cc;
}

AbSyn
abRdSExpr(FILE *file, FileName *pfn, int *plno)
{
        SExpr   sx;
        AbSyn   ab;

        sx = sxiRead(file, pfn, plno, sxNil, SXRW_MixedCase | SXRW_SrcPos);
        ab = abFrSExpr(sx);
        sxiFree(sx);

        return ab;
}

/*****************************************************************************
 *
 * :: Writing uninterpreted forms
 *
 ****************************************************************************/

int
abToBuffer(Buffer buf, AbSyn ab)
{
        Length          start = buf.position();
        AbSynTag        tag = abTag(ab);
        UShort          i, argc;

        // Uninferred exported syntax (notably macros) must retain the infix
        // boundary. Existing tag numbers and old AO syntax remain readable.
        BUF_PUT_BYTE(buf, tag == AB_Apply && ab->abHdr.infix ? AB_Infix : tag);

        switch (tag) {
        case AB_Nothing:
        case AB_Blank:
                break;

        case AB_IdSy:
        case AB_Id:
                buf.writeString((abIdSym(ab)).string());
                break;

        case AB_LitInteger:
        case AB_LitString:
        case AB_LitFloat:
                buf.writeString(abLeafStr(ab));
                break;

        default:
                argc = abArgc(ab);
                BUF_PUT_HINT(buf, argc);
                for (i = 0; i < argc; i += 1)
                        abToBuffer(buf, abArgv(ab)[i]);
        }

        return buf.position() - start;
}

AbSyn
abFrBuffer(Buffer buf)
{
        AbSyn    ab;
        AbSynTag tag;
        int      i, argc;
        BUF_GET_BYTE(buf, tag);
        if (tag >= AB_LIMIT)
                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                           "invalid abstract syntax tag in exported macro");
        bool infix = tag == AB_Infix;
        if (infix)
                tag = AB_Apply;
        switch (tag) {
        case AB_Nothing:
                ab = abNewNothing(SrcPos::none);
                break;
        case AB_Blank:
                ab = abNewBlank(SrcPos::none, ssymVariable);
                break;
        case AB_IdSy:
        case AB_Id:
                ab = abNewId(SrcPos::none, Symbol::intern(buf.readString()));
                break;
        case AB_LitInteger:
                ab = abNewLitInteger(SrcPos::none, buf.readString());
                break;
        case AB_LitString:
                ab = abNewLitString(SrcPos::none, buf.readString());
                break;
        case AB_LitFloat:
                ab = abNewLitFloat(SrcPos::none, buf.readString());
                break;
        default:
                BUF_GET_HINT(buf, argc);
                ab = abNewEmpty(tag, argc);
                for (i = 0; i < argc; i += 1)
                        abArgv(ab)[i] = abFrBuffer(buf);
                break;
        }
        ab->abHdr.infix = infix;
        return ab;
}

/*****************************************************************************
 *
 * :: Information associated with each abstract syntax tag
 *
 ****************************************************************************/

/*
 * These must have the same order as the elements of the enumeration.
 */

struct ab_info abInfoTable[] = {
        {AB_Id,          0, 0,  "Id",           TK_Id       },
        {AB_IdSy,        0, 0,  "IdSy",         TK_Id       },
        {AB_Blank,       0, 0,  "Blank",        TK_LIMIT    },
        {AB_DocText,     0, 0,  "DocText",      TK_PostDoc  },
        {AB_LitInteger,  0, 0,  "LitInteger",   TK_Int      },
        {AB_LitFloat,    0, 0,  "LitFloat",     TK_Float    },
        {AB_LitString,   0, 0,  "LitString",    TK_String   },
        {AB_Add,         0, 0,  "Add",          KW_Add      },
        {AB_And,         0, 0,  "And",          KW_And      },
        {AB_Apply,       0, 0,  "Apply",        KW_Juxtapose},
        {AB_Assert,      0, 0,  "Assert",       KW_Assert   },
        {AB_Assign,      0, 0,  "Assign",       KW_Assign   },
        {AB_Break,       0, 0,  "Break",        KW_Break    },
        {AB_Builtin,     0, 0,  "Builtin",      TK_LIMIT    },
        {AB_CoerceTo,    0, 0,  "CoerceTo",     KW_2Colon   },
        {AB_Collect,     0, 0,  "Collect",      TK_LIMIT    },
        {AB_Comma,       0, 0,  "Comma",        TK_LIMIT    },
        {AB_Declare,     0, 0,  "Declare",      KW_Colon    },
        {AB_Default,     0, 0,  "Default",      KW_Default  },
        {AB_Define,      0, 0,  "Define",       KW_2EQ      },
        {AB_DDefine,     0, 0,  "DDefine",      KW_Define   },
        {AB_Delay,       0, 0,  "Delay",        KW_Delay    },
        {AB_Do,          0, 0,  "Do",           KW_Do       },
        {AB_Documented,  0, 0,  "Documented",   TK_LIMIT    },
        {AB_Except,      0, 0,  "Except",       KW_Throw    },
        {AB_Exit,        0, 0,  "Exit",         KW_Implies  },
        {AB_Export,      0, 0,  "Export",       KW_Export   },
        {AB_Extend,      0, 0,  "Extend",       KW_Extend   },
        {AB_Fix,         0, 0,  "Fix",          KW_Fix      },
        {AB_Fluid,       0, 0,  "Fluid",        KW_Fluid    },
        {AB_For,         0, 0,  "For",          KW_For      },
        {AB_Foreign,     0, 0,  "Foreign",      TK_LIMIT    },
        {AB_Free,        0, 0,  "Free",         KW_Free     },
        {AB_Generate,    0, 0,  "Generate",     KW_Generate },
        {AB_Goto,        0, 0,  "Goto",         KW_Goto     },
        {AB_Has,         0, 0,  "Has",          KW_Has      },
        {AB_Hide,        0, 0,  "Hide",         KW_ColonStar},
        {AB_If,          0, 0,  "If",           KW_If       },
        {AB_Import,      0, 0,  "Import",       KW_Import   },
        {AB_Inline,      0, 0,  "Inline",       KW_Inline   },
        {AB_Iterate,     0, 0,  "Iterate",      KW_Iterate  },
        {AB_Label,       0, 0,  "Label",        KW_At       },
        {AB_Lambda,      0, 0,  "Lambda",       TK_LIMIT    },
        {AB_Let,         0, 0,  "Let",          KW_Let      },
        {AB_Local,       0, 0,  "Local",        KW_Local    },
        {AB_Macro,       0, 0,  "Macro",        KW_Macro    },
        {AB_MDefine,     0, 0,  "MDefine",      KW_MArrow   },
        {AB_MLambda,     0, 0,  "MLambda",      KW_Macro    },
        {AB_Never,       0, 0,  "Never",        KW_Never    },
        {AB_Not,         0, 0,  "Not",          KW_Not      },
        {AB_Nothing,     0, 0,  "Nothing",      TK_LIMIT    },
        {AB_Or,          0, 0,  "Or",           KW_Or       },
        {AB_Paren,       0, 0,  "Paren",        KW_OParen   },
        {AB_PLambda,     0, 0,  "PLambda",      TK_LIMIT    },
        {AB_PretendTo,   0, 0,  "PretendTo",    KW_Pretend  },
        {AB_Qualify,     0, 0,  "Qualify",      KW_Dollar   },
        {AB_Quote,       0, 0,  "Quote",        KW_Quote    },
        {AB_Raise,       0, 0,  "Raise",        KW_Throw    },
        {AB_Reference,   0, 0,  "Reference",    KW_Reference },
        {AB_Repeat,      0, 0,  "Repeat",       KW_Repeat   },
        {AB_RestrictTo,  0, 0,  "RestrictTo",   KW_At       },
        {AB_Return,      0, 0,  "Return",       KW_Return   },
        {AB_Select,      0, 0,  "Select",       KW_Select   },
        {AB_Sequence,    0, 0,  "Sequence",     TK_LIMIT    },
        {AB_Test,        0, 0,  "Test",         TK_LIMIT    },
        {AB_Try,         0, 0,  "Try",          KW_Try      },
        {AB_Unit,        0, 0,  "Unit",         TK_LIMIT    },
        {AB_Where,       0, 0,  "Where",        KW_Where    },
        {AB_While,       0, 0,  "While",        KW_While    },
        {AB_With,        0, 0,  "With",         KW_With     },
        {AB_Yield,       0, 0,  "Yield",        KW_Yield    },
        {AB_Infix,       0, 0,  "Infix",        TK_LIMIT    },
        {AB_TypeOf,      0, 0,  "TypeOf",       TK_LIMIT    },
        {AB_TypedPair,   0, 0,  "TypedPair",    TK_LIMIT    },
        {AB_Splice,      0, 0,  "Splice",       TK_LIMIT    },

        {AB_LIMIT,       0, 0,  "LIMIT",        TK_LIMIT    }
};

/*
 * Equality preserving functions for abTransferSemantics.
 */

local Sefo
abEqualMods(Sefo sefo)
{
        bool    changed = (sefo != NULL);

        while (changed)
                switch (abTag(sefo)) {
                case AB_Paren:
                        sefo = sefo->abParen.expr;
                        break;
                case AB_Hide:
                        sefo = sefo->abHide.type;
                        break;
                case AB_Define:
                        sefo = sefo->abDefine.lhs;
                        break;
                case AB_PretendTo:
                        sefo = sefo->abPretendTo.expr;
                        break;
                case AB_RestrictTo:
                        sefo = sefo->abRestrictTo.expr;
                        break;
                case AB_Qualify:
                        sefo = sefo->abQualify.what;
                        break;
                case AB_Declare:
                        if (abIsNothing(sefo->abDeclare.id)
                            || abTag(sefo->abDeclare.id) == AB_Label)
                                sefo = sefo->abDeclare.type;
                        else
                                changed = false;
                        break;
                case AB_Comma:
                        if (abArgc(sefo) == 1)
                                sefo = abArgv(sefo)[0];
                        else
                                changed = false;
                        break;
                  case AB_Label:
                        sefo = sefo->abLabel.expr;
                        break;
                default:
                        changed = false;
                        break;
                }

        return sefo;
}

/*
 * from and to should be two absyns that have exactly the same
 * structure. We transfer the sematics information from 'from'
 * to 'to'.
 */
void
abTransferSemantics(AbSyn from, AbSyn to)
{
        if (from == to)
                return;
        if (abState(to) > abState(from) || abHasTag(to, AB_Blank))
                return;
        AbSyn plainFrom = abSkipParens(from), plainTo = abSkipParens(to);
        if (abState(plainTo) > abState(plainFrom) ||
            abHasTag(plainTo, AB_Blank))
                return;
        bool changedArity = abIsApply(plainFrom) && abIsApply(plainTo) &&
                            plainTo->abHdr.infix &&
                            abArgc(plainFrom) != abArgc(plainTo) &&
                            abEqual(abApplyOp(plainFrom), abApplyOp(plainTo));
        if (abState(from) == AB_State_HasUnique &&
            abState(to) != AB_State_HasUnique &&
            ((from->abHdr.elaborated && !to->abHdr.elaborated) ||
             changedArity || abHasTag(plainTo, AB_TypeOf) ||
             abHasTag(plainTo, AB_TypedPair))) {
                // Cached TForms can infer one copy of a source expression
                // before transferring its semantics to another. The cache
                // already established the original syntax/scope identity.
                // Transfer the selected elaboration as a whole: recursively
                // pairing a n-ary argument vector or a domain value with the
                // original binary/TypeOf syntax would misalign their children.
                AbSyn selected = sefoCopy(
                        from->abHdr.elaborated ? from->abParen.expr : from);
                abElaborate(to, selected);
                // The selected child's value embedding was moved onto from's
                // wrapper. Preserve it when transferring that elaboration.
                abCopyValueContext(from, to);
                abTUnique(to) = abTUnique(from);
                if (abTForm(from))
                        abSetTForm(to, abTForm(from));
                return;
        }
        // Align grouping before the broader equal-modifiers fallback. Peeling
        // PretendTo/RestrictTo as well would skip their type operands, leaving
        // copied type identifiers without meanings when an archive is written.
        if (abTag(from) != abTag(to)) {
                from = abSkipParens(from);
                to = abSkipParens(to);
        }
        if (abState(to) > abState(from))
                return;

        if (from == to)
                return;

        if (abHasTag(to, AB_Blank))
                return;

        if (abTag(from) != abTag(to)) {
                from = abEqualMods(from);
                to   = abEqualMods(to);
        }

        abDEBUG({
                if (abTag(from) != abTag(to)) {
                        fprintf(dbOut,"'from' absyn = ");
                        abPrint(dbOut, from);
                        fnewline(dbOut);
                        fprintf(dbOut,"'to' absyn = ");
                        abPrint(dbOut, to);
                        fnewline(dbOut);
                }
        });

        abUse(to) = abUse(from);

        if (from->abHdr.seman) {
                abSetComment(to, abComment(from));
                abSetStab(to, abStab(from));
                abSetSyme(to, abSyme(from));
                abSetTForm(to, abTForm(from));
                abSetImplicit(to, abImplicit(from));
                abSetTContext(to, abTContext(from));
                abSetDefineIdx(to, abDefineIdx(from));
                abSetExtendFrontier(to, abExtendFrontier(from));
                if (abElaboration(from)) abSetElaboration(to, sefoCopy(abElaboration(from)));
        }

        switch (abState(from)) {
        case AB_State_HasPoss:
                abSetState(to, abState(from));
                abTPoss(to) = tpossRefer(abTPoss(from));
                break;

        case AB_State_HasUnique:
                abSetState(to, abState(from));
                abTUnique(to) = abTUnique(from);
                break;

        default:
                break;
        }

        if (abIsNothing(from) || abIsNothing(to))
                return;

        assert(abTag(from) == abTag(to));

        if (!abIsLeaf(from)) {
                int i, n = abArgc(from);
                assert(n == abArgc(to));

                for (i = 0; i < n; i += 1)
                        abTransferSemantics(abArgv(from)[i], abArgv(to)[i]);
        }
}

AbSeman
abNewSemantics(void)
{
        AbSeman as;
        as              = (AbSeman) stoAlloc((int) OB_Other, sizeof(*as));
        as->comment     = 0;
        as->stab        = 0;
        as->syme        = 0;
        as->tform       = 0;
        as->implicit    = 0;
        as->embed       = 0;
        as->defnIdx     = -1;
        as->impl        = NULL;
        as->extendFrontier = -1;
        as->elaboration = NULL;

        return as;
}

Doc
abSetComment(AbSyn ab, Doc comment)
{
        Doc new_ = NULL;
        assert(ab);
        if (! ab->abHdr.seman)
                ab->abHdr.seman = abNewSemantics();
        if (comment) {
                new_ = comment;
        }
        ab->abHdr.seman->comment = new_;
        return new_;
}

Stab
abSetStab(AbSyn ab, Stab stab)
{
        assert(ab);
        if (! ab->abHdr.seman)
                ab->abHdr.seman = abNewSemantics();
        ab->abHdr.seman->stab = stab;
        return stab;
}

Syme
abSetSyme(AbSyn ab, Syme syme)
{
        /* scobind may hand this a 0 ab */
        if (ab) {
                if (! ab->abHdr.seman)
                        ab->abHdr.seman = abNewSemantics();
                ab->abHdr.seman->syme = syme;
        }
        return syme;
}

void
abSetDefineIdx(AbSyn ab, int idx)
{
        /* scobind may hand this a 0 ab */
        if (ab) {
                if (! ab->abHdr.seman)
                        ab->abHdr.seman = abNewSemantics();
                ab->abHdr.seman->defnIdx = idx;
        }
}
void
abSetExtendFrontier(AbSyn ab, int frontier)
{
        if (ab) {
                if (!ab->abHdr.seman)
                        ab->abHdr.seman = abNewSemantics();
                ab->abHdr.seman->extendFrontier = frontier;
        }
}

void
abSetImpl(AbSyn ab, SImpl impl)
{
        if (impl == NULL && !ab->abHdr.seman)
                return;

        if (! ab->abHdr.seman)
                ab->abHdr.seman = abNewSemantics();

        ab->abHdr.seman->impl = impl;
}

AbSyn
abSetImplicit(AbSyn ab, AbSyn imp)
{
        assert(ab);
        if (! ab->abHdr.seman)
                ab->abHdr.seman = abNewSemantics();
        ab->abHdr.seman->implicit = imp;
        return imp;
}

AbSyn
abPackedRaw(AbSyn ab)
{
        return (abEmbedArg(ab) & AB_Embed_UnaryToRaw) ? abImplicit(ab) : NULL;
}

AbSyn
abPackedBox(AbSyn ab)
{
        if (!(abEmbedArg(ab) & AB_Embed_RawToUnary))
                return NULL;
        AbSyn imp = abImplicit(ab);
        if (abEmbedArg(ab) & AB_Embed_UnaryToRaw) {
                assert(imp && abHasTag(imp, AB_Apply) && abApplyArgc(imp) == 1);
                imp = abApplyArg(imp, 0);
        }
        return imp;
}

void
abSetPackedCallbacks(AbSyn ab, AbSyn box, AbSyn raw)
{
        const AbEmbed mask = AB_Embed_RawToUnary | AB_Embed_UnaryToRaw;
        AbEmbed       embed = 0;
        AbSyn         imp = NULL;
        if (box) {
                embed |= AB_Embed_RawToUnary;
                imp = box;
        }
        if (raw) {
                embed |= AB_Embed_UnaryToRaw;
                imp = raw;
        }
        if (box && raw) {
                // Keep the selected calls and their logical types. A fresh
                // outer call avoids modifying a borrowed typing copy, whose
                // implicit meaning can already refer to the older raw call.
                assert(abHasTag(raw, AB_Apply) && abApplyArgc(raw) == 1);
                assert(abState(raw) == AB_State_HasUnique &&
                       abState(box) == AB_State_HasUnique);
                // TI established each call in this value's logical context;
                // this storage operation neither selects nor proves a new
                // application from equal types or equal carrier widths.
                if (abApplyArg(raw, 0) != box) {
                        imp = sefoCopy(raw);
                        // General syntax copying intentionally drops impl.
                        // This same-context call retains the exact selection,
                        // including NULL, without restoring a Syme default.
                        abSetImpl(abApplyOp(imp), abSymeImpl(abApplyOp(raw)));
                        abApplyArg(imp, 0) = box;
                }
        }
        if (embed)
                abSetImplicit(ab, imp);
        abSetTContext(ab, (abTContext(ab) & ~mask) | embed);
}

local bool
abSamePackedCallback(AbSyn a, AbSyn b)
{
        if (a == b)
                return true;
        if (!a || !b)
                return false;
        assert(abHasTag(a, AB_Apply) && abApplyArgc(a) == 1);
        assert(abHasTag(b, AB_Apply) && abApplyArgc(b) == 1);
        return tfEqual(abTUnique(a), abTUnique(b)) &&
               tfEqual(abTUnique(abApplyArg(a, 0)),
                       abTUnique(abApplyArg(b, 0))) &&
               abSymeImpl(abApplyOp(a)) == abSymeImpl(abApplyOp(b)) &&
               sefoEqual(abApplyOp(a), abApplyOp(b));
}

void
abCopyValueContext(AbSyn from, AbSyn to)
{
        const AbEmbed mask = AB_Embed_RawToUnary | AB_Embed_UnaryToRaw;
        AbEmbed       incoming = abEmbedArg(from);
        if (!((incoming | abEmbedArg(to)) & mask)) {
                abAddTContext(to, incoming);
                return;
        }
        AbSyn valueBox = abPackedBox(from), contextRaw = abPackedRaw(to);
        AbSyn previousBox = abPackedBox(to), incomingRaw = abPackedRaw(from);
        // The selected value supplies boxing; its receiving context supplies
        // raw conversion. Repeated transfer may retain the same selection,
        // but must never discard a different selected declaration silently.
        if ((valueBox && previousBox &&
             !abSamePackedCallback(valueBox, previousBox)) ||
            (contextRaw && incomingRaw &&
             !abSamePackedCallback(contextRaw, incomingRaw)))
                comsgFatal(
                        to, ALDOR_E_ExplicitMsg,
                        "Packed callback selections disagree during transfer");
        abAddTContext(to, incoming & ~mask);
        abSetPackedCallbacks(to, valueBox ? valueBox : previousBox,
                             contextRaw ? contextRaw : incomingRaw);
}

TForm
abSetTForm(AbSyn ab, TForm tform)
{
        if (ab) {
                if (! ab->abHdr.seman)
                        ab->abHdr.seman = abNewSemantics();
                ab->abHdr.seman->tform = tform;
        }
        return tform;
}

AbEmbed
abSetTContext(AbSyn ab, AbEmbed tag)
{
        if (ab) {
                if (! ab->abHdr.seman)
                        ab->abHdr.seman = abNewSemantics();
                ab->abHdr.seman->embed = tag;
        }
        return tag;
}

AbEmbed
abAddTContext(AbSyn ab, AbEmbed tag)
{
        if (ab) {
                if (! ab->abHdr.seman)
                        ab->abHdr.seman = abNewSemantics();
                ab->abHdr.seman->embed |= tag;
        }
        return tag;
}

TPoss
abResetTPoss(AbSyn ab, TPoss tp)
{
        switch (abState(ab)) {
        case AB_State_HasPoss:
                tpossFree(abTPoss(ab));
                break;
        case AB_State_HasUnique:
                abSetState(ab, AB_State_HasPoss);
                break;
        default:
                break;
        }

        abTPoss(ab) = tp;
        return tp;
}

/*
 * Important: this function may increase the reference count
 * on the returned tposs. If you want to use this function for
 * debugging purposes you must call tpossFree when you have
 * finished with it otherwise it will hang around forever.
 */
TPoss
abReferTPoss(AbSyn ab)
{
        TPoss   result;

        switch (abState(ab)) {
        case AB_State_HasPoss:
                result = tpossRefer(abTPoss(ab));
                break;
        case AB_State_HasUnique:
                result = tpossSingleton(abTUnique(ab));
                break;
        default:
                result = tpossEmpty();
                break;
        }

        return result;
}

/* Collect all declared identifiers without treating a category tuple as a
 * declaration or rewriting the original declaration group. */

local bool
abDeclarationIdsP(AbSyn ab, bool withinDeclaration)
{
        ab = abSkipParens(ab);
        if (abTag(ab) == AB_Id)
                return withinDeclaration;
        if (abTag(ab) == AB_Declare)
                return abDeclarationIdsP(ab->abDeclare.id, true);
        if (abTag(ab) != AB_Comma || abArgc(ab) == 0)
                return false;
        for (Length i = 0; i < abArgc(ab); ++i)
                if (!abDeclarationIdsP(abArgv(ab)[i], withinDeclaration))
                        return false;
        return true;
}

local List<AbSyn>
abDeclaredIdsCollect(AbSyn ab, List<AbSyn> ids)
{
        ab = abSkipParens(ab);
        if (abTag(ab) == AB_Declare)
                return abDeclaredIdsCollect(ab->abDeclare.id, ids);
        if (abTag(ab) == AB_Comma) {
                for (Length i = 0; i < abArgc(ab); ++i)
                        ids = abDeclaredIdsCollect(abArgv(ab)[i], ids);
        }
        else {
                assert(abTag(ab) == AB_Id);
                ids = listCons<AbSyn>(ab, ids);
        }
        return ids;
}

List<AbSyn>
abDeclaredIds(AbSyn ab)
{
        if (!abDeclarationIdsP(ab, false))
                return listNil<AbSyn>;
        return listNReverse<AbSyn>(abDeclaredIdsCollect(ab, listNil<AbSyn>));
}

/*
 * Find the identifier in a Declare/Define/Assign. Should not be
 * invoked with a multi ...
 */

AbSyn
abDefineeId(AbSyn ab)
{
        AbSyn   r;

        r = abDefineeIdOrElse(ab, NULL);
        if (!r) {
                abBugPrelude(ab);
                bugBadCase(abTag(ab));
        }
        return r;
}


AbSyn
abDefineeIdOrElse(AbSyn ab, AbSyn failed)
{
        abDEBUG({
                fprintf(dbOut, "abDefineeIdOrElse: ");
                abPrint(dbOut, ab);
                fnewline(dbOut);
        });
        while (abTag(ab) != AB_Id)
                switch (abTag(ab)) {
                case AB_Paren:
                        ab = ab->abParen.expr;
                        break;
                case AB_Assign:
                        ab = ab->abAssign.lhs;
                        break;
                case AB_Define:
                        ab = ab->abDefine.lhs;
                        break;
                case AB_Documented:
                        ab = ab->abDocumented.expr;
                        break;
                case AB_Declare:
                        ab = ab->abDeclare.id;
                        break;
                case AB_For:
                        ab = ab->abFor.lhs;
                        break;
                case AB_Local:
                case AB_Free:
                case AB_Sequence:
                case AB_Comma:
                        if (abArgc(ab) < 1)
                                return failed;
#if AXL_EDIT_1_1_13_04
                        if (abArgc(ab) > 1)
                                bugWarning("abDefineeId comma bug");
#endif
                        ab = abArgv(ab)[0];
                        break;
                case AB_Id:
                        break;
                default:
                        return failed;
                }

        return ab;
}

/*
 * Find the type in a Declare/Define/Assign.
 */

AbSyn
abDefineeType(AbSyn ab)
{
        AbSyn   r;

        r = abDefineeTypeOrElse(ab, NULL);
        if (!r) {
                abBugPrelude(ab);
                bugBadCase(abTag(ab));
        }
        return r;
}

AbSyn
abDefineeTypeOrElse(AbSyn ab, AbSyn failed)
{
        abDEBUG({
                fprintf(dbOut, "abDefineeTypeOrElse: ");
                abPrint(dbOut, ab);
                fnewline(dbOut);
        });
        while (abTag(ab) != AB_Declare)
                switch (abTag(ab)) {
                case AB_Paren:
                        ab = ab->abParen.expr;
                        break;
                case AB_Assign:
                        ab = ab->abAssign.lhs;
                        break;
                case AB_Define:
                        ab = ab->abDefine.lhs;
                        break;
                case AB_Documented:
                        ab = ab->abDocumented.expr;
                        break;
                default:
                        return failed;
                }

        return ab->abDeclare.type;
}

/*****************************************************************************
 *
 * :: Debugging facilities
 *
 ****************************************************************************/

void
abDumpPosition(AbSyn ab)
{
        /* Display the source code where `ab' came from */
        if (ab)
        {
                spstackPrintDb(ab->abHdr.pos);
                fnewline(dbOut);
        }
}

