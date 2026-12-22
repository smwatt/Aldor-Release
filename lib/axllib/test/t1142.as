--> testgen c -O 

-- Historically the inliner required omitting -Wcheck; the focused gate now
-- checks both modes. The two operator getters deliberately return a domain
-- stored in a record: constant-hash advisories are expected, and no such
-- value is used as a dependent type in this generation regression.

#include "axllib"

macro {
	Z	== SingleInteger;
	OP	== ExpressionTreeOperator;
	TEXT	== TextWriter;
	TREE	== ExpressionTree;
}

ExpressionTreeOperator: Category == with { uniqueId: Z; }

ExpressionTreeLeaf: BasicType with { leaf: Integer -> %; } == add {
	Rep == Integer;
	import from Rep;
	sample:%			== leaf(1@Integer);
	leaf(n:Integer):%		== per n;
	(p:TEXT) << (l:%):TEXT		== p;
	(a:%) = (b:%):Boolean		== false;
}

ExpressionTree: BasicType with {
	leaf:		% -> ExpressionTreeLeaf;
	leaf?:		% -> Boolean;
	operator:	% -> OP;
} == add {
	macro {
		Tree == Record(oper:OP, argum: List %);
		Leaf == ExpressionTreeLeaf;
	}
	Rep == Union(uleaf: Leaf, utree: Tree);

	import from Rep;

	sample:%			== per [sample$Leaf];
	leaf?(t:%):Boolean		== rep(t) case uleaf;
	local tree(t:%):Tree		== rep(t).utree;
	leaf(t:%):Leaf			== rep(t).uleaf;
	operator(t:%):OP		== operator tree t;
	local operator(t:Tree):OP	== t.oper;
	(x:%) = (y:%):Boolean		== false;

	(p:TEXT) << (t:%):TEXT == {
		leaf? t => p << leaf t;
		stream(p, tree t);
	}

	local stream(p:TEXT, t:Tree):TEXT == p;
}
