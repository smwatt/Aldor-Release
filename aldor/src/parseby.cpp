///////////////////////////////////////////////////////////////////////////////
//
// parseby.cpp: Various support functions for the parser.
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

/*
 * The main job is done by axl.y.
 */

# include "axlphase.h"

static List<Token>        yytoklist;      /* The unseen tokens */
static int              yyerrcount;
AbSyn                   yypval;

// The two prefix forms have identical binding power. Only "not" tests
// its operand. Keep a splice intact through binding and type selection.
AbSyn
parsePrefixOperand(Token token, AbSyn operand)
{
        if (token.is(KW_Ampersand))
                return abNew(AB_Splice, token.position(), 1, operand);
        return abNewNot(token.position(), abNewTest(abPos(operand), operand));
}

AbSyn
parseTypedItem(SrcPos pos, AbSyn x)
{
        if (abHasTag(x, AB_Comma)) return parseMakeTypedPairs(pos, x);
        return abNew(AB_TypedPair, abPos(x), 2,
                     abNewId(pos, Symbol::internConst("pair")), x);
}

AbSyn
parseBracketOp(Token left, Token right)
{
        for (const auto& op : matchfixes) {
                if (!left.is(op.open)) continue;
                if (!right.is(op.close)) {
                        ++yyerrcount;
                        comsgError(abNewNothing(right.position()), ALDOR_E_SyntaxFullError,
                                   "mismatched matchfix delimiters");
                }
                return abNewId(left.position(), Symbol::internConst(op.symbol));
        }
        bug("unexpected matchfix opener");
        return nullptr;
}

AbSyn
parseMakeTypedPairs(SrcPos pos, AbSyn contents)
{
        // Distribute only over this delimiter's immediate comma list. The
        // Paren wrapper keeps a nested typed-pair expression one component;
        // ordinary application consumes its outer argument-list delimiter.
        int n = abHasTag(contents, AB_Comma) ? abArgc(contents) : 1;
        AbSyn list = abNewEmpty(AB_Comma, n);
        abSetPos(list, pos);
        for (int i = 0; i < n; ++i) {
                AbSyn x = abHasTag(contents, AB_Comma) ? abArgv(contents)[i] : contents;
                abArgv(list)[i] = parseTypedItem(abPos(x), x);
        }
        if (abHasTag(contents, AB_Comma)) abFreeNode(contents);
        if (n == 1) {
                AbSyn pair = abArgv(list)[0];
                abFreeNode(list);
                return abNewParen(pos, pair);
        }
        return abNewParen(pos, list);
}

AbSyn
parse(List<Token> *prest)
{
        extern int      yydebug;
        extern int      yyparse(void);
        AbSyn           absyn;

        yydebug = 0;
        DO_DEBUG(yydebug = 1);

        yyerrcount = 0;
        yytoklist  = *prest;

        yyparse();

        absyn     = yypval;
        *prest    = yytoklist;
        yypval    = 0;
        yytoklist = 0;

        /* 0 is understood by compilerCmd to indicate error. */
        if (yyerrcount)
                return 0;
        else
                return absyn;
}

union YYSTYPE {
        Token           tok;
        List<Token>       toklist;
        AbSyn           ab;
        List<AbSyn>       ablist;
};
extern union YYSTYPE yylval;

