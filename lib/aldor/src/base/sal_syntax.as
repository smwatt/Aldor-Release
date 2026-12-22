---------------------------- sal_syntax.as ---------------------------------
--
-- This file defines the syntax exception to be thrown by << on a TextReader
--
-- Copyright (c) Manuel Bronstein 2001
-- Copyright (c) INRIA 2001
-- Logiciel Salli ©INRIA 2001
-----------------------------------------------------------------------------

#include "aldor"

-- Historical documentation: SyntaxException: Manuel Bronstein; 23/4/2001; created.
-- Historical documentation: SyntaxExceptionType: Manuel Bronstein; 23/4/2001; created.
+++: SyntaxException is an exception type thrown by read operations from
+++: a TextReader.
+++:
+++: ~~~aldor
+++: throw SyntaxException
+++: try ... catch E in { E has SyntaxExceptionType => ... }
+++: ~~~
SyntaxException: SyntaxExceptionType == add;

+++: SyntaxExceptionType is the category of exceptions thrown by read operations
+++: from a TextReader.
define SyntaxExceptionType:Category == with;

