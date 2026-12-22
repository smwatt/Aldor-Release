///////////////////////////////////////////////////////////////////////////////
//
// genlisp.cpp: Foam-to-Lisp translation.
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

# include "axlphase.h"
# include "gf_util.h"
# include "foamop.h"
# include "bigint.h"
# include <limits.h>
#define FOAM_BOX_NO_LEGACY_TYPE_ALIAS 1
#include "foam_box.h"
#undef FOAM_BOX_NO_LEGACY_TYPE_ALIAS
#include "optfoam.h"

/*
 * The following naming conventions are used in this file:
 *   gli -- function: Foam -> SExpr
 *   gl0 -- utility function
 *   glv -- variable associated with genlisp
 */
/* Output:
 *  By default Common ie. package  directives are used.
 *
 * Alternative is scheme which puts
 * a call to Foam-Header and Foam-footer at the extremes of the file.
 *
 * Problems:
 *   Non-local returns
 *   labels + Seqs
 */

/*
 * Global variables used for lisp generation
 */
static Foam      glvDGlo;                        /* Unit globals */
static Foam      glvDConst;                      /* Unit constants */
static Foam      glvDFluid;                      /* Unit fluid identities */
static Foam      glvDFmt;                        /* Unit formats */
static Foam      glvUnitDefs;                    /* Unit definitions */
static Foam      glvDPar;                        /* Unit/Prog parameters */
static Foam      glvDLoc;                        /* Unit/Prog locals */
static Foam      glvLexFormats;                  /* Prog lex format stack */
static Foam      glvProg;                        /* Prog being translated */
static int       glvIsLeaf;                      /* Prog is a leaf proc */
static int       glvHasGoto;                     /* body needs a TAGBODY */
static int       glvLabelNum;                    /* temp label number */
static SExpr     glvFunName;                     /* name of function */
static MutString    glvFileName;                    /* name of .as file */
static Foam      glvActualLexFormats;            /* Lex Fomats used */

/*
 * Declaration of local functions.
 * For comments, see the functions themselves.
 */
local  SExpr     gliUnit                (Foam);
local  SExpr     gliDef                 (Foam);
local  SExpr     gliPushEnv             (Foam);
local  SExpr     gliEInfo               (Foam);
local  SExpr     gliEEnv                (Foam);
local  SExpr     gliPRef                (Foam);
local  SExpr     gliGlo                 (Foam);
local  SExpr     gliPlainGlo            (Foam);
local  SExpr     gliConst               (Foam);
local  SExpr     gliPar                 (Foam);
local  SExpr     gliLoc                 (Foam);
local  SExpr     gliLex                 (Foam);
local  SExpr     gliEnv                 (Foam);
local  SExpr     gliPCall               (Foam);
local  SExpr     gliArr                 (Foam);
local  SExpr     gliANew                (Foam);
local  SExpr     gliRNew                (Foam);
local  SExpr     gliRRNew               (Foam);
local  SExpr     gliRRElt               (Foam);
local  SExpr     gliTRNew               (Foam);
local  SExpr     gliIRElt               (Foam);
local  SExpr     gliTRElt               (Foam);
local  SExpr     gliTRSet               (Foam, Foam);
local  SExpr     gliRRFmt               (Foam);
local  int       gliRawTypeCode         (FoamBValTag);
local  SExpr     gliRElt                (Foam);
local  SExpr     gliAElt                (Foam);
local  SExpr     gliEElt                (Foam);
local  SExpr     gliSelect              (Foam);

local  SExpr     gliExpr                (Foam);
local  SExpr     gliSet                 (Foam);
local  SExpr     gliAssign              (Foam, Foam);
local  SExpr     gliCatch               (Foam, int);
local  SExpr     gl0FluidId             (int);
local  SExpr     gl0SetForm             (SExpr, SExpr);
local  SExpr     gliId                  (Foam);
local  SExpr     gliIf                  (Foam);

local  SExpr     gl0MakeUnitHeader      (void);
local  SExpr     gl0MakeUnitIface       (Foam, Foam);
local  SExpr     gl0ExprOf              (SExpr, int, Foam);
local  SExpr     gl0ListOf              (Foam);
local  Foam      gl0GetDecl             (Foam);
local  SExpr     gl0Prog                (Foam, Foam);
local  SExpr     gl0MakeDeclare         (Foam);
local  SExpr     gl0MakeSpecial         (Foam, SExpr);
local  SExpr     gl0DeclareDefun        (Foam, Foam);
local  SExpr     gl0DeclareVar          (Foam, int);
local  SExpr     gl0ProgType            (Foam, Foam);
local  SExpr     gl0typeName            (String);
local  SExpr     gl0IdName              (Foam);
local  SExpr     gl0IdPlainName         (Foam);
local  SExpr     gl0Id                  (FoamTag t, int, MutString);
local  SExpr     gl0OpenCall            (Foam);
local  SExpr     gl0MakeDDecl           (int);
local  bool      gl0IsLexFormat         (int);
local  SExpr     gl0FieldName           (MutString, int);
local  SExpr     gl0StructName          (int);
local  SExpr     gl0MakeKeyword         (String);
local  SExpr     gl0MakeLevel           (int);
local  SExpr     gl0VarNum              (String, int);
local  SExpr     gl0EnvInit             (Foam);
/* local  SExpr  gl0InitCode            (Foam, SExpr); */
local  SExpr     gl0EnvRef              (int, SExpr);
local  SExpr     gl0FlattenProgn        (SExpr);
local  SExpr     gl0FlattenProg1        (SExpr);
local  SExpr     gl0FlattenProgn        (SExpr);
local  MutString    gl0ExtractFileName     (void);
local  SExpr     gl0EEnv                (SExpr, int);
local  Foam      gl0InitFormats         (Foam);
local  void      gl0UseEnv              (Foam);

/*
 * Macros for Lisp expressions
 */
#define lispId(s)        sxiFrSymbol(Symbol::internConst(s))
#define lisp0(f)         sxiList(1, f)
#define lisp1(f,a)       sxiList(2, f, a)
#define lisp2(f,a,b)     sxiList(3, f, a, b)
#define lisp3(f,a,b,c)   sxiList(4, f, a, b, c)
#define lisp4(f,a,b,c,d) sxiList(5, f, a, b, c, d)

/*
 * foam types
 */
#define GL_Bool         lispId("Bool")
#define GL_SInt         lispId("SInt")
#define GL_HInt         lispId("HInt")
#define GL_BInt         lispId("BInt")
#define GL_SFlo         lispId("SFlo")
#define GL_Char         lispId("Char")
#define GL_Byte         lispId("Byte")
#define GL_DFlo         lispId("DFlo")

/*
 * foam instructions
 */
#define GL_CCall        lispId("CCall")
#define GL_Clos         lispId("Clos")
#define GL_ClosFun      lispId("ClosFun")
#define GL_ClosEnv      lispId("ClosEnv")
#define GL_DDecl        lispId("DDecl")
#define GL_RecDDecl     lispId(glTypedRecords ? "TypedRecDDecl" : "RecDDecl")
#define GL_Env          lispId("Env")
#define GL_Lex          lispId("Lex")
#define GL_RElt         lispId(glTypedRecords ? "TypedRElt" : "RElt")
#define GL_RNew         lispId(glTypedRecords ? "TypedRNew" : "RNew")
#define GL_EElt         lispId("EElt")
#define GL_AElt         lispId("AElt")
#define GL_ANew         lispId("ANew")
#define GL_EnvInfo      lispId("EnvInfo")
#define GL_SetEnvInfo   lispId("SetEnvInfo")
#define GL_ProgHash     lispId("ProgHashCode")
#define GL_SetProgHash  lispId("SetProgHashCode")
#define GL_SetClosEnv   lispId("SetClosEnv")
#define GL_SetClosFun   lispId("SetClosFun")
#define GL_FoamFunction lispId("foamfun")
#define GL_FoamFree     lispId("FoamFree")
#define GL_FoamEEnsure  lispId("FoamEnvEnsure")

/*
 * other foam support
 */
#define GL_e1           lispId("e1")
#define GL_EnvLevel     lispId("EnvLevel")
#define GL_EnvNext      lispId("EnvNext")
#define GL_MakeEnv      lispId("MakeEnv")
#define GL_MakeLevel    lispId("MakeLevel")
#define GL_MakeLit      lispId("MakeLit")
#define GL_SetLex       lispId("SetLex")
#define GL_SetAElt      lispId("SetAElt")
#define GL_SetRElt      lispId(glTypedRecords ? "TypedSetRElt" : "SetRElt")
#define GL_SetEElt      lispId("SetEElt")

#define GL_FileExports   lispId("FILE-EXPORTS")
#define GL_FileImports   lispId("FILE-IMPORTS")
#define GL_IgnoreVar    lispId("IGNORE-VAR")
#define GL_DefProg      lispId("DEFPROG")
#define GL_Seq          lispId("TAGBODY")
#define GL_DefSpecials   lispId("DEFSPECIALS")
#define GL_DeclareType  lispId("DECLARE-TYPE")
#define GL_DeclareFunction lispId("DECLARE-PROG")
#define GL_UnitHead     lispId("UNIT-HEADER")
#define GL_ReturnBlock  lispId("BLOCK-RETURN")

#define GL_NUL          lispId("CharCode0")
/*
 * Common Lisp/Scheme words
 */
#define GL_And          lispId("AND")
#define GL_Block        lispId("BLOCK")
#define GL_Case         lispId("CASES")
#define GL_Compile      lispId("COMPILE")
#define GL_Declare      lispId("DECLARE")
#define GL_Declaim      lispId("DECLAIM")
#define GL_Defconstant  lispId("DEFCONSTANT")
#define GL_Defstruct    lispId("DEFSTRUCT")
#define GL_Defun        lispId("DEFUN")
#define GL_Eval         lispId("EVAL")
#define GL_EvalWhen     lispId("EVAL-WHEN")
#define GL_Ftype        lispId("FTYPE")
#define GL_Funcall      lispId("FUNCALL")
#define GL_Function     lispId("FUNCTION")
#define GL_Go           lispId("GO")
#define GL_If           lispId("IF")
#define GL_When           lispId("WHEN")
#define GL_Ignore       lispId("IGNORE")
#define GL_InPackage    lispId("IN-PACKAGE")
#define GL_Integer      lispId("INTEGER")
#define GL_Lambda       lispId("LAMBDA")
#define GL_Load         lispId("LOAD")
#define GL_Loop         lispId("LOOP")
#define GL_Let          lispId("LET")
#define GL_MVSetq       lispId("MULTIPLE-VALUE-SETQ")
#define GL_Nil          lispId("NIL")
#define GL_Or           lispId("OR")
#define GL_Proclaim     lispId("PROCLAIM")
#define GL_Progn        lispId(langOpt == GLLANG_SCHEME ? "BEGIN" : "PROGN")
#define GL_Quote        lispId("QUOTE")
#define GL_Return       lispId("RETURN")
#define GL_ReturnFrom   lispId("RETURN-FROM")
#define GL_Setq         lispId("SETQ")
#define GL_TLSetq         lispId("top-level-define")
#define GL_Setf         lispId("SETF")
#define GL_Special      lispId("SPECIAL")
#define GL_T            lispId("T")
#define GL_The          lispId("THE")
#define GL_Type         lispId("TYPE")
#define GL_Values       lispId("VALUES")

