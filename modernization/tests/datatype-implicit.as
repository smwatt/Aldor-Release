-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
macro MachineRaw == Int128$MachineNew;
import from Boolean, SingleInteger, Pointer;
import { Int128__MaxVal: () -> MachineRaw;
         Int128__MinVal: () -> MachineRaw; } from Builtin;
Wide: DataType with {
	fromRaw: MachineRaw -> %;
	=: (%, %) -> Boolean;
} == add {
	Rep == MachineRaw;
	import { Int128__EQ: (Rep, Rep) -> Bits1$MachineNew; } from Builtin;
	import { test: Bool$MachineNew -> Boolean; } from MachineNew;
	fromRaw(x: MachineRaw): % == per x;
	(x: %) = (y: %): Boolean ==
		test(Int128__EQ(rep x, rep y) pretend Bool$MachineNew);
}
sets: SingleInteger := 0;
units: SingleInteger := 0;
Index(T: DataType): with {
	new: () -> %;
	apply: (%, T) -> T;
	set!: (%, T, T) -> T;
	last: () -> T;
} == add {
	new(): % == nil$Pointer pretend %;
	apply(c: %, x: T): T == x;
	local saved: T;
	set!(c: %, i: T, x: T): T == {
		free sets, saved;
		saved := x;
		sets := sets + 1;
		x;
	}
	last(): T == saved;
}
Pairs(T: DataType): with {
	new: () -> %;
	apply: (%, T, T) -> (T, T);
} == add {
	new(): % == nil$Pointer pretend %;
	apply(c: %, x: T, y: T): (T, T) == (x, y);
}
Units(T: DataType): with {
	new: () -> %;
	apply: (%, T) -> ();
	last: () -> T;
} == add {
	new(): % == nil$Pointer pretend %;
	local saved: T;
	last(): T == saved;
	apply(c: %, x: T): () == {
		free units, saved;
		saved := x;
		units := units + 1;
	}
}
exercise(T: DataType, hi: T, lo: T, same: (T, T) -> Boolean): () == {
	Indexer == Index(T);
	Pairer == Pairs(T);
	Consumer == Units(T);
	import from Indexer, Pairer, Consumer;
	c: Indexer := new();
	p: Pairer := new();
	u: Consumer := new();
	if not same(c hi, hi) then error "IMPLICIT apply result failure";
	c(hi) := lo;
	if not same(last()$Indexer, lo) then error "IMPLICIT set argument failure";
	if sets ~= 1 then error "IMPLICIT set count failure";
	saved: T := (c(hi) := lo);
	if not same(saved, lo) or sets ~= 2 then
		error "IMPLICIT set value failure";
	(a, b) := p(hi, lo);
	if not same(a, hi) or not same(b, lo) then
		error "IMPLICIT multiple result failure";
	u hi;
	if not same(last()$Consumer, hi) then error "IMPLICIT unit argument failure";
	if units ~= 1 then error "IMPLICIT unit count failure";
}
import from Wide;
exercise(Wide, fromRaw(Int128__MaxVal()), fromRaw(Int128__MinVal()),
         (x: Wide, y: Wide): Boolean +-> x = y);
import from TextWriter, String, Character;
print << "IMPLICIT-TYPED PASS" << newline;
