///////////////////////////////////////////////////////////////////////////////
//
// optfoam.cpp: Foam-to-foam optimizaion.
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
# include "optfoam.h"

# include "of_inlin.h"
# include "of_cfold.h"
# include "of_cfoldnew.h"
# include "of_peepnew.h"
# include "compcfg.h"
# define FOAM_BOX_NO_LEGACY_TYPE_ALIAS 1
# include "foam_box.h"
# undef FOAM_BOX_NO_LEGACY_TYPE_ALIAS
# include "of_env.h"
# include "of_hfold.h"
# include "of_deadv.h"
# include "of_emerg.h"
# include "of_cprop.h"
# include "of_jflow.h"
# include "of_peep.h"
# include "of_comex.h"
# include "of_retyp.h"
# include "of_deada.h"
# include "of_killp.h"
# include "of_argsub.h"
# include "of_rrfmt.h"
# include "inlutil.h"
# include "flatten.h"
# include "of_selftail.h"
# include "of_unroll.h"
# include "of_coalesce.h"
# include "of_chain.h"

bool    optfDebug = false;

# define optfDEBUG(s)   DEBUG_IF(optfDebug, s)

// Build 42: select the accepted modern path by default. Selection remains
// independent of optimization levels and -Qall; explicit -Qno-* is rollback.
static bool optScalarEmit = true;
static bool optNewConstFold = true;
static bool optNewPeep = true;
static int  optMustTail = 0;
static int optInline;
static int optInlineAll;
static int optJFlowLimit;
static int optInlineLimit;
int optInlineRoof;
static int optConstFold;
static int optFloatFold;
static int optHashFold;
static int optDeadVar;
static int optDeadAssign;
static int optPeepHole;
static int optCommExp;
static int optEnvMerge;
static int optEnvOpts;
static int optCopyProp;
static int optJumpFlow;
static int optCast;
static int optCC;
static int optArgSub;
static int optCcFnonstd;
static int optIgnoreAsserts;
static int optKillPointers;
static int optCleanStack;
static int optEmergeRRFmt;
static int  optSelfTail;
static int  optUnroll;
static int  optUnrollFactor;
static int  optArithmeticCoalesce;
static int  optMemorySchedule;
static int  optNativeChain;
static int  optNativeLoopChain;

#define OPT_Negate              "no-"
#define OPT_All                 "all"
#define OPT_InlineAll           "inline-all"

#define OPT_MaxQLevel           9
#define OPT_MaxLevel            4
#define OPT_DefaultLevel        1

static int optLevel = OPT_DefaultLevel;

enum optNature {
        OPT_FLAG,
        OPT_FLOAT,
        OPT_INTEGER
};

struct optControl {
        String     name;
        enum optNature  nature;
        int             *pvar;
        int             value[OPT_MaxLevel+1];
        // A level supplies defaults, never an override of an explicit control.
        // Keep this beside the authoritative option, not in command-line order
        // heuristics: library/configuration options and user options share it.
        bool            explicitlySet = false;

        void
        setExplicit(int selected)
        {
                *pvar = selected;
                explicitlySet = true;
        }
};

/******************************************************************************
 *
 * :: Local operations
 *
 *****************************************************************************/

local  void     optSetAllTo             (bool);
local  void     optSetLevel             (int);
extern void     optPrintOpts            (void);
local  void     optSetJFlowLimit        (void);
local  void     optOptimizationsInit    (void);


/*
 * Control Option processing: note that -Qinline-limit and -Qinline-size
 * arguments supplied by the user are multiplied by 100.
 */
