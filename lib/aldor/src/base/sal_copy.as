------------------------------- sal_copy.as ----------------------------------
--
-- Types that have a copy function
--
-- Copyright (c) Manuel Bronstein 1999
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"


-- Historical documentation: Manuel Bronstein, 24/3/99, created.
+++: Types whose objects can be copied.
define CopyableType: Category == with {
	copy: % -> %;
	++: Returns a copy of the argument.
	++: Use this before applying in-place operations to a parameter.
	copy!: (%, %) -> %;
	++: copy!(x, y) returns a copy of y, where the storage used by x is allowed
	++: to be destroyed or reused, so x is lost after this call.
	++: The call copy!(x, y) may cause x to be destroyed, so do not use it unless
	++: x has been locally allocated, and is guaranteed not to share space
	++: with other elements. Some functions are not necessarily copying their
	++: arguments and can thus create memory aliases.
	default copy!(a:%, b:%):% == copy b;
}