/* Make a new label for goto */
#define gl0GenLabel() lispId(strPrintf("G_%d", glvLabelNum++))

#define gl0GlobalInfo(f,x,y,z) genGlobalInfo(f,x,y,z)

#define SOPT_COMMON     "common"
#define SOPT_SCHEME     "scheme"
#define SOPT_FTYPE      "ftype="
#define SOPT_CASE       "mixedcase"
#define SOPT_RECORDS    "records="

enum gllangOpt { GLLANG_COMMON, GLLANG_SCHEME };
static enum gllangOpt langOpt = GLLANG_COMMON; /* by default */
static bool glTypedRecords = false; /* Build 42 structural policy stays default. */

ULong   glWriteMode     = 0;
static int glimixedCase;

int
genLispOption(MutString opt)
{
        String s;

        if      (strEqual(opt, SOPT_COMMON)) langOpt = GLLANG_COMMON;
        else if (strEqual(opt, SOPT_SCHEME)) langOpt = GLLANG_SCHEME;
        else if (strEqual(opt, SOPT_CASE))   glimixedCase = true;
        else if ((s = strIsPrefix(SOPT_RECORDS, opt)) != 0) {
                if (strEqual(s, "typed"))
                        glTypedRecords = true;
                else if (strEqual(s, "structural"))
                        glTypedRecords = false;
                else
                        return -1;
        }
        else if ((s = strIsPrefix(SOPT_FTYPE, opt))!=0)   sxiLispFileType = s;
        else return -1;

        return 0;
}

/*
 * Top level entry point for lisp generation.
 */

SExpr
genLisp(Foam foam)
{
        foamRejectInternalExecution(foam);
        foamRejectBuiltinExecution(foam,langOpt==GLLANG_COMMON ? "CommonLisp" : "Scheme");
        glWriteMode  = glimixedCase ? SXRW_MixedCase : SXRW_FoldCase;
        glWriteMode |= (langOpt == GLLANG_COMMON) ? SXRW_Packages : SXRW_Guile;
        return gliUnit(foam);
}

/*
 * Generate lisp for a single file.
 */
local SExpr
gliUnit(Foam foam)
{
        SExpr   defl, sx, exports;
        Foam    defs, initDef, initProg, initSeq;
        int     i;

        assert(foamTag(foam) == FOAM_Unit);

        glvDGlo      = foamUnitGlobals(foam);
        glvDConst    = foamUnitConstants(foam);
        glvDFluid    = foamUnitFluids(foam);
        glvDFmt      = foam->foamUnit.formats;


        glvHasGoto   = 0;
        glvLabelNum  = 0;
        glvFunName   = sxNil;
        glvFileName  = gl0ExtractFileName();
        glvLexFormats= 0;

        defs = foam->foamUnit.defs;
        glvUnitDefs = defs;
        assert(foamTag(defs) == FOAM_DDef);

        defl  = sxCons(gl0MakeUnitHeader(), sxNil);
        // Representation policy belongs to hosted artifacts, not portable AO.
        defl = sxCons(lisp2(lispId("RecordModule"), sxiFrString(glvFileName),
                          sxiFrString(glTypedRecords ? "typed" : "structural")), defl);
        exports = sxNil;

        /* Resolve each declared fluid once, by the same cross-unit name used
         * by native fiGetFluid. Only binding-bearing programs get a scope. */
        for (i = 0; i < foamDDeclArgc(glvDFluid); ++i)
                defl = sxCons(lisp2(lispId("FoamDeclareFluid"), gl0FluidId(i),
                                    sxiFrString(glvDFluid->foamDDecl.argv[i]
                                                        ->foamDecl.id)),
                              defl);

        if (langOpt == GLLANG_COMMON) {
                /* FOAM globals live in the value namespace, including those
                 * assigned by Set rather than Def in the initializer. */
                sx = sxNil;
                for (i = 0; i < foamDDeclArgc(glvDGlo); i++)
                        sx = sxCons(
                                gl0Id(FOAM_Glo, i,
                                      glvDGlo->foamDDecl.argv[i]->foamGDecl.id),
                                sx);
                // Scalar/value constants created by optimization are value
                // bindings too, not function names. Declare them before use.
                for (i = 0; i < foamArgc(defs); i++) {
                        Foam def = foamArgv(defs)[i].code;
                        if (foamTag(def->foamDef.lhs) == FOAM_Const &&
                            foamTag(def->foamDef.rhs) != FOAM_Prog)
                                sx = sxCons(gliExpr(def->foamDef.lhs), sx);
                }
                if (!sxiNull(sx))
                        defl = sxCons(lisp1(GL_Declaim,
                                            sxCons(GL_Special, sxNReverse(sx))),
                                      defl);
        }

        if (langOpt == GLLANG_SCHEME) {
                /* Scheme set! mutates an existing binding; unlike CL SETQ it
                 * cannot introduce globals assigned by an initializer. */
                for (i = 0; i < foamDDeclArgc(glvDGlo); i++) {
                        Foam decl = glvDGlo->foamDDecl.argv[i];
                        if (decl->foamGDecl.dir == FOAM_GDecl_Import)
                                continue;
                        defl = sxCons(
                                lisp2(lispId("DEFINE"),
                                      gl0Id(FOAM_Glo, i, decl->foamGDecl.id),
                                      GL_Nil),
                                defl);
                }
                // Non-program constants occupy Scheme's value namespace too.
                // Their later top-level Def lowers to set!, which requires an
                // existing binding just like globals assigned by initializers.
                for (i = 0; i < foamArgc(defs); i++) {
                        Foam def = foamArgv(defs)[i].code;
                        if (foamTag(def->foamDef.lhs) != FOAM_Const ||
                            foamTag(def->foamDef.rhs) == FOAM_Prog)
                                continue;
                        defl = sxCons(lisp2(lispId("DEFINE"),
                                            gliExpr(def->foamDef.lhs), GL_Nil),
                                      defl);
                }
        }

        /* collect defun names in a list and make proclaims. */
        for (i = 0; i < foamArgc(defs); i++) {
                sx = gl0MakeDeclare(foamArgv(defs)[i].code);
                if (!sxiNull(sx)) defl = sxCons(sx, defl);
        }

        initDef     = foamArgv(defs)[0].code;
        assert(foamTag(initDef) == FOAM_Def);
        initProg    = initDef->foamDef.rhs;
        assert(foamTag(initProg) == FOAM_Prog);
        initSeq     = initProg->foamProg.body;
        /*!! this may not always be a valid assumption. */
        assert(foamTag(initSeq) == FOAM_Seq);

        /* proclaim defs in initialization program. */
        for (i = 0; i < foamArgc(initSeq); i++) {
                sx = gl0MakeDeclare(foamArgv(initSeq)[i].code);
                if (!sxiNull(sx)) defl = sxCons(sx, defl);
        }


        /* proclaim specials for globals. */
        sx = sxNil;
        for (i = 0; i < foamArgc(initSeq); i++)
                sx = gl0MakeSpecial(foamArgv(initSeq)[i].code, sx);
        if (!sxiNull(sx)) { /* Warning: Untested! */
                sx = sxCons(GL_DefSpecials, sx);
                defl = sxCons(sx, defl);
        }

        /* Declare layout metadata; only lexical environments use host types. */
        for(i=lexesSlot; i < foamArgc(glvDFmt); i++) {
                sx = gl0MakeDDecl(i);
                if (!sxiNull(sx)) defl = sxCons(sx, defl);
        }

        /* first, make program definitions. */
        for (i = 1; i < foamArgc(defs); i++)
                if (foamTag(foamArgv(defs)[i].code) == FOAM_Prog)
                        defl = sxCons(gliDef(foamArgv(defs)[i].code), defl);
        defl = sxCons(gliDef(initDef), defl);

        /* next, make other definitions. */
        for (i = 1; i < foamArgc(defs); i++)
                if (foamTag(foamArgv(defs)[i].code) != FOAM_Prog)
                        defl = sxCons(gliDef(foamArgv(defs)[i].code), defl);

        defl = sxNConc(gl0MakeUnitIface(defs, glvDFmt->foamDFmt.argv[globalsSlot]), defl);

        defl = sxNReverse(defl);

        return defl;
}


/*
 * Form an "in-package" expression for the generated code.
 */

local SExpr
gl0MakeUnitHeader(void)
{
        if (langOpt==GLLANG_COMMON)
                return lisp1(GL_InPackage, sxiFrString("FOAM-USER"));
        else
                return lisp0(GL_UnitHead);
}


/*
 * Generate lisp for an arbitrary Foam expression.
 */

local SExpr
gliBitsLiteral(Foam foam)
{
        BInt n = bintNew(0);
        for (int i = foamArgc(foam) - 1; i >= 0; --i) {
                BInt shifted = bintShift(n, 8),
                     digit = bintNew(foamArgv(foam)[i].data);
                BInt sum = bintPlus(shifted, digit);
                bintFree(n);
                bintFree(shifted);
                bintFree(digit);
                n = sum;
        }
        SExpr result = sxiFrBigInteger(n); // S-expression owns the integer.
        return result;
}
local void
gliBuiltinFormat(Foam scalar, int fmt)
{
        foamBuiltinValidate(scalar);
        FoamOpInfo info{};
        foamOpInfo(unsigned(foamArgv(scalar)[0].data), info);
        if (info.resultCount() < 2 || fmt <= 0 || fmt >= foamArgc(glvDFmt))
                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                           "scalar operation result format mismatch");
        Foam decls = glvDFmt->foamDFmt.argv[fmt];
        if (foamDDeclArgc(decls) != int(info.resultCount()))
                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                           "scalar operation result format mismatch");
        for (unsigned i = 0; i < info.resultCount(); ++i)
                if (decls->foamDDecl.argv[i]->foamDecl.type !=
                    info.result(i).type)
                        comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                   "scalar operation result format mismatch");
}
local SExpr
gliBuiltinOp(Foam foam)
{
        foamBuiltinValidate(foam);
        FoamOpInfo info{};
        foamOpInfo(unsigned(foamArgv(foam)[0].data), info);
        for (unsigned i = 0; i < info.argumentCount(); ++i)
                if (foamExprType(foamArgv(foam)[i + 1].code, glvProg, glvDFmt,
                                 NULL, NULL, NULL) != info.argument(i).type)
                        comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                   "scalar operation operand type mismatch");
        bool hinted=info.orthogonal && info.orthogonal->chain.hinted;
        FoamOpInfo mathematical = info;
        if (hinted)
                foamOpInfo(foamChainBase(info.selector), mathematical);
        SExpr name = sxiFrSymbol(Symbol::intern(mathematical.name()));
        if (langOpt == GLLANG_COMMON && !hinted)
                return gl0ExprOf(name, 1, foam);
        // Scheme leaves call operand order unspecified. Bind once, left to right.
        SExpr bindings = sxNil, args = sxNil;
        for (unsigned i = 0; i < mathematical.argumentCount(); ++i) {
                SExpr temp = sxiFrSymbol(Symbol::intern(
                        strPrintf("scalarArg%d", glvLabelNum++)));
                bindings =
                        sxCons(lisp1(temp, gliExpr(foamArgv(foam)[i + 1].code)),
                               bindings);
                args = sxCons(temp, args);
        }
        SExpr call = sxCons(name, sxNReverse(args));
        if (hinted)
                for (unsigned i = info.argumentCount();
                     i > mathematical.argumentCount(); --i)
                        call = lisp2(GL_Progn, gliExpr(foamArgv(foam)[i].code),
                                     call);
        return lisp2(lispId("LET*"), sxNReverse(bindings), call);
}

