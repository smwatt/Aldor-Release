/*****************************************************************************
 *
 * optfoam.h: Foam-to-foam optimizaion.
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

#ifndef _OPTFOAM_H_
#define _OPTFOAM_H_

# include "axlobs.h"


extern void     optSetInit              (void);
extern int      optSetOptimization      (String);
extern int      optSetStdOptimization   (void);
extern void     optSetLoopOption        (void);

extern bool     optIsCcOptimizeWanted   (void);
extern bool     optIsCcFNonStdWanted    (void);
extern bool     optIsFloatFoldWanted    (void);
extern bool     optIsDeadVarWanted      (void);
extern bool     optIsSelfTailWanted     (void);
extern bool     optIsMustTailWanted     (void);
extern bool     optIsScalarEmitWanted   (void);
namespace aldor::scalar { struct Target; }
extern bool     optIsNewConstantFolderWanted(void);
extern bool     optIsNewPeepholeWanted(void);
extern bool     optIsMemoryScheduleWanted(void);
extern bool     optIsNativeChainWanted(void);
extern bool     optIsNativeLoopChainWanted(void);
extern bool     optIsArithmeticCoalesceWanted(void);
extern aldor::scalar::Target optScalarTarget(void);
extern bool     optIsMaxLevel           (void);
extern bool     optIsIgnoreAssertsWanted(void);
extern bool     optIsKillPointersWanted (void);
extern bool     optIsCleanStackWanted   (void);

/* Internal compile-time observer, also used by direct pass acceptance. */
typedef void (*FoamOptimizerObserver)(const char *, Foam, void *);
extern Foam     optimizeFoam            (Foam, FoamOptimizerObserver = nullptr, void * = nullptr);
extern Foam     optimizeFoamForC        (Foam);

#define OPT_CPROP               (1 << 0)
#define OPT_JFLOW               (1 << 1)
#define OPT_CSE                 (1 << 2)
#define OPT_DEADV               (1 << 3)
#define OPT_PEEP                (1 << 4)
#define OPT_CAST                (1 << 5)

#define optIsCPropPending(prog) (foamOptInfo(prog)->optMask & OPT_CPROP)
#define optIsJFlowPending(prog) (foamOptInfo(prog)->optMask & OPT_JFLOW)
#define optIsCsePending(prog)   (foamOptInfo(prog)->optMask & OPT_CSE)
#define optIsDeadvPending(prog) (foamOptInfo(prog)->optMask & OPT_DEADV)
#define optIsPeepPending(prog)  (foamOptInfo(prog)->optMask & OPT_PEEP)
#define optIsCastPending(prog)  (foamOptInfo(prog)->optMask & OPT_CAST)

#define optSetCPropPending(prog) (foamOptInfo(prog)->optMask |= OPT_CPROP)
#define optSetJFlowPending(prog) (foamOptInfo(prog)->optMask |= OPT_JFLOW)
#define optSetCsePending(prog)   (foamOptInfo(prog)->optMask |= OPT_CSE)
#define optSetDeadvPending(prog) (foamOptInfo(prog)->optMask |= OPT_DEADV)
#define optSetPeepPending(prog)  (foamOptInfo(prog)->optMask |= OPT_PEEP)
#define optSetCastPending(prog)  (foamOptInfo(prog)->optMask |= OPT_CAST)

#define optResetCPropPending(prog) (foamOptInfo(prog)->optMask &= ~OPT_CPROP)
#define optResetJFlowPending(prog) (foamOptInfo(prog)->optMask &= ~OPT_JFLOW)
#define optResetCsePending(prog)   (foamOptInfo(prog)->optMask &= ~OPT_CSE)
#define optResetDeadvPending(prog) (foamOptInfo(prog)->optMask &= ~OPT_DEADV)
#define optResetPeepPending(prog)  (foamOptInfo(prog)->optMask &= ~OPT_PEEP)
#define optResetCastPending(prog)  (foamOptInfo(prog)->optMask &= ~OPT_CAST)

#endif /* !_OPTFOAM_H_ */
