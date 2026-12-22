#pile

#include "axllib"
import from Machine
import from MachineNew

liftRaw(x: SInt): Cross(SInt) == x
unliftRaw(x: Cross(SInt)): SInt == x

RawCells == Record(head: SInt, value: Cross(SInt), tail: SInt)

newRawCells(head: SInt, value: SInt, tail: SInt): RawCells ==
	import from RawCells
	[head, liftRaw(value), tail]

rawCellValue(x: RawCells): SInt ==
	import from RawCells
	unliftRaw(x.value)

lift32(x: Int32): Cross(Int32) == x
unlift32(x: Cross(Int32)): Int32 == x

Cells32 == Record(head: Int32, value: Cross(Int32), tail: Int32)

newCells32(head: Int32, value: Int32, tail: Int32): Cells32 ==
	import from Cells32
	[head, lift32(value), tail]

cellValue32(x: Cells32): Int32 ==
	import from Cells32
	unlift32(x.value)

sameRaw32(x: Int32, y: Int32): Boolean ==
	(x = y) pretend Boolean

lift128(x: Int128): Cross(Int128) == x
unlift128(x: Cross(Int128)): Int128 == x

WideCells == Record(head: Int32, value: Cross(Int128), tail: Int32)

newWideCells(head: Int32, value: Int128, tail: Int32): WideCells ==
	import from WideCells
	[head, lift128(value), tail]

wideCellValue(x: WideCells): Int128 ==
	import from WideCells
	unlift128(x.value)