struct optControl       optControl[] = {
/* name         nature    pvar                 Q0   Q1    Q2    Q3    Q4. */
{"inline",      OPT_FLAG,  &optInline,        { 0,  0,    1,    1,    1}},
{OPT_InlineAll, OPT_FLAG,  &optInlineAll,     { 0,  0,    0,    1,    1}},
{"inline-limit",OPT_FLOAT, &optInlineLimit,   { 0,  0,  500,  600,  800}},
{"inline-size", OPT_FLOAT, &optInlineRoof,    { 0,  0, 1000, 2000, 4000}},
{"cfold",       OPT_FLAG,  &optConstFold,     { 0,  1,    1,    1,    1}},
{"ffold",       OPT_FLAG,  &optFloatFold,     { 0,  0,    1,    1,    1}},
{"hfold",       OPT_FLAG,  &optHashFold,      { 0,  1,    1,    1,    1}},
{"deadvar",     OPT_FLAG,  &optDeadVar,       { 0,  1,    1,    1,    1}},
{"dassign",     OPT_FLAG,  &optDeadAssign,    { 0,  0,    1,    1,    1}},
{"peep",        OPT_FLAG,  &optPeepHole,      { 0,  1,    1,    1,    1}},
{"cprop",       OPT_FLAG,  &optCopyProp,      { 0,  0,    1,    1,    1}},
{"cse",         OPT_FLAG,  &optCommExp,       { 0,  0,    1,    1,    1}},
{"env",         OPT_FLAG,  &optEnvOpts,       { 0,  0,    1,    1,    1}},
{"emerge",      OPT_FLAG,  &optEnvMerge,      { 0,  0,    1,    1,    1}},
{"emerge-rr",   OPT_FLAG,  &optEmergeRRFmt,   { 0,  0,    1,    1,    1}},
{"flow",        OPT_FLAG,  &optJumpFlow,      { 0,  0,    1,    1,    1}},
{"cast",        OPT_FLAG,  &optCast,          { 0,  0,    1,    1,    1}},
{"cc",          OPT_FLAG,  &optCC,            { 0,  0,    1,    1,    1}},
{"del-assert",  OPT_FLAG,  &optIgnoreAsserts, { 0,  0,    1,    1,    1}},
{"cc-fnonstd",  OPT_FLAG,  &optCcFnonstd,     { 0,  0,    0,    0,    0}},
/* The next three are experimental or future-work */
{"killp",       OPT_FLAG,  &optKillPointers,  { 0,  0,    0,    0,    0}},
{"cstack",      OPT_FLAG,  &optCleanStack,    { 0,  0,    0,    0,    0}},
{"argsub",      OPT_FLAG,  &optArgSub,        { 0,  0,    0,    0,    0}},
{"self-tail",   OPT_FLAG,  &optSelfTail,      { 0,  1,    1,    1,    1}},
// B51: the source/product-matched B50 policy is ordinary Q3 and above.
// Q4 is also the table entry inherited by Q5--Q9 (production release libraries
// use Q5). Q0--Q2 and the ordinary Q1 invocation remain unchanged. These are
// requests, not legality assertions: each pass/backend retains its own proofs
// and portable fallback. Coalescing remains an independent diagnostic control.
{"unroll",      OPT_FLAG,  &optUnroll,        { 0,  0,    0,    1,    1}},
{"unroll-factor",OPT_INTEGER,&optUnrollFactor,{ 4,  4,    4,    8,    8}},
{"arithmetic-coalesce",OPT_FLAG,&optArithmeticCoalesce,{0,0,0,0,0}},
{"memory-schedule",OPT_FLAG,&optMemorySchedule,{0,0,0,1,1}},
{"native-chain",OPT_FLAG,&optNativeChain,{0,0,0,1,1}},
{"native-loop-chain",OPT_FLAG,&optNativeLoopChain,{0,0,0,1,1}},
{ 0 }
};

/* optInlineLimit for            Q5   Q6    Q7     Q8   Q9   */
static int optQInlineLimit[] = {1000, 1400, 1800, 3000,  -1};

/*
 * Set all flags to the given value.
 */
local void
optSetAllTo(bool flag)
{
        int     i;

        for (i = 0; optControl[i].name; i++)
                if (optControl[i].nature == OPT_FLAG)
                        optControl[i].setExplicit(flag);
}

