------------------------------   sit_OPnoteq.as   ------------------------------
-- Copyright (c) Marco Codutti 1995
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it ©INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1995-97
-----------------------------------------------------------------------------

#include "algebra"
#include "algebrauid"

macro {
	TEXT == TextWriter;
	TREE == ExpressionTree;
	SI   == MachineInteger;

	NOTYET(a,b) == p << a << " output for " << b << " not yet implemented.";
}


-- Historical documentation: ExpressionTreeNotEqual: Marco Codutti; 12 June 95; created.
+++: ExpressionTreeNotEqual is the not equal operator for expression trees.
+++:
+++: The following functions are not yet implemented and produce dummy results : C,
+++: fortran.
ExpressionTreeNotEqual: ExpressionTreeOperator == add
{
	import from String, TREE;

	name:Symbol             == -"~=";
	arity:SI                == 2;
	uniqueId:SI             == UID__NOTEQUAL;
	texParen?(p:SI):Boolean == true;

	aldor  (p:TEXT, l:List TREE): TEXT == INFIX2(aldor,p,l,"~=");
	axiom   (p:TEXT, l:List TREE): TEXT == INFIX2(axiom,p,l,"~=");
	C       (p:TEXT, l:List TREE): TEXT == NOTYET("C","~=");
	fortran (p:TEXT, l:List TREE): TEXT == NOTYET("fortran","~=");
	lisp    (p:TEXT, l:List TREE): TEXT == NOTYET("lisp","~=");
	maple   (p:TEXT, l:List TREE): TEXT == INFIX2(maple,p,l,"<>");
	tex     (p:TEXT, l:List TREE): TEXT == INFIX2(tex,p,l,"\ne ");
	infix   (p:TEXT, l:List TREE): TEXT == INFIX2(infix,p,l," ~= ");
}
