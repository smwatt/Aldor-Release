-- Copyright (c) 1990-2007 Aldor Software Organization Ltd (Aldor.org).
--> testcomp
--> testgen c

#include "axllib.as"
#pile

import from Machine;

import
	forn0GetEnvBorrowed: BArr -> BPtr;
	forn0Puts: BPtr -> BSInt;
from Foreign C "forn0c.h"

import
	CONS: (Pointer, Pointer) -> Pointer
	CAR:  Pointer -> Pointer
	CDR:  Pointer -> Pointer
from Foreign Lisp

-- The environment owns value; use it immediately and never make it a String.
showEnv(s: String): String ==
	value: BPtr := forn0GetEnvBorrowed data s;
	if not (nil?(value)::Boolean) then forn0Puts value;
	s

CONS
CAR
CDR
