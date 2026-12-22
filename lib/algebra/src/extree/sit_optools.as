-------------------------- sit_optools.as --------------------------
--
-- Tools for generic operator methods
--
-- Copyright (c) Manuel Bronstein 1994
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1994-97
-----------------------------------------------------------------------------

#include "algebra"


macro {
	TEXT	== TextWriter;
	TREE 	== ExpressionTree;
}

-- Historical documentation: ExpressionTreeOperatorTools: Manuel Bronstein; 21/11/94;
-- created.
+++: ExpressionTreeOperatorTools provides utilities that make it simpler to write new
+++: operator types.
ExpressionTreeOperatorTools: with {
	+++: Writes $farg(t_1)~op~\dots~op~farg(t_n)$ to $p$, calling $farg$ on each
	+++: argument, and calling $paren?$ to decide whether to parenthetize each argument.
	+++: Uses $left$ and $right$, which default to ``('' and ``)'' when
	+++: parenthetizing.
	+++:
	+++: See prefix.
	+++:
	+++: $p$ denotes the port to write to. [$t_1,\dots,t_n$] denote the arguments of
	+++: the operator. ${paren?}$ denotes the parenthetization function. ${farg}$
	+++: denotes the function for the arguments. ${op}$ denotes the infix symbol.
	+++: ${left}$ denotes the left parenthesis (optional). ${right}$ denotes the
	+++: right parenthesis (optional).
	infix: (TEXT, List TREE, TREE -> Boolean, (TEXT, TREE) -> TEXT,
		String, lp:String == "(", rp:String == ")") -> TEXT;
	+++: Writes $(s t_1 … t_n)$ to $p$, where each $t_i$ is written in Lisp
	+++: format.
	+++:
	+++: $p$ denotes the port to write to. $s$ denotes a Lisp operator name.
	+++: [$t_1,…,t_n$] denote the arguments of the operator.
	lisp: (TEXT, String, List TREE) -> TEXT;
	+++: Writes a unary prefix application to the output port. Calls the argument writer and
	+++: uses the parenthesization predicate to decide whether the argument needs
	+++: parentheses.
	+++:
	+++: See infix.
	prefix: (TEXT, TREE, TREE -> Boolean, (TEXT, TREE) -> TEXT,
		String, lp:String == "(", rp:String == ")") -> TEXT;
	+++: Writes $op(farg(t_1),…,farg(t_n))$ to the output port, calling the argument
	+++: writer on each argument. The optional delimiters control the surrounding
	+++: parentheses.
	prefix: (TEXT, List TREE, (TEXT, TREE) -> TEXT,
		String, lp:String == "(", rp:String == ")") -> TEXT;
} == add {
	import from MachineInteger;

	local alwaysTrue(t:TREE):Boolean == true;

        prefix(p:TEXT, t:TREE, par?:TREE -> Boolean, f:(TEXT,TREE) -> TEXT,
		op:String, lp:String, rp:String):TEXT == {
			p := p << op;
			paren? := par? t;
			if paren? then p := p << lp;
			p := f(p, t);
			paren? => p << rp;
			p;
	}

        prefix(p:TEXT, l:List TREE, f:(TEXT,TREE) -> TEXT,
		op:String, lp:String, rp:String):TEXT == {
			p := p << op << lp;
			for t in l for i in #l.. by -1 repeat {
				p := f(p, t);
				if i > 1 then p := p << ",";
			}
			p << rp;
	}

        infix(p:TEXT, l:List TREE, par?:TREE -> Boolean, f:(TEXT,TREE) -> TEXT,
		op:String, lp:String, rp:String):TEXT == {
			empty? l => p;
			empty? rest l => f(p, first l);
			paren? := par? first l;
			if paren? then p := p << lp;
			p := f(p, first l);
			for t in rest l repeat {
				if paren? then p := p << rp;
				p := p << op;
				paren? := par? t;
				if paren? then p := p << lp;
				p := f(p, t);
			}
			paren? => p << rp;
			p;
	}

	lisp(p:TEXT, s:String, l:List TREE):TEXT == {
		import from TREE;
		p := p << "(" << s;
		for arg in l repeat p := lisp(p << " ", arg);
		p << ")";
	}
}