local SExpr
gliExpr(Foam foam)
{
        if (foamIsFixedBitType(foamTag(foam))) return gliBitsLiteral(foam);
        if (foamIsNewBuiltin(foam)) return gliBuiltinOp(foam);
        SExpr     sx = sxNil;

        switch (foamTag(foam)) {
          case FOAM_NonAssoc:
                return gliExpr(foamArgv(foam)[0].code);
          case FOAM_Prog:
                bugBadCase(FOAM_Prog);
                break;

          case FOAM_NOp:
          case FOAM_Nil:
                sx = GL_Nil;
                break;
          case FOAM_CCall: {
                  sx = gl0ExprOf(GL_CCall, 1, foam);
                  break;
          }
          case FOAM_OCall: {
                  sx = gl0OpenCall(foam);
                  break;
          }
          case FOAM_BVal: {
                  FoamBValTag op = (FoamBValTag) foam->foamBVal.builtinTag;
                  if (foamRepresentationQuery(op)) {
                          AInt value;
                          if (!foamRepresentationParameter(op,optScalarTarget(),value))
                                  comsgFatal(NULL,ALDOR_E_ExplicitMsg,
                                             "Representation parameters require a supported explicit Box target");
                          sx=sxiFrInteger(value);
                          break;
                  }
                  if(op==FOAM_BVal_HostEnvironment) {
                          sx=sxiFrInteger(int(langOpt==GLLANG_COMMON ? FoamHostEnv::CommonLisp : FoamHostEnv::Scheme));
                          break;
                  }
                  // The supported Scheme execution profile is GNU Guile exact
                  // integers, not an assertion about every Scheme dialect.
                  if(op==FOAM_BVal_HostHasNativeIntegers) {
                          sx=langOpt==GLLANG_COMMON ? lisp2(GL_The,GL_Bool,GL_T)
                              : lisp0(lispId("Host_HasNativeIntegers"));
                          break;
                  }
                  if (op == FOAM_BVal_HostHasGmpProvider) {
                          sx = lisp2(GL_The, GL_Bool, GL_Nil);
                          break;
                  }
                  if (op == FOAM_BVal_HostUsesBdwGc) {
                          sx = lisp0(lispId("Host_UsesBdwGc"));
                          break;
                  }
                  int typeCode = gliRawTypeCode(op);
                  sx = typeCode != INT_MIN ? sxiFrInteger(typeCode) :
                          gl0ExprOf(foamBValSExpr(op), 1, foam);
                  break;
          }
          case FOAM_BCall: {
                  FoamBValTag op = (FoamBValTag) foam->foamBCall.op;
                  if (foamRepresentationQuery(op)) {
                          AInt value;
                          if (!foamRepresentationParameter(op,optScalarTarget(),value))
                                  comsgFatal(NULL,ALDOR_E_ExplicitMsg,
                                             "Representation parameters require a supported explicit Box target");
                          sx=sxiFrInteger(value);
                          break;
                  }
                  if(op==FOAM_BVal_TryBoxIData) {
                          sx=lisp2(lispId("TryBoxIData"),gliExpr(foam->foamBCall.argv[0]),
                                   sxiFrInteger(FOAM_BOX_IDATA_BITC));
                          break;
                  }
                  if(op==FOAM_BVal_HostEnvironment) {
                          sx=sxiFrInteger(int(langOpt==GLLANG_COMMON ? FoamHostEnv::CommonLisp : FoamHostEnv::Scheme));
                          break;
                  }
                  // The supported Scheme execution profile is GNU Guile exact
                  // integers, not an assertion about every Scheme dialect.
                  if(op==FOAM_BVal_HostHasNativeIntegers) {
                          sx=langOpt==GLLANG_COMMON ? lisp2(GL_The,GL_Bool,GL_T)
                              : lisp0(lispId("Host_HasNativeIntegers"));
                          break;
                  }
                  if (op == FOAM_BVal_HostHasGmpProvider) {
                          sx = lisp2(GL_The, GL_Bool, GL_Nil);
                          break;
                  }
                  if (op == FOAM_BVal_HostUsesBdwGc) {
                          sx = lisp0(lispId("Host_UsesBdwGc"));
                          break;
                  }
                  int typeCode = gliRawTypeCode(op);
                  sx = typeCode != INT_MIN && foamArgc(foam) == 1 ?
                          sxiFrInteger(typeCode) :
                          gl0ExprOf(foamBValSExpr(op), 1, foam);
                  break;
          }
          case FOAM_PCall:
                sx = gliPCall(foam);
                break;
          case FOAM_If:
                sx = gliIf(foam);
                break;
          case FOAM_Set:
                sx = gliSet(foam);
                break;
          case FOAM_Fluid:
                  sx = lisp1(lispId("FoamFluidValue"),
                             gl0FluidId(foam->foamFluid.index));
                  break;
          case FOAM_Throw:
                  sx = lisp2(lispId("FoamThrow"), gliExpr(foam->foamThrow.tag),
                             gliExpr(foam->foamThrow.val));
                  break;
          case FOAM_Catch:
                  sx = gliCatch(foam, glvProg->foamProg.retType == FOAM_NOp
                                              ? glvProg->foamProg.format
                                              : emptyFormatSlot);
                  break;
          case FOAM_Protect:
                  sx = lisp2(lispId("FoamProtect"),
                             gliAssign(foam->foamProtect.val,
                                       foam->foamProtect.expr),
                             gliExpr(foam->foamProtect.after));
                  break;
          case FOAM_Def:
                sx = gliDef(foam);
                break;
          case FOAM_PushEnv:
                sx = gliPushEnv(foam);
                break;
          case FOAM_PopEnv:
                sx = GL_Nil;
                break;
          case FOAM_Loose:
                  /* Drop this root, retaining all independently held aliases. */
                  sx = lisp2(GL_Setf, gliExpr(foam->foamLoose.loc), GL_Nil);
                  break;
          case FOAM_EEnv:
                sx = gliEEnv(foam);
                break;
          case FOAM_Seq: {
                // This is the statement/value boundary. TAGBODY (and Scheme's
                // corresponding macro) interprets bare symbols and integers as
                // labels, although ordinary FOAM expressions can lower to such
                // atoms: NOp/PopEnv/Nil become NIL, a Loc becomes its identifier,
                // and bit literals become integers. Only FOAM_Label denotes a
                // control-flow label. Protect every other atomic statement with
                // a one-value expression before flattening nested sequences.
                // VALUES is not flattened like PROGN; it evaluates the atom and
                // preserves its value. Value contexts still use gliExpr directly,
                // so nil arguments, assignments and returns are unchanged.
                SExpr statements = sxNil;
                for (int i = 0; i < foamArgc(foam); ++i) {
                        Foam statement = foamArgv(foam)[i].code;
                        SExpr expression = gliExpr(statement);
                        if (foamTag(statement) != FOAM_Label && !sxiConsP(expression))
                                expression = lisp1(GL_Values, expression);
                        statements = sxCons(expression, statements);
                }
                sx = sxCons(GL_Progn, sxNReverse(statements));
                break;
          }
          case FOAM_Par:
          case FOAM_Loc:
          case FOAM_Glo:
          case FOAM_Const:
                sx = gliId(foam);
                break;
          case FOAM_Lex:
                sx = gliLex(foam);
                break;
          case FOAM_Return:
                if(foamIsNewBuiltin(foamSkipNonAssoc(foam->foamReturn.value)) && glvProg->foamProg.retType==FOAM_NOp)
                        gliBuiltinFormat(foamSkipNonAssoc(foam->foamReturn.value),glvProg->foamProg.format);
                sx = lisp2(GL_ReturnBlock, glvFunName,
                           gliExpr(foam->foamReturn.value));
                break;
          case FOAM_Cast:
                sx = gliExpr(foam->foamCast.expr);
                {
                        FoamTag from =
                                foamExprType(foam->foamCast.expr, glvProg,
                                             glvDFmt, NULL, NULL, NULL);
                        int to = foam->foamCast.type,
                            fw = foamFixedBitWidth(from),
                            tw = foamFixedBitWidth(to);
                        if ((from == FOAM_RepCell || to == FOAM_RepCell) &&
                            from != to &&
                            !tfDataCarrierSupported(
                                    (FoamTag) (from == FOAM_RepCell ? to
                                                                    : from)))
                                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                           "Unsupported RepCell carrier cast");
                        /* Hosted native records are host objects, not integer
                         * words.  FOAM's historical Rec/Word/Box carrier casts
                         * must therefore preserve identity instead of masking
                         * the host object as a scalar. */
                        if (from == FOAM_RepCell && to == FOAM_Box) {
                                /* A hosted Box can protect a managed object,
                                 * not just contain integer bits. */
                        }
                        else if ((from == FOAM_Rec &&
                                  (to == FOAM_Word || to == FOAM_Box)) ||
                                 (to == FOAM_Rec &&
                                  (from == FOAM_Word || from == FOAM_Box))) {
                                /* identity */
                        }
                        else if (tw) {
                                if (from == FOAM_Bool)
                                        sx = lisp1(lispId("FoamBoolBit"), sx);
                                else if (from == FOAM_Char &&
                                         to >= FOAM_Bits1 && to <= FOAM_Bits128)
                                        sx = lisp1(lispId("CharOrd"), sx);
                                else if (from == FOAM_SFlo && tw == 32)
                                        sx = lisp1(lispId("FoamFloat32Bits"),
                                                   sx);
                                else if (from == FOAM_DFlo && tw == 64)
                                        sx = lisp1(lispId("FoamFloat64Bits"),
                                                   sx);
                                sx = lisp2(lispId("FoamMask"), sxiFrInteger(tw),
                                           sx);
                        }
                        else if (fw && to == FOAM_Bool)
                                sx = lisp1(lispId("FoamBitBool"), sx);
                        else if (fw == 32 && to == FOAM_SFlo)
                                sx = lisp1(lispId("FoamBitsFloat32"), sx);
                        else if (fw == 64 && to == FOAM_DFlo)
                                sx = lisp1(lispId("FoamBitsFloat64"), sx);
                        else if (to == FOAM_SInt &&
                                 (fw >= 64 || from == FOAM_Word))
                                sx = lisp2(lispId("FoamSigned"),
                                           sxiFrInteger(64), sx);
                        // B41.0: host Booleans are not host integer Words.
                        // Use the same explicit 0/1 boundary as Bool/SInt.
                        else if ((to == FOAM_SInt || to == FOAM_Word) &&
                                 from == FOAM_Bool)
                                sx = lisp3(GL_If, sx, sxiFrInteger(1),
                                           sxiFrInteger(0));
                        else if (to == FOAM_Bool &&
                                 (from == FOAM_SInt || from == FOAM_Word))
                                sx = lisp1(lispId("NOT"),
                                           lisp1(lispId("ZEROP"), sx));
                }
                break;
          case FOAM_Clos:
                if (langOpt == GLLANG_COMMON) {
                        Foam prog = foam->foamClos.prog;
                        SExpr env = gliExpr(foam->foamClos.env);
                        if (foamTag(prog) == FOAM_Const)
                                /* The historical Clos macro quotes this name. */
                                sx = lisp2(GL_Clos, env, gl0IdName(prog));
                        else {
                                /* A computed program is already a function value.
                                 * Evaluate the environment first, exactly once. */
                                SExpr temp = lispId(strPrintf("closureEnv%d", glvLabelNum++));
                                sx = lisp2(lispId("LET*"), lisp0(lisp1(temp, env)),
                                           lisp2(lispId("CONS"), gliExpr(prog), temp));
                        }
                }
                else if (foamHasSideEffect(foam->foamClos.env) ||
                         foamHasSideEffect(foam->foamClos.prog)) {
                        SExpr env = lispId(strPrintf("closureEnv%d", glvLabelNum++));
                        SExpr prog = lispId(strPrintf("closureProg%d", glvLabelNum++));
                        sx = lisp2(lispId("LET*"),
                             lisp1(lisp1(env, gliExpr(foam->foamClos.env)),
                                   lisp1(prog, gliExpr(foam->foamClos.prog))),
                             lisp2(GL_Clos, env, prog));
                }
                else sx = gl0ExprOf(GL_Clos, int0, foam);
                break;
          case FOAM_Env:
                sx = gliEnv(foam);
                break;
          case FOAM_EInfo:
                sx = gliEInfo(foam);
                break;
          case FOAM_PRef:
                sx = gliPRef(foam);
                break;
          case FOAM_Arr:
                sx = gliArr(foam);
                break;
          case FOAM_CEnv:
                sx = gl0ExprOf(GL_ClosEnv, int0, foam);
                break;
          case FOAM_CProg:
                sx = gl0ExprOf(GL_ClosFun, int0, foam);
                break;
          case FOAM_Values:
                sx = gl0ExprOf(GL_Values, int0, foam);
                break;
          case FOAM_MFmt:
                if (foamTag(foamSkipNonAssoc(foam->foamMFmt.value)) == FOAM_Catch)
                        return gliCatch(foamSkipNonAssoc(foam->foamMFmt.value),
                                        foam->foamMFmt.format);
                if(foamIsNewBuiltin(foamSkipNonAssoc(foam->foamMFmt.value)))
                        gliBuiltinFormat(foamSkipNonAssoc(foam->foamMFmt.value),foam->foamMFmt.format);
                sx = gliExpr(foam->foamMFmt.value);
                break;
          case FOAM_EElt:
                sx = gliEElt(foam);
                break;
          case FOAM_Char: /* XXX: Should be fixed elsewhere */
                sx = lisp2(GL_The, GL_Char,
                           (foam->foamChar.CharData=='\0')
                           ? GL_NUL
                           : (unsigned(foam->foamChar.CharData)<32 || unsigned(foam->foamChar.CharData)>=127)
                           ? lisp1(lispId("CharNum"),sxiFrInteger(unsigned(foam->foamChar.CharData)))
                           : sxiFrChar(foam->foamChar.CharData));
                break;
          case FOAM_Bool:
                sx = lisp2(GL_The, GL_Bool, (foam->foamBool.BoolData ?
                                            GL_T : GL_Nil));
                break;
          case FOAM_Byte:
                sx = lisp2(GL_The, GL_Byte,
                           sxiFrInteger(foam->foamByte.ByteData));
                break;
          case FOAM_SInt:
                sx = lisp2(GL_The, GL_SInt,
                           sxiFrInteger(foam->foamSInt.SIntData));
                break;
          case FOAM_HInt:
                sx = lisp2(GL_The, GL_HInt,
                           sxiFrInteger(foam->foamHInt.HIntData));
                break;
          case FOAM_Word: {
                  // Preserve all 64 transport bits without a signed host conversion.
                  uint64_t word = (uint64_t) foamArgv(foam)[0].data;
                  BInt     sum = bintNew(0);
                  for (int i = 7; i >= 0; --i) {
                          BInt digit = bintNew((word >> (i * 8)) & 255),
                               shifted = bintShift(sum, 8);
                          BInt next = bintPlus(shifted, digit);
                          bintFree(sum);
                          bintFree(digit);
                          bintFree(shifted);
                          sum = next;
                  }
                  sx = sxiFrBigInteger(sum);
                  break;
          }
          case FOAM_BInt:
                sx = lisp2(GL_The, GL_BInt,
                           sxiFrBigInteger(foam->foamBInt.BIntData));
                break;
          case FOAM_SFlo:
                sx = lisp2(GL_The, GL_SFlo, sxiFrSFloat(foamToSFlo(foam)));
                break;
          case FOAM_DFlo:
                sx = lisp2(GL_The, GL_DFlo, sxiFrFloat(foamToDFlo(foam),langOpt==GLLANG_COMMON ? 'd' : 'e'));
                break;
          case FOAM_Goto:
                sx = lisp1(GL_Go,
                           lispId(strPrintf("Lab%d", foam->foamGoto.label)));
                glvHasGoto = 1;
                break;
          case FOAM_Label:
                sx = lispId(strPrintf("Lab%d", foam->foamGoto.label));
                // Even an unreferenced label needs statement/tag semantics.
                glvHasGoto = 1;
                break;
          case FOAM_Select:
                sx = gliSelect(foam);
                break;
          case FOAM_ANew:
                sx = gliANew(foam);
                break;
          case FOAM_RNew:
                sx = gliRNew(foam);
                break;
          case FOAM_RRFmt:
                  sx = gliRRFmt(foam);
                  break;
          case FOAM_RRNew:
                  sx = gliRRNew(foam);
                  break;
          case FOAM_RRElt:
                  sx = gliRRElt(foam);
                  break;
          case FOAM_TRNew:
                  sx = gliTRNew(foam);
                  break;
          case FOAM_IRElt:
                  sx = gliIRElt(foam);
                  break;
          case FOAM_TRElt:
                sx = gliTRElt(foam);
                break;
          case FOAM_AElt:
                sx = gliAElt(foam);
                break;
          case FOAM_RElt:
                sx = gliRElt(foam);
                break;
          case FOAM_Free:
                sx = lisp1(GL_FoamFree, gliExpr(foam->foamFree.place));
                break;
          case FOAM_EEnsure:
                sx = lisp1(GL_FoamEEnsure, gliExpr(foam->foamEEnsure.env));
                break;
          default:
                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                           strPrintf("unsupported hosted FOAM instruction %s; normalized executable FOAM required",
                                     foamInfo(foamTag(foam)).str));
                break;
        }
        return sx;
}

