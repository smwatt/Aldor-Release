--------------------------- sal_kntry.as ------------------------------------
--
-- This file defines read/write key-entry pairs for tables
--
--  Copyright (c) 1990-2007 Aldor Software Organization Ltd (Aldor.org).
-- Copyright: INRIA, UWO, and University of Lille I, 2001
-- Copyright: Marc Moreno Maza
-----------------------------------------------------------------------------

#include "aldor"


-- Historical documentation: KeyEntry: Marc Moreno Maza; 23/5/2001; created.
+++: Mutable key-entry pairs from $K$ and $V$. When $K$ is a PrimitiveType,
+++: pairs compare equal exactly when their keys compare equal. When $K$ is totally
+++: ordered, pair comparisons use only their keys, making pairs suitable for tables
+++: indexed by unique keys.
KeyEntry(K:Type, V:Type): CopyableType with {
	if K has PrimitiveType then PrimitiveType;
	if K has TotallyOrderedType then TotallyOrderedType;
	+++: Creates the key-entry pair $[k,v]$.
	bracket: (K, V) -> %;
	+++: Returns the entry of the pair.
	entry: % -> V;
	+++: Returns (key p, entry p).
	explode: % -> (K, V);
	+++: Returns the key of the pair.
	key: % -> K;
	free!: % -> ();
	+++: Changes the entry to $v$ and returns $v$.
	setEntry!: (%, V) -> V;
	+++: Changes the key to $k$ and returns $k$.
	setKey!: (%, K) -> K;
} == add {
	Rep == Record(lft: K, rgt: V);
	import from Rep;

	key(e:%):K		== rep(e).lft;
	entry(e:%):V		== rep(e).rgt;
	pair(a:K, b:V):%	== per [a, b];
	bracket(a:K, b:V):%	== pair(a, b);
	setKey!(e:%, a:K):K	== rep(e).lft := a;
	setEntry!(e:%, b:V):V	== rep(e).rgt := b;
	free!(e:%):()		== dispose! rep e;
	explode(e:%):(K, V)	== explode rep e;
	copy(e:%):%		== pair explode e;

	copy!(x:%, y:%):% == {
		setKey!(x, key y);
		setEntry!(x, entry y);
		x;
	}

	if K has PrimitiveType then {
		(x:%) = (y:%):Boolean == { import from K; key(x) = key(y) }
	}

	if K has TotallyOrderedType then {
		(x:%) < (y:%):Boolean == { import from K; key(x) < key(y) }
	}
}