/*
 * Set all flags and control variables to the values suitable for the
 * given optimization level. Individual controls have precedence independent of
 * whether -Q3 precedes or follows them. Repeated levels still select the last
 * level's defaults; repeated explicit controls still select their last value.
 * optSetInit clears provenance between independent compiler invocations.
 */
local void
optSetLevel(int lev)
{
        int     i, index;

        optLevel = lev;
        index = (lev > OPT_MaxLevel ? OPT_MaxLevel : lev);

        for (i = 0; optControl[i].name; i++) {
                if (optControl[i].explicitlySet) continue;
                *optControl[i].pvar = optControl[i].value[index];
                if (optControl[i].pvar == &optInlineLimit && lev > OPT_MaxLevel)
                        optInlineLimit = optQInlineLimit[lev - OPT_MaxLevel - 1];
        }
}

void
optPrintOpts(void)
{
        int i;
        printf("Optimizations selected:\n");
        for (i = 0; optControl[i].name; i++)
                printf("%15s %d\n", optControl[i].name, *optControl[i].pvar);
        printf("%15s %d\n", "musttail", optMustTail);
        printf("%15s %d\n", "scalar-emit", optScalarEmit);
        printf("%15s %d\n", "cfold-new", optNewConstFold);
        printf("%15s %d\n", "peep-new", optNewPeep);
}

void
optSetInit(void)
{
        optScalarEmit = true;
        optNewConstFold = true;
        optNewPeep = true;
        optMustTail = 0;
        for (int i = 0; optControl[i].name; ++i)
                optControl[i].explicitlySet = false;
        optSetLevel(OPT_DefaultLevel);
}

int
optSetStdOptimization(void)
{
        return optSetOptimization("2");
}

void
optSetLoopOption(void)
{
        inlSetGenerators();
}

int
optSetOptimization(String opt)
{
        int     i;
        String s;
        bool    isOn;

        /* LEVELS: -Qn for n in 0..OPT_MaxLevel */
        i = opt[0] - '0';
        if (!opt[1] && 0 <= i && i <= OPT_MaxQLevel) {
                optSetLevel(i);
                return 0;
        }

        /* INTEGERS: -Qxxx=nnn or -Qxxx:nnn */
        for (i = 0; optControl[i].name; i++) {
                if (optControl[i].nature != OPT_FLOAT &&
                    optControl[i].nature != OPT_INTEGER)
                        continue;
                if ((s = strAIsPrefix(optControl[i].name, opt)) == 0) continue;
                if (*s != '=' && *s != ':') continue;

                s += 1;
                if (optControl[i].nature==OPT_INTEGER) {
                        char *end;
                        long value=strtol(s,&end,10);
                        if (*end || (value!=2 && value!=4 && value!=8)) return -1;
                        optControl[i].setExplicit(int(value));
                        return 0;
                }
                optControl[i].setExplicit((int) (100 * atof(s)));
                return 0;
        }

        /* FLAGS: -Qxxx -Qno-xxx ... */
        isOn = true;
        while ((s = strAIsPrefix(OPT_Negate, opt)) != 0) {
                isOn = !isOn;
                opt  = s;
        }

        if (strEqual(opt, "peep-new")) {
                optNewPeep = isOn;
                return 0;
        }
        if (strEqual(opt, "cfold-new")) {
                optNewConstFold = isOn;
                return 0;
        }
        if (strEqual(opt, "scalar-emit")) {
                optScalarEmit = isOn;
                return 0;
        }
        if (strEqual(opt, "musttail")) {
                optMustTail = isOn;
                return 0;
        }
        if (strAEqual(opt, OPT_All)) {
                optSetAllTo(isOn);
                return 0;
        }
        for (i = 0; optControl[i].name; i++) {
                if (!strEqual(opt, optControl[i].name)) continue;
                if (optControl[i].nature != OPT_FLAG) continue;
                optControl[i].setExplicit(isOn);
                // Preserve inline-all's existing prerequisite, including when
                // a lower level is subsequently selected on the command line.
                if (isOn && optControl[i].pvar == &optInlineAll)
                        for (int j = 0; optControl[j].name; ++j)
                                if (optControl[j].pvar == &optInline)
                                        optControl[j].setExplicit(true);
                return 0;
        }

        /* FAILED */
        return -1;
}