local SExpr
gliSet(Foam foam)
{
        return gliAssign(foam->foamSet.lhs, foam->foamSet.rhs);
}

/* Native FOAM can store a logical result in a Word slot (notably the
 * runtime's flat environment). Hosted Booleans are host logical objects;
 * preserve the slot's numeric Word contract just as an explicit Cast does. */
local SExpr
gliAssignmentValue(Foam destination, Foam value)
{
        SExpr result = gliExpr(value);
        if (foamExprType(destination, glvProg, glvDFmt, NULL, NULL, NULL) ==
                    FOAM_Word &&
            foamExprType(value, glvProg, glvDFmt, NULL, NULL, NULL) ==
                    FOAM_Bool)
                return lisp3(GL_If, result, sxiFrInteger(1), sxiFrInteger(0));
        return result;
}

local SExpr
gliAssign(Foam destination, Foam value)
{
       SExpr lhs,rhs;

        if (foamTag(destination) == FOAM_Values)
          return lisp2(GL_MVSetq, gl0ListOf(destination), gliExpr(value));

        if (foamTag(destination) == FOAM_IRElt || foamTag(destination) == FOAM_TRElt)
                return gliTRSet(destination, value);

        lhs=gliExpr(destination);
        rhs=gliAssignmentValue(destination,value);
        return gl0SetForm(lhs,rhs);
}

local SExpr
gl0FluidId(int index)
{
        if (index < 0 || index >= foamDDeclArgc(glvDFluid))
                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                           "invalid hosted FOAM fluid index");
        return lispId(strPrintf("F-%s",
                                glvDFluid->foamDDecl.argv[index]->foamDecl.id));
}

local SExpr
gliCatch(Foam foam, int format)
{
        if (format <= 0 || format >= foamArgc(glvDFmt))
                comsgFatal(
                        NULL, ALDOR_E_ExplicitMsg,
                        "hosted Catch requires a complete MFmt result format");
        Foam decls = glvDFmt->foamDFmt.argv[format];
        int  count = foamDDeclArgc(decls);
        if ((count != 2 && count != 3) ||
            decls->foamDDecl.argv[0]->foamDecl.type != FOAM_Bool)
                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                           "invalid hosted Catch result format");
        for (int i = 1; i < count; ++i)
                if (decls->foamDDecl.argv[i]->foamDecl.type != FOAM_Word)
                        comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                   "invalid hosted Catch result carrier");
        return lisp2(lispId(count == 3 ? "FoamCatchValue" : "FoamCatchVoid"),
                     gliExpr(foam->foamCatch.ref),
                     gliExpr(foam->foamCatch.expr));
}

/*
  * convert reader form to a writer form
  * Could make this into a switch..
  * Currently - a -> (setq a ..)
  *             (aref x) -> (setaref x)
  *             (RElt x) -> (setrelt x)
  * destructive on rdr form in last 2 cases
  */
