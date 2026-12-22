-------------------------- alg_rring.as ----------------------------------
-- Copyright (c) Manuel Bronstein 2004
-- Copyright (c) INRIA 2004, Version 1.1.0
-- Logiciel libalgebra (c) INRIA 2004, dans sa version 1.1.0
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: RRing: Manuel Bronstein; 17/11/2004; created.
+++: RRing R is the category of R-rings, i.e. rings that are also R-modules.
+++:
+++: $R$ denotes the coefficient ring.
define RRing(R:Ring):Category == Join(Ring, Module R, LinearArithmeticType R);