Foam
optimizeFoam(Foam foam, FoamOptimizerObserver observer, void *context)
{
        foamRequireBoxProfile(foam);
        if (foamHasNewBuiltins(foam) || optScalarEmit) {
                // Stage 4A's executable profile is shared by all four targets.
                // Check eligibility before unreachable/dead code can disappear;
                // final target lowering retains its independent validation.
                for (const char *backend : {"C99", "interpreter", "CommonLisp", "Scheme"})
                        foamRejectBuiltinExecution(foam, backend);
                if (!foamAudit(foam))
                        comsgFatal(NULL, ALDOR_E_ExplicitMsg, "invalid scalar optimizer input");
                // Saved FOAM has no transient optimizer state. Preserve state
                // already supplied by ordinary source generation.
                foamIter(foam->foamUnit.defs, arg, {
                        Foam prog=(*arg)->foamDef.rhs;
                        if (foamTag(prog)==FOAM_Prog && !foamOptInfo(prog))
                                foamOptInfo(prog)=inlInfoNew(NULL,prog,NULL,false);
                });
        }
        auto entering = [&](const char *pass) {
                if (observer) observer(pass, foam, context);
        };
        // B41.2 opt-in remains independent of -Qall and optimization levels.
        aldor::scalar::Target target{};
        if(optNewConstFold || optNewPeep) target=optScalarTarget();

        auto foldConstants=[&]() {
                entering(optNewConstFold?"cfold-new":"cfold");
                return optNewConstFold
                               ? cfoldNewUnit(foam, optConstFold, optFloatFold,
                                              target)
                               : cfoldUnit(foam, optConstFold, optFloatFold);
        };
        bool    newConsts = false;
        int     i, iters;
        optfDEBUG(optPrintOpts());

        optOptimizationsInit();

        if (optDeadVar)   {
                optfDEBUG(fprintf(dbOut, "Starting deadvar...\n"));
                entering("deadv");
                dvElim(foam);
                DO_DEBUG(stoAudit());
        }
        if (optInline)    {
                optfDEBUG(fprintf(dbOut, "Starting inline...\n"));
                entering("inline");
                inlineUnit(foam, optInlineAll, optInlineLimit, true);
                DO_DEBUG(stoAudit());
        }
        /* Maybe we ought to cprop before cfold? */
        if (optConstFold || optFloatFold) {
                optfDEBUG(fprintf(dbOut, "Starting cfold...\n"));
                newConsts = foldConstants();
                DO_DEBUG(stoAudit());
        }
        while (newConsts && optInline) {
                optfDEBUG(fprintf(dbOut, "Starting expr inline...\n"));
                /* If const folding made new constants, inline them. */
                entering("inline");
                inlineUnit(foam, optInlineAll, optInlineLimit, false);
                newConsts = foldConstants();
                DO_DEBUG(stoAudit());
        }
        if (optHashFold) {
                optfDEBUG(fprintf(dbOut, "Starting hfold...\n"));
                entering("hfold");
                hfoldUnit(foam);
                entering("cprop");
                cpropUnit(foam, false);
                foldConstants();
                DO_DEBUG(stoAudit());
        }
        // Promote typed raw containers before rrfmt lowers Het fields to
        // addressable single-element cells. Keep this under emerge's existing
        // optimization policy; the normal emerge step also handles direct use.
        if (optEnvMerge)
                emPromoteUnit(foam);
        if (optEmergeRRFmt)  {
                optfDEBUG(fprintf(dbOut, "Starting emerge-rr...\n"));
                entering("rrfmt");
                rrUnitEmerge(foam);
                DO_DEBUG(stoAudit());
        }
        if (optEnvMerge)  {
                optfDEBUG(fprintf(dbOut, "Starting emerge...\n"));
                entering("emerg");
                emMergeUnit(foam);
                DO_DEBUG(stoAudit());
        }
        if (optDeadVar)   {
                optfDEBUG(fprintf(dbOut, "Starting deadvar...\n"));
                entering("deadv");
                dvElim(foam);
                DO_DEBUG(stoAudit());
        }
        if (optEnvOpts) {
                optfDEBUG(fprintf(dbOut, "Starting env. opts...\n"));
                entering("env");
                oeUnit(foam);
                DO_DEBUG(stoAudit());
        }
        if (optCast) {
                optfDEBUG(fprintf(dbOut, "Starting retype...\n"));
                entering("retype");
                retypeUnit(foam);
                DO_DEBUG(stoAudit());
        }

        if (optLevel > 5)
                iters = 5;
        else if (optLevel == 0)
                iters = 1;
        else
                iters = optLevel;

        for (i=0; i<iters; i++) {
        optfDEBUG(fprintf(dbOut, "STARTING LOOP (%d)\n", i));

                optfDEBUG(foamWrSExpr(dbOut, foam, int0));
#if 0
                if (optInline)    {
                        optfDEBUG(fprintf(dbOut, "Starting inline...\n"));
                        entering("inline");
                        inlineUnit(foam, optInlineAll, optInlineLimit, true);
                        DO_DEBUG(stoAudit());
                }
#endif
                if (optCopyProp)  {
                        optfDEBUG(fprintf(dbOut, "Starting cprop...\n"));
                        entering("cprop");
                        cpropUnit(foam, i == 0);
                        DO_DEBUG(stoAudit());
                }
                if (optPeepHole)  {
                        optfDEBUG(fprintf(dbOut, "Starting peep...\n"));
                        entering(optNewPeep?"peep-new":"peep");
                        if(optNewPeep)peepNewUnit(foam,optFloatFold,target);
                        else peepUnit(foam,optFloatFold,optNewConstFold?&target:nullptr);
                        DO_DEBUG(stoAudit());
                }
                if (optConstFold || optFloatFold) {
                        optfDEBUG(fprintf(dbOut, "Starting cfold...\n"));
                        newConsts = foldConstants();
                        DO_DEBUG(stoAudit());
                }
                if (optCommExp)  {
                        optfDEBUG(fprintf(dbOut, "Starting cse...\n"));
                        entering("cse");
                        cseUnit(foam);
                        DO_DEBUG(stoAudit());
                }
#if 0
                while (newConsts && optInline) {
                        optfDEBUG(fprintf(dbOut, "Starting expr inline...\n"));
                        /* If const folding made new constants, inline them. */
                        entering("inline");
                        inlineUnit(foam, optInlineAll, optInlineLimit, false);
                        newConsts = foldConstants();
                        DO_DEBUG(stoAudit());
                }
#endif
#if 0
                if (optArgSub)  {
                        optfDEBUG(fprintf(dbOut, "Starting argsub...\n"));
                        argsubUnit(foam);
                        DO_DEBUG(stoAudit());
                }
#endif
                if (optJumpFlow)  {
                        optfDEBUG(fprintf(dbOut, "Starting jflow...\n"));
                        entering("jflow");
                        jflowUnit(foam, optJFlowLimit);
                        DO_DEBUG(stoAudit());
                }
                if (optDeadAssign) {
                        optfDEBUG(fprintf(dbOut, "Starting dead assign...\n"));
                        entering("deada");
                        deadAssign(foam);
                        DO_DEBUG(stoAudit());
                }

                if (optDeadVar)   {
                        optfDEBUG(fprintf(dbOut, "Starting deadvar...\n"));
                        entering("deadv");
                        dvElim(foam);
                        DO_DEBUG(stoAudit());
                }
#if 0
                if (optEnvMerge)  {
                        optfDEBUG(fprintf(dbOut, "Starting emerge...\n"));
                        entering("emerg");
                        emMergeUnit(foam);
                        DO_DEBUG(stoAudit());
                }
#endif
        }

        if (optEnvOpts) {
                optfDEBUG(fprintf(dbOut, "Starting env. opts...\n"));
                entering("env");
                oeUnit(foam);
                DO_DEBUG(stoAudit());
        }

        if (optPeepHole)  {
                optfDEBUG(fprintf(dbOut, "Starting peep...\n"));
                entering(optNewPeep?"peep-new":"peep");
                if(optNewPeep)peepNewUnit(foam,optFloatFold,target);
                else peepUnit(foam,optFloatFold,optNewConstFold?&target:nullptr);
                DO_DEBUG(stoAudit());
        }

        // The final peep can consume constants made after the last CFG round.
        // Reuse pending flags: unchanged programs do not rebuild their graphs.
        if ((optNewConstFold || optNewPeep) && optPeepHole && optJumpFlow) {
                entering("jflow");
                jflowUnit(foam,optJFlowLimit);
                DO_DEBUG(stoAudit());
        }

        optfDEBUG(fprintf(dbOut, "(Starting patchUnit...)\n"));

        entering("patch");
        fpPatchUnit(foam);

        /*
        * inlSetAfterInline turns on checking for domainGetExport
        * when using -W runtime.
        */
        inlSetAfterInline();

        if (optInline) {
                optfDEBUG(fprintf(dbOut, "(Starting unitInfoRefresh...)\n"));
                entering("summary");
                inuUnitInfoRefresh(foam);
        }

        /* Remove any nested CCalls, etc */
        /*flattenUnit(foam);*/

        optfDEBUG(fprintf(dbOut, "Optimizations finished.\n"));

        if (optSelfTail) {
                entering("selftail");
                selfTailUnit(foam);
        }

        // B41.5: inlining and optimizer synthesis may introduce legacy calls
        // after initial source generation. Lower them once with the same proofs.
        // This is not another optimization iteration and never changes the ABI.
        if (optScalarEmit) {
                entering("scalar-emit");
                foam = foamEmitScalarOps(foam, optScalarTarget());
        }

        if (optNativeChain) {
                entering("native-chain");
                chainUnit(foam, optScalarTarget());
        }
        foamAuditAll(foam, 0xffff);

        assert(foamAudit(foam));

        foamRequireBoxProfile(foam);
        return foam;
}

