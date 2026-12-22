-- Singleton transport shares the component's representation. Keep the
-- component types visible across this separately compiled interface.
#pile

#include "axllib"

I == SingleInteger
import from I
Cell == Record(value: I)
macro Pair == Cross(I, I)
macro Function == I -> I
Cells == Record(head: I, cell: Cross(Cell), tail: I)

liftInteger(x: I): Cross(I) == x
unliftInteger(x: Cross(I)): I == x
liftString(x: String): Cross(String) == x
unliftString(x: Cross(String)): String == x
liftCell(x: Cell): Cross(Cell) == x
unliftCell(x: Cross(Cell)): Cell == x
liftPair(x: Pair): Cross(Pair) == x
unliftPair(x: Cross(Pair)): Pair == x
liftFunction(x: Function): Cross(Function) == x
unliftFunction(x: Cross(Function)): Function == x
liftTuple(x: Tuple I): Cross(Tuple I) == x
unliftTuple(x: Cross(Tuple I)): Tuple I == x
liftNested(x: Cross(I)): Cross(Cross(I)) == x
unliftNested(x: Cross(Cross(I))): Cross(I) == x

genericLift(T: Type, x: T): Cross(T) == x
genericUnlift(T: Type, x: Cross(T)): T == x

newCell(x: I): Cell ==
	import from Cell
	[x]

cellValue(x: Cell): I ==
	import from Cell
	x.value

setCellValue(x: Cell, y: I): () ==
	import from Cell
	x.value := y

newCells(head: I, cell: Cell, tail: I): Cells ==
	import from Cells
	[head, liftCell(cell), tail]

cellsValue(x: Cells): Cell ==
	import from Cells
	unliftCell(x.cell)

cellsEnds(x: Cells): (I, I) ==
	import from Cells
	(x.head, x.tail)

selection(x: I): I == 1
selection(x: Cross(I)): I == 2