local SExpr
gl0SetForm(SExpr rdr, SExpr value)
{
        if (sxSymbolP(rdr)==sxT)
                return lisp2(GL_Setq, rdr, value);

        assert(sxSymbolP(sxCar(rdr))==sxT);

        if (sxCar(rdr)==GL_AElt) {
                sxCar(rdr)=GL_SetAElt;
                sxNConc(rdr, lisp0(value));
                return rdr;
        }
        if (sxCar(rdr) == lispId("FoamFluidValue")) {
                sxCar(rdr) = lispId("SetFoamFluidValue");
                sxNConc(rdr,lisp0(value));
                return rdr;
        }
        if (sxCar(rdr)==GL_RElt) {
                sxCar(rdr)=GL_SetRElt;
                sxNConc(rdr,lisp0(value));
                return rdr;
        }
        if (sxCar(rdr)==GL_EElt) {
                sxCar(rdr)=GL_SetEElt;
                sxNConc(rdr,lisp0(value));
                return rdr;
        }
        if (sxCar(rdr)==GL_Lex) {
                sxCar(rdr)=GL_SetLex;
                sxNConc(rdr,lisp0(value));
                return rdr;
        }
        if (sxCar(rdr)==GL_EnvInfo) {
                sxCar(rdr)=GL_SetEnvInfo;
                sxNConc(rdr,lisp0(value));
                return rdr;
        }
        if (sxCar(rdr)==GL_ClosEnv) {
                sxCar(rdr)=GL_SetClosEnv;
                sxNConc(rdr,lisp0(value));
                return rdr;
        }
        if (sxCar(rdr)==GL_ClosFun) {
                sxCar(rdr)=GL_SetClosFun;
                sxNConc(rdr,lisp0(value));
                return rdr;
        }
        if (sxCar(rdr) == GL_ProgHash) {
                sxCar(rdr) = GL_SetProgHash;
                sxNConc(rdr, lisp0(value));
                return rdr;
        }
        NotReached(return 0);
}

/* generate lisp for a name, appropriately quoting functions */
local SExpr
gliId(Foam foam)
{
        SExpr   sx = gl0IdName(foam);

        /* Program constants name functions, but expression positions require
         * their values in Common Lisp's separate function namespace. */
        if (langOpt == GLLANG_COMMON && foamTag(foam) == FOAM_Const &&
            gl0GetDecl(foam)->foamDecl.type == FOAM_Prog)
                sx = lisp1(GL_Function, sx);
        return sx;
}

/* generate lisp for a name. */
local SExpr
gl0IdName(Foam foam)
{
        switch (foamTag(foam)) {
          default:      bugBadCase(foamTag(foam));
          case FOAM_Glo:   return gliGlo(foam);
          case FOAM_Const: return gliConst(foam);
          case FOAM_Par:   return gliPar(foam);
          case FOAM_Loc:   return gliLoc(foam);
          case FOAM_Lex:   return gliLex(foam);
        }
}

local SExpr
gl0IdInfo(Foam decl, int ix)
{
        MutString name, exporter;
        int hash;
        SExpr sxTypeId;

        gl0GlobalInfo(decl, &name, &exporter, &hash);

        if (decl->foamGDecl.protocol == FOAM_Proto_Init)
                sxTypeId = lispId("initializer");
        else
                sxTypeId = sxiFrInteger(hash);

        return sxCons(gl0Id(FOAM_Glo, ix, decl->foamGDecl.id),
                      sxCons(sxiFrString(name),
                             sxCons(sxTypeId,
                                    sxCons(sxiFrString(exporter),
                                           sxNil))));
}

local SExpr
gl0IdPlainName(Foam foam)
{
        if (foamTag(foam) != FOAM_Glo) bugBadCase(foamTag(foam));
        return gliPlainGlo(foam);
}

local SExpr
gliConst(Foam foam)
{
        Foam    decl = gl0GetDecl(foam);
        int     ix   = foam->foamConst.index;
        SExpr   val;

        val =  gl0Id(FOAM_Const, ix, strPrintf("%s-%s", glvFileName,
                                                 decl->foamDecl.id));
        return val;

}

local SExpr
gliGlo(Foam foam)
{
        Foam    decl = gl0GetDecl(foam);
        int     ix   = foam->foamGlo.index;

        if (decl->foamGDecl.protocol == FOAM_Proto_Lisp)
                return gl0IdPlainName(foam);

        return  gl0Id(FOAM_Glo, ix, decl->foamGDecl.id);
}

local SExpr
gliPlainGlo(Foam foam)
{
        Foam    decl = gl0GetDecl(foam);
        MutString  str  = decl->foamGDecl.id;

        return  sxiFrSymbol(Symbol::intern(str));
}

local SExpr
gliPar(Foam foam)
{
        Foam    decl = gl0GetDecl(foam);
        int     ix   = foam->foamPar.index;

        return  gl0Id(FOAM_Par, ix, decl->foamDecl.id);
}

local SExpr
gliLoc(Foam foam)
{
        Foam    decl = gl0GetDecl(foam);
        int     ix   = foam->foamLoc.index;

        return  gl0Id(FOAM_Loc, ix, decl->foamDecl.id);
}

local SExpr
gliLex(Foam foam)
{
        int     lv    = foam->foamLex.level;
        int     ix    = foam->foamLex.index;
        int     fi    = glvLexFormats->foamDEnv.argv[lv];
        Foam    ddecl = glvDFmt->foamDFmt.argv[fi];
        Foam    decl  = ddecl->foamDDecl.argv[ix];
        MutString  buf;
        SExpr   access;

        assert (foamTag(ddecl) == FOAM_DDecl);
        assert (foamTag(decl)  == FOAM_Decl);
        assert (strlen(decl->foamDecl.id) < 180);

        gl0UseEnv(foam);
        buf = strPrintf("Struct-%s-%d-%s-%d", glvFileName,
                        fi, decl->foamDecl.id, ix);
        access = lispId(buf);
        return lisp3(GL_Lex, access, sxiFrInteger(ix), gl0VarNum("l", lv));
}


/*
 * Construct bindings+types for all locals
 *
 */

local SExpr
gl0MakeLocals(Foam locals, SExpr inits0)
{
        SExpr     typedVars, liId, inits = inits0;
        int       i, argc = foamDDeclArgc(locals);
        Foam      *argv = locals->foamDDecl.argv;
        MutString    id;
        String typeId;

        assert(foamTag(locals) == FOAM_DDecl);

        typedVars = sxNil;

        for (i=0; i<argc; i++) {
                id = argv[i]->foamDecl.id;
                liId = gl0Id(FOAM_Loc, i, id);
                typeId = foamInfo(argv[i]->foamDecl.type).str;
                typedVars = sxCons(lisp1(liId, gl0typeName(typeId)),
                                   typedVars);
        }

        if (sxiNull(inits0))
                return sxNReverse(typedVars);

        for(; inits != sxNil; inits = sxCdr(inits)) {
                liId = sxSecond(sxCar(inits)); /* Nasty ! */
                typeId = (sxiToSymbol(liId)).string()[0]=='l'
                         ? "Level" : "Env";
                typedVars = sxCons(lisp1(liId, gl0typeName(typeId)),
                                   typedVars);
        }

        return sxNReverse(typedVars);
}


local SExpr
gl0typeName(String str)
{
        if (strcmp(str,"RepCell")==0)
                return lispId("T");
        if (strcmp(str,"Rec")==0)
                return lispId("Record");
        // Int32 has no distinct hosted Lisp object representation: it uses
        // the exact integer carrier shared with Bits32.  Keep the FOAM type
        // statically known while emitting the host's established carrier
        // type for declarations, record slots and procedure signatures.
        if (langOpt == GLLANG_COMMON && strcmp(str, "Int32") == 0)
                return lispId("Bits32");
        if (strcmp(str, "RRec") == 0)
                return lispId("Ptr");
        if (strcmp(str, "TR") == 0)
                return lispId("Ptr");
        else
                return lispId(str);
}

/*
 * Form an expression with op and foam[start]..foam[argc-1] as args.
 */
local SExpr
gl0ExprOf(SExpr op, int start, Foam foam)
{
        SExpr   sx;
        int     foami, sxi;

        sx = sxCons(op, sxNil);
        for (foami = start, sxi = 1; foami < foamArgc(foam); foami++, sxi++)
                sx = sxCons(gliExpr(foamArgv(foam)[foami].code), sx);
        sx = sxNReverse(sx);

        return sx;
}

local SExpr
gl0ListOf(Foam foam)
{
        SExpr   sx;
        int     i;

        sx =  sxNil;
        for (i = 0; i < foamArgc(foam); i++)
                sx = sxCons(gliExpr(foamArgv(foam)[i].code), sx);
        sx = sxNReverse(sx);

        return sx;
}

/*
 * Get the declaration object for a global, parameter or local.
 */
local Foam
gl0GetDecl(Foam foam)
{
        int     ix;
        Foam     decl;

        switch (foamTag(foam)) {
          case FOAM_Glo:
                ix = foam->foamGlo.index;
                decl = glvDGlo->foamDDecl.argv[ix];
                break;
          case FOAM_Const:
                ix = foam->foamConst.index;
                decl = glvDConst->foamDDecl.argv[ix];
                break;
          case FOAM_Par:
                ix = foam->foamPar.index;
                decl = glvDPar->foamDDecl.argv[ix];
                break;
          case FOAM_Loc:
                ix = foam->foamLoc.index;
                decl = glvDLoc->foamDDecl.argv[ix];
                break;
          default:
                bugBadCase(foamTag(foam));
                NotReached(decl = 0);
        }
        assert(foamTag(decl) == FOAM_Decl || foamTag(decl) == FOAM_GDecl);
        return decl;
}

/*
 * Create the symbol for an identifier, given the level, index and string
 */
local SExpr
gl0Id(FoamTag tag, int idx, MutString str)
{
        MutString    buf;

        if (*str)
                switch (tag) {
                  case FOAM_Glo:   buf = strPrintf("G-%s",        str); break;
                  case FOAM_Const: buf = strPrintf("C%d-%s", idx, str); break;
                  case FOAM_Par:   buf = strPrintf("P%d-%s", idx, str); break;
                  case FOAM_Loc:   buf = strPrintf("T%d-%s", idx, str); break;
                  default:         bugBadCase(tag); NotReached(buf = 0);
                }
        else
                switch (tag) {
                  case FOAM_Glo:   bugBadCase(tag); NotReached(buf = 0); break;
                  case FOAM_Const: buf = strPrintf("C%d", idx); break;
                  case FOAM_Par:   buf = strPrintf("P%d", idx); break;
                  case FOAM_Loc:   buf = strPrintf("T%d", idx); break;
                  default:         bugBadCase(tag); NotReached(buf = 0);
                }
        return sxiFrSymbol(Symbol::intern(buf));
}

#define gl0Level(i)     gl0VarNum("l", i)
#define gl0Env(i)       gl0VarNum("e", i)
#define gl0MakeEnv(e,l) lisp2(GL_MakeEnv, e, l)
#define gl0EnvLevel(i)  lisp1(GL_EnvLevel, gl0Env(i))
#define gl0EnvNext(i)   lisp1(GL_EnvNext, gl0Env(i))

#define emptyEnv(x) ((x == emptyFormatSlot) || \
                     (foamArgc(glvDFmt->foamDFmt.argv[x]) == 0))

