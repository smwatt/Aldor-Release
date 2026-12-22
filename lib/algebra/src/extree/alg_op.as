------------------------------- alg_op.as ----------------------------------
-- Copyright Swiss Federal Polytechnic Institute Zurich, 1994
--
-- This type must be included inside "sit_extree.as" to be compiled,
-- but is in a separate file for documentation purposes.


macro {
	Z	== MachineInteger;
	OP	== ExpressionTreeOperator;
	TEXT	== TextWriter;
	TREE	== ExpressionTree;
}

-- Historical documentation: ExpressionTreeOperator: Manuel Bronstein; 21/11/94; created.
-- Historical documentation: ExpressionTreeOperator: Manuel Bronstein; 23/6/2003; added
-- infix.
+++: Operators for expression trees.
define ExpressionTreeOperator: Category == with {
	+++: Writes the operator applied to the given arguments to the given writer in Aldor
	+++: notation.
	aldor:		(TEXT, List TREE) -> TEXT;
	+++: Writes the operator applied to the given arguments to the given writer in Axiom
	+++: notation.
	axiom:		(TEXT, List TREE) -> TEXT;
	+++: Writes the operator applied to the given arguments to the given writer in C
	+++: notation.
	C:		(TEXT, List TREE) -> TEXT;
	+++: Writes the operator applied to the given arguments to the given writer in Fortran
	+++: notation.
	fortran:	(TEXT, List TREE) -> TEXT;
	+++: Writes the operator applied to the given arguments to the given writer in infix
	+++: notation.
	infix:		(TEXT, List TREE) -> TEXT;
	+++: Writes the operator applied to the given arguments to the given writer in Lisp
	+++: notation.
	lisp:		(TEXT, List TREE) -> TEXT;
	+++: Writes the operator applied to the given arguments to the given writer in Maple
	+++: notation.
	maple:		(TEXT, List TREE) -> TEXT;
	+++: Writes the operator applied to the given arguments to the given writer in TeX
	+++: notation.
	tex:		(TEXT, List TREE) -> TEXT;
	+++: Returns $-1$ if this operator can be applied to any number of arguments,
	+++: $n ≥ 0$ if this operator can be applied to exactly $n$ arguments.
	arity:		Z;
	+++: Returns the name of this operator.
	name:		Symbol;
	+++: Returns true if an expression tree with this operator as root should be
	+++: parenthetized when appearing as argument of an operator of precedence prec, false
	+++: otherwise.
	+++:
	+++: Arguments: $prec$: an operator precedence.
	texParen?:	Z -> Boolean;
	+++: Returns an integer key which is associated to this operator only. This is used for
	+++: testing whether two operators are equal.
	uniqueId:	Z;
	default {
		infix(p:TEXT, l:List TREE):TEXT == {
			import from TREE, String, Symbol;
			p := p << name << "(";
			for arg in l repeat p := infix(p << " ", arg);
			p << ")";
		}

		lisp(p:TEXT, l:List TREE):TEXT == {
			import from TREE, String, Symbol;
			p := p << "(" << name;
			for arg in l repeat p := lisp(p << " ", arg);
			p << ")";
		}
	}
}

