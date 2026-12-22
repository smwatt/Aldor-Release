/*****************************************************************************
 *
 * of_chain.h: Shared value-flow proof and advisory hint publication for
 * threaded builtins.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// Shared value-flow proof and advisory hint publication for threaded builtins.
// Copyright (C) 2026 Stephen M. Watt. Apache-2.0; see legal/LICENSE.
#ifndef ALDOR_OF_CHAIN_H
#define ALDOR_OF_CHAIN_H
#include "foam.h"
#include "foamop.h"
#include <map>

struct FoamChainOperation {
        Foam                     statement{}, call{}, outputs{};
        const FoamChainMetadata &metadata() const;
        Foam                     input() const;
        Foam                     state() const;
};
// One resolved-signature authority for native scheduling and C composition.
// This is not an instruction IR: it records the existing builtin's mathematical
// payload/state distinction. Target fragments still decide native availability.
struct FoamChainShape {
        FoamChainNative native = FoamChainNative::None;
        FoamTag         payload = FOAM_NOp, state = FOAM_NOp;
        bool            product = false;
};
extern bool foamChainShape(const FoamOpInfo &, FoamChainShape &);
// Initial register arithmetic candidates, independent of pointer/index width.
// Subword carries and wider values retain their ordinary portable realization.
inline unsigned
foamNativeArithmeticWidth(FoamTag type)
{
        unsigned width = foamFixedBitWidth(type);
        return width == 32 || width == 64 ? width : 0;
}
using FoamChainTrees = StoRootVector<Foam>;
struct FoamChainNodeLess {
        bool
        operator()(Foam a, Foam b) const
        {
                return std::less<void *>{}(a.asPointer(), b.asPointer());
        }
};
struct FoamChainUseLess {
        bool
        operator()(const std::pair<Foam, AInt> &a,
                   const std::pair<Foam, AInt> &b) const
        {
                return a.first == b.first
                               ? a.second < b.second
                               : FoamChainNodeLess{}(a.first, b.first);
        }
};
// Requires the existing use-def lists to remain attached until this proof has
// finished. Used by width coalescing as well as hint discovery; neither owns a
// private definition of single-use threaded identity or transparent copies.
class FoamChainUseDef {
        using Key = std::pair<Foam, AInt>;
        std::map<Key, unsigned, FoamChainUseLess,
                 StoRootAllocator<std::pair<const Key, unsigned>>>
                              uses;
        Foam                  program, formats;
        aldor::scalar::Target target;
        void                  reads(Foam);
        Foam                  reference(Foam) const;
        FoamChainUseDef(Foam, Foam, const aldor::scalar::Target &);

      public:
        FoamChainUseDef(FlowGraph, Foam, const aldor::scalar::Target &);
        // Flag composition needs a single-use result; cached exact operations
        // may additionally retain publicly observed mathematical results.
        bool        origin(Foam, FoamChainOperation &, FoamChainTrees &,
                           bool singleUse = true) const;
        static bool operation(Foam, FoamChainOperation &);
        // A region's final local definition needs copy-out when any reaching
        // read is outside its suffix, including next-iteration reads before it.
        bool liveOutsideSuffix(Foam, AInt, Foam, unsigned) const;
};
// Backend-local auxiliary state, derived from ordinary mathematical operations.
// There is no FOAM state token, extra mathematical operand/result or physical
// state type. Compatible selectors append only portable identity/position data.
struct NativeChainCall {
        unsigned slot{}, facts{};
        Foam     program{};
};
struct NativeChainPlans {
        using Map = std::map<
                Foam, NativeChainCall, FoamChainNodeLess,
                StoRootAllocator<std::pair<const Foam, NativeChainCall>>>;
        Map  calls;
        void build(Foam, const aldor::scalar::Target &, bool,
                   unsigned firstId = 1);
        void copied(Foam, Foam);
        void forget(Foam);
        const NativeChainCall *
        find(Foam program, Foam call) const
        {
                auto i = calls.find(call);
                return i == calls.end() || i->second.program != program
                               ? nullptr
                               : &i->second;
        }
};
extern void chainStripUnit(Foam);
extern bool chainUnit(Foam, const aldor::scalar::Target &);
extern bool chainProg(Foam, Foam, const aldor::scalar::Target &);
// C-only scheduling changes order after AO optimization. Recompute hints in its
// private straight-line branch using exactly the same dependency proof.
extern bool     chainIdentity(Foam, unsigned &, unsigned &);
extern unsigned chainNextId(Foam);
extern void     chainSequence(Foam, Foam, Foam *, const aldor::scalar::Target &,
                              unsigned &);
#endif
