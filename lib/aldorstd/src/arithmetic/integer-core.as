---- integer-core.as: Common immutable Box representation and substantial out-
---- of-line operations.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Common immutable Box representation and substantial out-of-line operations.
#include "axllib"
#include "aldorstd-internal/storage.as"
#include "aldorstd-internal/integer-rep.as"
#library DALib "digit-arithmetic.ao"
#library CMLib "classical-multiplication.ao"
#library KMLib "karatsuba.ao"
#library CD "classical-division.ao"
#library RD "reciprocal-division.ao"
#library RCore "recip-core.ao"
#library NTT "ntt.ao"
#library HLib "hybrid-multiplication.ao"
import from HLib;
#library NumberScan "number-scan.ao"
#library RadixParams "radix-parameters.ao"
#library RadixConvert "radix-conversion.ao"
#library RadixRecursive "recursive-radix.ao"
#library HDLibrary "hybrid-division.ao"
import from RadixParams,RadixConvert,RadixRecursive,HDLibrary;
import from DALib,CMLib,KMLib,CD,RD,RCore,NTT,NumberScan;
IntegerCore: with {
 +++ Construct a signed native value, preferring the compiler's IData encoding.
 fromSigned:(value:Int)->BValue;
 +++ Promote an already computed signed word known not to fit IData.
 +++ No repeated representability test or magnitude normalization.
 promoteSigned:(value:Int)->BValue;
 +++ Construct a full unsigned native value; never reinterpret its high bit as sign.
 fromUnsigned:(value:Nat)->BValue;
 +++ Construct directly from sign and count initialized, least-significant-first
 +++ U16 cells in a primitive Arr. Empty/high-zero inputs denote zero; normalize
 +++ sign and prefer IData. The caller retains the input; no input is modified.
 +++ Exactly zero or one result allocation; no intermediate magnitude array.
 +++ Require an actual U16 buffer, not an erased array of arbitrary element types.
 +++ Error "Integer: serialized size overflow" before reading an impossible extent.
 fromU16:(negative?:Boolean,source:Arr$MachineNew,count:Nat)->BValue;
 +++ Construct sign*magnitude*2^shift directly from one native magnitude.
 +++ Zero or one result allocation; zero is canonical. Checked capacity arithmetic.
 fromBinaryWord:(magnitude:Nat,shift:Nat,negative?:Boolean)->BValue;
 +++ Number of U16 cells in the canonical magnitude encoding; zero needs one.
 u16Length:(value:BValue)->Nat;
 +++ Write the canonical LSF U16 prefix and return sign/count. Preserve value
 +++ and output cells beyond count; require initialized value and writable U16
 +++ capacity, disjoint from value backing storage. No allocation. Error
 +++ "Integer: serialized output too small".
 writeU16!:(destination:Arr$MachineNew,capacity:Nat,value:BValue)
             ->(negative?:Boolean,count:Nat);
 +++ Publish an already computed signed double-width product. No multiplication.
 +++ Require the product is known not to fit IData; digits are already normalized.
 promoteProduct:(high:Nat,low:Nat)->BValue;
 +++ General signed addition/subtraction. subtractRight selects x-y.
 sum:(x:BValue,y:BValue,subtractRight:Boolean)->BValue;
 +++ Internal Natural difference mode: operands nonnegative, subtractRight=true.
 +++ Reject a negative difference before allocating any result.
 sum:(x:BValue,y:BValue,subtractRight:Boolean,nonnegativeDifference?:Boolean)->BValue;
 +++ Immutable signed multiplication, with policy outside the immediate entry point.
 product:(x:BValue,y:BValue)->BValue;
 +++ Fused immutable x*y+z. Accumulate in fresh unpublished result storage;
 +++ no immutable temporary product. Zero/one result allocation and, for large
 +++ products, at most one caller-owned Hybrid multiplication workspace.
 timesPlus:(x:BValue,y:BValue,z:BValue)->BValue;
 +++ Return the nonnegative low count magnitude bits. count=0 gives zero;
 +++ large count returns abs(x). No general shifts, division or mask Integer.
 magnitudeLow:(x:BValue,count:Nat)->BValue;
 +++ Internal experiment control: mode 0=policy, 1=classical, 2=Karatsuba, 3=NTT, 4=hybrid.
 +++ This is not an Integer/Natural public export. Same result for all modes.
 productMode:(x:BValue,y:BValue,mode:Nat)->BValue;
 +++ Current native64 policy constants; benchmarked independently before acceptance.
 recursiveCutoff:Nat; topCutoff:Nat;
 +++ Native64 NTT and reciprocal defaults measured in L1.7a.
 +++ Reciprocal eligibility uses nx-ny >= max(quotientCutoff,ny/2).
 nttCutoff:Nat; reciprocalCutoff:Nat; reciprocalQuotientCutoff:Nat;
 +++ Karatsuba eligibility, before the later NTT selection. Retained for the
 +++ accepted 32/64 cutoff controls; multiplicationAlgorithm gives actual choice.
 usesKaratsuba:(xLength:Nat,yLength:Nat)->Boolean;
 +++ Internal allocation-aware dispatch diagnostics. Values are 0 for a digit
 +++ path, 1 classical, 2 Karatsuba/reciprocal-KM, 3 NTT/reciprocal-NTT, 4 reciprocal-Hybrid.
 multiplicationAlgorithm:(xLength:Nat,yLength:Nat)->Nat;
 divisionAlgorithm:(xLength:Nat,yLength:Nat,remainderOnly:Boolean)->Nat;
 +++ Test-only controls for matched COMPLETE PUBLIC operations. Configure
 +++ outside timing, restore both modes to zero afterwards. Ordinary Integer
 +++ and Natural interfaces do not export these controls. Immediate paths do
 +++ not consult them. Division modes 1 classical, 2 reciprocal-KM, 3 reciprocal-NTT, 4 reciprocal-Hybrid.
 setAlgorithmTestModes!:(multiplicationMode:Nat,divisionMode:Nat)->();
 +++ Compare signed values, returning -1, 0 or 1.
 compare:(x:BValue,y:BValue)->Int;
 +++ True exactly when x<0. Zero has no sign.
 negative?:(x:BValue)->Boolean;
 +++ Exact immutable sign change, with canonical zero.
 negate:(x:BValue)->BValue;
 +++ Checked native retractions. Reject nonrepresentable values.
 toSigned:(x:BValue)->Int; toUnsigned:(x:BValue)->Nat;
 +++ Return count magnitude bits from bit first, zero extended. count=0 gives
 +++ zero; allow count=W (native Nat width), error "Integer: bit count exceeds
 +++ native width" for count>W. No first+count overflow, full-width shifts,
 +++ intermediate Integers or storage allocation. At most two allocated digits.
 bits:(x:BValue,first:Nat,count:Nat)->Nat;
 +++ Magnitude properties, independent of sign. Radix position is not an array index.
 bitLength:(x:BValue)->Nat;
 radixDigit:(x:BValue,position:Index,width:Nat)->Digit;
 +++ Truncating quotient by positive digit, with nonnegative remainder magnitude.
 quotientRemainder:(x:BValue,divisor:Digit)->(quotient:BValue,remainder:Digit);
 +++ Return truncating quotient and signed remainder, each published once.
 divide:(x:BValue,divisor:Digit)->(quotient:BValue,remainder:BValue);
 +++ Signed remainder by positive digit, without allocating a quotient.
 remainder:(x:BValue,divisor:Digit)->BValue;
 +++ Truncating arbitrary divisor operations; remainder has dividend sign.
 +++ Require y~=0. Quotient-only/remainder-only do not publish an unused result.
 divide:(x:BValue,y:BValue)->(quotient:BValue,remainder:BValue);
 quotient:(x:BValue,y:BValue)->BValue;
 remainder:(x:BValue,y:BValue)->BValue;
 +++ Euclidean modulus in [0,abs(y)), including negative divisors.
 modulus:(x:BValue,y:BValue)->BValue;
 +++ Nonnegative ordinary Euclidean GCD; gcd(0,0)=0. Preserve operands.
 gcd:(x:BValue,y:BValue)->BValue;
 +++ Private prepared three-array loop for allocation validation. Arrays have
 +++ equal capacity, initialized cells, distinct storage and metadata at zero.
 +++ Require workspace>=remainderWorkspaceSize(capacity,capacity).
 +++ Rotate references, do not copy arrays; no allocation in optimized iteration.
 gcdPrepared!:(a:NewArray(Digit),na:Nat,b:NewArray(Digit),nb:Nat,
               r:NewArray(Digit),workspace:NewArray(Digit))->(value:NewArray(Digit),used:Nat);
 +++ Shift magnitude by count, preserving sign. Downward shift truncates towards zero.
 shiftUp:(x:BValue,count:Nat)->BValue; shiftDown:(x:BValue,count:Nat)->BValue;
 +++ Shared reentrant Aldor grammar, 1-based input and first unconsumed position.
 +++ Reject floating syntax, malformed input, and negative nonzero Natural input.
 scan:(text:String,position:SingleInteger,natural?:Boolean)->(value:BValue,next:SingleInteger);
 +++ Format using Aldor radix prefixes for radices other than ten. Radix 2..36.
 format:(x:BValue,radix:SingleInteger)->String;
 +++ Forward-only character emission. No temporary String per group (or complete
 +++ formatted String). Reuse mathematical conversion for nonbinary radices.
 writeTo:(stream:TextWriter,x:BValue,radix:SingleInteger)->();
 +++ Maximal power with base^power<=2^W, including equality.
 +++ Convert the unsigned magnitude to ACTUAL radix digits, least significant
 +++ first. Radix zero denotes 2^W; radix one is invalid. Zero exports [0].
 +++ Return exact logical array length and preserve x. Sign is separate.
 +++ Errors "Invalid radix base", "Radix conversion size overflow".
 toDdigits:(x:BValue,radix:Nat)->(digits:NewArray(Nat));
 +++ Construct from unsigned LSF digits. Radix zero denotes 2^W; one is invalid.
 +++ Accept high zeros/empty zero; require every digit<radix, except radix zero
 +++ admits every Nat. Validate before allocating; preserve input storage.
 +++ Errors "Invalid radix base", "Invalid radix digit",
 +++ "Radix conversion size overflow".
 fromDigits:(radix:Nat,digits:NewArray(Nat),negative?:Boolean)->BValue;
 +++ Internal experiment control:0=policy,1=classical,2=recursive.
 setRadixTestModes!:(inputMode:Nat,outputMode:Nat)->();
 radixInputLeafCutoff:Nat;radixOutputLeafCutoff:Nat;
 radixInputCutoff:Nat;radixOutputCutoff:Nat;
 +++ Infinite two's-complement bit, with position>=0 counted from bit zero.
 +++ Negative values have infinitely many high one bits; no allocation.
 bit?:(x:BValue,position:Nat)->Boolean;
 +++ Set/clear a bit in infinite two's-complement arithmetic; preserve x.
 +++ No writable representation escapes. Reject unrepresentable result storage.
 withBit:(x:BValue,position:Nat,value:Boolean)->BValue;
 +++ Infinite two's-complement boolean operation: code 0=and, 1=or, 2=xor.
 booleanOperation:(x:BValue,y:BValue,code:Nat)->BValue;
 +++ Value hash; independent of immediate/allocated representation and capacity.
 +++ Nonnegative 30-bit result, safely representable by historical SingleInteger.
 hash:(x:BValue)->SingleInteger;
 +++ Canonical little-endian magnitude octets, with sign separate. Zero is one
 +++ zero octet and sign false. Each element is an Nat in 0..255.
 serialize:(x:BValue)->(negative?:Boolean,octets:NewArray(Nat));
 +++ Read-only test diagnostics: capacity, used digits, sign. No writable access.
 representation:(x:BValue)->(capacity:Nat,used:Nat,negative:Boolean);
} == add {
 import from Nat,Int,Index,Digit,Boolean,SingleInteger,Character,String,TextWriter;
 import from NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic,ClassicalMultiplication,NumberSyntax;
 inline from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW;
 inline from DigitArithmetic,ClassicalMultiplication;
 inline from ScalarWordStorage;
 -- Digit and Nat have the same ordinary native-word scalar carrier. This
 -- changes allocation classification, not either array's layout or arithmetic.
 local newDigits(n:Nat):NewArray(Digit)==
  new(n)$ScalarWordStorage pretend NewArray(Digit);
 local newWords(n:Nat):NewArray(Nat)==new(n)$ScalarWordStorage;
 import {Gar__SetHeader:(H:Type,T:Type,a:BGar,header:H)->H;} from Builtin;
 n64 ==> (64@SingleInteger pretend Nat);
 metaBase ==> (4294967296@SingleInteger pretend Nat);
 maxUsed ==> (2147483647@SingleInteger pretend Nat);
 -- Native64 defaults measured on Apple M3 Max; independently retunable.
 -- L1.13: fused middle passes reduce recursive overhead. The robust32 default
 -- retains power-of-two leaf shapes and improves irregular-size controls;
 -- lower20..28 choices regress at4096 digits in the repeat controls.
 recursiveDefault ==> (32@SingleInteger pretend Nat);
 reciprocalDefault ==> (8192@SingleInteger pretend Nat);
 reciprocalQuotientDefault ==> (16384@SingleInteger pretend Nat);
 radixInputLeafDefault ==> (32@SingleInteger pretend Nat);
 radixOutputLeafDefault ==> (32@SingleInteger pretend Nat);
 recursiveCutoff:Nat==recursiveDefault;
 topCutoff:Nat==64@SingleInteger pretend Nat;
 nttCutoff:Nat==32768@SingleInteger pretend Nat;
 reciprocalCutoff:Nat==reciprocalDefault;
 reciprocalQuotientCutoff:Nat==reciprocalQuotientDefault;
 KM==KaratsubaMultiplication(recursiveDefault);
 import from KM;
 inline from KM;
 D==ClassicalDivision(ClassicalMultiplication);
 import from D;
 inline from D;
 NK==NTTMultiplication;
 RK==ReciprocalDivision(KM);RN==ReciprocalDivision(NK);
 -- Prepared multiplications inside Newton reuse an existing workspace. Their
 -- measured NTT cutoff can be lower than the allocating public product cutoff.
 -- L1.12 prepared crossover is sustained from 48 digits. This composed
 -- policy already owns workspace; the allocating public threshold stays 64.
 HM==HybridMultiplication(recursiveDefault,48@SingleInteger pretend Nat,16384@SingleInteger pretend Nat);
 RH==ReciprocalDivision(HM);
 -- Configuration can be evaluated before this domain's exported constants.
 -- Use the defining expressions, as for KM, not an early self-export lookup.
 HD==HybridDivision(HM,reciprocalDefault,reciprocalQuotientDefault);
 radixInputLeafCutoff:Nat==radixInputLeafDefault;
 radixOutputLeafCutoff:Nat==radixOutputLeafDefault;
 -- L1.9 native64 measurements: group counts, independently selected from the
 -- density-scaled base32 recursive leaves. Output uses conservative capacity G;
 -- nine-sample dense-radix controls support96 (about6K bits), formerly128.
 -- Binary bases always bypass recursion. Test modes retain matched controls.
 radixInputCutoff:Nat==512@SingleInteger pretend Nat;
 radixOutputCutoff:Nat==96@SingleInteger pretend Nat;
 RC==RecursiveRadixCore(HM,HD,radixInputLeafDefault,radixOutputLeafDefault);
 local radixIntoSize:(Nat,Nat)->Nat:=toNativeWorkspaceSize$RC;
 local radixFromSize:(Nat,Nat,Nat)->Nat:=fromNativeWorkspaceSize$RC;
 local radixIntoRun:(NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,Nat,NewArray(Digit),Index,Nat)->Nat:=into!$RC;
 local radixFromRun:(NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,Nat,NewArray(Digit),Index,Nat)->Nat:=from!$RC;
 local radixInputMode:Nat:=0;local radixOutputMode:Nat:=0;
 setRadixTestModes!(im:Nat,om:Nat):()=={
  free radixInputMode,radixOutputMode;
  if im>(2@SingleInteger pretend Nat) or om>(2@SingleInteger pretend Nat) then error "Radix: invalid algorithm test mode";
  radixInputMode:=im;radixOutputMode:=om;
 }
 -- Small valid nonmaximal powers can represent many groups in few native
 -- words. Measurements reject recursive setup for that short-magnitude case.
 local recursiveInput?(groups:Nat,nativeCapacity:Nat,binaryBits:Nat):Boolean==binaryBits=0 and (radixInputMode=(2@SingleInteger pretend Nat) or (radixInputMode=0 and groups>=radixInputCutoff and nativeCapacity>=(64@SingleInteger pretend Nat)));
 -- A small supplied radix can produce many digits from a short magnitude.
 -- Measured public crossover also requires at least24 native source words.
 local recursiveOutput?(groups:Nat,nativeLength:Nat,binaryBits:Nat):Boolean==binaryBits=0 and (radixOutputMode=(2@SingleInteger pretend Nat) or (radixOutputMode=0 and groups>=radixOutputCutoff and nativeLength>=(24@SingleInteger pretend Nat)));
 local hybridSize:(Nat,Nat)->Nat := workspaceSize$HM;
 local hybridRun:(NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat)->() := setMul!$HM;
 local reciprocalHybridSize:(Nat,Nat)->Nat := workspaceSize$RH;
 local nttSize:(Nat,Nat)->Nat := workspaceSize$NK;
 local nttRun:(NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat)->() := setMul!$NK;
 local reciprocalKMSize:(Nat,Nat)->Nat := workspaceSize$RK;
 local reciprocalNTTSize:(Nat,Nat)->Nat := workspaceSize$RN;
 -- The same scalarized implementation backs the DivideAlgorithm facade.
 -- Resolve these private entries once, rather than passing escaping descriptors
 -- through an algorithm-selected map or reconstructing a configured domain.
 local reciprocalKMRun:(NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,Boolean)->() := run!$ReciprocalCore(KM);
 local reciprocalNTTRun:(NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,Boolean)->() := run!$ReciprocalCore(NK);
 local reciprocalHybridRun:(NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,Boolean)->() := run!$ReciprocalCore(HM);
 local multiplicationOverride:Nat:=0;local divisionOverride:Nat:=0;
 setAlgorithmTestModes!(multiplyMode:Nat,divideMode:Nat):()=={
  free multiplicationOverride,divisionOverride;
  if multiplyMode>(4@SingleInteger pretend Nat) or divideMode>(4@SingleInteger pretend Nat) then error "Integer: invalid algorithm test mode";
  multiplicationOverride:=multiplyMode;divisionOverride:=divideMode;
 }
 usesKaratsuba(nx:Nat,ny:Nat):Boolean==min(nx,ny)>=topCutoff;
 multiplicationAlgorithm(nx:Nat,ny:Nat):Nat=={
  if min(nx,ny)<=1 then 0;
  else if min(nx,ny)>=nttCutoff then 3@SingleInteger pretend Nat;
  else if usesKaratsuba(nx,ny) then 2@SingleInteger pretend Nat else 1;
 }
 divisionAlgorithm(nx:Nat,ny:Nat,onlyR:Boolean):Nat=={
  if ny<=1 or nx<ny then 0;
  -- Use the quotient-length bound, not a fixed dividend/divisor ratio.
  -- nx-ny is one less than that bound. Keep genuinely short quotients
  -- classical even for large divisors; arithmetic avoids extent overflow.
  -- GCD deliberately retains its classical implementation.
  else if ny>=reciprocalCutoff and nx-ny>=max(reciprocalQuotientCutoff,ny quo (2@SingleInteger pretend Nat)) then
   4@SingleInteger pretend Nat else 1;
 }
 local at(i:Index,n:Nat):Index==i+(n pretend Int);
 local small?(x:BValue):Boolean==IsBoxIData(x) pretend Boolean;
 local signed(x:BValue):Int==UnboxIData(x) pretend Int;
 local mag(s:Int):Nat==if s<0 then 0@Nat-(s pretend Nat) else s pretend Nat;
 local array(x:BValue):NewArray(Digit)==UnboxGar(x) pretend NewArray(Digit);
 local header(a:NewArray(Digit)):Nat==coerce(elt(a,0@Index))$Digit;
 local used(a:NewArray(Digit)):Nat==(header(a) rem metaBase) quo (1@Nat+1);
 local capacity(a:NewArray(Digit)):Nat==header(a) quo metaBase;
 local ro(a:NewArray(Digit),n:Nat):DigitSpan==span(a,1@Index,at(1@Index,n));
 local rw(a:NewArray(Digit),n:Nat):DigitSpanRW==span(a,1@Index,at(1@Index,n));
 local plus(a:Nat,b:Nat):Nat=={
  (v,ok):=NatW__AddChk(a pretend BNat,b pretend BNat);
  if not(ok pretend Boolean) then error "Integer: size overflow";v pretend Nat;
 }
 local times(a:Nat,b:Nat):Nat=={
  (v,ok):=NatW__MulChk(a pretend BNat,b pretend BNat);
  if not(ok pretend Boolean) then error "Integer: size overflow";v pretend Nat;
 }
 local fresh(n:Nat):NewArray(Digit)=={
  if n>maxUsed then error "Integer: capacity exceeds metadata range";
  a:NewArray(Digit):=newDigits plus(n,1);
  set!(a,0@Index,coerce(n*metaBase)$Digit);a;
 }
 local write(a:NewArray(Digit),i:Nat,d:Nat):()=={set!(a,at(1@Index,i),coerce(d)$Digit);}
 local read(a:NewArray(Digit),i:Nat):Nat==coerce(elt(a,at(1@Index,i)))$Digit;
 local clear!(a:NewArray(Digit),first:Nat,last:Nat):()=={
  while first<last repeat {write(a,first,0);first:=first+1;}
 }
 local zero():BValue=={(b,ok):=TryBoxIData(0@Nat pretend BWord);b;}
 local tryMagnitude(m:Nat,neg:Boolean):(BValue,Boolean)=={
  if m=0 then return (zero(),true);
  if not neg and m>((max$Int)@Int pretend Nat) then return (zero(),false);
  if neg and m>((max$Int)@Int pretend Nat)+1 then return (zero(),false);
  v:Nat:=if neg then 0@Nat-m else m;
  (b,ok):=TryBoxIData(v pretend BWord);(b,ok pretend Boolean);
 }
 -- Nonempty normalized magnitude, known not to fit IData. All capacity is
 -- initialized and digits [n,cap) are zero. Publication never copies storage.
 local finishMagnitude(a:NewArray(Digit),n:Nat,cap:Nat,neg:Boolean):BValue=={
  set!(a,0@Index,coerce(cap*metaBase+n*(1@Nat+1)+(if neg then 1@Nat else 0@Nat))$Digit);
  BoxGar(a pretend BGar);
 }
 -- All digits [0,n) initialized; remaining capacity is initialized here once.
 -- Normalization never copies storage and never publishes a writable descriptor.
 local publish(a:NewArray(Digit),n:Nat,neg:Boolean):BValue=={
  while n>0 and read(a,n-1)=0 repeat n:=n-1;
  if n=0 then return zero();
  if n=1 then { (b,ok):=tryMagnitude(read(a,0),neg);if ok then return b; }
  cap:=capacity a;clear!(a,n,cap);
  finishMagnitude(a,n,cap,neg);
 }
 -- One/two already normalized digits, known not to fit IData. No spans,
 -- count scans, repeated TryBoxIData, metadata reads or publication pass.
 local allocatedWords(lo:Nat,hi:Nat,neg:Boolean):BValue=={
  n:Nat:=if hi=0 then 1@Nat else (2@SingleInteger pretend Nat);
  a:NewArray(Digit):=newDigits(n+1);
  -- Known one/two-digit metadata avoids variable-value shift helper calls.
  packed:Nat:=if hi=0 then (4294967298@SingleInteger pretend Nat) else (8589934596@SingleInteger pretend Nat);
  set!(a,0@Index,coerce(packed+(if neg then 1@Nat else 0@Nat))$Digit);
  write(a,0,lo);if hi~=0 then write(a,1,hi);
  BoxGar(a pretend BGar);
 }
 local fromMagnitude(m:Nat,neg:Boolean):BValue=={
  (b,ok):=tryMagnitude(m,neg);if ok then return b;
  allocatedWords(m,0,neg);
 }
 fromSigned(x:Int):BValue==fromMagnitude(mag x,x<0);
 promoteSigned(x:Int):BValue==allocatedWords(mag x,0,x<0);
 fromUnsigned(x:Nat):BValue==fromMagnitude(x,false);
 fromBinaryWord(v:Nat,shift:Nat,neg:Boolean):BValue=={
  if v=0 then return zero();
  width:Nat:=SIntTimes(SizeOfWord(),8@SingleInteger) pretend Nat;offset:=shift quo width;k:=shift rem width;
  lo:Nat:=v;hi:Nat:=0;
  if k~=0 then {
   lo:=Bits64__ShL(v pretend BBits,k pretend BNat) pretend Nat;
   hi:=Bits64__ShR(v pretend BBits,(width-k) pretend BNat) pretend Nat;
  }
  if offset=0 and hi=0 then return fromMagnitude(lo,neg);
  n:=plus(offset,if hi=0 then 1@Nat else (2@SingleInteger pretend Nat));
  a:=fresh n;clear!(a,0,offset);write(a,offset,lo);
  if hi~=0 then write(a,offset+1,hi);
  publish(a,n,neg);
 }
 import {SizeOfWord:()->SingleInteger;
         SIntTimes:(SingleInteger,SingleInteger)->SingleInteger;
         SIntShiftDn:(SingleInteger,SingleInteger)->SingleInteger;
         Arr__Elt:(T:Type,a:Arr$MachineNew,i:BNat)->T;
         Arr__Set:(T:Type,a:Arr$MachineNew,i:BNat,value:T)->T;} from Builtin;
 -- Keep the serialized radix as a resolved domain value. Current FOAM strength
 -- reduction turns a literal multiply into a slow runtime shift helper; the
 -- ordinary native multiplication with this invariant compiles to madd.
 local serializedRadix:Nat:=65536@SingleInteger pretend Nat;
 local u16(a:Arr$MachineNew,i:Nat):Nat==
  Arr__Elt(Bits16$MachineNew,a,i pretend BNat) pretend Nat;
 fromU16(neg:Boolean,source:Arr$MachineNew,n:Nat):BValue=={
  -- Two bytes per input cell must be representable even before the high-zero
  -- scan. Size/capacity checks precede allocation, never speculative buffers.
  if n>max@Nat quo (2@SingleInteger pretend Nat) then error "Integer: serialized size overflow";
  while n>0 and u16(source,n-1)=0 repeat n:=n-1;
  if n=0 then return zero();
  width:Nat:=SIntTimes(SizeOfWord(),8@SingleInteger) pretend Nat;
  if width<(16@SingleInteger pretend Nat) or width rem (16@SingleInteger pretend Nat)~=0 then error "Integer: unsupported serialized word width";
  parts:=width quo (16@SingleInteger pretend Nat);
  words:=n quo parts+(if n rem parts=0 then 0@Nat else 1@Nat);
  -- Native arithmetic by the CONSTANT U16 radix lowers to lsl/orr, avoiding
  -- the current out-of-line variable-width shift helpers. No Integer multiply.
  factor:Nat:=serializedRadix;
  if words=1 then {
   v:Nat:=0;j:=n;
   while j>0 repeat {j:=j-1;v:=v*factor+u16(source,j);}
   return fromMagnitude(v,neg);
  }
  if words>maxUsed then error "Integer: serialized size overflow";
  a:=fresh words;i:Nat:=0;offset:Nat:=0;
  while i<words repeat {
   j:=min(parts,n-offset);v:Nat:=0;
   while j>0 repeat {j:=j-1;v:=v*factor+u16(source,offset+j);}
   write(a,i,v);offset:=offset+parts;i:=i+1;
  }
  -- The last input cell is nonzero, so the last native digit is nonzero.
  -- All capacity is initialized; publish performs no copying/allocation.
  publish(a,words,neg);
 }
 u16Length(x:BValue):Nat=={
  h:=bitLength x;
  if h=0 then 1@Nat else h quo (16@SingleInteger pretend Nat)+(if h rem (16@SingleInteger pretend Nat)=0 then 0@Nat else 1@Nat);
 }
 writeU16!(out:Arr$MachineNew,cap:Nat,x:BValue):(Boolean,Nat)=={
  n:=u16Length x;
  if cap<n then error "Integer: serialized output too small";
  parts:Nat:=(SIntTimes(SizeOfWord(),8@SingleInteger) pretend Nat) quo (16@SingleInteger pretend Nat);
  -- Establish the representation once. The logical U16 extent proves that
  -- each native word read here belongs to the normalized used prefix.
  immediate?:Boolean:=small? x;local a:NewArray(Digit);
  if not immediate? then a:=array x;
  immediateWord:=if immediate? then word(x) else 0@Nat;
  i:Nat:=0;wordIndex:Nat:=0;
  while i<n repeat {
   v:=if immediate? then immediateWord else read(a,wordIndex);j:=min(parts,n-i);
   while j>0 repeat {
    Arr__Set(Bits16$MachineNew,out,i pretend BNat,v pretend Bits16$MachineNew);
    -- Only the next W/16 low cells are consumed. Arithmetic and logical
    -- right shifts have identical remaining low bits over that finite prefix;
    -- sign extension above it is discarded with this local native word.
    v:=SIntShiftDn(v pretend SingleInteger,16@SingleInteger) pretend Nat;
    i:=i+1;j:=j-1;
   }
   wordIndex:=wordIndex+1;
  }
  (negative? x,n);
 }
 promoteProduct(hi:Nat,lo:Nat):BValue=={
  neg: Boolean:=(hi pretend Int)<0;
  if neg then {hi:=max@Nat-hi+(if lo=0 then 1@Nat else 0@Nat);lo:=0@Nat-lo;}
  allocatedWords(lo,hi,neg);
 }
 negative?(x:BValue):Boolean==if small? x then signed(x)<0 else header(array x) rem (1@Nat+1)=1;
 local count(x:BValue):Nat==if small? x then (if signed(x)=0 then 0@Nat else 1@Nat) else used(array x);
 local word(x:BValue):Nat==if small? x then mag signed x else read(array x,0);
 local magnitudeWord(x:BValue,i:Nat):Nat=={
  n:=count x;if i>=n then 0 else if small? x then word x else read(array x,i);
 }
 bit?(x:BValue,p:Nat):Boolean=={
  i:=p quo n64;k:=p rem n64;neg:=negative? x;n:=count x;
  if i>=n then return neg;
  v:=magnitudeWord(x,i);
  if neg then {
   carry:Nat:=1;j:Nat:=0;
   while j<i and carry=1 repeat {if magnitudeWord(x,j)~=0 then carry:=0;j:=j+1;}
   v:=max@Nat-v+carry;
  }
  (Bits64__And(Bits64__ShR(v pretend BBits,k pretend BNat),1@Nat pretend BBits) pretend Nat)~=0;
 }
 withBit(x:BValue,p:Nat,b:Boolean):BValue=={
  if bit?(x,p)=b then return x;
  i:=p quo n64;k:=p rem n64;n:=count x;cap:=plus(max(n,plus(i,1)),1);
  a:=fresh cap;j:Nat:=0;while j<n repeat {write(a,j,magnitudeWord(x,j));j:=j+1;}clear!(a,n,cap);
  mask:=Bits64__ShL(1@Nat pretend BBits,k pretend BNat) pretend Nat;
  fragment:=span(a,at(1@Index,i),at(1@Index,cap))@DigitSpanRW;
  carry:=if b~=negative? x then add!(fragment,coerce(mask)$Digit) else sub!(fragment,coerce(mask)$Digit);
  if carry~=0@Digit then error "Integer: bit update invariant";
  publish(a,cap,negative? x);
 }
 booleanOperation(x:BValue,y:BValue,code:Nat):BValue=={
  if code>(2@SingleInteger pretend Nat) then error "Integer: invalid boolean operation";
  xn:=negative? x;yn:=negative? y;n:=plus(max(count x,count y),1);
  neg:Boolean:=if code=0 then xn and yn else if code=1 then xn or yn else xn~=yn;
  a:=fresh n;cx:Nat:=1;cy:Nat:=1;cr:Nat:=1;i:Nat:=0;
  while i<n repeat {
   u:=magnitudeWord(x,i);v:=magnitudeWord(y,i);
   if xn then {old:=u;u:=max@Nat-u+cx;if old~=0 then cx:=0;}
   if yn then {old:=v;v:=max@Nat-v+cy;if old~=0 then cy:=0;}
   meet:=Bits64__And(u pretend BBits,v pretend BBits) pretend Nat;
   d:Nat:=if code=0 then meet else if code=1 then Bits64__Or(u pretend BBits,v pretend BBits) pretend Nat else u+v-meet-meet;
   if neg then {old:=d;d:=max@Nat-d+cr;if old~=0 then cr:=0;}
   write(a,i,d);i:=i+1;
  }
  publish(a,n,neg);
 }
 hash(x:BValue):SingleInteger=={
  h:Nat:=if negative? x then 1 else 0;i:Nat:=0;n:=count x;
  while i<n repeat {
   d:=magnitudeWord(x,i);j:Nat:=0;
   while j<n64 repeat {
    h:=(h*(257@SingleInteger pretend Nat)+(d rem (256@SingleInteger pretend Nat))) rem (1073741824@SingleInteger pretend Nat);
    d:=d quo (256@SingleInteger pretend Nat);j:=j+(8@SingleInteger pretend Nat);
   }
   i:=i+1;
  }
  h pretend SingleInteger;
 }
 serialize(x:BValue):(Boolean,NewArray(Nat))=={
  import from NewArray(Nat),RadixParameters;
  inline from NewArray(Nat);
  byteBits==>(8@SingleInteger pretend Nat);
  n:=max(1@Nat,ceiling(bitLength x,byteBits));a:NewArray(Nat):=newWords(storageSize n);i:Nat:=0;
  while i<n repeat {set!(a,coerce(i)$Index,coerce(radixDigit(x,coerce(i)$Index,byteBits))$Digit);i:=i+1;}
  (negative? x,a);
 }
 local groupsOf(x:BValue,b:Nat):(Nat,NewArray(Nat))=={
  (power,d,full?,bits,ell,upper):=grouping(b)$RadixParameters;
  (power,toDdigits(x,d));
 }
 toDdigits(x:BValue,b:Nat):NewArray(Nat)=={
  import from NewArray(Nat),RadixParameters,ClassicalRadixCore;
  inline from NewArray(Nat);
  (d,full?,bits,ell,upper):=radixInfo(b)$RadixParameters;
  h:=bitLength x;g:=groupCapacity(h,b);
  if count(x)<=1 then {
   v:=word x;t:=v;n:Nat:=1;
   if not full? then while t>=d repeat {t:=t quo d;n:=n+1;}
   out:NewArray(Nat):=newWords(storageSize n);i:Nat:=0;
   while i<n repeat {
    set!(out,coerce(i)$Index,if full? then v else v rem d);
    if not full? then v:=v quo d;i:=i+1;
   }
   return out;
  }
  recursive?:Boolean:=recursiveOutput?(g,count x,bits);nw:Nat:=if recursive? then radixFromSize(count x,h,b) else 0;
  storageSize nw;
  a:NewArray(Digit):=newDigits(storageSize g);
  w:NewArray(Digit):=if nw=0 then a else newDigits nw;
  u:=if recursive? then radixFromRun(a,0@Index,g,array x,1@Index,count x,b,w,0@Index,nw)
     else from!(a,0@Index,g,array x,1@Index,count x,b)$ClassicalRadixCore;
  -- Construction-time publication, not array resizing. a is freshly allocated,
  -- all physical cells were initialized by the kernel, and NO array/span view
  -- has escaped. Gar's physical tail extent is independent of its user header.
  -- Set the final logical length ONCE, then expose the identical Nat Word-slot
  -- layout. Never change a published NewArray's length. No final copy is needed.
  Gar__SetHeader(BNat,BWord,a pretend BGar,u pretend BNat);
  a pretend NewArray(Nat);
 }
 fromDigits(b:Nat,groups:NewArray(Nat),neg:Boolean):BValue==fromGroups(b,groups,neg);
 local fromGroups(b:Nat,groups:NewArray(Nat),neg:Boolean):BValue=={
  import from NewArray(Nat),RadixParameters,ClassicalRadixCore;
  inline from NewArray(Nat);
  (d,full?,bits,ell,upper):=radixInfo(b)$RadixParameters;
  t:=length groups;i:Nat:=0;
  while i<t repeat {
   if not full? and elt(groups,coerce(i)$Index)>=d then error "Invalid radix digit";
   i:=i+1;
  }
  while t>0 and elt(groups,coerce(t-1)$Index)=0@Nat repeat t:=t-1;
  if t=0 then return zero();
  if t=1 then return fromMagnitude(elt(groups,0@Index),neg);
  c:=nativeCapacity(t,b);
  if c>maxUsed then error "Radix conversion size overflow";
  storageSize(checkedAdd(c,1));
  recursive?:Boolean:=recursiveInput?(t,c,bits);nw:Nat:=if recursive? then radixIntoSize(t,b) else 0;
  storageSize nw;
  a:=fresh c;
  w:NewArray(Digit):=if nw=0 then a else newDigits nw;
  -- Private read-only view: NewArray(Nat) and NewArray(Digit) have the SAME
  -- Gar Word-slot layout; both element domains use the identical native Word
  -- representation. No coercion API, writable view or retained alias escapes.
  -- This is not a reinterpretation facility for arbitrary generic element types.
  u:=if recursive? then radixIntoRun(a,1@Index,c,groups pretend NewArray(Digit),0@Index,t,b,w,0@Index,nw)
     else into!(a,1@Index,c,groups pretend NewArray(Digit),0@Index,t,b)$ClassicalRadixCore;
  publish(a,u,neg);
 }
 representation(x:BValue):(Nat,Nat,Boolean)==if small? x then (0,count x,negative? x) else (capacity(array x),count x,negative? x);
 -- Decode a stable operand once at an arithmetic entry. A is a null
 -- private local for immediate values and is used only for allocated values.
 -- No descriptor or tuple escapes; all outputs are ordinary scalar locals.
 MagnitudeParts(V,A,N,S,W,H) ==> {
  if small? V then {
   W:=mag signed V;N:=if W=0 then 0@Nat else 1@Nat;S:=signed(V)<0;
  }
  else {
   A:=array V;H:=header A;
   N:=(H rem metaBase) quo (2@SingleInteger pretend Nat);
   S:=H rem (2@SingleInteger pretend Nat)=1;W:=read(A,0);
  }
 }
 -- Order already decoded magnitudes; retain the ordinary read-only spans for
 -- longer values. Callers supply stable locals from MagnitudeParts.
 MagnitudeOrder(C,AX,NX,WX,AY,NY,WY) ==> {
  if NX<NY then C:=-1@Int;
  else if NX>NY then C:=1@Int;
  else if NX=0 then C:=0@Int;
  else if NX=1 then C:=(if WX<WY then -1@Int else if WX>WY then 1@Int else 0@Int);
  else C:=compare(ro(AX,NX),ro(AY,NY))$DigitArithmetic;
 }
 local cmpMagnitude(x:BValue,y:BValue):Int=={
  local nx,ny,wx,wy,hx,hy:Nat;local xn,yn:Boolean;
  ax:NewArray(Digit):=0@SingleInteger pretend NewArray(Digit);
  ay:NewArray(Digit):=0@SingleInteger pretend NewArray(Digit);
  MagnitudeParts(x,ax,nx,xn,wx,hx);MagnitudeParts(y,ay,ny,yn,wy,hy);
  local c:Int;MagnitudeOrder(c,ax,nx,wx,ay,ny,wy);c;
 }
 compare(x:BValue,y:BValue):Int=={
  xn:=negative? x;yn:=negative? y;if xn~=yn then return (if xn then -1 else 1);
  c:=cmpMagnitude(x,y);if xn then -c else c;
 }
 toUnsigned(x:BValue):Nat=={
  if negative? x or count(x)>1 then error "Integer: not representable as Nat";
  word x;
 }
 toSigned(x:BValue):Int=={
  if small? x then return signed x;
  if count(x)>1 then error "Integer: not representable as Int";
  d:=word x;neg:=negative? x;bound:=((max$Int)@Int pretend Nat)+(if neg then 1@Nat else 0@Nat);
  if d>bound then error "Integer: not representable as Int";
  (if neg then 0@Nat-d else d) pretend Int;
 }
 negate(x:BValue):BValue=={
  if small? x then return fromSigned(-signed x);
  n:=count x;a:=fresh n;b:=array x;i:Nat:=0;
  while i<n repeat {write(a,i,read(b,i));i:=i+1;}
  publish(a,n,not negative? x);
 }
 -- Keep the allocating multiword tail shared behind one private call. The
 -- entry's one-word paths need not carry this tail's span/allocation locals.
 -- Stable decoded operands, nx>=2, nx>=ny>=1. ay may be null for an
 -- immediate one-word y; only the word kernel uses that case. Both owners
 -- remain ordinary parameters across allocation; no descriptor escapes.
 local sumMany(ax:NewArray(Digit),nx:Nat,ay:NewArray(Digit),ny:Nat,wy:Nat,xn:Boolean,yn:Boolean):BValue=={
  n:=if xn=yn then plus(max(nx,ny),1) else max(nx,ny);
  r:=fresh n;local carry:Digit;
  -- A stored one-digit magnitude supplies the same full native word as IData.
  if ny=1 then {
   if xn=yn then carry:=setAdd!(rw(r,n),ro(ax,nx),coerce(wy)$Digit)
   else carry:=setSub!(rw(r,n),ro(ax,nx),coerce(wy)$Digit);
  }
  else {
   if xn=yn then carry:=setAdd!(rw(r,n),ro(ax,nx),ro(ay,ny),0@Digit)
   else carry:=setSub!(rw(r,n),ro(ax,nx),ro(ay,ny),0@Digit);
  }
  if carry~=0@Digit then error "Integer: unexpected sum carry";
  -- Nonzero same-sign magnitudes with nx>=2 use n or n-1 digits, both
  -- outside IData. The kernel initialized all n words, including a spare 0.
  if xn=yn then {
   u:=if read(r,n-1)=0 then n-1 else n;
   return finishMagnitude(r,u,n,xn);
  }
  publish(r,n,xn);
 }
 local sumManyRun:(NewArray(Digit),Nat,NewArray(Digit),Nat,Nat,Boolean,Boolean)->BValue:=sumMany;
 sum(x:BValue,y:BValue,subtractRight:Boolean):BValue==sum(x,y,subtractRight,false);
 sum(x:BValue,y:BValue,subtractRight:Boolean,nonnegativeDifference?:Boolean):BValue=={
  local nx,ny,wx,wy,hx,hy:Nat;local xn,yn:Boolean;
  ax:NewArray(Digit):=0@SingleInteger pretend NewArray(Digit);
  ay:NewArray(Digit):=0@SingleInteger pretend NewArray(Digit);
  MagnitudeParts(x,ax,nx,xn,wx,hx);MagnitudeParts(y,ay,ny,yn,wy,hy);
  yn:=yn~=subtractRight;
  if ny=0 then return x;
  if nx=0 then {
   if nonnegativeDifference? then error "Natural: negative difference";
   return (if subtractRight then negate y else y);
  }
  if xn~=yn then {
   local cmp:Int;MagnitudeOrder(cmp,ax,nx,wx,ay,ny,wy);
   if cmp=0 then return zero();
   if cmp<0 then {t:=x;x:=y;y:=t;tN:=nx;nx:=ny;ny:=tN;tA:=ax;ax:=ay;ay:=tA;tW:=wx;wx:=wy;wy:=tW;oldSign:=xn;xn:=yn;yn:=oldSign;}
  }
  if nonnegativeDifference? and xn then error "Natural: negative difference";
  if nx<=1 and ny<=1 then {
   aWord:=wx;bWord:=wy;
   if xn~=yn then return fromMagnitude(aWord-bWord,xn);
   s:=aWord+bWord;carryWord:=if s<aWord then 1@Nat else 0@Nat;
   if carryWord=0 then return fromMagnitude(s,xn);
   return allocatedWords(s,carryWord,xn);
  }
  -- At least one operand allocated. Put the longer magnitude first for mixed paths.
  if nx<ny then {t:=x;x:=y;y:=t;tN:=nx;nx:=ny;ny:=tN;tA:=ax;ax:=ay;ay:=tA;tW:=wx;wx:=wy;wy:=tW;}
  sumManyRun(ax,nx,ay,ny,wy,xn,yn);
 }
 local karatsuba!(r:NewArray(Digit),nr:Nat,x:NewArray(Digit),nx:Nat,y:NewArray(Digit),ny:Nat,w:NewArray(Digit)):()=={
  setMul!(rw(r,nr),ro(x,nx),ro(y,ny),span(w)@DigitSpanRW)$KM;
 }
 product(x:BValue,y:BValue):BValue==productMode(x,y,multiplicationOverride);
 productMode(x:BValue,y:BValue,mode:Nat):BValue=={
  local r:NewArray(Digit);
  local nx,ny,wx,wy,hx,hy:Nat;local xn,yn:Boolean;
  ax:NewArray(Digit):=0@SingleInteger pretend NewArray(Digit);
  ay:NewArray(Digit):=0@SingleInteger pretend NewArray(Digit);
  MagnitudeParts(x,ax,nx,xn,wx,hx);MagnitudeParts(y,ay,ny,yn,wy,hy);
  if nx=0 or ny=0 then return zero();
  neg:=xn~=yn;
  if nx<ny then {t:=x;x:=y;y:=t;tN:=nx;nx:=ny;ny:=tN;tA:=ax;ax:=ay;ay:=tA;tW:=wx;wx:=wy;wy:=tW;oldSign:=xn;xn:=yn;yn:=oldSign;}
  if ny=1 and wy=1 then return (if yn then negate x else x);
  if nx=1 then {
   (low,high):=Chain64__MulLoHI(wx pretend BBits,wy pretend BBits);
   lo:=low pretend Nat;hi:=high pretend Nat;
   if hi=0 then return fromMagnitude(lo,neg);
   return allocatedWords(lo,hi,neg);
  }
  n:=plus(nx,ny);
  if ny=1 then {
   r:=fresh n;
   carry:=setMul!(rw(r,n),ro(ax,nx),coerce(wy)$Digit,0@Digit);
   if carry~=0@Digit then error "Integer: unexpected product carry";
  }
  else if mode=(4@SingleInteger pretend Nat) then {
   nw:=hybridSize(nx,ny);w:NewArray(Digit):=newDigits nw;
   r:=fresh n;hybridRun(r,1@Index,n,ax,1@Index,nx,ay,1@Index,ny,w,0@Index,nw);
  }
  else if mode=(3@SingleInteger pretend Nat) or (mode=0 and multiplicationAlgorithm(nx,ny)=(3@SingleInteger pretend Nat)) then {
   nw:=nttSize(nx,ny);w:NewArray(Digit):=newDigits nw;
   r:=fresh n;
   nttRun(r,1@Index,n,ax,1@Index,nx,ay,1@Index,ny,w,0@Index,nw);
  }
  else if mode=(2@SingleInteger pretend Nat) or (mode=0 and usesKaratsuba(nx,ny)) then {
   nw:=workspaceSize(nx,ny)$KM;w:NewArray(Digit):=newDigits nw;
   r:=fresh n;
   karatsuba!(r,n,ax,nx,ay,ny,w);
  }
  else {r:=fresh n;setMul!(rw(r,n),ro(ax,nx),ro(ay,ny),span(r,1@Index,1@Index)@DigitSpanRW)$ClassicalMultiplication;}
  -- Both magnitudes are normalized and nonzero, and nx>=2 here. Their
  -- product uses n or n-1 digits, hence at least two and never IData.
  -- Every digit of the fresh n-capacity result is initialized by the kernel.
  u:=if read(r,n-1)=0 then n-1 else n;
  finishMagnitude(r,u,n,neg);
 }
 timesPlus(x:BValue,y:BValue,z:BValue):BValue=={
  nx:=count x;ny:=count y;nz:=count z;
  if nx=0 or ny=0 then return z;
  if nz=0 then return product(x,y);
  neg:=(negative? x)~=(negative? y);zn:=negative? z;
  if nx=1 and ny=1 and nz<=1 then {
   (low,high):=Chain64__MulLoHI(word(x) pretend BBits,word(y) pretend BBits);
   lo:=low pretend Nat;hi:=high pretend Nat;v:=word z;
   if neg=zn then {nativeSum:=lo+v;if nativeSum<lo then hi:=hi+1;lo:=nativeSum;}
   else if hi=0 and lo<v then {lo:=v-lo;neg:=zn;}
   else {borrow:=lo<v;lo:=lo-v;if borrow then hi:=hi-1;}
   if hi=0 then return fromMagnitude(lo,neg);
   return allocatedWords(lo,hi,neg);
  }
  if nx<ny then {t:=x;x:=y;y:=t;tn:=nx;nx:=ny;ny:=tn;}
  cap:=plus(max(plus(nx,ny),nz),1);
  -- Allocation belongs here, never in the supplied algorithm. Initialize every
  -- scanned Word slot before another allocation. No published operand is changed.
  r:=fresh cap;clear!(r,0,cap);
  if nx=1 then {
   -- The addend can be allocated even when both factors are immediate. Do
   -- not fabricate an array span for either one-word factor.
   (productLow,productHigh):=Chain64__MulLoHI(word(x) pretend BBits,word(y) pretend BBits);
   write(r,0,productLow pretend Nat);write(r,1,productHigh pretend Nat);
  }
  else if ny=1 then {
   carry:=setMul!(rw(r,cap),ro(array x,nx),coerce(word y)$Digit,0@Digit);
   if carry~=0@Digit then error "Integer: unexpected product carry";
  }
  else {
   nw:=hybridSize(nx,ny);
   if nw=0 then hybridRun(r,1@Index,cap,array x,1@Index,nx,array y,1@Index,ny,r,0@Index,0@Nat)
   else {
    w:NewArray(Digit):=newDigits nw;
    hybridRun(r,1@Index,cap,array x,1@Index,nx,array y,1@Index,ny,w,0@Index,nw);
   }
  }
  local c:Digit;
  if neg=zn then {
   if small? z then c:=add!(rw(r,cap),coerce(word z)$Digit)
   else c:=add!(rw(r,cap),ro(array z,nz),0@Digit);
  }
  else {
   cmp:Int:=0;
   if small? z then {
    u:=significantDigits(ro(r,cap))$DigitArithmetic;
    cmp:=if u>1 then 1@Int else if read(r,0)<word(z) then -1@Int else if read(r,0)>word(z) then 1@Int else 0@Int;
   }
   else cmp:=compare(ro(r,cap),ro(array z,nz))$DigitArithmetic;
   if cmp=0 then return zero();
   if cmp>0 then {
    if small? z then c:=sub!(rw(r,cap),coerce(word z)$Digit)
    else c:=sub!(rw(r,cap),ro(array z,nz),0@Digit);
   }
   else {
    neg:=zn;
    if small? z then {write(r,0,word(z)-read(r,0));c:=0@Digit;}
    else c:=setSub!(rw(r,cap),ro(array z,nz),ro(r,cap),0@Digit);
   }
  }
  if c~=0@Digit then error "Integer: unexpected fused carry";
  publish(r,cap,neg);
 }
 magnitudeLow(x:BValue,k:Nat):BValue=={
  h:=bitLength x;if k=0 or h=0 then return zero();
  if k>=h then return (if negative? x then negate x else x);
  whole:=k quo n64;fragment:=k rem n64;n:=whole+(if fragment=0 then 0@Nat else 1@Nat);
  if n=1 then return fromMagnitude(bits(x,0@Nat,k),false);
  a:=fresh n;i:Nat:=0;while i<n repeat {write(a,i,magnitudeWord(x,i));i:=i+1;}
  if fragment~=0 then write(a,n-1,Bits64__And(read(a,n-1) pretend BBits,Bits64__ShR(max@Nat pretend BBits,(n64-fragment) pretend BNat)) pretend Nat);
  publish(a,n,false);
 }
 bitLength(x:BValue):Nat=={
  n:=count x;if n=0 then return 0;
  if n>1 then return bitLength(ro(array x,n))$DigitArithmetic;
  d:=word x;if d>((max$Int)@Int pretend Nat) then n64 else SIntLength(d pretend SingleInteger) pretend Nat;
 }
 bits(x:BValue,first:Nat,nbits:Nat):Nat=={
  w:Nat:=SIntTimes(SizeOfWord(),8@SingleInteger) pretend Nat;
  if nbits>w then error "Integer: bit count exceeds native width";
  if nbits=0 then return 0;
  if not small? x then return bits(ro(array x,count x),first,nbits)$DigitArithmetic;
  if first>=w then return 0;
  NativeWordFragment(word(x),first,nbits,w);
 }
 radixDigit(x:BValue,p:Index,w:Nat):Digit=={
  if w=0 or w>n64 then error "Integer: invalid radix width";
  if not small? x then return radixDigit(ro(array x,count x),p,w)$DigitArithmetic;
  pos:=coerce(p)$Index;if pos>n64 quo w then return 0;
  k:=pos*w;if k>=n64 then return 0;
  d:=Bits64__ShR(word(x) pretend BBits,k pretend BNat);
  if w<n64 then d:=Bits64__And(d,Bits64__ShR(max@Nat pretend BBits,(n64-w) pretend BNat));
  coerce(d pretend Nat)$Digit;
 }
 quotientRemainder(x:BValue,d:Digit):(BValue,Digit)==digitQuotient(x,d,negative? x);
 local digitQuotient(x:BValue,d:Digit,quotientNeg:Boolean):(BValue,Digit)=={
  divisor:=coerce(d)$Digit;if divisor=0 then error "Integer: division by zero";
  if divisor=1 then return ((if quotientNeg=negative?(x) then x else negate x),0@Digit);
  local n,v,h:Nat;local xn:Boolean;
  b:NewArray(Digit):=0@SingleInteger pretend NewArray(Digit);
  MagnitudeParts(x,b,n,xn,v,h);
  digitQuotientParts(b,n,v,d,quotientNeg);
 }
 -- d is nonzero and not one. Keep the word result construction independent
 -- of the multiword copy/division locals, using an ordinary held map.
 local digitQuotientWord(v:Nat,d:Digit,quotientNeg:Boolean):(BValue,Digit)=={
  divisor:=coerce(d)$Digit;
  (fromMagnitude(v quo divisor,quotientNeg),coerce(v rem divisor)$Digit);
 }
 local digitQuotientWordRun:(Nat,Digit,Boolean)->(BValue,Digit):=digitQuotientWord;
 -- d is nonzero and not one. Reuse the canonical magnitude facts already
 -- held by division; b is read only when n>1 and stays an ordinary owner.
 local digitQuotientParts(b:NewArray(Digit),n:Nat,v:Nat,d:Digit,quotientNeg:Boolean):(BValue,Digit)=={
  if n=0 then return (zero(),0@Digit);
  if n=1 then return digitQuotientWordRun(v,d,quotientNeg);
  a:=fresh n;i:Nat:=0;while i<n repeat {write(a,i,read(b,i));i:=i+1;}
  remainderDigit:=div!(rw(a,n),d,0@Digit);(publish(a,n,quotientNeg),remainderDigit);
 }
 divide(x:BValue,d:Digit):(BValue,BValue)=={(q,r):=quotientRemainder(x,d);(q,fromMagnitude(coerce(r)$Digit,negative? x));}
 remainder(x:BValue,d:Digit):BValue==fromMagnitude(digitRemainder(x,d),negative? x);
 local digitRemainder(x:BValue,d:Digit):Nat=={
  divisor:=coerce(d)$Digit;if divisor=0 then error "Integer: division by zero";
  if divisor=1 then return 0;
  local n,v,h:Nat;local xn:Boolean;
  a:NewArray(Digit):=0@SingleInteger pretend NewArray(Digit);
  MagnitudeParts(x,a,n,xn,v,h);
  digitRemainderParts(a,n,v,d);
 }
 -- Same nonunit-divisor premise; no quotient storage is created.
 local digitRemainderParts(a:NewArray(Digit),n:Nat,v:Nat,d:Digit):Nat=={
  divisor:=coerce(d)$Digit;if n<=1 then return v rem divisor;
  remainderWord:Nat:=0;
  while n>0 repeat {n:=n-1;(q,t):=Chain64__DivStep(read(a,n) pretend BBits,remainderWord pretend BBits,divisor pretend BBits);remainderWord:=t pretend Nat;}
  remainderWord;
 }
 -- Select only the requested immutable results. The remainder array is also
 -- the algorithm's normalized divisor storage; quotient-only still needs it.
 local division(x:BValue,y:BValue,wantQ:Boolean,wantR:Boolean,euclidean?:Boolean):(BValue,BValue)=={
  local nx,ny,wx,wy,hx,hy:Nat;local xn,yn:Boolean;
  ax:NewArray(Digit):=0@SingleInteger pretend NewArray(Digit);
  ay:NewArray(Digit):=0@SingleInteger pretend NewArray(Digit);
  MagnitudeParts(x,ax,nx,xn,wx,hx);MagnitudeParts(y,ay,ny,yn,wy,hy);
  if ny=0 then error "Integer: division by zero";
  local cmp:Int;MagnitudeOrder(cmp,ax,nx,wx,ay,ny,wy);
  if cmp<0 then {
   if euclidean? and xn then return (zero(),if yn then sum(x,y,true,false) else sum(x,y,false,false));
   return (zero(),if wantR then x else zero());
  }
  qn:=xn~=yn;
  if cmp=0 then return ((if wantQ then fromMagnitude(1,qn) else zero()),zero());
  if ny=1 then {
   d:=coerce(wy)$Digit;
   if not wantQ then {
    rdWord:=if wy=1 then 0@Nat else digitRemainderParts(ax,nx,wx,d);
    if euclidean? and xn and rdWord~=0 then rdWord:=wy-rdWord;
    return (zero(),fromMagnitude(rdWord,(if euclidean? then false else xn)));
   }
   (q,rd):=if wy=1 then ((if qn=xn then x else negate x),0@Digit)
           else if nx=1 then digitQuotientWordRun(wx,d,qn)
           else digitQuotientParts(ax,nx,wx,d,qn);
   (q,if wantR then fromMagnitude(coerce(rd)$Digit,xn) else zero());
  }
  else {
   nq:=nx-ny+1;
   algorithm:=if divisionOverride~=0 then divisionOverride else divisionAlgorithm(nx,ny,not wantQ);
   nw:=if algorithm=(4@SingleInteger pretend Nat) then reciprocalHybridSize(nx,ny) else if algorithm=(2@SingleInteger pretend Nat) then reciprocalKMSize(nx,ny) else if algorithm=(3@SingleInteger pretend Nat) then reciprocalNTTSize(nx,ny) else workspaceSize(nx,ny)$D;
   local w,r:NewArray(Digit);
   qa:NewArray(Digit):=0@SingleInteger pretend NewArray(Digit);
   rs:Index:=1@Index;qs:Index:=1@Index;
   if wantQ and not wantR then {
    -- One managed owner, disjoint absolute intervals. Scratch never escapes
    -- as a public result; even a one-digit quotient uses fromMagnitude below.
    endR:=plus(nw,ny);scratchSize:=if nq=1 then plus(endR,1) else endR;
    w:=newDigits scratchSize;r:=w;rs:=coerce(nw)$Index;
    if nq=1 then {qa:=w;qs:=coerce(endR)$Index;} else qa:=fresh nq;
   }
   else {w:=newDigits nw;r:=fresh ny;if wantQ then qa:=fresh nq;}
   local qValue:BValue;local rValue:BValue;qValue:=zero();rValue:=zero();
   if wantQ then {
    if algorithm=(4@SingleInteger pretend Nat) then reciprocalHybridRun(qa,qs,nq,r,rs,ny,ax,1@Index,nx,ay,1@Index,ny,w,0@Index,nw,true);
    else if algorithm=(2@SingleInteger pretend Nat) then reciprocalKMRun(qa,qs,nq,r,rs,ny,ax,1@Index,nx,ay,1@Index,ny,w,0@Index,nw,true);
    else if algorithm=(3@SingleInteger pretend Nat) then reciprocalNTTRun(qa,qs,nq,r,rs,ny,ax,1@Index,nx,ay,1@Index,ny,w,0@Index,nw,true);
    else divide!(span(qa,qs,at(qs,nq)),span(r,rs,at(rs,ny)),ro(ax,nx),ro(ay,ny),span(w,0@Index,coerce(nw)$Index)@DigitSpanRW)$D;
    qValue:=if not wantR and nq=1 then fromMagnitude(coerce(elt(qa,qs))$Digit,qn) else publish(qa,nq,qn);
   }
   else {
    if algorithm=(4@SingleInteger pretend Nat) then reciprocalHybridRun(r,1@Index,0,r,1@Index,ny,ax,1@Index,nx,ay,1@Index,ny,w,0@Index,nw,false);
    else if algorithm=(2@SingleInteger pretend Nat) then reciprocalKMRun(r,1@Index,0,r,1@Index,ny,ax,1@Index,nx,ay,1@Index,ny,w,0@Index,nw,false);
    else if algorithm=(3@SingleInteger pretend Nat) then reciprocalNTTRun(r,1@Index,0,r,1@Index,ny,ax,1@Index,nx,ay,1@Index,ny,w,0@Index,nw,false);
    else remainder!(rw(r,ny),ro(ax,nx),ro(ay,ny),span(w)@DigitSpanRW)$D;
   }
   if wantR then {
    if euclidean? and xn and significantDigits(ro(r,ny))~=0 then {
     -- Adjust fresh magnitude before publication; do not allocate an absolute
     -- divisor or an immutable truncating remainder merely to discard it.
     borrow:=setSub!(rw(r,ny),ro(ay,ny),ro(r,ny),0@Digit);
    }
    rValue:=publish(r,ny,(if euclidean? then false else xn));
   }
   (qValue,rValue);
  }
 }
 divide(x:BValue,y:BValue):(BValue,BValue)==division(x,y,true,true,false);
 quotient(x:BValue,y:BValue):BValue=={(q,r):=division(x,y,true,false,false);q;}
 remainder(x:BValue,y:BValue):BValue=={(q,r):=division(x,y,false,true,false);r;}
 modulus(x:BValue,y:BValue):BValue=={
  (q,r):=division(x,y,false,true,true);r;
 }
 local wordGcd(a:Nat,b:Nat):Nat=={
  while b~=0 repeat {t:=a rem b;a:=b;b:=t;}a;
 }
 gcdPrepared!(a:NewArray(Digit),na:Nat,b:NewArray(Digit),nb:Nat,
              r:NewArray(Digit),w:NewArray(Digit)):(NewArray(Digit),Nat)=={
  -- All four owning arrays are prepared before this boundary. Spans are local
  -- views; Q3 scalarizes them at the configured division entry.
  while nb~=0 repeat {
   nr:=min(na,nb);
   remainder!(rw(r,nr),ro(a,na),ro(b,nb),span(w)@DigitSpanRW)$D;
   nextUsed:=significantDigits(ro(r,nr));
   old:=a;a:=b;b:=r;r:=old;na:=nb;nb:=nextUsed;
  }
  (a,na);
 }
 -- A prepared-loop map value preserves this measurement/call boundary;
 -- it adds no adapter or allocation and is resolved once at initialization.
 local runEuclid:(NewArray(Digit),Nat,NewArray(Digit),Nat,NewArray(Digit),NewArray(Digit))->(NewArray(Digit),Nat) := gcdPrepared!;
 gcd(x:BValue,y:BValue):BValue=={
  nx:=count x;ny:=count y;
  if nx=0 then return (if negative? y then negate y else y);
  if ny=0 then return (if negative? x then negate x else x);
  if cmpMagnitude(x,y)=0 then return (if negative? x then negate x else x);
  if nx<ny then {t:=x;x:=y;y:=t;tn:=nx;nx:=ny;ny:=tn;}
  if ny=1 then {
   d:=word y;remWord:Nat:=0;
   if nx=1 then remWord:=word(x) rem d;
   else {
    aa:=array x;i:=nx;
    while i>0 repeat {i:=i-1;(q,rd):=Chain64__DivStep(read(aa,i) pretend BBits,remWord pretend BBits,d pretend BBits);remWord:=rd pretend Nat;}
   }
   return fromMagnitude(wordGcd(d,remWord),false);
  }
  -- Every later dividend/divisor fits nx. Planner nx+1 bounds every iteration,
  -- including rotations whose dividend was initially the smaller operand.
  nw:=remainderWorkspaceSize(nx,nx)$D;w:NewArray(Digit):=newDigits nw;i:=0@Nat;
  while i<nw repeat {set!(w,coerce(i)$Index,0@Digit);i:=i+1;}
  a:=fresh nx;clear!(a,0,nx);
  b:=fresh nx;clear!(b,0,nx);
  r:=fresh nx;clear!(r,0,nx);
  xa:=array x;ya:=array y;i:=0@Nat;
  while i<nx repeat {write(a,i,read(xa,i));i:=i+1;}
  i:=0@Nat;while i<ny repeat {write(b,i,read(ya,i));i:=i+1;}
  (answer,answerUsed):=runEuclid(a,nx,b,ny,r,w);publish(answer,answerUsed,false);
 }
 shiftUp(x:BValue,k:Nat):BValue=={
  if k=0 or count(x)=0 then return x;
  if small?(x) and k<n64 and bitLength(x)<=n64-k then return fromMagnitude(Bits64__ShL(word(x) pretend BBits,k pretend BNat) pretend Nat,negative? x);
  n:=count x;whole:=k quo n64;bits:=k rem n64;nr:=plus(plus(n,whole),1);a:=fresh nr;
  clear!(a,0,whole);i:Nat:=0;
  if small? x then write(a,whole,word x) else {b:=array x;while i<n repeat {write(a,whole+i,read(b,i));i:=i+1;}}
  write(a,whole+n,0);
  carry:=shiftUp!(rw(a,nr),bits,0@Digit);publish(a,nr,negative? x);
 }
 shiftDown(x:BValue,k:Nat):BValue=={
  if k=0 then return x;n:=count x;whole:=k quo n64;bits:=k rem n64;if whole>=n then return zero();
  if n=1 then {d:=Bits64__ShR(word(x) pretend BBits,bits pretend BNat);return fromMagnitude(d pretend Nat,negative? x);}
  nr:=n-whole;a:=fresh nr;b:=array x;i:Nat:=0;
  while i<nr repeat {write(a,i,read(b,whole+i));i:=i+1;}
  carry:=shiftDown!(rw(a,nr),bits,0@Digit);publish(a,nr,negative? x);
 }
 -- I/O implementations follow below; no historical Integer/BInt engine.
 local powerTwoWidth(radix:SingleInteger):Nat=={
  r:Nat:=radix pretend Nat;w:Nat:=0;
  while r>1 and r rem (1@Nat+1)=0 repeat {r:=r quo (1@Nat+1);w:=w+1;}
  if r=1 then w else 0;
 }
 local groupInfo(radix:SingleInteger):(Nat,SingleInteger)=={
  r:Nat:=radix pretend Nat;p:Nat:=1;k:SingleInteger:=0;
  while p<=max@Nat quo r repeat {p:=p*r;k:=k+1;}(p,k);
 }
 scan(s:String,pos:SingleInteger,natural?:Boolean):(BValue,SingleInteger)=={
  import from RadixParameters;
  (neg,base,first,last,frac,exp,nextPos,floating?):=lex(s,pos);
  if floating? then error "Integer: floating syntax";
  len:=#s;nd:SingleInteger:=0;i:=first;nonzero:Boolean:=false;significantFirst:=first;
  while i<last repeat {
   if not nonzero and digitValue(s.i)~=0 then {nonzero:=true;significantFirst:=i;}
   if nonzero then nd:=nd+1;i:=advance(s,i,len);
  }
  if not nonzero then return (zero(),nextPos);
  if natural? and neg then error "Natural: negative input";
  first:=significantFirst;r:Nat:=base pretend Nat;
  (groupPower,groupRadix,full?,groupBits,ell,upper):=grouping r;
  group:SingleInteger:=groupPower pretend SingleInteger;
  if nd<=group then return(fromMagnitude(scanDigits(s,first,last,base,len)$Nat,neg),nextPos);
  groups:=ceiling(nd pretend Nat,groupPower);
  w:=powerTwoWidth base;
  cap:=if w>0 then nativeBound(nd pretend Nat,w) else nativeCapacity(groups,groupRadix);
  if cap>maxUsed then error "Radix conversion size overflow";storageSize(checkedAdd(cap,1));
  if recursiveInput?(groups,cap,groupBits) then {
   -- Scan directly into LSF grouped storage, with no substring and one cached
   -- String length. The fresh Digit/Nat arrays have identical Word-slot layout.
   input:NewArray(Digit):=newDigits(storageSize groups);remaining:=nd;position:=groups;
   i:=first;take:=nd rem group;if take=0 then take:=group;
   while remaining>0 repeat {
    begin:=i;j:SingleInteger:=0;while j<take repeat {i:=advance(s,i,len);j:=j+1;}
    value:=scanDigits(s,begin,i,base,len)$Nat;position:=position-1;
    set!(input,coerce(position)$Index,coerce(value)$Digit);
    remaining:=remaining-take;take:=group;
   }
   return(fromGroups(groupRadix,input pretend NewArray(Nat),neg),nextPos);
  }
  a:=fresh cap;
  if w>0 then {
   clear!(a,0,cap);remaining:=nd;i:=first;take:=nd rem group;if take=0 then take:=group;
   while remaining>0 repeat {
    begin:=i;j:SingleInteger:=0;while j<take repeat {i:=advance(s,i,len);j:=j+1;}
    value:=scanDigits(s,begin,i,base,len)$Nat;remaining:=remaining-take;
    offset:=checkedMul(remaining pretend Nat,w);q:=offset quo n64;b:=offset rem n64;
    low:=Bits64__ShL(value pretend BBits,b pretend BNat);
    write(a,q,Bits64__Or(read(a,q) pretend BBits,low) pretend Nat);
    if b>0 and q+1<cap then {
     high:=Bits64__ShR(value pretend BBits,(n64-b) pretend BNat);
     write(a,q+1,Bits64__Or(read(a,q+1) pretend BBits,high) pretend Nat);
    }
    take:=group;
   }
   return(publish(a,cap,neg),nextPos);
  }
  remaining:=nd;i:=first;take:=nd rem group;if take=0 then take:=group;u:Nat:=0;
  while remaining>0 repeat {
   begin:=i;j:SingleInteger:=0;while j<take repeat {i:=advance(s,i,len);j:=j+1;}
   value:=scanDigits(s,begin,i,base,len)$Nat;
   -- The first partial group also uses D: the initial magnitude is zero.
   carry:=mul!(rw(a,u),coerce(groupRadix)$Digit,coerce(value)$Digit);
   if carry~=0@Digit then {write(a,u,coerce(carry)$Digit);u:=u+1;}
   remaining:=remaining-take;take:=group;
  }
  (publish(a,u,neg),nextPos);
 }
 local prefix!(s:String,neg:Boolean,r:SingleInteger):SingleInteger=={
  i:SingleInteger:=1;if neg then {s.i:=char "-";i:=i+1;}
  if r~=10 then {
   if r>=10 then {s.i:=digitCharacter(r quo 10);i:=i+1;}
   s.i:=digitCharacter(r rem 10);i:=i+1;s.i:=char "r";i:=i+1;
  }
  i;
 }
 local stringSize(n:Nat):SingleInteger=={
  if n>((max$Int)@Int pretend Nat)-1 then error "Integer: output too long";n pretend SingleInteger;
 }
 format(x:BValue,radix:SingleInteger):String=={
  checkRadix radix;
  if small? x then return format(signed x,radix)$Int;
  neg:=negative? x;bits:=bitLength x;w:=powerTwoWidth radix;
  prefix:SingleInteger:=(if neg then 1 else 0)+(if radix=10 then 0 else if radix<10 then 2 else 3);
  if w>0 then {
   n:=bits quo w+(if bits rem w=0 then 0@Nat else 1@Nat);
   s:String:=new(stringSize(plus(n,prefix pretend Nat)),char 0);
   outPos:=prefix!(s,neg,radix);src:=ro(array x,count x);p:=n;
   while p>0 repeat {p:=p-1;d:=radixDigit(src,coerce(p)$Index,w)$DigitArithmetic;s.outPos:=digitCharacter(coerce(d)$Digit pretend SingleInteger);outPos:=outPos+1;}
   s;
  }
  else {
   import from NewArray(Nat),RadixParameters;
   inline from NewArray(Nat);
   (power,groups):=groupsOf(x,radix pretend Nat);t:=length groups;
   base:Nat:=radix pretend Nat;leading:=elt(groups,coerce(t-1)$Index);
   leadingWidth:Nat:=1;v:=leading;while v>=base repeat {v:=v quo base;leadingWidth:=leadingWidth+1;}
   characters:=checkedAdd(checkedMul(t-1,power),leadingWidth);
   s:String:=new(stringSize(checkedAdd(characters,prefix pretend Nat)),char 0);
   outPos:=prefix!(s,neg,radix);position:=t;
   while position>0 repeat {
    position:=position-1;value:=elt(groups,coerce(position)$Index);
    width:=if position=t-1 then leadingWidth else power;
    endPos:=outPos+(width pretend SingleInteger);cursor:=endPos;
    while cursor>outPos repeat {
     cursor:=cursor-1;s.cursor:=digitCharacter((value rem base) pretend SingleInteger);value:=value quo base;
    }
    outPos:=endPos;
   }
   s;
  }
 }
 local writeGroup!(stream:TextWriter,value:Nat,width:Nat,base:Nat):()=={
  place:Nat:=1;i:Nat:=1;while i<width repeat {place:=place*base;i:=i+1;}
  repeat {
   write!(stream,digitCharacter((value quo place) pretend SingleInteger));
   if place=1 then break;value:=value rem place;place:=place quo base;
  }
 }
 writeTo(stream:TextWriter,x:BValue,base:SingleInteger):()=={
  import from NewArray(Nat);inline from NewArray(Nat);
  checkRadix base;
  if negative? x then write!(stream,char "-");
  if base~=10 then {
   if base>=10 then write!(stream,digitCharacter(base quo 10));
   write!(stream,digitCharacter(base rem 10));write!(stream,char "r");
  }
  b:Nat:=base pretend Nat;
  if count x<=1 then {
   v:=word x;width:Nat:=1;t:=v;while t>=b repeat {width:=width+1;t:=t quo b;}
   writeGroup!(stream,v,width,b);return;
  }
  binaryWidth:=powerTwoWidth base;
  if binaryWidth>0 then {
   bits:=bitLength x;n:=bits quo binaryWidth+(if bits rem binaryWidth=0 then 0@Nat else 1@Nat);
   while n>0 repeat {n:=n-1;write!(stream,digitCharacter(coerce(radixDigit(x,coerce(n)$Index,binaryWidth))$Digit pretend SingleInteger));}
  }
  else {
   (power,groups):=groupsOf(x,b);t:=length groups;leading:=elt(groups,coerce(t-1)$Index);
   width:Nat:=1;v:=leading;while v>=b repeat {width:=width+1;v:=v quo b;}
   writeGroup!(stream,leading,width,b);t:=t-1;
   while t>0 repeat {t:=t-1;writeGroup!(stream,elt(groups,coerce(t)$Index),power,b);}
  }
 }
}
