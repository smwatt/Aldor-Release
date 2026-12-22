/*****************************************************************************
 *
 * of_unroll.h: Counted-loop expansion; see of_unroll.cpp for legality and
 * pipeline placement.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// Counted-loop expansion; see of_unroll.cpp for legality and pipeline placement.
// Copyright (C) 2026 Stephen M. Watt. Apache-2.0; see legal/LICENSE.
#ifndef ALDOR_OF_UNROLL_H
#define ALDOR_OF_UNROLL_H
#include "foam.h"
#include "loops.h"
extern bool unrollUnit(Foam, unsigned, const aldor::scalar::Target &);
// Duplicate exactly the first test/body of a two-block natural loop. This
// preserves ordinary sequential semantics without arithmetic or alias proofs;
// the caller separately decides profitability and any native-state applicability.
extern bool peelFirstIteration(Loop);

// Query the actual three-block control shape produced by this pass. Keeping
// this description beside its constructor lets late native scheduling reuse
// the original distance/overflow proof instead of guessing induction facts.
struct UnrolledRegion {
        BBlock   header{}, distance{}, body{};
        Foam     induction{}, limit{}, remaining{};
        unsigned factor{}, widthCode{};
};
extern bool unrollRegion(Loop, Foam, const aldor::scalar::Target &,
                         UnrolledRegion &);
#endif