// Code expansion belongs after the separately compiled inlining boundary.
// Publishing expanded bodies in AO makes a consumer spend its inlining budget
// on duplicated loop statements, preventing otherwise ordinary aggregate
// elimination. Keep the mathematical program compact and expand the backend's
// private copy, just before native scheduling. This does not change legality,
// the selected factor or the caller's inlining limits.
Foam
optimizeFoamForC(Foam input)
{
        if ((!optUnroll && !optArithmeticCoalesce) ||
            !foamHasNewBuiltins(input))
                return input;

        Foam foam = foamCopy(input);
        Foam definitions = foam->foamUnit.defs;
        // foamCopy preserves optimizer pointers. A backend copy needs its own
        // worklists/graphs; updating the shared ones would mutate saved FOAM.
        for (int n = 0; n < foamArgc(definitions); ++n) {
                Foam program = definitions->foamDDef.argv[n]->foamDef.rhs;
                if (foamTag(program) == FOAM_Prog)
                        foamOptInfo(program) =
                                inlInfoNew(nullptr, program, nullptr, false);
        }
        auto target = optScalarTarget();
        if (optNativeChain)
                chainStripUnit(foam);
        bool expanded=optUnroll && unrollUnit(foam,optUnrollFactor,target);
        bool coalesced=optArithmeticCoalesce && coalesceUnit(foam,target);
        if (expanded || coalesced) {
                cpropUnit(foam, false);
                if (optConstFold) {
                        if (optNewConstFold)
                                cfoldNewUnit(foam, optConstFold, optFloatFold,
                                             target);
                        else
                                cfoldUnit(foam, optConstFold, optFloatFold);
                }
                if (optDeadAssign)
                        deadAssign(foam);
                if (optJumpFlow)
                        jflowUnit(foam, optJFlowLimit);
                fpPatchUnit(foam);
        }
        // Copies acquire fresh procedure-local IDs only after duplication and
        // cleanup. Existing annotations never certify the copied recurrence.
        if (optNativeChain)
                chainUnit(foam, target);
        foamAuditAll(foam, 0xffff);
        assert(foamAudit(foam));
        return foam;
}