local SExpr
gliEnv(Foam foam)
{
        int level = foam->foamEnv.level;
        gl0UseEnv(foam);
        if (!glvLexFormats) return GL_Nil;       /* if at top level */
        if (glvIsLeaf && level == 0 &&
            (glvLexFormats->foamDEnv.argv[level] == emptyFormatSlot
             || glvLexFormats->foamDEnv.argv[level] == envUsedSlot))
                return gl0MakeEnv(gl0VarNum("e", level+1), GL_Nil);
        else
                return gl0VarNum("e", level);
}

local SExpr
gliDef(Foam foam)
{
       SExpr lhs,rhs;

        /* see if we have a function defintion */
        if (foamTag(foam->foamDef.rhs) != FOAM_Prog) {
                if (foamTag(foam->foamDef.lhs) == FOAM_Values)
                        return lisp2(GL_MVSetq, gl0ListOf(foam->foamDef.lhs),
                                     gliExpr(foam->foamDef.rhs));
                lhs=gliExpr(foam->foamDef.lhs);
                Foam value = foam->foamDef.rhs;
                // gen0GetGlobalDefs uses a typed Nil static placeholder before
                // the module initializer assigns the value. Match C's static
                // numeric zero without changing general Nil cast semantics.
                if (foamTag(foam) == FOAM_Def &&
                    foamTag(foam->foamDef.lhs) == FOAM_Glo &&
                    foamTag(value) == FOAM_Cast &&
                    foamTag(value->foamCast.expr) == FOAM_Nil) {
                        FoamTag type = (FoamTag)gl0GetDecl(foam->foamDef.lhs)->foamGDecl.type;
                        if (value->foamCast.type == type &&
                            (type == FOAM_SFlo || type == FOAM_DFlo ||
                             type == FOAM_SInt)) {
                                Foam zero = type == FOAM_SFlo ? foamNewSFlo(0.0)
                                          : type == FOAM_DFlo ? foamNewDFlo(0.0) : foamNewSInt(0);
                                rhs = gliExpr(zero);
                                foamFree(zero);
                                return gl0SetForm(lhs,rhs);
                        }
                }
                rhs=gliAssignmentValue(foam->foamDef.lhs,value);
                return gl0SetForm(lhs,rhs);
        }
        else
                return gl0Prog(foam->foamDef.lhs, foam->foamDef.rhs);
}

/* generate lisp for a Foam program */
local SExpr
gl0Prog(Foam lhs, Foam prog)
{
        Foam            params, locals, body;
        SExpr           sx, name = gl0IdName(lhs), ei, hdr;

        assert(foamTag(prog) == FOAM_Prog);

#ifdef NEW_FORMATS
        params  = glvDFmt->foamDFmt.argv[prog->foamProg.params];
#else
        params  = prog->foamProg.params;
#endif
        locals  = prog->foamProg.locals;
        body    = prog->foamProg.body;

        glvLabelNum  = 0;
        glvHasGoto   = 0;
        glvDPar      = params;
        glvDLoc      = locals;
        glvProg      = prog;
        glvIsLeaf    = foamProgIsLeaf(prog);
        glvLexFormats= prog->foamProg.levels;
        glvActualLexFormats = gl0InitFormats(glvLexFormats);
        glvFunName   = name;

        sx = gliExpr(body);
        ei = gl0EnvInit(prog);

        if (glvHasGoto) {
                sx = gl0FlattenProgn(sx);
        }

        if (foamArgc(prog->foamProg.fluids)) {
                SExpr bindings = sxNil;
                for (int i = 0; i < foamArgc(prog->foamProg.fluids); ++i)
                        bindings =
                                sxCons(gl0FluidId(prog->foamProg.fluids
                                                          ->foamDFluid.argv[i]),
                                       bindings);
                sx = lisp2(lispId("FoamFluidScope"), sxNReverse(bindings), sx);
        }

        hdr= sxCons(GL_DefProg,
                    sxCons(gl0ProgType(lhs,prog),
                           lisp0(gl0MakeLocals(locals,ei))));

        if (sxCar(sx) == GL_Progn) sx = sxCdr(sx);
        else sx = lisp0(sx);

        glvLexFormats = 0;
        foamFree(glvActualLexFormats);
        return(sxNConc(hdr,sxNConc(ei,sx)));
}

local Foam
gl0InitFormats(Foam foam)
{
        Foam new_;
        int  i;
        assert(foamTag(foam) == FOAM_DEnv);
        new_ = foamCopy(foam);
        for (i=0; i<foamArgc(foam); i++)
                new_->foamDEnv.argv[i] = (AInt) emptyFormatSlot;

        return new_;
}

/* make lexical environment initializations */
local SExpr
gl0EnvInit(Foam prog)
{
        Foam    levels = glvActualLexFormats;
        SExpr   sx = sxNil;
        SExpr   chain;
        int     index = foamProgIndex(prog);

        int     i, level, maxLevel = -1;

        if (!foamProgIsLeaf(prog)) {
                sx = sxCons(lisp2(GL_Setq, gl0Level(int0),
                                  gl0MakeLevel(index)), sx);
                sx = sxCons(lisp2(GL_Setq, gl0Env(int0),
                                  gl0MakeEnv(gl0Env(1), gl0Level(int0))), sx);
        }
        /* compute highest lex level used */

        for (i=1; i< foamArgc(levels); i++) {
                level = levels->foamDEnv.argv[i];
                if (!emptyEnv(level) || level == envUsedSlot) maxLevel = i;
        }

        /* Construct initialiser block */
        chain = sxNil;
        for (i=1; i <= maxLevel; i++) {
                level = levels->foamDEnv.argv[i];

                if (i == 1)
                        chain = gl0EnvNext(i);
                else if (level == envUsedSlot || !emptyEnv(level)) {
                        sx = sxCons(lisp2(GL_Setq, gl0Env(i), chain),
                                    sx);
                        chain = gl0EnvNext(i);
                }
                else
                        chain = lisp1(GL_EnvNext, chain);

                if (!emptyEnv(level) && level != envUsedSlot)
                        sx = sxCons(lisp2(GL_Setq, gl0Level(i),
                                             gl0EnvLevel(i)), sx);
        }
        if (chain != sxNil) sxiFree(chain);
        return sxNReverse(sx);
}

local SExpr
gl0MakeLevel(int i)
{
        MutString  buf;

        if (emptyEnv(i) || i == envUsedSlot) return GL_Nil;

        buf = strPrintf("MAKE-Struct-%s-%d", glvFileName, i);
        return lisp2(GL_MakeLevel,lispId(buf), lispId(buf+strlen("MAKE-")));
}

local void
gl0UseEnv(Foam foam)
{
        AInt val;
        int  level;

        switch(foamTag(foam)) {
          case FOAM_Lex:
                level = foam->foamLex.level;
                val   = glvLexFormats->foamDEnv.argv[level];
                break;
          case FOAM_Env:
                level = foam->foamEnv.level;
                val   = 0;
                break;
          default:
                level = 0;
                val   = 0;
                bug("Use Env called with non-lex instr");
                break;
        }

        if (glvActualLexFormats->foamDEnv.argv[level] == emptyFormatSlot
            || glvActualLexFormats->foamDEnv.argv[level] == 0)
                glvActualLexFormats->foamDEnv.argv[level] = val;

}

local SExpr
gl0VarNum(String s, int i)
{
        MutString  buf;
        buf = strPrintf("%s%d", s, i);
        return lispId(buf);
}

/* make proclaim for each define and add name to defun list. */
local SExpr
gl0MakeDeclare(Foam foam)
{
        int     tag;
        Foam    rhs, lhs;

        if (foamTag(foam) != FOAM_Def) return sxNil;

        rhs = foamSkipNonAssoc(foam->foamDef.rhs);
        lhs = foam->foamDef.lhs;
        tag = foamTag(rhs);

        if (foamTag(lhs) != FOAM_Glo && foamTag(lhs) != FOAM_Const)
                return sxNil;

        switch (tag) {
          case FOAM_OCall:
                return gl0DeclareVar(lhs,rhs->foamOCall.type);
          case FOAM_CCall:
                return gl0DeclareVar(lhs,rhs->foamCCall.type);
          case FOAM_BCall: {
                FoamOpInfo info{};
                foamBuiltinValidate(rhs);
                foamOpInfo(unsigned(foamArgv(rhs)[0].data), info);
                /* NOp denotes a tuple expression, not a void variable. */
                if (info.resultCount() == 1)
                        return gl0DeclareVar(lhs, info.result(0).type);
                return sxNil;
          }
          case FOAM_Clos:
                return gl0DeclareVar(lhs, FOAM_Clos);
          case FOAM_Prog:
                return gl0DeclareDefun(lhs, rhs);
          default:
                return sxNil;
        }
}


local SExpr
gl0MakeUnitIface(Foam defs, Foam globals)
{
        SExpr imports = sxNil;
        SExpr exports = sxNil;
        Foam  gdecl;
        int i;

        assert(foamTag(defs) == FOAM_DDef);
        assert(foamTag(globals) == FOAM_DDecl);

        for (i=0; i<foamDDeclArgc(globals); i++) {
                gdecl = globals->foamDDecl.argv[i];
                if (gdecl->foamGDecl.protocol != FOAM_Proto_Foam
                    && gdecl->foamGDecl.protocol != FOAM_Proto_Init)
                        continue;
                else if (gdecl->foamGDecl.dir == FOAM_GDecl_Import)
                        imports = sxCons(gl0IdInfo(gdecl, i),
                                         imports);
                else if (gdecl->foamGDecl.dir == FOAM_GDecl_Export)
                        exports = sxCons(gl0IdInfo(gdecl, i),
                                         exports);
                else
                        bug("odd value for gdecl direction");
        }
        exports = lisp1(GL_FileExports, lisp1(GL_Quote, exports));
        imports = lisp1(GL_FileImports, lisp1(GL_Quote, imports));

        exports = lisp1(exports, imports);
        return exports;
}


/* make proclaim for each define and add name to defun list. */
local SExpr
gl0MakeSpecial(Foam foam, SExpr specList)
{
        Foam    lhs;

        if (foamTag(foam) != FOAM_Def) return specList;
        lhs = foam->foamDef.lhs;
        if (foamTag(lhs) != FOAM_Glo) return specList;
        return sxCons(gl0IdName(lhs), specList);

}

local SExpr
gliPushEnv(Foam foam)
{
        SExpr   sx;
        int     fmt = foam->foamPushEnv.format;

        if (fmt == emptyFormatSlot || fmt == envUsedSlot)
                sx = gl0MakeEnv(gliExpr(foam->foamPushEnv.parent), GL_Nil);
        else
                sx = gl0MakeEnv(gliExpr(foam->foamPushEnv.parent),
                                gl0MakeLevel(fmt));
        return sx;
}

local SExpr
gliEInfo(Foam foam)
{
        return lisp1(GL_EnvInfo, gliExpr(foam->foamEInfo.env));
}

