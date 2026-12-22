#include "axllib"
#include "aldorstd-internal/storage.as"
import {probeForeignClear:NewArray(Digit)->();} from Foreign C;
Probe: with {
 bump!: (NewArray(Digit),Nat) -> ();
 sum: DigitSpan -> Nat;
 foldValue: (Digit,NewArray(Digit),Nat) -> Nat;
 lateValue: (Digit,NewArray(Digit)) -> Nat;
 callValue: (Digit,NewArray(Digit)) -> Nat;
} == add {
 import from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,Boolean;
 inline from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan;
 bump!(a:NewArray(Digit),n:Nat):() == {
  j:Nat:=0;
  while j<n repeat {
   i:=coerce(j)$Index;
   set!(a,i,coerce(coerce(elt(a,i))$Digit+1)$Digit);
   j:=j+1;
  }
 }
 sum(s:DigitSpan):Nat == {
  j:Nat:=0;v:Nat:=0;i:=start s;n:=length s;
  while j<n repeat {v:=v+coerce(elt(s,i+(j pretend Int)))$Digit;j:=j+1;}
  v;
 }
 foldValue(value:Digit,a:NewArray(Digit),n:Nat):Nat == {
  j:Nat:=0;v:Nat:=0;
  while j<n repeat {
   v:=v+coerce(value)$Digit;
   set!(a,0@Index,coerce(j)$Digit);
   j:=j+1;
  }
  v;
 }
 lateValue(value:Digit,a:NewArray(Digit)):Nat == {
  set!(a,0@Index,0@Digit);
  coerce(value)$Digit;
 }
 callValue(value:Digit,a:NewArray(Digit)):Nat == {
  probeForeignClear(a);
  coerce(value)$Digit;
 }
}