int
yylex(void)
{
        do {
                if (!yytoklist)
                        return 0;

                yylval.tok = car(yytoklist);
                yytoklist  = cdr(yytoklist);

        } while (yylval.tok.is(TK_Comment));

        // All matchfixes have the same grammar. Keep the original tokens
        // as semantic values so the reduction can check the closing kind.
        if (yylval.tok.isOpener() || yylval.tok.isCloser())
                for (const auto& op : matchfixes) {
                        if (yylval.tok.is(op.open)) return KW_OBrack;
                        if (yylval.tok.is(op.close)) return KW_CBrack;
                }
        // Only the grammar class is shared. abNewOfToken takes the actual
        // symbol from yylval, including for qualified operators and exports.
        switch (yylval.tok.tag()) {
        case KW_Ampersand:
                return KW_Not;  // prefix class, dispatched by parsePrefixOperand
        case KW_OPlus: case KW_OMinus:
                return KW_PlusMinus;
        case KW_2Backslash: case KW_OTimes: case KW_OSlash: case KW_ODot:
                return KW_Backslash;
        case KW_RightTack: case KW_LeftTack: case KW_VDash: case KW_DashV:
        case KW_DoubleTurnstilePair: case KW_TackPair:
                return KW_Wedge;
        default:
                return yylval.tok.tag();
        }
}

local bool
hasAnyRealTokens(List<Token> tl)
{
        for ( ; tl; tl = cdr(tl))
                if (car(tl).tag() != KW_BackTab) return true;
        return false;
}

#define YaccOverflow      "yacc stack overflow"
#define YaccError         "syntax error"
#define YaccErrorNoBackup "syntax error - cannot backup"

int
yyerrorfn(String s)
{
        SrcPos  pos = yylval.tok.position();

        if (strEqual(s, YaccOverflow))
                comsgFatal(abNewNothing(pos), ALDOR_F_SyntaxOverflow, int0);

        else if (!hasAnyRealTokens(yytoklist))
                comsgError(abNewNothing(pos), ALDOR_E_SyntaxNoRecovery);

        else if (strEqual(s, YaccError) || strEqual(s, YaccErrorNoBackup))
        {
                bool    e = yylval.tok.is(TK_Error);
                MutString  msg = yylval.tok.stringValue();
                AbSyn   nowt = abNewNothing(pos);


                /* Give full error message if possible */
                if (e)  comsgError(nowt, ALDOR_E_SyntaxFullError, msg);
                else    comsgError(nowt, ALDOR_E_SyntaxError);
        }
        else
                comsgError(abNewNothing(pos), ALDOR_E_SyntaxErrorHuh, s);

        return ++yyerrcount;
}

AbSyn
parseMakeJuxtapose(AbSyn aa, AbSyn ab)
{
        SrcPos  pa = abPos(aa), pb = abPos(ab);

        if ((pa).line() != (pb).line())
                comsgWarning(ab, ALDOR_W_FunnyJuxta);

        // TypeOf has one expression operand, including a comma-valued one.
        // Ordinary prefix application expands comma delimiters into actuals;
        // doing that here would lose the intrinsic's operand boundary before
        // normalization can recognize it.
        if (abIsTheId(aa, Symbol::internConst("TypeOf")))
                return abNewApply1(pa, aa, ab);

        if (abTag(ab) == AB_Paren) {
                AbSyn delimiter = ab;
                ab = ab->abParen.expr;
                abFreeNode(delimiter);
                // Nested comma/unit delimiters remain argument-list syntax.
                if (abHasTag(abSkipParens(ab), AB_Comma))
                        while (abTag(ab) == AB_Paren) {
                                delimiter = ab;
                                ab = ab->abParen.expr;
                                abFreeNode(delimiter);
                        }
        }
        return abNewPrefix(pa, aa, ab);
}


/*
 * Warn about deprecated syntax and then return the AbSyn
 * unchanged. Use a generic message if tok not recognised.
 */
AbSyn
parseDeprecated(TokenTag tok, AbSyn ab)
{
        switch (tok)
        {
           case KW_Always:
                comsgWarning(ab, ALDOR_W_OldSyntaxAlways);
                break;
           case KW_But:
                comsgWarning(ab, ALDOR_W_OldSyntaxCatch);
                break;
           case KW_Except:
                comsgWarning(ab, ALDOR_W_OldSyntaxThrow);
                break;
           default:
                comsgWarning(ab, ALDOR_W_OldSyntaxUnknown);
                break;
        }

        return ab;
}