local SExpr
gliPRef(Foam foam)
{
        return lisp1(GL_ProgHash, gliExpr(foam->foamPRef.prog));
}

local SExpr
gliEEnv(Foam foam)
{
        return gl0EEnv(gliExpr(foam->foamEEnv.env), foam->foamEEnv.level);
}

local SExpr
gl0EEnv(SExpr env, int level)
{
        SExpr sx = env;

        while (level-- > 0)
                sx = lisp1(GL_EnvNext, sx);
        return sx;
}

#define typeIdentifier(type) (gl0typeName(foamInfo(type).str))

local SExpr
gl0DeclareVar(Foam lhs, int type)
{
        SExpr  name = gl0IdName(lhs);
        SExpr  ltype = typeIdentifier(type);
        if (langOpt == GLLANG_COMMON)
                return lisp1(GL_Declaim, lisp2(GL_Type, ltype, name));
        return lisp2(GL_DeclareType, name, ltype);
}

local SExpr
gl0DeclareDefun(Foam lhs, Foam rhs)
{
        if (langOpt == GLLANG_COMMON) {
                SExpr signature = gl0ProgType(lhs, rhs);
                SExpr returns = sxCar(signature);
                SExpr params = sxSecond(signature), types = sxNil;
                for (; !sxiNull(params); params = sxCdr(params))
                        types = sxCons(sxSecond(sxCar(params)), types);
                /* &optional with no optional types requires exactly the
                 * declared value count, including zero values for void. */
                returns =
                        sxCons(GL_Values, sxNConc(sxCdr(returns),
                                                  lisp0(lispId("&OPTIONAL"))));
                return lisp1(
                        GL_Declaim,
                        lisp2(GL_Ftype,
                              lisp2(GL_Function, sxNReverse(types), returns),
                              gl0IdName(lhs)));
        }
        return sxCons(GL_DeclareFunction,gl0ProgType(lhs,rhs));
}


local SExpr
gl0ProgType(Foam lhs, Foam rhs)
{
        SExpr name, argTypes, retTypes, sx;
        Foam  params, *argv, format, decl;
        AInt type;
        int i;

        name    = gl0IdName(lhs);
#ifdef NEW_FORMATS
        params  = glvDFmt->foamDFmt.argv[rhs->foamProg.params];
#else
        params  = rhs->foamProg.params;
#endif
        argv    = params->foamDDecl.argv;
        argTypes = sxNil;

        /* parameters..*/
        for (i = 0; i < foamDDeclArgc(params); i++)
                argTypes = sxCons(lisp1(gl0Id(FOAM_Par,i,argv[i]->foamDecl.id),
                                        typeIdentifier(argv[i]->foamDecl.type)),
                                  argTypes);

        argTypes = sxCons(lisp1( GL_e1, GL_Env), argTypes);
        argTypes = sxNReverse(argTypes);

        /* Return type */
        type = rhs->foamProg.retType;
        retTypes = sxNil;
        if (type == FOAM_NOp){
                /* multiple value return case */
                int fmt=rhs->foamProg.format;
                if (fmt==0)
                        retTypes=sxNil;
                else {
                        format = glvDFmt->foamDFmt.argv[fmt];
                        for (i = 0; i < foamDDeclArgc(format); i++){
                                decl = format->foamDDecl.argv[i];
                                retTypes =
                                  sxCons(typeIdentifier(decl->foamDecl.type),
                                         retTypes);
                        }
                }
                retTypes = sxNReverse(retTypes);
        }
        /* single value return case */
        else retTypes = sxCons(typeIdentifier(type), sxNil);

        sx = lisp1(sxCons(name, retTypes), argTypes);
        return sx;
}

local SExpr
gliPCall(Foam foam)
{
        SExpr sx;
        int   foami;

        /*!! check for lisp protocol */
        sx = sxCons(gl0IdPlainName(foam->foamPCall.op), sxNil);
        /* slot 3 is the first function argument. */
        for (foami = 3; foami < foamArgc(foam); foami++)
                sx = sxCons(gliExpr(foamArgv(foam)[foami].code), sx);
        sx = sxNReverse(sx);

        return sx;
}

local SExpr
gl0OpenCall(Foam foam)
{
        SExpr   sx;
        int     foami;

        bool ordered = false;
        for (foami = 2; foami < foamArgc(foam); ++foami)
                ordered = ordered ||
                          foamHasSideEffect(foamArgv(foam)[foami].code);
        if (ordered) {
                /* Logical operands are env, arg0, ...; the host procedure's
                 * environment parameter is last. Snapshot before reordering.
                 * Keep ordinary normalized/pure calls on the existing path. */
                SExpr bindings = sxNil, args = sxNil, environment = sxNil;
                for (foami = 2; foami < foamArgc(foam); ++foami) {
                        Foam  operand = foamArgv(foam)[foami].code;
                        SExpr value = gliExpr(operand);
                        if (!foamIsData(operand) &&
                            foamTag(operand) != FOAM_Const) {
                                SExpr temp = lispId(
                                        strPrintf("callArg%d", glvLabelNum++));
                                bindings = sxCons(lisp1(temp, value), bindings);
                                value = temp;
                        }
                        if (foami == 2)
                                environment = value;
                        else
                                args = sxCons(value, args);
                }
                args = sxNConc(sxNReverse(args), lisp0(environment));
                return lisp2(lispId("LET*"), sxNReverse(bindings),
                             sxCons(gl0IdName(foam->foamOCall.op), args));
        }

        sx = sxCons(gl0IdName(foam->foamOCall.op), sxNil);
        /* slot 3 is the first function argument. */
        for (foami = 3; foami < foamArgc(foam); foami++)
                sx = sxCons(gliExpr(foamArgv(foam)[foami].code), sx);
        /* slot 2 is the environment. */
        sx = sxCons(gliExpr(foamArgv(foam)[2].code), sx);
        sx = sxNReverse(sx);

        return sx;
}

/* Declare layout/initialization metadata for an ordinary record or level. */
local SExpr
gl0MakeDDecl(int formatIndex)
{
        Foam    decl, format = glvDFmt->foamDFmt.argv[formatIndex];
        int     i;
        SExpr   def, field, name, type;
        String typeId;

        assert(foamTag(format) == FOAM_DDecl);

        if (formatIndex == envUsedSlot) return sxNil;
        // Empty ordinary records need layout metadata on both hosts; preserve
        // Common Lisp's separate historical empty-level representation.
        bool record = formatIndex >= FOAM_FORMAT_START &&
                      format->foamDDecl.usage != FOAM_DDecl_LocalEnv &&
                      format->foamDDecl.usage != FOAM_DDecl_NonLocalEnv &&
                      !gl0IsLexFormat(formatIndex);
        // Signatures and multiple-result formats do not allocate ordinary records.
        if (glTypedRecords && record && format->foamDDecl.usage != FOAM_DDecl_Record)
                return sxNil;
        if (foamDDeclArgc(format) == 0 && !record && langOpt != GLLANG_SCHEME)
                return sxNil;

        def = sxNil;

        for (i=foamDDeclArgc(format)-1; i>=0; i--) {
                decl = format->foamDDecl.argv[i];
                assert(foamTag(decl) == FOAM_Decl);
                field = gl0FieldName(decl->foamDecl.id, i);
                typeId = foamStr(decl->foamDecl.type);
                type  = gl0typeName(typeId);
                def = sxCons(record && glTypedRecords
                             ? lisp2(field, type, sxiFrString(strPrintf("foam:%s", typeId)))
                             : lisp1(field, type), def);
        }

        name = gl0StructName(formatIndex);
        return sxCons(record ? GL_RecDDecl : GL_DDecl,
                      sxCons(name, def));
}

local bool
gl0IsLexFormat(int formatIndex)
{
        Foam def, prog, levels;
        for (int i = 0; i < foamArgc(glvUnitDefs); i++) {
                def = foamArgv(glvUnitDefs)[i].code;
                if (foamTag(def) != FOAM_Def ||
                    foamTag(def->foamDef.rhs) != FOAM_Prog)
                        continue;
                prog = def->foamDef.rhs;
                levels = prog->foamProg.levels;
                for (int level = 0; level < foamArgc(levels); level++)
                        if (levels->foamDEnv.argv[level] == formatIndex)
                                return true;
        }
        return false;
}

local SExpr
gl0FieldName(MutString field, int i)
{
        MutString          buf;
        buf = strPrintf("%s-%d", field, i);
        return lispId(buf);
}

/*!! give it a unique name */
local SExpr
gl0StructName(int i)
{
        MutString  buf;
        buf = strPrintf("Struct-%s-%d", glvFileName, i);
        return lispId(buf);
}

local SExpr
gl0MakeKeyword(String s)
{
        return sx0InternInFrString(s, sx0KeywordPackage);
}

#if 0
/* generate file initialization code */
local SExpr
gl0InitCode(Foam foam, SExpr defl)
{
        SExpr   code, forms = sxNil, initFn, initEnv;
        MutString  initName;

        assert (foamTag(foam) == FOAM_Unit);

        initFn = sxSecond(sxCar(defl));
        initName = sxiToString(sxSymbolName(initFn));
        initName[0] = 'E';
        initEnv = lispId(initName);

        /* set up call to initialization program. */
        code   = lisp1(GL_CCall, initFn);
        forms  = sxNReverse(sxCons(code, forms));
        code   = sxCons(GL_EvalWhen, sxCons(lisp1(GL_Load, GL_Eval), forms));
        return sxCons(code, defl);
}
#endif

/* generate lisp strings for arrays. */
local SExpr
gliArr(Foam foam)
{
        MutString          s;
        int             i;
        assert(foamTag(foam) == FOAM_Arr);
        assert(foam->foamArr.baseType == FOAM_Char);

        bool byteLiteral = false;
        for (i = 0; i < foamArgc(foam) - 1; ++i)
                if ((unsigned char) foam->foamArr.eltv[i] >= 128)
                        byteLiteral = true;
        if (byteLiteral) {
                SExpr codes = sxNil;
                for (i = foamArgc(foam) - 2; i >= 0; --i)
                        codes = sxCons(
                                sxiFrInteger(
                                        (unsigned char) foam->foamArr.eltv[i]),
                                codes);
                return sxCons(lispId("MakeByteLit"), codes);
        }

        s = strAlloc(foamArgc(foam));
        for(i=0; i < foamArgc(foam)-1; i++) s[i] = foam->foamArr.eltv[i];
        s[i] = 0;
        return lisp1(GL_MakeLit,sxiFrString(s));
}

