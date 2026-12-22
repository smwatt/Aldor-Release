#pile

#include "axllib"
#library Singleton "singleton-provider.ao"
import from Singleton
import from SingleInteger, Boolean, String, Character

macro Pair == Cross(I, I)
macro Function == I -> I

passed: SingleInteger := 0

verify(ok: Boolean): () ==
	not ok => error "Singleton Cross value failure"
	free passed := passed + 1

verify(unliftInteger(liftInteger(42)) = 42)
verify(unliftString(liftString("abc")) = "abc")
verify(genericUnlift(I, genericLift(I, 37)) = 37)
verify(genericUnlift(String, genericLift(String, "def")) = "def")

cell: Cell := newCell(7)
stored: Cross(Cell) := liftCell(cell)
setCellValue(cell, 11)
verify(cellValue(unliftCell(stored)) = 11)
setCellValue(unliftCell(stored), 13)
verify(cellValue(cell) = 13)

bundle: Cells := newCells(17, cell, 19)
setCellValue(cellsValue(bundle), 23)
verify(cellValue(cell) = 23)
(head: I, tail: I) := cellsEnds(bundle)
verify(head = 17)
verify(tail = 19)

pair: Pair := (29, 31)
onePair: Cross(Pair) := liftPair(pair)
(left: I, right: I) := unliftPair(onePair)
verify(left = 29)
verify(right = 31)

increment(x: I): I == x + 1
oneFunction: Cross(Function) := liftFunction(increment)
verify(unliftFunction(oneFunction)(41) = 42)

import from Tuple I
tuple: Tuple I := (2, 3, 5)
oneTuple: Cross(Tuple I) := liftTuple(tuple)
sameTuple: Tuple I := unliftTuple(oneTuple)
verify(length(sameTuple) = 3)
verify(element(sameTuple, 1) = 2)
verify(element(sameTuple, 2) = 3)
verify(element(sameTuple, 3) = 5)

inner: Cross(I) := liftInteger(43)
outer: Cross(Cross(I)) := liftNested(inner)
verify(unliftInteger(unliftNested(outer)) = 43)
verify(selection(47@I) = 1)
verify(selection(inner) = 2)

calls: I := 0
nextValue(): I ==
	free calls := calls + 1
	53

verify(unliftInteger(liftInteger(nextValue())) = 53)
verify(calls = 1)

verify(cellValue(genericUnlift(Cell, genericLift(Cell, cell))) = 23)
(left, right) := genericUnlift(Pair, genericLift(Pair, pair))
verify(left = 29 and right = 31)
verify(genericUnlift(Function, genericLift(Function, increment))(59) = 60)
sameTuple := genericUnlift(Tuple I, genericLift(Tuple I, tuple))
verify(length(sameTuple) = 3 and element(sameTuple, 3) = 5)

print << "Singleton Cross PASS=" << passed << " FAIL=0 SKIP=0" << newline