/* This seems reasonable. Note: assumes that with -Q3 limit=600 */
local void
optSetJFlowLimit(void)
{
        if (optInlineLimit > -1)
                optJFlowLimit = optInlineLimit / 20;
        else
                optJFlowLimit = 30000;
}

bool
optIsCcOptimizeWanted(void)
{
        return optCC;
}

bool
optIsCcFNonStdWanted(void)
{
        return optCcFnonstd;
}

bool
optIsFloatFoldWanted(void)
{
  return optFloatFold;
}

bool
optIsIgnoreAssertsWanted(void)
{
        return optIgnoreAsserts;
}

bool
optIsDeadVarWanted(void)
{
        return optDeadVar;
}

bool
optIsKillPointersWanted(void)
{
        return optKillPointers;
}

bool
optIsCleanStackWanted(void)
{
        return optCleanStack;
}

bool
optIsMaxLevel(void)
{
        return optLevel == OPT_MaxQLevel;
}

/* Put here a every call needed to initialize an optimization. */
local void
optOptimizationsInit()
{
        dvInit();
        optSetJFlowLimit();
}

bool
optIsSelfTailWanted(void)
{
        return optSelfTail;
}
bool
optIsMustTailWanted(void)
{
        return optMustTail;
}

// Explicit opt-in; Q-level changes must not silently enable or disable it.
bool
optIsScalarEmitWanted(void)
{
        return optScalarEmit;
}

