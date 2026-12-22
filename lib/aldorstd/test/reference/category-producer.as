#include "axllib"
#include "storage.as"
#library BigLibrary "new-integer.ao"
import from BigLibrary;
import from SingleInteger;
OrderProducer:with {
 integers:()->PackedArray(NewInteger);
 naturals:()->PackedArray(NewNatural);
}==add {
 integers():PackedArray(NewInteger)=={
  import from NewInteger,PackedArray(NewInteger);
  a:PackedArray(NewInteger):=new(6,0@NewInteger);
  a.1:=0;a.2:=1;a.3:= -1;a.4:=2^130+7;a.5:= -(2^259+19);a.6:=2^63;a;
 }
 naturals():PackedArray(NewNatural)=={
  import from NewNatural,PackedArray(NewNatural);
  a:PackedArray(NewNatural):=new(4,0@NewNatural);
  a.1:=0;a.2:=1;a.3:=2^130+7;a.4:=2^259+19;a;
 }
}