local SExpr
gliEElt(Foam foam)
{
        int     lv    = foam->foamEElt.level;
        int     ix    = foam->foamEElt.lex;
        int     fi    = foam->foamEElt.env;
        Foam    ddecl = glvDFmt->foamDFmt.argv[fi];
        Foam    decl  = ddecl->foamDDecl.argv[ix];
        SExpr   envRef = gl0EnvRef(lv, gliExpr(foam->foamEElt.ref));
        MutString  buf;
        SExpr   access;

        assert (foamTag(ddecl) == FOAM_DDecl);
        assert (foamTag(decl)  == FOAM_Decl);
        assert (strlen(decl->foamDecl.id) < 180);

        buf = strPrintf("Struct-%s-%d-%s-%d", glvFileName,
                        fi, decl->foamDecl.id, ix);
        access = lispId(buf);
        return lisp3(GL_EElt,access,sxiFrInteger(ix),envRef);
}

local SExpr
gl0EnvRef(int level, SExpr env)
{
        int i;
        for(i=0; i< level; i++)
                env = lisp1(GL_EnvNext, env);
        return lisp1(GL_EnvLevel, env);
}

local SExpr
gliIf(Foam foam)
{
        Foam  test = foam->foamIf.test;
        SExpr condition = gliExpr(test);
        // Historical runtime/cache FOAM can retain a Word-valued test.
        // Native If branches on nonzero; host Lisp/Scheme both treat numeric
        // zero as true. Keep actual Bool tests on their logical host path.
        if (foamExprType(test, glvProg, glvDFmt, NULL, NULL, NULL) == FOAM_Word)
                condition =
                        lisp1(lispId("NOT"), lisp1(lispId("ZEROP"), condition));
        glvHasGoto = 1;
        return lisp2(GL_When, condition,
                        lisp1(GL_Go,
                              lispId(strPrintf("Lab%d", foam->foamIf.label))));
}

local SExpr
gl0FlattenProgn(SExpr sx)
{
        SExpr r;
        if (sxCar(sx) != GL_Progn) return sx;
        r = sxCons(GL_Seq, sxNReverse(gl0FlattenProg1(sxCdr(sx))));
        return r;
}

local SExpr
gl0FlattenProg1(SExpr sx)
{
        SExpr   stmts = sxNil;
        if (sxiNull(sx)) return stmts;
        for(; !sxiNull(sx); sx = sxCdr(sx)) {
                if (sxiConsP(sxCar(sx)) && sxCar(sxCar(sx)) == GL_Progn) {
                        stmts = sxNConc(gl0FlattenProg1(sxCdr(sxCar(sx))),
                                                        stmts);
                }
                else
                        stmts = sxCons(sxCar(sx), stmts);
        }
        return stmts;
}

local SExpr
gliSelect(Foam foam)
{
        int i, n = foamArgc(foam) - 1;
        SExpr   branches = sxNil, key;

        glvHasGoto = 1;
        key = gliExpr(foam->foamSelect.op);
        for(i=0; i < n; i++)
                branches = sxCons(lisp1(sxiFrInteger(i),
                                        lisp1(GL_Go,
                      lispId(strPrintf("Lab%d", foam->foamSelect.argv[i])))),
                                  branches);
        return sxCons(GL_Case, sxCons(key, branches));
}

local SExpr
gliANew(Foam foam)
{
        return sxiList(3,
                       GL_ANew,
                       gl0typeName(foamInfo(foam->foamANew.eltType).str),
                       gliExpr(foam->foamANew.size));
}

local SExpr
gliRNew(Foam foam)
{
        SExpr name = gl0StructName(foam->foamRNew.format);
        return lisp1(GL_RNew, name);
}

local SExpr
gliRRFmt(Foam foam)
{
        Foam  values = foam->foamRRFmt.fmt;
        SExpr bindings = sxNil, args = sxNil;
        for (int i = 0; i < foamArgc(values); ++i) {
                SExpr id = lispId(strPrintf("rrfmtField%d", glvLabelNum++));
                SExpr binding = sxCons(
                        id, sxCons(gliExpr(values->foamValues.argv[i]), sxNil));
                bindings = sxCons(binding, bindings);
                args = sxCons(id, args);
        }
        bindings = sxNReverse(bindings);
        args = sxNReverse(args);
        SExpr sizes = sxCons(lispId("LIST"), args);
        SExpr body = lisp1(lispId("FoamRawRecordFormat"), sizes);
        return lisp2(lispId("LET*"), bindings, body);
}

local SExpr
gliRRNew(Foam foam)
{
        return lisp2(lispId("FoamRawRecordNew"),
                     sxiFrInteger(foam->foamRRNew.argc),
                     gliExpr(foam->foamRRNew.fmt));
}

local SExpr
gliRRElt(Foam foam)
{
        SExpr dataId = lispId(strPrintf("rrfmtRecord%d", glvLabelNum++));
        SExpr formatId = lispId(strPrintf("rrfmtFormat%d", glvLabelNum++));
        SExpr bindings = sxCons(
                sxCons(formatId, sxCons(gliExpr(foam->foamRRElt.fmt), sxNil)),
                sxCons(sxCons(dataId,
                              sxCons(gliExpr(foam->foamRRElt.data), sxNil)),
                       sxNil));
        SExpr body = lisp3(lispId("FoamRawRecordElt"), dataId,
                           sxiFrInteger(foam->foamRRElt.field), formatId);
        return lisp2(lispId("LET*"), bindings, body);
}

local int
gl0TRHeaderCount(int format)
{
        Foam ddecl = glvDFmt->foamDFmt.argv[format];
        return ddecl->foamDDecl.argv[0]->foamDecl.format;
}

local int
gl0TRTailCount(int format)
{
        Foam ddecl = glvDFmt->foamDFmt.argv[format];
        return foamDDeclArgc(ddecl) - 1 - gl0TRHeaderCount(format);
}

local SExpr
gliTRNew(Foam foam)
{
        int format = foam->foamTRNew.format;
        return lisp3(lispId("FoamTRNew"),
                     sxiFrInteger(gl0TRHeaderCount(format)),
                     sxiFrInteger(gl0TRTailCount(format)),
                     gliExpr(foam->foamTRNew.size));
}

local SExpr
gliIRElt(Foam foam)
{
        return lisp2(lispId("FoamTRGet"), gliExpr(foam->foamIRElt.expr),
                     sxiFrInteger(foam->foamIRElt.field));
}

local SExpr
gliTRElt(Foam foam)
{
        SExpr record = lispId(strPrintf("trRecord%d", glvLabelNum++));
        SExpr index = lispId(strPrintf("trIndex%d", glvLabelNum++));
        SExpr bindings = sxCons(
                sxCons(record, sxCons(gliExpr(foam->foamTRElt.expr), sxNil)),
                sxCons(sxCons(index,
                              sxCons(gliExpr(foam->foamTRElt.index), sxNil)),
                       sxNil));
        int   format = foam->foamTRElt.format;
        SExpr offset = lisp2(
                lispId("+"),
                sxiFrInteger(gl0TRHeaderCount(format) + foam->foamTRElt.field),
                lisp2(lispId("*"), index,
                      sxiFrInteger(gl0TRTailCount(format))));
        return lisp2(lispId("LET*"), bindings,
                     lisp2(lispId("FoamTRGet"), record, offset));
}

local SExpr
gliTRSet(Foam lhs, Foam rhs)
{
        SExpr record = lispId(strPrintf("trRecord%d", glvLabelNum++));
        SExpr value = lispId(strPrintf("trValue%d", glvLabelNum++));
        SExpr index = sxNil, bindings;
        int   format, field;
        Foam  expr;
        if (foamTag(lhs) == FOAM_IRElt) {
                format = lhs->foamIRElt.format;
                field = lhs->foamIRElt.field;
                expr = lhs->foamIRElt.expr;
        }
        else {
                format = lhs->foamTRElt.format;
                field = lhs->foamTRElt.field;
                expr = lhs->foamTRElt.expr;
                index = lispId(strPrintf("trIndex%d", glvLabelNum++));
        }
        bindings = sxCons(sxCons(record, sxCons(gliExpr(expr), sxNil)), sxNil);
        if (index != sxNil)
                bindings = sxNConc(
                        bindings,
                        sxCons(sxCons(index,
                                      sxCons(gliExpr(lhs->foamTRElt.index),
                                             sxNil)),
                               sxNil));
        bindings = sxNConc(
                bindings,
                sxCons(sxCons(value, sxCons(gliExpr(rhs), sxNil)), sxNil));
        SExpr offset =
                index == sxNil
                        ? sxiFrInteger(field)
                        : lisp2(lispId("+"),
                                sxiFrInteger(gl0TRHeaderCount(format) + field),
                                lisp2(lispId("*"), index,
                                      sxiFrInteger(gl0TRTailCount(format))));
        return lisp2(lispId("LET*"), bindings,
                     lisp3(lispId("FoamTRSet"), record, offset, value));
}

local int
gliRawTypeCode(FoamBValTag op)
{
        switch (op) {
        case FOAM_BVal_TypeInt8:
                return -1;
        case FOAM_BVal_TypeInt16:
                return -2;
        case FOAM_BVal_TypeInt32:
                return -3;
        case FOAM_BVal_TypeInt64:
                return -4;
        case FOAM_BVal_TypeInt128:
                return -5;
        case FOAM_BVal_TypeNil:
                return 0;
        case FOAM_BVal_TypeChar:
                return 1;
        case FOAM_BVal_TypeBool:
                return 2;
        case FOAM_BVal_TypeByte:
                return 3;
        case FOAM_BVal_TypeHInt:
                return 4;
        case FOAM_BVal_TypeSInt:
                return 5;
        case FOAM_BVal_TypeBInt:
                return 6;
        case FOAM_BVal_TypeSFlo:
                return 7;
        case FOAM_BVal_TypeDFlo:
                return 8;
        case FOAM_BVal_TypeWord:
                return 9;
        case FOAM_BVal_TypeClos:
                return 10;
        case FOAM_BVal_TypePtr:
                return 11;
        case FOAM_BVal_TypeRec:
                return 12;
        case FOAM_BVal_TypeArr:
                return 14;
        case FOAM_BVal_TypeTR:
                return 15;
        default:
                return INT_MIN;
        }
}

local SExpr
gliAElt(Foam foam)
{
        return lisp2(GL_AElt, gliExpr(foam->foamAElt.expr),
                     gliExpr(foam->foamAElt.index));
}

local SExpr
gliRElt(Foam foam)
{
        int     ix    = foam->foamRElt.field;
        int     fi    = foam->foamRElt.format;
        Foam    ddecl = glvDFmt->foamDFmt.argv[fi];
        Foam    decl  = ddecl->foamDDecl.argv[ix];

        assert (foamTag(ddecl) == FOAM_DDecl);
        assert (foamTag(decl)  == FOAM_Decl);
        assert (strlen(decl->foamDecl.id) < 180);

        return lisp4(GL_RElt,
                     gl0StructName(fi),
                     lispId(decl->foamDecl.id),
                     sxiFrInteger(ix),
                     gliExpr(foam->foamRElt.expr));
}

local MutString
gl0ExtractFileName()
{
        Foam decl = glvDConst->foamDDecl.argv[0];
        return strCopy(decl->foamDecl.id);
}