bool
optIsNewConstantFolderWanted(void)
{
        return optNewConstFold;
}

// B41.4: selected-target facts shared with the direct retyping entry.
aldor::scalar::Target
optScalarTarget(void)
{
        auto width = [](const char *key) {
                MutString value = compCfgLookupTargetString(key);
                unsigned  result = 0;
                if (value) {
                        for (unsigned w : {16u, 32u, 64u, 128u})
                                if (strEqual(value, std::to_string(w).c_str()))
                                        result = w;
                        strFree(value);
                }
                return result;
        };
        aldor::scalar::Target target{
                width("foam-word-bits"),
                width("foam-sint-bits"),
                compCfgLookupTargetBoolean("foam-char-ascii"),
                width("foam-float-bits"),
                width("foam-pointer-bits"),
                width("foam-box-bits")};
        MutString representation =
                compCfgLookupTargetString("foam-box-representation");
        if (representation) {
                if (strEqual(representation, "native"))
                        target.boxRepresentation = FOAM_BOX_REP;
                else if (strEqual(representation, "LoBox"))
                        target.boxRepresentation = FOAM_BOX_LOBOX;
                else if (strEqual(representation, "NanBox"))
                        target.boxRepresentation = FOAM_BOX_NANBOX;
                strFree(representation);
        }
        return target;
}
bool
optIsNewPeepholeWanted(void)
{
        return optNewPeep;
}

bool
optIsMemoryScheduleWanted(void)
{
        return optMemorySchedule;
}
bool
optIsNativeChainWanted(void)
{
        return optNativeChain;
}
bool
optIsNativeLoopChainWanted(void)
{
        return optNativeLoopChain;
}
bool
optIsArithmeticCoalesceWanted(void)
{
        return optArithmeticCoalesce;
}
