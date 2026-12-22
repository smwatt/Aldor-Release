-------------------------- sit_algebra.as ----------------------------------
-- Copyright (c) Manuel Bronstein 2000
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: Algebra: Manuel Bronstein; 14/2/2000; created.
+++: Algebra R is the category of algebras over R, i.e. R-rings such that $R \cdot 1$
+++: is included in the center (in other word, multiplication by R is bilinear).
+++:
+++: $R$ denotes the coefficient ring.
define Algebra(R:Ring):Category == RRing(R) with {};

