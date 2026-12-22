----------------------- sit_parser.as ---------------------------------
--
-- Parser Category
--
-- Copyright (c) Niklaus Mannhart 1995
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it ©INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1995-97
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: Parser: Niklaus Mannhart; 25/03/96; created.
-- Historical documentation: Parser: Manuel Bronstein; 25/09/96; turned into a category.
-- Historical documentation: ParserReader: Niklaus Mannhart; 25/03/96; created.
-- Historical documentation: ParserReader: Manuel Bronstein; 25/09/96; turned into a
-- category.
+++: Parser is the category for parser objects.
define Parser: Category == with {
	+++: Returns true if the input is finished, false otherwise.
	+++:
	+++: $p$ denotes a parser.
	eof?:	      % -> Boolean;
	+++: Returns the code for the last parsing error.
	+++:
	+++: $p$ denotes a parser.
	lastError:    % -> MachineInteger;
	+++: Returns either an expression tree for the next parsed expression, or failed in case
	+++: of error or end of input.
	+++:
	+++: See lastError(%).
	+++:
	+++: $p$ denotes a parser.
	parse!:       % -> Partial ExpressionTree;
};


+++: ParserReader is the category for parser objects that parse text readers.
define ParserReader: Category == Parser with {
	+++: Returns a parser that takes its input on r.
	+++:
	+++: $r$ denotes the input stream to parse.
	parser:	TextReader -> %;
}
