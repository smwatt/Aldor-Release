----------------------------- sit_saexcpt.as --------------------------------
-- Copyright (c) Manuel Bronstein 1999
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it ©INRIA 1999, dans sa version 0.1.12
-----------------------------------------------------------------------------

#include "algebra"

-- Historical documentation: ReducibleModulusException: Manuel Bronstein; 15/11/99;
-- created.
-- Historical documentation: ReducibleModulusExceptionType: Manuel Bronstein; 15/11/99;
-- created.
+++: ReducibleModulusException(R, m, a) is an exception type thrown by inversion modulo a
+++: reducible element of R.
+++:
+++: $m$ denotes the modulus. $a$ denotes a
+++: proper factor of $m$.
ReducibleModulusException(R:CommutativeRing, m:R, a:R):
	ReducibleModulusExceptionType R == add {
		modulus:R == m;
		factor:R == a;
}

+++: ReducibleModulusExceptionType R is the category of exceptions thrown by inversion
+++: modulo a reducible element of R. The constants modulus and factor contain the
+++: modulus and a proper factor respectively.
define ReducibleModulusExceptionType(R:CommutativeRing):Category == with {
	modulus: R;
	factor: R;
}

