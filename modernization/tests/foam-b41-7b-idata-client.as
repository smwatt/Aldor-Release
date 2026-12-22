-- B41.7b: separately compiled signed-IData representation boundary.
#include "axllib"
import from MachineNew;
import MachineNewReferenceOperations from Builtin;
export { b417TryIData: Word -> Box; b417TryValid: Word -> Bool;
         b417UnIData: Box -> Word; b417IsIData: Box -> Bool; } to Foreign C;
b417TryIData(x: Word): Box == { (b,ok):=TryBoxIData x; b; }
b417TryValid(x: Word): Bool == { (b,ok):=TryBoxIData x; ok; }
b417UnIData(x: Box): Word == UnboxIData x;
b417IsIData(x: Box): Bool == IsBoxIData x;
