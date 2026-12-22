----------------------------- sit_pable.as ----------------------------------
--
-- Expression Tree Arithmetic Interpreters
--
-- Copyright (c) Manuel Bronstein 1999
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-----------------------------------------------------------------------------

#include "algebra"
#include "algebrauid"

macro {
	TREE	== ExpressionTree;
	LEAF	== ExpressionTreeLeaf;
}


-- Historical documentation: Parsable: Manuel Bronstein; 30/08/99; created.
+++: Types that convert expression trees into themselves whenever possible.
define Parsable: Category == InputType with {
	+++: Returns the value of the expression tree in this type when evaluation is possible.
	eval:	TREE -> Partial %;
	+++: Returns the value of the leaf in this type when evaluation is possible.
	eval:	LEAF -> Partial %;
	+++: Returns the value of $op(e_1,…,e_n)$ in this type when evaluation is
	+++: possible; $op$ is an operator code from include/algebrauid.as.
	eval:	(MachineInteger, List TREE) -> Partial %;
	default {
		eval(t:TREE):Partial % == {
			TRACE("parsable::eval ", t);
			leaf? t => eval leaf t;
			evalOp t;
		}

		local evalOp(t:TREE):Partial % == {
			import from Boolean;
			TRACE("parsable::evalOp ", t);
			assert(~leaf? t);
			eval(uniqueId$operator(t), arguments t);
		}

		<< (port:TextReader):% == {
			import from InfixExpressionParser;
			import from Partial TREE, Partial %;
			retract eval retract parse! parser port;
		}
	}
}
