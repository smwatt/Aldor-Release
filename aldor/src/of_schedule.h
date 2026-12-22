/*****************************************************************************
 *
 * of_schedule.h: Native scheduling plans: FOAM dataflow, C-owned
 * address/layout guards.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// Native scheduling plans: FOAM dataflow, C-owned address/layout guards.
// Copyright (C) 2026 Stephen M. Watt. Apache-2.0; see legal/LICENSE.
#ifndef ALDOR_OF_SCHEDULE_H
#define ALDOR_OF_SCHEDULE_H
#include "foam.h"
#include "foamop.h"
struct ScheduleGuard {
        Foam destination{}, source{};
        // A record field or invariant array scalar has a one-element source
        // extent; a varying stream covers the complete remaining prefix.
        bool sourceMetadata = false, allowExact = false;
};
// A private native realization of an ordinary counted loop, never an AO/FOAM
// operation. Addresses are expanded first-element lvalues; GenC owns layouts.
// Existing scheduling guards apply to the complete remaining prefix.
struct ScheduledChainLoop {
        Foam a{}, b{}, destination{}, induction{}, carry{}, multiplier{};
        FoamChainNative native = FoamChainNative::None;
        FoamTag         payload = FOAM_NOp;
};
struct ScheduledRegion {
        Foam program{}, first{}, original{}, ordered{}, remaining{},
                invariants{};
        StoRootVector<ScheduleGuard> guards;
        ScheduledChainLoop           loop;
        AInt                         initialized = -1, safe = -1;
        unsigned                     factor = 0;
};
struct NativeSchedules {
        StoRootVector<ScheduledRegion> regions;
        const ScheduledRegion *
        find(Foam program, Foam first) const
        {
                for (const auto &region : regions)
                        if (region.program == program && region.first == first)
                                return &region;
                return nullptr;
        }
};
// Called on a private C-emission copy; never changes AO or hosted output.
extern void scheduleNativeUnit(Foam, const aldor::scalar::Target &, bool,
                               NativeSchedules &, bool chains = false,
                               bool loopChains = false);
#endif
