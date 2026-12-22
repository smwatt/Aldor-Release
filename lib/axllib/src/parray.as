-------------------------------------------------------------------------------
----
---- parray.as: Data sturctures for one-dimensional arrays.
----
-------------------------------------------------------------------------------
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 1990-2026 Stephen M. Watt.

#include "axllib.as"
#include "foamcount.as"

SI ==> SingleInteger;

-- PrimitiveArray(S: Type):Join(PrimitiveArrayCategory(S), FortranArray) with {
PrimitiveArray(S: DenseStorageCategory):Join(
	PrimitiveArrayCategory(S),
	DenseStorageCategory,
	FortranArray) with
{
	if (S has FortranFString) then FortranFStringArray;

	coerce: BArr -> %;
		++ Used by convert$FortranArray
} == add
{
	Rep == BArr;

	import from Machine;

	new(size: SI): % ==
		per (PackedArrayNew(size::BSInt)$S);

	apply(a: %, i: SI): S ==
		(PackedArrayGet(rep a, rtCountMachine(rtCountPrev(rtCount(i))))$S);

	set!(a: %, i: SI, val: S): S ==
		(PackedArraySet(rep a, rtCountMachine(rtCountPrev(rtCount(i))), val)$S);

	-- FortranArray export which is applied automatically
	-- to array-like values that are passed to Fortran.
	convert(x:%):BArr == rep x;

	-- This one is applied after the call giving a pointer
	-- to the array modified by Fortran. There is nothing
	-- that we can do except assume that `a' aliases `x'.
	convert(x:%, a:BArr):BSInt == 0;

        new(size:SI, val:S):% == {
                a := new size;
                i: RtCount := rtCountZero;
                stop: RtCount := rtCount(if size > 0 then size else 0);
                while rtCountLess(i,stop) repeat {
                        i := rtCountNext(i);
                        a(rtCountInteger(i)) := val;
                }
                a
        }

	dispose!(a: %): () ==
		dispose! rep a;

        resize!(a: %, osz: SI, nsz: SI): % == {
                nsz <= osz => a;
                r := new nsz;
                i: RtCount := rtCountZero;
                stop: RtCount := rtCount(if osz > 0 then osz else 0);
                while rtCountLess(i,stop) repeat {
                        i := rtCountNext(i);
                        j := rtCountInteger(i);
                        r.j := a.j;
                }
		dispose! rep a;
                r
        }


	-- This export is used by convert$FortranArray and
	-- unflatten$FortranMultiArray.
	coerce(x:BArr):% == per x;


	-- Export of FortranFStringArray
	if (S has FortranFString) then
		#():SInt == (#()$S);

	-- Explicit exports of DenseStorageCategory to improve inlining.
	import
	{
		ArrNew: (Word, BSInt) -> BArr;
		ArrElt: (BArr, BSInt) -> Rep;
		ArrSet: (BArr, BSInt, Rep) -> Rep;
	} from Builtin;

	PackedArrayNew(n:BSInt):BArr ==
		ArrNew((0@BSInt) pretend Word, n);

	PackedArrayGet(a:BArr, i:BSInt):% ==
		per ArrElt(a, i);

	PackedArraySet(a:BArr, i:BSInt, e:%):% ==
		per ArrSet(a, i, rep e);

	PackedRecordGet(p:BPtr):% ==
		per ArrElt(p pretend BArr, 0);

	PackedRecordSet(p:BPtr, e:%):% ==
		per ArrSet(p pretend BArr, 0, rep e);

	PackedRepSize():BSInt == {
		import {
			TypeWord: () -> BSInt;
			RawRepSize: BSInt -> BSInt;
		} from Builtin;

		RawRepSize(TypeWord());
	}
}
