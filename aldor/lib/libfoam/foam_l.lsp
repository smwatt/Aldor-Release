;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;;
;;; foam_l.lsp: FOAM Operations for Common Lisp
;;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;;
;;; This file is part of Aldor.
;;;
;;; Aldor is licensed under the Apache License, Version 2.0.
;;;
;;;
;;; See legal/LICENSE in the Aldor distribution for details.
;;;
;;; Copyright (C) 1990-2026 Stephen M. Watt.
;;;
;;; Client files should begin with
;;;   (in-package "FOAM-USER")
;;;
;;; To Do:
;;;   Test cases.
;;;   Scan and format functions need to be rewritten to handle complete syntax.
;;;   Deftypes for each Foam type?
;;;

(defpackage "FOAM" (:use "COMMON-LISP"))
(defpackage "FOAM-USER" (:use "COMMON-LISP" "FOAM") (:shadow "ZEROP"))
(in-package "FOAM-USER")

;; Historical generated Bool casts spell their Word zero-test ZEROP. A hosted
;; Word can carry a number, a machine Bool through an erased closure result,
;; or a traced reference. Native zero/Nil/false are the same zero carrier;
;; non-Nil references and true are nonzero. Keep CL:ZEROP's numeric checks in
;; the production numeric runtime, and give only generated code this adapter.
(declaim (inline zerop))
(defun zerop (value)
  (or (null value) (and (numberp value) (cl:zerop value))))
(in-package "FOAM")

;; Forward function interfaces used before their definitions/companions load.
(declaim (ftype (function (t) t) foam-function-info insert-types type2init)
         (ftype (function (t t) t) foam-record-module |FoamPointerEQ|))

(export '(
 compile-as-file cases

 |Nil| |Clos| |Char| |Bool| |Byte| |HInt| |SInt| |BInt| |SFlo| |DFlo| |Ptr|
 |Word| |Box| |Arb| |Env| |Level| |Arr| |Record| |Prog|

 |ClosInit| |CharInit| |BoolInit| |ByteInit| |HIntInit| |SIntInit| 
 |BIntInit| |SFloInit| |DFloInit| |PtrInit| |WordInit| |ArbInit| |EnvInit|
 |ArrInit| |RecordInit| |LevelInit| |BoxInit|

 |BoolFalse| |BoolTrue| |BoolNot| |BoolAnd| |BoolOr| |BoolEQ| |BoolNE|

 |CharSpace| |CharNewline| |CharTab| |CharMin| |CharMax| |CharIsDigit|
 |CharIsLetter| |CharEQ| |CharNE| |CharLT| |CharLE|
 |CharLower| |CharUpper| |CharOrd| |CharNum| |CharCode0|

 |SFlo0| |SFlo1| |SFloMin| |SFloMax| |SFloEpsilon| |SFloIsZero|
 |SFloIsNeg| |SFloIsPos| |SFloEQ| |SFloNE| |SFloLT|
 |SFloLE| |SFloNegate| |SFloPrev| |SFloNext| |SFloPlus|
 |SFloMinus| |SFloTimes| |SFloTimesPlus| |SFloDivide|
 |SFloRPlus| |SFloRMinus| |SFloRTimes| |SFloRTimesPlus|
 |SFloRDivide| |SFloDissemble| |SFloAssemble|
 |SFloRound| |SFloTruncate| |SFloFraction|

 |DFlo0| |DFlo1| |DFloMin| |DFloMax| |DFloEpsilon|
 |DFloIsZero| |DFloIsNeg| |DFloIsPos| |DFloEQ| |DFloNE|
 |DFloLT| |DFloLE| |DFloNegate| |DFloPrev| |DFloNext|
 |DFloPlus| |DFloMinus| |DFloTimes| |DFloTimesPlus|
 |DFloDivide| |DFloRPlus| |DFloRMinus| |DFloRTimes|
 |DFloRTimesPlus| |DFloRDivide| |DFloDissemble|
 |DFloAssemble| |Byte0| |Byte1| |ByteMin| |ByteMax|
 |DFloRound| |DFloTruncate| |DFloFraction|

 |HInt0| |HInt1| |HIntMin| |HIntMax|

 |SInt0| |SInt1| |SIntMin| |SIntMax| |SIntIsZero| |SIntIsNeg|
 |SIntIsPos| |SIntIsEven| |SIntIsOdd| |SIntEQ| |SIntNE|
 |SIntLT| |SIntLE| |SIntNegate| |SIntPrev| |SIntNext|
 |SIntPlus| |SIntMinus| |SIntTimes| |SIntTimesPlus|
 |SIntMod| |SIntQuo| |SIntRem| |SIntDivide| |SIntGcd|
 |SIntPlusMod| |SIntMinusMod| |SIntTimesMod|
 |SIntTimesModInv| |SIntLength| |SIntShiftUp|
 |SIntShiftDn| |SIntBit| |SIntNot| |SIntAnd| |SIntOr| |SIntXOr|

 |WordTimesDouble| |WordDivideDouble| |WordPlusStep| |WordTimesStep|

 |BInt0| |BInt1| |BIntIsZero| |BIntIsNeg| |BIntIsPos| |BIntIsEven|
 |BIntIsOdd| |BIntIsSingle| |BIntEQ| |BIntNE| |BIntLT|
 |BIntLE| |BIntNegate| |BIntPrev| |BIntNext| |BIntPlus|
 |BIntMinus| |BIntTimes| |BIntTimesPlus| |BIntMod|
 |BIntQuo| |BIntRem| |BIntDivide| |BIntGcd|
 |BIntSIPower| |BIntBIPower| |BIntLength| |BIntShiftUp|
 |BIntShiftDn| |BIntBit|

 |PtrNil| |PtrIsNil| |PtrMagicEQ| |PtrEQ| |PtrNE|

 |FormatSFlo| |FormatDFlo| |FormatSInt| |FormatBInt|
 |fgetss| |fputss|

 |ScanSFlo| |ScanDFlo| |ScanSInt| |ScanBInt|

 |SFloToDFlo| |DFloToSFlo| |ByteToSInt| |SIntToByte| |HIntToSInt|
 |SIntToHInt| |SIntToBInt| |BIntToSInt| |SIntToSFlo|
 |SIntToDFlo| |BIntToSFlo| |BIntToDFlo| |Int16ToFlo32| |Nat16ToFlo32|
 |Int16ToFlo64| |Nat16ToFlo64| |Int32ToFlo64| |Nat32ToFlo64| |PtrToSInt|
 |SIntToPtr| |BoolToSInt|

 |ArrToSFlo| |ArrToDFlo| |ArrToSInt| |ArrToBInt|

 |PlatformRTE| |PlatformOS| |Halt| |Host_UsesBdwGc|
 |TryBoxIData| |UnboxIData| |IsBoxIData|
 |RepCellLow| |RepCellHigh| |RepCellJoin|
 |DataBufferPrepare| |DataBufferEnsure| |DataBufferGet| |DataBufferSet| |DataBufferCapture| |DataCall|
 |BoxBits32| |BoxInt32| |BoxFlo32| |BoxBits128| |BoxRec|
 |UnboxBits32| |UnboxInt32| |UnboxFlo32| |UnboxBits128| |UnboxRec|
 |IsBoxBits32| |IsBoxInt32| |IsBoxFlo32| |IsBoxBits128| |IsBoxRec|
 |BoxBits64| |BoxInt64| |BoxNat64| |BoxFlo64|
 |UnboxBits64| |UnboxInt64| |UnboxNat64| |UnboxFlo64|
 |IsBoxBits64| |IsBoxInt64| |IsBoxNat64| |IsBoxFlo64|
 |Box32Bits64| |Box32Int64| |Box32Nat64| |Box32Flo64| |Box32Bits128| |Box64Bits128|
 |Pair_New| |Pair_Car| |Pair_Cdr| |Pair_SetCar| |Pair_SetCdr|
 |BoxPair| |UnboxPair| |IsBoxPair|
 |BoxArr| |UnboxArr| |IsBoxArr|
 |BoxHet| |UnboxHet| |IsBoxHet|
 |BoxGar| |UnboxGar| |IsBoxGar|

 |Clos| |CCall| |ClosEnv| |ClosFun| |SetClosEnv| |SetClosFun|
 |DDecl| |RecDDecl| |RNew| |ANew| |RElt| |EElt| |AElt| |Lex|
 |SetLex| |SetRElt| |SetAElt| |SetEElt|
 |FoamRawRecordFormat| |FoamRawRecordNew| |FoamRawRecordElt| |FoamTRNew| |FoamTRGet| |FoamTRSet| |RawRepSize|
 |SizeOfInt8| |SizeOfInt16| |SizeOfInt32| |SizeOfInt64| |SizeOfInt128|
 |SizeOfNil| |SizeOfChar| |SizeOfBool| |SizeOfByte| |SizeOfHInt|
 |SizeOfSInt| |SizeOfBInt| |SizeOfSFlo| |SizeOfDFlo| |SizeOfWord|
 |SizeOfClos| |SizeOfPtr| |SizeOfRec| |SizeOfArr| |SizeOfTR|
 |FoamFree| |StoForceGC| |StoInHeap| |StoIsWritable|

 declare-prog declare-type
 defprog ignore-var block-return
 |FoamDeclareFluid| |FoamFluidValue| |SetFoamFluidValue| |FoamFluidScope|
 |FoamCatchValue| |FoamCatchVoid| |FoamThrow| |FoamProtect|
 defspecials file-exports file-imports
 typed-let foamfn |FoamProg| |alloc-prog-info|

 |MakeEnv| |EnvLevel| |EnvNext| |EnvInfo| |SetEnvInfo| |FoamEnvEnsure|
 |MakeLit| |MakeByteLit| |MakeLevel|
 |printNewLine| |printChar| |printString| |printSInt| |printBInt| |printSFloat|
 |printDFloat| 
 |strLength| |formatSInt| |formatBInt| |formatSFloat| |formatDFloat|
 
 |ProgHashCode| |SetProgHashCode| |ProgFun|
 |G-mainArgc| |G-mainArgv|
 |stdinFile| |stdoutFile| |stderrFile|
 |fputc| |fputs| |foamfun|


 ;; trancendental functions
 |sqrt| |pow| |log| |exp| |sin| |cos| |tan| |sinh| |cosh| |tanh| 
 |asin| |acos| |atan| |atan2|

 ;; debuging
 |fiSetDebugVar| |fiGetDebugVar| |fiSetDebugger| |fiGetDebugger|
 ;; Blatent hacks..
 |G-stdoutVar| |G-stdinVar| |G-stderrVar|
 |fiStrHash|

 axiomxl-file-init-name
 axiomxl-global-name
))


;; type defs for Foam types
;; ANSI Common Lisp removed STRING-CHAR. This is the host character type;
;; byte-character operation semantics are not widened by this type spelling.
(deftype |Char| () 'character)
(deftype |Clos| () 'list)
;; Program values are host functions; NIL initializes an unassigned slot.
(deftype |Prog| () '(or null function))
(deftype |Bool| () '(member t nil))
(deftype |Byte| () 'unsigned-byte)
(deftype |HInt| () '(integer #.(- (expt 2 15)) #.(1- (expt 2 15))))
(deftype |SInt| () 'fixnum)

#+:AKCL
(deftype |BInt| () t)
#-:AKCL
(deftype |BInt| () 'integer)

(deftype |SFlo| () 'short-float)

#+:AKCL
(deftype |DFlo| () t)
#-:AKCL
(deftype |DFlo| () 'long-float)

(deftype |Level| () t) ;; structure??

(deftype |Nil|  () t)
(deftype |Ptr|  () t)
(deftype |Word| () t)
(deftype |Box| () '(or fixnum vector double-float cons structure-object))
(deftype |Arr|  () t)
(deftype |Record| () t)
(deftype |Arb|  () t)
(deftype |Env|  () t)  ; (or cons nil)

;; default values for types.  Used as initializers in lets.
(defconstant |CharInit| (the |Char| '#\Space))
(defconstant |ClosInit| (the |Clos| nil))
(defconstant |BoolInit| (the |Bool| nil))
(defconstant |ByteInit| (the |Byte| 0))
(defconstant |HIntInit| (the |HInt| 0))
(defconstant |SIntInit| (the |SInt| 0))
(defconstant |BIntInit| (the |BInt|  0))
(defconstant |SFloInit| (the |SFlo| 0.0s0))
(defconstant |DFloInit| (the |DFlo| 0.0d0))
(defconstant |PtrInit|  (the |Ptr|  nil))
(defconstant |ArrInit|  (the |Arr|  nil))
(defconstant |RecordInit|  (the |Record|  nil))
(defconstant |WordInit| (the |Word| nil))
(defconstant |BoxInit| #())
(defconstant |ArbInit|  (the |Arb|  nil))
(defconstant |EnvInit|  (the |Env|  nil))
(defconstant |LevelInit|  (the |Level|  nil))

;; Bool values are assumed to be either 'T or NIL.
;; Thus non-nil values are canonically represented.
(defmacro |BoolFalse|     () NIL)
(defmacro |BoolTrue|      () 'T)
(defmacro |BoolNot|      (x) `(NOT ,x))
(defmacro |BoolAnd|    (x y)
  `(let ((xx ,x) (yy ,y)) (AND xx yy))) ;; force evaluation of both args
(defmacro |BoolOr|     (x y)
  `(let ((xx ,x) (yy ,y)) (OR  xx yy))) ;; force evaluation of both args
(defmacro |BoolEQ|     (x y) `(EQ ,x ,y))
(defmacro |BoolNE|     (x y) `(NOT (|BoolEQ| ,x ,y)))

(defconstant |CharCode0| (code-char 0))

(defmacro |CharSpace|    () '#\Space)
(defmacro |CharNewline|  () '#\Newline)
(defmacro |CharTab| () #\Tab)
(defmacro |CharMin|      ()  |CharCode0|)
(defmacro |CharMax|      ()  #.(code-char 255))
(defmacro |CharIsDigit| (x) `(if (DIGIT-CHAR-P (the |Char| ,x)) 't nil))
(defmacro |CharIsLetter|(x) `(ALPHA-CHAR-P (the |Char| ,x)))
(defmacro |CharLT|    (x y) `(CHAR< (the |Char| ,x) (the |Char| ,y)))
(defmacro |CharLE|    (x y) `(CHAR<= (the |Char| ,x) (the |Char| ,y)))
(defmacro |CharEQ|    (x y) `(CHAR= (the |Char| ,x) (the |Char| ,y)))
(defmacro |CharNE|    (x y) `(CHAR/= (the |Char| ,x) (the |Char| ,y)))
(defmacro |CharLower|   (x) `(the |Char| (CHAR-DOWNCASE (the |Char| ,x))))
(defmacro |CharUpper|   (x) `(the |Char| (CHAR-UPCASE (the |Char| ,x))))
(defmacro |CharOrd|     (x) `(CHAR-INT (the |Char| ,x)))
(defmacro |CharNum|     (x) `(CODE-CHAR (the |SInt| ,x)))

(defmacro |SFlo0|        () 0.0s0)
(defmacro |SFlo1|        () 1.0s0)
(defmacro |SFloMin|      () least-positive-normalized-single-float)
(defmacro |SFloMax|      () most-positive-short-float)
(defmacro |SFloEpsilon|  () (scale-float 1.0f0 -23))
(defmacro |SFloIsZero|  (x) `(zerop (the |SFlo| ,x)))
(defmacro |SFloIsNeg|   (x) `(minusp (the |SFlo| ,x)))
(defmacro |SFloIsPos|   (x) `(plusp (the |SFlo| ,x)))
(defmacro |SFloLT|    (x y) `(< (the |SFlo| ,x) (the |SFlo| ,y)))
(defmacro |SFloLE|    (x y) `(<= (the |SFlo| ,x) (the |SFlo| ,y)))
(defmacro |SFloEQ|    (x y) `(= (the |SFlo| ,x) (the |SFlo| ,y)))
(defmacro |SFloNE|    (x y) `(/= (the |SFlo| ,x) (the |SFlo| ,y)))
(defmacro |SFloNegate|  (x) `(the |SFlo| (- (the |SFlo| ,x))))
(defmacro |SFloPlus| (x y) `(|Flo32_Add| ,x ,y))
(defmacro |SFloMinus| (x y) `(the |SFlo| (- (the |SFlo| ,x) (the |SFlo| ,y))))
(defmacro |SFloTimes| (x y) `(the |SFlo| (* (the |SFlo| ,x) (the |SFlo| ,y))))
(defmacro |SFloTimesPlus| (x y z)
  `(|Flo32_MulAdd| ,x ,y ,z))
(defmacro |SFloDivide|	(x y) `(the |SFlo| (/ (the |SFlo| ,x) (the |SFlo| ,y))))
(defmacro |SFloRPlus| (x y r) `(foam-legacy-rounded 32 '+ ,x ,y nil ,r))
(defmacro |SFloRMinus| (x y r) `(foam-legacy-rounded 32 '- ,x ,y nil ,r))
(defmacro |SFloRTimes| (x y r) `(foam-legacy-rounded 32 '* ,x ,y nil ,r))
(defmacro |SFloRTimesPlus| (x y z r) `(foam-legacy-rounded 32 'times-plus ,x ,y ,z ,r))
(defmacro |SFloRDivide| (x y r) `(foam-legacy-rounded 32 '/ ,x ,y nil ,r))

;; These are no longer foam builtins
;;(defmacro |SFloRound|    (x) `(the |BInt| (round (the |SFlo| ,x))))
;;(defmacro |SFloTruncate| (x) `(the |BInt| (truncate (the |SFlo| ,x))))
;;(defmacro |SFloFloor|    (x) `(the |BInt| (floor (the |SFlo| ,x))))
;;(defmacro |SFloCeiling|  (x) `(the |BInt| (ceiling (the |SFlo| ,x))))

(defmacro |DFlo0|         () 0.0d0)
(defmacro |DFlo1|         () 1.0d0)
(defmacro |DFloMin|       () least-positive-normalized-double-float)
(defmacro |DFloMax|       () most-positive-long-float)
(defmacro |DFloEpsilon|   () (scale-float 1.0d0 -52))
(defmacro |DFloIsZero|   (x) `(zerop (the |DFlo| ,x)))
(defmacro |DFloIsNeg|    (x) `(minusp (the |DFlo| ,x)))
(defmacro |DFloIsPos|    (x) `(plusp (the |DFlo| ,x)))
(defmacro |DFloLE|     (x y) `(<= (the |DFlo| ,x) (the |DFlo| ,y)))
(defmacro |DFloEQ|     (x y) `(= (the |DFlo| ,x) (the |DFlo| ,y)))
(defmacro |DFloLT|     (x y) `(< (the |DFlo| ,x) (the |DFlo| ,y)))
(defmacro |DFloNE|     (x y) `(/= (the |DFlo| ,x) (the |DFlo| ,y)))
(defmacro |DFloNegate|   (x) `(the |DFlo| (- (the |DFlo| ,x))))
(defmacro |DFloPlus|   (x y) `(the |DFlo| (+ (the |DFlo| ,x) (the |DFlo| ,y))))
(defmacro |DFloMinus|  (x y) `(the |DFlo| (- (the |DFlo| ,x) (the |DFlo| ,y))))
(defmacro |DFloTimes|  (x y) `(the |DFlo| (* (the |DFlo| ,x) (the |DFlo| ,y))))
(defmacro |DFloDivide| (x y) `(the |DFlo| (/ (the |DFlo| ,x) (the |DFlo| ,y))))
(defmacro |DFloTimesPlus| (x y z)
  `(|Flo64_MulAdd| ,x ,y ,z))

(defmacro |DFloRPlus| (x y r) `(foam-legacy-rounded 64 '+ ,x ,y nil ,r))
(defmacro |DFloRMinus| (x y r) `(foam-legacy-rounded 64 '- ,x ,y nil ,r))
(defmacro |DFloRTimes| (x y r) `(foam-legacy-rounded 64 '* ,x ,y nil ,r))
(defmacro |DFloRTimesPlus| (x y z r) `(foam-legacy-rounded 64 'times-plus ,x ,y ,z ,r))
(defmacro |DFloRDivide| (x y r) `(foam-legacy-rounded 64 '/ ,x ,y nil ,r))


;; Legacy Machine conversion contracts. Use an exact quotient/remainder:
;; Common Lisp ROUND's ties-to-even rule differs from the legacy strict-half
;; rule. Return exactly one FOAM value, including for TRUNCATE.
(defun foam-legacy-float-rational (name value single-p)
  (unless (floatp value) (error "~A: expected a flonum" name))
  (handler-case (rational (coerce value (if single-p 'single-float 'double-float)))
    (arithmetic-error () (error "~A: non-finite conversion" name))))
(defun foam-legacy-round-integer (name value mode single-p)
  (unless (and (integerp mode) (<= 0 mode 4))
    (error "~A: invalid rounding mode ~S" name mode))
  (let* ((x (foam-legacy-float-rational name value single-p))
         (q (truncate x)))
    (values (case mode
      (1 (+ q (if (> (abs (- x q)) 1/2) (if (minusp x) -1 1) 0)))
      (2 (ceiling x)) (3 (floor x)) (otherwise q)))))
(defun |SFloRound| (x mode) (foam-legacy-round-integer "SFloRound" x mode t))
(defun |DFloRound| (x mode) (foam-legacy-round-integer "DFloRound" x mode nil))
(defun |SFloTruncate| (x) (foam-legacy-round-integer "SFloTruncate" x 0 t))
(defun |DFloTruncate| (x) (foam-legacy-round-integer "DFloTruncate" x 0 nil))
(defun foam-legacy-float-fraction (name value single-p)
  (let* ((x (foam-legacy-float-rational name value single-p))
         (r (- x (truncate x))))
    (coerce r (if single-p 'single-float 'double-float))))
(defun |SFloFraction| (x) (foam-legacy-float-fraction "SFloFraction" x t))
(defun |DFloFraction| (x) (foam-legacy-float-fraction "DFloFraction" x nil))
;;(defmacro |DFloFloor|    (x) `(the |BInt| (floor (the |DFlo| ,x))))
;;(defmacro |DFloCeiling|  (x) `(the |BInt| (ceiling (the |DFlo| ,x))))

(defmacro |Byte0|         () 0)
(defmacro |Byte1|         () 1)
(defmacro |ByteMin|       () 0)
(defmacro |ByteMax|       () 255)

(defmacro |HInt0|         () 0)
(defmacro |HInt1|         () 1)
(defmacro |HIntMin|       () #.(- (expt 2 15)))
(defmacro |HIntMax|       () #.(1- (expt 2 15)))

(defmacro |SInt0|         () 0)
(defmacro |SInt1|         () 1)
(defmacro |SIntMin|       () `(the |SInt| most-negative-fixnum))
(defmacro |SIntMax|       () `(the |SInt| most-positive-fixnum))
(defmacro |SIntIsZero|   (x) `(zerop (the |SInt| ,x)))
(defmacro |SIntIsNeg|    (x) `(minusp (the |SInt| ,x)))
(defmacro |SIntIsPos|    (x) `(plusp (the |SInt| ,x)))
(defmacro |SIntIsEven|   (x) `(evenp (the |SInt| ,x)))
(defmacro |SIntIsOdd|    (x) `(oddp (the |SInt| ,x)))
(defmacro |SIntLE|     (x y) `(<= (the |SInt| ,x) (the |SInt| ,y)))
(defmacro |SIntEQ|     (x y) `(= (the |SInt| ,x) (the |SInt| ,y)))
(defmacro |SIntLT|     (x y) `(< (the |SInt| ,x) (the |SInt| ,y)))
(defmacro |SIntNE|     (x y) `(/= (the |SInt| ,x) (the |SInt| ,y)))
(defmacro |SIntNegate|   (x) `(the |SInt| (- (the |SInt| ,x))))
(defmacro |SIntPrev|      (x) `(the |SInt| (1- (the |SInt| ,x))))
(defmacro |SIntNext|      (x) `(the |SInt| (1+ (the |SInt| ,x))))
(defmacro |SIntPlus|   (x y) `(the |SInt| (+ (the |SInt| ,x) (the |SInt| ,y))))
(defmacro |SIntMinus|  (x y) `(the |SInt| (- (the |SInt| ,x) (the |SInt| ,y))))
(defmacro |SIntTimes|  (x y) `(the |SInt| (* (the |SInt| ,x) (the |SInt| ,y))))
(defmacro |SIntTimesPlus| (x y z)
  `(the |SInt| (+ (* (the |SInt| ,x) (the |SInt| ,y)) (the |SInt| ,z))))
(defmacro |SIntMod|    (x y) `(the |SInt| (mod(the |SInt| ,x) (abs (the |SInt| ,y)))))
(defmacro |SIntQuo|    (x y)
  `(the |SInt| (values (truncate (the |SInt| ,x) (the |SInt| ,y)))))
(defmacro |SIntRem|    (x y) `(the |SInt| (rem(the |SInt| ,x)(the |SInt| ,y))))
;;! declare all let variables
(defmacro |SIntDivide| (x y) `(truncate (the |SInt| ,x) (the |SInt| ,y)))
(defmacro |SIntGcd|  (x y) `(the |SInt| (gcd (the |SInt| ,x) (the |SInt| ,y))))

(defmacro |SIntPlusMod|  (a b c)
  `(the |SInt| (mod (+ (the |SInt| ,a) (the |SInt| ,b)) (the |SInt| ,c))))
(defmacro |SIntMinusMod| (a b c)
  `(the |SInt| (mod (- (the |SInt| ,a) (the |SInt| ,b)) (the |SInt| ,c))))
(defmacro |SIntTimesMod| (a b c)
  `(the |SInt| (mod (* (the |SInt| ,a) (the |SInt| ,b)) (the |SInt| ,c))))
;; |SIntTimesModInv|
(defmacro |SIntLength|  (x) `(the |SInt| (integer-length (the |SInt| ,x))))
(defmacro |SIntShiftUp| (x y) `(the |SInt| (ash (the |SInt| ,x) (the |SInt| ,y))))
(defmacro |SIntShiftDn| (x y) `(the |SInt| (ash (the |SInt| ,x) (the |SInt| (- (the |SInt| ,y))))))

(defmacro |SIntBit|   (x i)
  `(let ((xx ,x) (ii ,i)) (declare (type |SInt| xx ii)) (logbitp ii xx)))
(defmacro |SIntNot|     (a) `(the |SInt| (lognot (the |SInt| ,a))))
(defmacro |SIntAnd|   (a b)
  `(the |SInt| (logand (the |SInt| ,a) (the |SInt| ,b))))
(defmacro |SIntOr|    (a b)
  `(the |SInt| (logior (the |SInt| ,a) (the |SInt| ,b))))

;; WordTimesDouble
;; WordDivideDouble
;; WordPlusStep
;; WordTimesStep

(defmacro |SIntSIPower| (x y)
  `(let ((xx ,x) (yy ,y))
     (declare (type |SInt| xx yy))
     (if (minusp yy) (error "cannot raise integers to negative powers")
       (the |SInt| (expt xx yy)))))
(defmacro |SIntBIPower| (x y)
  `(let ((xx ,x) (yy ,y))
     (declare (type |SInt| xx))
     (declare (type |BInt| yy))
     (if (minusp yy) (error "cannot raise integers to negative powers")
       (the |SInt| (expt xx yy)))))

(defmacro |BInt0|        () 0)
(defmacro |BInt1|        () 1)
(defmacro |BIntIsZero|  (x) `(zerop (the |BInt| ,x)))
(defmacro |BIntIsNeg|   (x) `(minusp(the |BInt| ,x)))
(defmacro |BIntIsPos|   (x) `(plusp (the |BInt| ,x)))
(defmacro |BIntIsEven|  (x) `(evenp (the |BInt| ,x)))
(defmacro |BIntIsOdd|   (x) `(oddp  (the |BInt| ,x)))
(defmacro |BIntIsSingle| (x) `(typep ,x '|SInt|))
(defmacro |BIntLE|    (x y) `(<= (the |BInt| ,x) (the |BInt| ,y)))
(defmacro |BIntEQ|    (x y) `(=  (the |BInt| ,x) (the |BInt| ,y)))
(defmacro |BIntLT|    (x y) `(<  (the |BInt| ,x) (the |BInt| ,y)))
(defmacro |BIntNE|    (x y) `(/= (the |BInt| ,x) (the |BInt| ,y)))
(defmacro |BIntNegate|  (x) `(the |BInt| (-   (the |BInt| ,x))))
(defmacro |BIntPrev|     (x) `(the |BInt| (1-  (the |BInt| ,x))))
(defmacro |BIntNext|     (x) `(the |BInt| (1+  (the |BInt| ,x))))
(defmacro |BIntPlus|  (x y) `(the |BInt| (+ (the |BInt| ,x) (the |BInt| ,y))))
(defmacro |BIntMinus| (x y) `(the |BInt| (- (the |BInt| ,x) (the |BInt| ,y))))
(defmacro |BIntTimes| (x y) `(the |BInt| (* (the |BInt| ,x) (the |BInt| ,y))))
(defmacro |BIntTimesPlus| (x y z)
  `(the |BInt| (+ (* (the |BInt| ,x) (the |BInt| ,y)) (the |BInt| ,z))))
(defmacro |BIntMod|   (x y) `(the |BInt| (mod(the |BInt| ,x) (abs (the |BInt| ,y)))))
(defmacro |BIntQuo|   (x y)
  `(the |BInt| (values (truncate (the |BInt| ,x) (the |BInt| ,y)))))
(defmacro |BIntRem|   (x y)
  `(the |BInt| (rem (the |BInt| ,x) (the |BInt| ,y))))
(defmacro |BIntDivide| (x y) `(truncate (the |BInt| ,x) (the |BInt| ,y)))
(defmacro |BIntGcd|   (x y)
  `(the |BInt| (gcd (the |BInt| ,x) (the |BInt| ,y))))
(defmacro |BIntSIPower| (x y)
  `(let ((xx ,x) (yy ,y))
     (declare (type |BInt| xx))
     (declare (type |SInt| yy))
     (if (minusp yy) (error "cannot raise integers to negative powers")
       (the |BInt| (expt xx yy)))))
(defmacro |BIntBIPower| (x y)
  `(let ((xx ,x) (yy ,y))
     (declare (type |BInt| xx))
     (declare (type |BInt| yy))
     (if (minusp yy) (error "cannot raise integers to negative powers")
       (the |BInt| (expt xx yy)))))
(defmacro |BIntLength|  (x) `(the |SInt| (integer-length (the |BInt| ,x))))
(defmacro |BIntShiftUp| (x y) `(the |BInt| (ash (the |BInt| ,x)(the |SInt| ,y))))
(defmacro |BIntShiftDn| (x y) `(the |BInt| (ash (the |BInt| ,x) (the |SInt| (- (the |SInt| ,y))))))

(defmacro |BIntBit|   (x i)
  `(let ((xx ,x) (ii ,i)) (declare (type |BInt| xx) (type |SInt| ii))
	(logbitp ii xx)))
;;(defmacro |BIntAbs|     (x) `(the |BInt| (abs (the |BInt| ,x))))

(defmacro |PtrNil|      () ())
(defun |FoamPointerIsNil| (x)
  (or (null x)
      #+sbcl (and (typep x 'sb-sys:system-area-pointer)
                  (zerop (sb-sys:sap-int x)))))
(defmacro |PtrIsNil| (x) `(|FoamPointerIsNil| ,x))
(defun |PtrToSInt| (pointer)
  (cond ((|FoamPointerIsNil| pointer) 0)
        #+sbcl
        ((typep pointer 'sb-sys:system-area-pointer)
         (let* ((address (sb-sys:sap-int pointer))
                (signed (if (logbitp (1- sb-vm:n-word-bits) address)
                            (- address (ash 1 sb-vm:n-word-bits)) address)))
           (unless (typep signed 'fixnum)
             (error "PtrToSInt: address outside hosted SInt range"))
           signed))
        (t (error "PtrToSInt: protected hosted object has no numeric address"))))
(defun |SIntToPtr| (integer)
  (unless (typep integer 'fixnum)
    (error "SIntToPtr: value outside hosted SInt range"))
  (cond ((zerop integer) nil)
        #+sbcl (t (sb-sys:int-sap (logand integer (1- (ash 1 sb-vm:n-word-bits)))))
        #-sbcl (t (error "SIntToPtr: native address transport unavailable"))))
(defmacro |PtrEQ|    (x y) `(|FoamPointerEQ| ,x ,y))
(defmacro |PtrNE|    (x y) `(not (|FoamPointerEQ| ,x ,y)))

;; |WordTimesDouble| |WordDivideDouble| |WordPlusStep| |WordTimesStep|


;;(defvar |FoamOutputString|
;;  (make-array 80 :element-type 'string-char :adjustable t :fill-pointer 0))
(defun foam-format-write (text arr i)
  (let ((end (+ i (length text)))
        (capacity (or (position (code-char 0) arr) (1- (length arr)))))
    (unless (and (integerp i) (<= 0 i) (<= end capacity))
      (error "FormatNumber: the array given is not big enough"))
    (replace arr text :start1 i)
    (setf (char arr end) (code-char 0))
    end))

(defun |FormatNumber| (c arr i)
  (foam-format-write (format nil (if (integerp c) "~D" "~a") c) arr i))

;; Native fiFormat[SD]Flo uses %.9g/%.17g: round the exact binary value to the
;; requested number of decimal
;; significant digits, ties to even, then choose fixed/scientific notation.
;; Work with rationals so host printer padding, reader markers and shortest
;; digit policies cannot become the FOAM buffer contract.
(defun foam-format-dfloat (value &optional (precision 17))
  #+sbcl (when (sb-ext:float-nan-p value)
           (return-from foam-format-dfloat
             ;; Darwin printf canonicalizes the NaN sign; the supported
             ;; Unix printf spelling otherwise retains a negative sign.
             #+darwin "nan"
             #-darwin (if (minusp (float-sign value)) "-nan" "nan")))
  #+sbcl (when (sb-ext:float-infinity-p value)
           (return-from foam-format-dfloat
             (if (minusp value) "-inf" "inf")))
  (let* ((sign (if (minusp (float-sign value)) "-" ""))
         (x (abs (rational value))))
    (when (zerop x) (return-from foam-format-dfloat (concatenate 'string sign "0")))
    (let* ((exponent (- (length (format nil "~D" (numerator x)))
                        (length (format nil "~D" (denominator x)))))
           (exponent (if (< x (expt 10 exponent)) (1- exponent) exponent))
           (digits (round (/ x (expt 10 (- exponent (1- precision)))))))
      (when (= digits (expt 10 precision)) (setf digits (/ digits 10) exponent (1+ exponent)))
      (let* ((text (string-right-trim "0" (format nil "~D" digits)))
             (count (length text))
             (body (if (or (< exponent -4) (>= exponent precision))
                       (concatenate 'string (subseq text 0 1)
                         (if (> count 1) (concatenate 'string "." (subseq text 1)) "")
                         "e" (if (minusp exponent) "-" "+")
                         (format nil "~2,'0d" (abs exponent)))
                       (let ((point (1+ exponent)))
                         (cond ((<= point 0)
                                (concatenate 'string "0." (make-string (- point) :initial-element #\0) text))
                               ((>= point count)
                                (concatenate 'string text (make-string (- point count) :initial-element #\0)))
                               (t (concatenate 'string (subseq text 0 point) "." (subseq text point))))))))
        (concatenate 'string sign body)))))

(defmacro |FormatSFlo| (c arr i)
  `(foam-format-write (foam-format-dfloat (float ,c 0.0f0) 9) ,arr ,i))
(defmacro |FormatDFlo| (c arr i) `(foam-format-write (foam-format-dfloat ,c) ,arr ,i))
(defmacro |FormatSInt| (c arr i) `(|FormatNumber| ,c ,arr ,i))
(defmacro |FormatBInt| (c arr i) `(|FormatNumber| ,c ,arr ,i))

(set-syntax-from-char (code-char 0) #\space) ;;makes null char act like white space

(defun foam-legacy-byte-suffix (buffer offset)
  (unless (and (stringp buffer) (integerp offset) (<= 0 offset (length buffer)))
    (error "Scan: invalid buffer or offset"))
  (let* ((end (or (position (code-char 0) buffer :start offset) (length buffer)))
         (text (subseq buffer offset end)))
    (unless (every (lambda (c) (<= (char-code c) 255)) text)
      (error "Scan: expected byte characters"))
    text))

(defun foam-legacy-scan-integer (buffer offset small)
  (let* ((text (foam-legacy-byte-suffix buffer offset))
         (size (length text))
         (start (or (position-if-not
                     (lambda (c) (member (char-code c) '(32 9 10 13 11 12))) text) size))
         (negative (and (< start size) (char= (char text start) #\-)))
         (digits (if (and (< start size)
                          (or negative (and small (char= (char text start) #\+))))
                     (1+ start) start))
         (i digits) (n 0))
    (loop while (and (< i size) (char<= #\0 (char text i) #\9))
          do (setf n (+ (* n 10) (- (char-code (char text i)) 48))) (incf i))
    (let ((value (if negative (- n) n)))
      ;; Native strtol's saturation lies outside this hosted FIXNUM carrier.
      ;; Reject that unrepresentable result rather than return a wrong type.
      (when (and small (not (typep value '|SInt|)))
        (error "ScanSInt: result outside hosted SInt range"))
      ;; Native BInt scanning consumes leading whitespace/minus even without
      ;; digits; strtol instead rolls back to the original offset in that case.
      (values value (+ offset (if (and small (= i digits)) 0 i))))))

#+(and sbcl (not win32))
(sb-alien:define-alien-routine ("atof" foam-legacy-atof) sb-alien:double
  (text sb-alien:c-string))

#+(and sbcl win32)
(progn
  ;; The default Windows atof rejects hexadecimal floating literals.
  ;; Resolve the C99 implementation in the Universal C Runtime.
  (sb-alien:define-alien-routine ("GetModuleHandleA" foam-module-handle)
      sb-sys:system-area-pointer
    (name sb-alien:c-string))
  (sb-alien:define-alien-routine ("GetProcAddress" foam-procedure-address)
      sb-sys:system-area-pointer
    (module sb-sys:system-area-pointer)
    (name sb-alien:c-string))
  (defun foam-legacy-atof (text)
    (let* ((module (foam-module-handle "ucrtbase.dll"))
           (address (foam-procedure-address module "atof")))
      (when (zerop (sb-sys:sap-int address))
        (error "Cannot resolve atof in ucrtbase.dll"))
      (sb-alien:alien-funcall
       (sb-alien:sap-alien address (* (function double-float sb-alien:c-string)))
       text))))

(defun foam-legacy-scan-float (buffer offset prototype)
  (let* ((text (foam-legacy-byte-suffix buffer offset))
         (value
           #+sbcl
           ;; Match native atof and its cast, including prefix/hex syntax,
           ;; signed zero, infinities and NaNs. Mask only these conversions;
           ;; the caller's floating trap policy is restored on exit.
           (sb-int:with-float-traps-masked (:invalid :divide-by-zero :overflow :underflow :inexact)
             (float (foam-legacy-atof text) prototype))
           #-sbcl
           (let ((*read-eval* nil) (*read-default-float-format* (type-of prototype)))
             (float (read-from-string text nil 0) prototype))))
    ;; The legacy native ScanSFlo/DFlo position is the complete NUL-terminated
    ;; suffix, including junk. It is deliberately not a strtod end pointer.
    (values value (+ offset (length text)))))

(defmacro |ScanSFlo| (arr i) `(foam-legacy-scan-float ,arr ,i 0.0f0))
(defmacro |ScanDFlo| (arr i) `(foam-legacy-scan-float ,arr ,i 0.0d0))
(defmacro |ScanSInt| (arr i) `(foam-legacy-scan-integer ,arr ,i t))
(defmacro |ScanBInt| (arr i) `(foam-legacy-scan-integer ,arr ,i nil))

;; 18/8/93: Evil bug in genfoam---nil generated.
(defmacro hacked-the (type x)
  (if x `(the ,type ,x) `(the ,type 0)))

(defmacro |HIntToSInt| (x) `(the |SInt| (hacked-the |HInt| ,x)))
(defmacro |ByteToSInt| (x) `(coerce (hacked-the |Byte| ,x) '|SInt|))
(defmacro |BoolToSInt|  (x) `(if ,x 1 0))
(defmacro |BIntToSInt| (x) `(hacked-the |SInt| ,x))
(defmacro |SIntToBInt| (x) `(hacked-the |BInt| ,x))
(defmacro |SIntToSFlo| (x) `(coerce (hacked-the |SInt| ,x) '|SFlo|))
(defmacro |SIntToByte| (x) `(coerce (hacked-the |SInt| ,x) '|Byte|))
(defmacro |SIntToHInt| (x) `(coerce (hacked-the |SInt| ,x) '|HInt|))
(defmacro |SIntToDFlo| (x) `(coerce (hacked-the |SInt| ,x) '|DFlo|))
(defmacro |BIntToSFlo| (x) `(coerce (hacked-the |BInt| ,x) '|SFlo|))
(defmacro |BIntToDFlo| (x) `(coerce (hacked-the |BInt| ,x) '|DFlo|))
;; ArrTo* has one FOAM result; the host reader's secondary position belongs
;; only to the distinct Scan* interface. Keep it from escaping a tail return.
(defmacro |ArrToSFlo| (x) `(values (foam-legacy-scan-float ,x 0 0.0f0)))
(defmacro |ArrToDFlo| (x) `(values (foam-legacy-scan-float ,x 0 0.0d0)))
(defmacro |ArrToSInt|  (x) `(values (read-from-string ,x nil (|SInt0|))))
(defmacro |ArrToBInt|  (x) `(values (read-from-string ,x nil (|BInt0|))))

(defmacro |Clos| (x y) `(let ((xx ,x) (yy #',y)) (cons yy xx)))
(defmacro |ClosFun| (x) `(car ,x))
(defmacro |ClosEnv| (x) `(cdr ,x))
(defmacro |SetClosFun| (x y) `(rplaca ,x ,y))
(defmacro |SetClosEnv| (x y) `(rplacd ,x ,y))

(defmacro |MakeEnv| 	(x y) 
  `(let ((xx ,x) (yy ,y)) (cons yy (cons xx nil))))

(defmacro |EnvLevel|	(x)   `(car ,x))
(defmacro |EnvNext|	(x)   `(cadr ,x))
(defmacro |EnvInfo|	(x)   `(if (and (consp ,x) (consp (cdr ,x)))
				   (cddr ,x) nil))
(defmacro |SetEnvInfo|	(x val)   `(rplacd (cdr  ,x) ,val))

#+:CCL
(defmacro |FoamEnvEnsure| (e) 
  `(let ((einf (|EnvInfo| ,e)))
     (if einf (|CCall| einf) nil)))
#-:CCL
(defmacro |FoamEnvEnsure| (e) 
  `(if (|EnvInfo| ,e) (|CCall| (|EnvInfo| ,e)) nil))

(defconstant null-char-string (string (code-char 0)))
(defmacro |MakeLit| (s) `(concatenate 'string ,s null-char-string))
(defun |MakeByteLit| (&rest codes)
  (concatenate 'string (map 'string #'code-char codes) null-char-string))

;; functions are represented by symbols, with the symbol-value being some
;; information, and the symbol-function is the function itself.
;; 1-valued lisp should represent progs as either a pair or defstruct.

(defmacro |FunProg| (x) x)

(defstruct FoamProgInfoStruct
  (funcall nil :type (or null function))
  (hashval 0   :type |SInt|))

(defun |ProgHashCode| (x)
  (let ((aa (foam-function-info x)))
    (if (null aa) 0
      (FoamProgInfoStruct-hashval aa))))

(defun |SetProgHashCode| (x y)
  (let ((aa (foam-function-info x)))
    (if (null aa) 0
      (setf (FoamProgInfoStruct-hashval aa) y))))

;; In a hurry -> O(n) lookup..
(defvar foam-function-list ())

(defun alloc-prog-info (fun val)
  (setq foam-function-list (cons (cons fun val) foam-function-list)))

(defun foam-function-info (fun)
  (let ((xx (assoc fun foam-function-list)))
    (if (null xx) nil
      (cdr xx))))

;; Ordinary record names describe layout/initialization, not runtime identity.
;; Lexical levels retain their separate existing representation below.

(defvar *foam-level-layouts* (make-hash-table :test #'eq))

(defun foam-register-level (name fields)
  (setf (get name 'struct-args) fields)
  (let ((accessors (mapcar (lambda (field)
                    (intern (concatenate 'string (symbol-name name) "-"
                                         (symbol-name (car field)))
                            (symbol-package name))) fields)))
    (setf (gethash name *foam-level-layouts*)
          (cons (mapcar #'cadr fields) (coerce accessors 'vector)))
    (loop for accessor in accessors for index from 0 do
      (setf (get accessor 'foam-level-owner) name
            (get accessor 'foam-level-index) index))))

(defun foam-external-level-accessor (owner index object)
  (let ((expected (gethash owner *foam-level-layouts*))
        (actual (gethash (type-of object) *foam-level-layouts*)))
    (unless (and expected actual (equal (car expected) (car actual))
                 (integerp index) (<= 0 index) (< index (length (cdr actual))))
      (error "Incompatible FOAM external environment layout: ~s / ~s field ~s"
             owner (type-of object) index))
    (aref (cdr actual) index)))

(defmacro |DDecl| (name &rest args)
  (foam-register-level name args)
  `(progn
     (eval-when (:compile-toplevel :load-toplevel :execute)
       (foam-register-level ',name ',args))
     (defstruct ,name ,@(insert-types args))))

(defmacro |RecDDecl| (name &rest args)
  (foam-record-module (symbol-name name) "structural")
  (setf (get name 'struct-args) args)
  ;; Ordinary records have layout metadata, never a nominal host type.
  `(eval-when (:compile-toplevel :load-toplevel :execute)
     (foam-record-module ,(symbol-name name) "structural")
     (setf (get ',name 'struct-args) ',args)))

(defun insert-types (slots)
  (mapcar #'(lambda (slot)
              `(,(car slot) ,(type2init (cadr slot))
                :type ,(cadr slot)))
	  slots))

(defmacro |RNew| (name)
  (let* ((struct-args (get name 'struct-args))
         (count (length struct-args))
         (init-args (mapcar (lambda (x) (type2init (cadr x))) struct-args)))
    (cond ((zerop count) `(make-array 0))
          ((= count 1) `(cons ,(car init-args) nil))
          ((= count 2) `(cons ,@init-args))
          (t `(vector ,@init-args)))))

(defmacro |RElt| (name field index rec)
  (declare (ignore field))
  (let ((count (length (get name 'struct-args))))
    (unless (and (integerp index) (<= 0 index) (< index count))
      (error "Invalid FOAM record field ~S in ~S" index name))
    (cond ((> count 2) `(svref ,rec ,index))
          ((zerop index) `(car ,rec))
          (t `(cdr ,rec)))))

(defmacro |SetRElt| (name field index rec val)
  `(setf (|RElt| ,name ,field ,index ,rec) ,val))

(defmacro |AElt| (name index)
  `(|FoamArrRef| ,name ,index))

(defmacro |SetAElt| (name index val)
  `(|FoamArrSet| ,name ,index ,val))

;; Het marker is carried in the existing outer raw-record vector; RRFmt stays
;; size-only and field slots remain one-element traced vectors.
(defparameter +foam-het-marker+ (make-symbol "FOAM-HET"))
(defparameter +foam-raw-slot-marker+ (make-symbol "FOAM-RAW-SLOT"))

;; Hosted raw records retain one traced FOAM value per declared field.  The
;; address returned by RRElt is represented by that field's one-element array,
;; which is also the interface used by generated PackedRecordGet/Set code.
(defun |FoamRawRecordFormat| (sizes)
  (unless (every (lambda (size) (and (integerp size) (>= size 0))) sizes)
    (error "invalid FOAM raw-record field size"))
  (coerce sizes 'vector))

(defun |FoamRawRecordNew| (count format)
  (unless (and (integerp count) (>= count 0)
               (vectorp format) (= count (length format)))
    (error "invalid FOAM raw-record format/count"))
  (let ((record (make-array (1+ count))))
    (setf (aref record 0) +foam-het-marker+)
    (dotimes (i count record)
      (setf (aref record (1+ i)) (vector +foam-raw-slot-marker+ nil)))))

(defun |FoamRawRecordElt| (record field format)
  (unless (and (vectorp record) (> (length record) 0)
               (eq (aref record 0) +foam-het-marker+)
               (vectorp format) (= (1- (length record)) (length format))
               (integerp field) (<= 0 field) (< field (length format)))
    (error "FOAM raw-record field index out of range"))
  (aref record (1+ field)))

(defparameter +foam-tr-marker+ (make-symbol "FOAM-TR"))
(defparameter +foam-tr-slot-marker+ (make-symbol "FOAM-TR-SLOT"))

(defun |FoamTRNew| (headers stride size)
  (unless (and (integerp headers) (>= headers 0)
               (integerp stride) (>= stride 0)
               (integerp size) (>= size 0))
    (error "invalid FOAM trailing-record size"))
  (let* ((count (+ headers (* stride size)))
         (record (make-array (1+ count))))
    (setf (aref record 0) +foam-tr-marker+)
    (dotimes (i count (values record))
      (setf (aref record (1+ i)) (vector +foam-tr-slot-marker+ nil)))))

(defun |FoamTRP| (value)
  (and (vectorp value) (> (length value) 0)
       (eq (aref value 0) +foam-tr-marker+)))

(defun |FoamTRGet| (record slot)
  (unless (and (|FoamTRP| record) (integerp slot)
               (<= 0 slot) (< slot (1- (length record))))
    (error "FOAM trailing-record field index out of range"))
  (aref (aref record (1+ slot)) 1))

(defun |FoamTRSet| (record slot value)
  (unless (and (|FoamTRP| record) (integerp slot)
               (<= 0 slot) (< slot (1- (length record))))
    (error "FOAM trailing-record field index out of range"))
  (setf (aref (aref record (1+ slot)) 1) value))

;; Match the historical interpreter/C99 advisory BVal on the supported SBCL
;; target.  Other Common Lisp implementations remain explicitly unsupported.
(defun |StoForceGC| ()
  (let* ((package (find-package "SB-EXT"))
         (collector (and package (find-symbol "GC" package))))
    (if (and collector (fboundp collector))
        (funcall collector)
        (error "FOAM StoForceGC requires SBCL"))))

;; Protected Lisp references stay Lisp objects, never fabricated addresses.
;; SBCL reports actual GC-space membership. SAPs denote foreign addresses;
;; their targets are not the protected object holding the address.
(defun |StoInHeap| (pointer)
  #+sbcl (and (not (typep pointer 'sb-sys:system-area-pointer))
              (sb-kernel:dynamic-space-obj-p pointer))
  #-sbcl (error "FOAM StoInHeap requires SBCL"))

(defun |StoIsWritable| (pointer)
  #+sbcl (cond ((|FoamPointerIsNil| pointer) -1)
              ((typep pointer 'sb-sys:system-area-pointer) 0)
              ((sb-kernel:read-only-space-obj-p pointer) -1)
              ((sb-kernel:dynamic-space-obj-p pointer) 1)
              (t 0))
  #-sbcl (error "FOAM StoIsWritable requires SBCL"))

;; Public RTE enumeration: C=1, Common Lisp=2. Native Unix targets use
;; PlatformOS=1000; unclassified systems retain the native fallback zero.
(defun |PlatformRTE| () 2)
(defun |PlatformOS| ()
  (let ((system (software-type)))
    (if (or (member :cygwin *features*)
            ;; Native Windows SBCL inherits the Cygwin build environment.
            #+(and sbcl win32)
            (eql 0 (search "CYGWIN" (sb-ext:posix-getenv "ALDOR_HOST_SYSTEM")))
            (eql 0 (search "CYGWIN" system :test #'char-equal))
            (member system '("Darwin" "Linux" "FreeBSD" "OpenBSD" "NetBSD"
                             "DragonFly" "SunOS" "AIX" "HP-UX" "GNU")
                    :test #'string-equal))
        1000 0)))

(defun |RawRepSize| (type)
  (unless (integerp type) (error "invalid FOAM raw-record type code"))
  ;; The supported hosted target uses a 64-bit FOAM Word. All historical
  ;; pointer/scalar representations fit one word; Int128 uses two.
  (if (= type -5) 16 8))

(defun |SizeOfInt8| () 1)
(defun |SizeOfInt16| () 2)
(defun |SizeOfInt32| () 4)
(defun |SizeOfInt64| () 8)
(defun |SizeOfInt128| () 16)
(defun |SizeOfNil| () 8)
(defun |SizeOfChar| () 1)
(defun |SizeOfBool| () 8)
(defun |SizeOfByte| () 1)
(defun |SizeOfHInt| () 2)
(defun |SizeOfSInt| () 8)
(defun |SizeOfBInt| () 8)
(defun |SizeOfSFlo| () 4)
(defun |SizeOfDFlo| () 8)
(defun |SizeOfWord| () 8)
(defun |SizeOfClos| () 8)
(defun |SizeOfPtr| () 8)
(defun |SizeOfRec| () 8)
(defun |SizeOfArr| () 8)
(defun |SizeOfTR| () 8)

(defmacro |MakeLevel| (builder struct)
  (if (get struct 'struct-args)
      `(,builder)
    'nil))


(defmacro |EElt| (accessor n var)
  (let ((owner (get accessor 'foam-level-owner)) (object (gensym "LEVEL")))
    (unless (and owner (eql n (get accessor 'foam-level-index)))
      (error "Invalid FOAM external environment accessor: ~s / ~s" accessor n))
    `(let ((,object ,var))
       (if (typep ,object ',owner) (,accessor ,object)
           (funcall (foam-external-level-accessor ',owner ,n ,object) ,object)))))

(defmacro |SetEElt| (accessor n var val)
  (let ((owner (get accessor 'foam-level-owner))
        (object (gensym "LEVEL")) (value (gensym "VALUE")))
    (unless (and owner (eql n (get accessor 'foam-level-index)))
      (error "Invalid FOAM external environment accessor: ~s / ~s" accessor n))
    `(let* ((,object ,var) (,value ,val))
       (if (typep ,object ',owner) (setf (,accessor ,object) ,value)
           (funcall (fdefinition (list 'setf (foam-external-level-accessor ',owner ,n ,object)))
                    ,value ,object)))))

(defmacro |Lex| (accessor n var)
  (declare (ignore n))
  `(,accessor ,var))

(defmacro |SetLex| (accessor n var val)
  (declare (ignore n))
  `(progn ;; (print ',accessor)
	  (setf (,accessor ,var) ,val)))

;; Atomic arguments for fun don't need a let to hold the fun.
;; CCall's with arguments need a let to hold the prog and the env.
(defmacro |CCall| (fun &rest args)
  (cond ((and (atom fun) (null args))
	 `(funcall (|FunProg| (|ClosFun| ,fun)) (|ClosEnv| ,fun)))
	((null args)
	 `(let ((c ,fun))
	    (funcall (|FunProg| (|ClosFun| c)) (|ClosEnv| c))))
	((atom fun)
	 `(let ((fun (|FunProg| (|ClosFun| ,fun)))
		(env (|ClosEnv| ,fun)))
	    (funcall fun ,@args env)))
	(t
	 `(let ((c ,fun))
	    (let ((fun (|FunProg| (|ClosFun| c)))
		  (env (|ClosEnv| c)))
	      (funcall fun ,@args env))))))

(defmacro |FoamFree| (o)
  (declare (ignore o)) '())

;; macros for defining things

(defmacro declare-prog (name-result params)
  `(proclaim '(function ,(car name-result) ,params ,@(cdr name-result))))

(defmacro declare-type (name type)
  `(proclaim '(type ,name ,type)))

(defmacro defprog (type temps &rest body)
  `(progn (defun ,(caar type) ,(mapcar #'car (cadr type))
	    (typed-let ,temps ,@body))
	  (alloc-prog-info #',(caar type) (make-FoamProgInfoStruct))))

(defmacro defspecials (&rest lst)
  `(proclaim '(special ,@lst)))

(defmacro top-level-define (&rest junk)
  `(setq ,@junk))

;; Runtime macros

;; control transfer
(defvar *foam-fluid-cells* (make-hash-table :test #'equal))
(defvar *foam-catch-target* nil)

(defun foam-fluid-cell (name)
  (or (gethash name *foam-fluid-cells*)
      (let ((cell (make-symbol name)))
        (set cell nil)
        (setf (gethash name *foam-fluid-cells*) cell))))

(defmacro |FoamDeclareFluid| (id name)
  `(defparameter ,id (foam-fluid-cell ,name)))
(defun |FoamFluidValue| (cell) (symbol-value cell))
(defun |SetFoamFluidValue| (cell value) (set cell value))
(defmacro |FoamFluidScope| (cells &body body)
  ;; Only DFluid owners enter here. PROGV restores exactly the exited binding
  ;; scopes, including nonlocal returns and exceptions, without call markers.
  `(progv (list ,@cells) (list ,@(mapcar (constantly nil) cells)) ,@body))

(defun foam-catch-core (closure)
  (let* ((target (gensym "FOAM-CATCH")) (*foam-catch-target* target)
         (ok nil) (value 0))
    (let ((exception (catch target
                       (setf value (|CCall| closure))
                       (setf ok t)
                       0)))
      (values ok value exception))))

(defmacro |FoamCatchValue| (closure ignored)
  (let ((saved (gensym "CLOSURE")) (unused (gensym "IGNORED")))
    `(let* ((,saved ,closure) (,unused ,ignored))
       (declare (ignore ,unused))
       (foam-catch-core ,saved))))
(defmacro |FoamCatchVoid| (closure ignored)
  `(multiple-value-bind (ok value exception) (|FoamCatchValue| ,closure ,ignored)
     (declare (ignore value))
     (values ok exception)))
(defun |FoamThrow| (target value)
  (throw (if (or (null target) (eql target 0)) *foam-catch-target* target) value))
(defmacro |FoamProtect| (body after)
  ;; Result assignment is part of BODY, before cleanup can make another call.
  `(unwind-protect ,body ,after))

(defmacro block-return (obj val)
  `(return-from ,obj ,val))

#-:CCL
(defmacro typed-let (letvars &rest forms)
  `(let ,(mapcar #'(lambda (var)
		     (list (car var) (type2init (cadr var))))
		 letvars )
     (declare ,@(mapcar #'(lambda (var)
			    (list 'type (cadr var) (car var)))
			letvars))
     ,@forms))

#+:CCL
(defmacro typed-let (letvars &rest forms)
  `(let ,(mapcar #'(lambda (var) (car var))
		 letvars )
     ,@forms))

(defmacro cases (&rest junk)
  `(case ,@junk))


;;; Boot macros
(defmacro file-exports (lst)
  `(eval-when (load eval)
	      (when (fboundp 'process-export-entry)
		    (mapcar #'process-export-entry ,lst))
	nil))

(defmacro file-imports (lst)
  `(eval-when (load eval)
	      (when (fboundp 'process-import-entry)
		    (mapcar #'process-import-entry ,lst))
	nil))

(defmacro ignore-var (var)
  `(declare (ignore ,var)))

(defmacro |ANew| (type size)
  (if (eq type '|Char|)
      `(make-string ,size)
      `(|FoamArrNew| ',type ,size)))

#-:CCL
(defun type2init (x)
  (cond
   ((member x '(|Bits1| |Bits2| |Bits4| |Bits8| |Bits16| |Bits32| |Bits64| |Bits128|)) 0)
   ((eq x '|Char|) '|CharInit|)
   ((eq x '|Clos|) '|ClosInit|)
   ((eq x '|Bool|) '|BoolInit|)
   ((eq x '|Byte|) '|ByteInit|)
   ((eq x '|HInt|) '|HIntInit|)
   ((eq x '|SInt|) '|SIntInit|)
   ((eq x '|BInt|) '|BIntInit|)
   ((eq x '|SFlo|) '|SFloInit|)
   ((eq x '|DFlo|) '|DFloInit|)
   ((eq x '|Ptr|) '|PtrInit|)
   ((eq x '|Word|) '|WordInit|)
   ((eq x '|Box|) '|BoxInit|)
   ((eq x '|Arr|) '|ArrInit|)
   ((eq x '|Record|) '|RecordInit|)
   ((eq x '|Arb|) '|ArbInit|)
   ((eq x '|Env|) '|EnvInit|)
   ((eq x '|Level|) '|LevelInit|)
   ((eq x '|Nil|) nil)
   (t nil)))

#+:CCL
(defun type2init (x) nil)

;; opsys interface
(defvar |G-mainArgc| 0)
(defvar |G-mainArgv| (vector))
(defmacro |stdinFile| () '*standard-input*)
(defmacro |stdoutFile| () '*standard-output*)
(defmacro |stderrFile| () '*error-output*)

;; Format functions
;needs to stop when it gets a null character
(defun |strLength| (s)
  (or (position |CharCode0| s) (length s)))

(defun |formatSInt| (n) (format nil "~D" n))
(defun |formatBInt| (n) (format nil "~D" n))
(defun |formatSFloat| (x) (format nil "~G" x))
(defun |formatDFloat| (x) (format nil "~G" x))


;; Printing functions
(defun foam-write-byte-character (c stream)
  ;; FOAM Char is a byte. Bivalent ports must receive that byte directly,
  ;; otherwise a host UTF-8 encoder encodes C3 A9 a second time as C3 83 C2 A9.
  ;; Character-only/string ports retain their historical character behavior.
  (if (< (char-code c) 128)
      (write-char c stream)
      (handler-case (write-byte (char-code c) stream)
        (type-error () (write-char c stream))))
  c)
(defun |printNewLine| (cs) (terpri cs))
(defun |printChar|  (cs c) (foam-write-byte-character c cs))

;needs to stop when it gets a null character
(defun |printString| (cs s)
  (dotimes (i (length s))
	   (let ((c (schar s i)))
	     (if (char= c |CharCode0|)
		 (return i)
	       (foam-write-byte-character c cs)))))

(defun |printSInt| (cs n) (format cs "~D" n))
(defun |printBInt| (cs n) (format cs "~D" n))
(defun |printSFloat| (cs x) (format cs "~G" x))
(defun |printDFloat| (cs x) (format cs "~G" x))

(defun |fputc| (si cs)
  (|printChar| cs (code-char si))
  si)

(defun |fputs| (s cs)
  (|printString| cs s))

;; read a string into s starting at pos i1, ending at i2
;; we should probably macro-out cases where args are constant

;; fill s[i1..i2] with a null terminated string read from
;; the given input stream
(defun |fgetss| (s i1 i2 f)
  (labels ((aux (n)
		(if (= n i2)
		    (progn (setf (schar s n) (code-char 0))
			   (- n i1))
		  (let ((c (read-char f)))
		    (setf (schar s n) c)
		    (if (equal c #\newline)
			(progn (setf (char s (+ n 1)) (code-char 0))
			       (- n i1))
		      (aux (+ n 1)))))))
	  (aux i1)))
		
;; write s[i1..i2) to the output stream f
;; stop on any null characters

(defun |fputss| (s i1 i2 f)
  (labels ((aux (n)
		(if (= n i2) (- n i1)
		  (let ((c (schar s n)))
		    (if  (equal (code-char 0) c)
			 (- n i1)
		      (progn (foam-write-byte-character c f)
			     (aux (+ n 1))))))))
	  (setq i2 (if (minusp i2) (|strLength| s)
		     (min i2 (|strLength| s))))
	  (aux i1)))

;; function for compiling and loading from lisp

;; The non-ANSI compile-as-file helper is isolated in
;; foam_l_legacy_compiler.lsp; supported loading uses foam_l_loader.lsp.


;; given the name of a file (a string), return the name of the AXIOM-XL function
;; that initialises the file.
(defun axiomxl-file-init-name (filename)
  (intern (format nil "G-~a" (string-downcase filename)) 'foam-user))

;; given the name of the file, id name, and hashcode, return the
;; AXIOM-XL identifier for that object

(defun axiomxl-global-name (file id hashcode)
  (intern (format nil "G-~a_~a_~9,'0d" (string-downcase file) id hashcode) 'foam-user))

;; double float elementary functions
(defmacro |sqrt| (x) `(sqrt ,x))
(defmacro |pow| (a b) `(expt ,a ,b))
(defmacro |log| (a)  `(log ,a))
(defmacro |exp| (a) `(exp ,a))

(defmacro |sin| (a) `(sin ,a))
(defmacro |cos| (a) `(cos ,a))
(defmacro |tan| (a) `(tan ,a))

(defmacro |sinh| (a) `(sinh ,a))
(defmacro |cosh| (a) `(cosh ,a))
(defmacro |tanh| (a) `(tanh ,a))

(defmacro |asin| (a) `(asin ,a))
(defmacro |acos| (a) `(acos ,a))
(defmacro |atan| (a) `(atan ,a))
(defmacro |atan2| (a b) `(atan ,a ,b))

(defun |Halt| (n) 
  (error (cond ((= n 101) "System Error: Unfortunate use of dependant type")
	       ((= n 102) "User error: Reached a 'never'")
	       ((= n 103) "User error: Bad union branch")
	       ((= n 104) "User error: Assertion failed")
	       (t (format nil "Unknown halt condition ~a" n)))))
;; debuging
(defvar *foam-debug-var* nil)
(defun |fiGetDebugVar| () *foam-debug-var*)

(defun |fiSetDebugVar| (x) (setq *foam-debug-var* x))
(defun |fiSetDebugger| (x y) (declare (ignore x y)) ())
(defun |fiGetDebugger| (x) (declare (ignore x)) ())

;; Output ports
(defparameter |G-stdoutVar| t)
(defparameter |G-stdinVar| t)
(defparameter |G-stderrVar| t)

(export '(|fiFputc| |fiFputs| |fiRaiseException|))
(defun |fiFputc| (character stream)
  (let ((byte (logand character 255)))
    (foam-write-byte-character (code-char byte) stream)
    byte))
(defun |fiFputs| (text stream)
  (let ((end (or (position (code-char 0) text) (length text))))
    (if (position-if (lambda (c) (>= (char-code c) 128)) text :end end)
        (dotimes (i end) (foam-write-byte-character (char text i) stream))
        (write-string text stream :end end))
    end))
(defun |fiRaiseException| (message)
  (let ((handler (find-symbol "G-aldorRuntimeException" "FOAM-USER")))
    (if (and handler (boundp handler))
        (|CCall| (symbol-value handler) message nil)
        (error "Aldor runtime exception: ~a" message))))

;; Optional Axiom integration. Resolve the real hash function at call time so
;; ordinary FOAM loading does not require or create the BOOT package. Keep the
;; existing hash and trailing-terminator convention when integration is present.
(defun |fiStrHash| (x)
  (let* ((package (find-package "BOOT"))
         (hash (and package (find-symbol "hashString" package))))
    (unless (and hash (fboundp hash))
      (error "fiStrHash requires optional BOOT::|hashString| integration"))
    (funcall hash (subseq x 0 (- (length x) 1)))))

;; Private historical comparison helpers remain for compatibility. They no
;; longer define PtrMagicEQ, whose public behavior is the PtrEQ alias below.
(defmacro |politicallySound| (u v) 
 `(or (eql ,u ,v) (eq ,u ,v)))

(defun |PtrMagicEQ| (u v)
  ;; Build42.1 user decision: deprecated spelling, existing pointer identity.
  ;; In particular, never traverse structural cons records or closures.
  (|PtrEQ| u v))

(defun |magicEq1| (u v)
 (cond ( (and (atom u) (atom v)) (|politicallySound| u v))
       ( (or (atom u) (atom v)) nil)
       ( (|politicallySound| (car u) (car v)) (|magicEq1| (cdr u) (cdr v)))
       (t nil)))


;; Resolve the companion beside this runtime, independently of the caller's cwd.
(load (merge-pathnames "foam_l_primitives.lsp" (or *load-truename* *compile-file-truename*)))
(load (merge-pathnames "foam_l_records.lsp" (or *load-truename* *compile-file-truename*)))

;; Canonical spelling retained in the frozen legacy registry.
(defmacro |SIntXOr| (x y) `(logxor (the |SInt| ,x) (the |SInt| ,y)))


;; Hosted scalar Boxes use SData in a host fixnum. Codes 1 and 2 retain the
;; former UData/IData type identities; Flo32 keeps its established Code 3.
;; SData layout: [Code:16][payload:32][tag:3]. Boxed cells retain tag/code/payload.
(defconstant +foam-box-sdata-tag+ 3)
(defconstant +foam-box-code-bits32+ 1)
(defconstant +foam-box-code-int32+ 2)
(defconstant +foam-box-code-flo32+ 3)
(defconstant +foam-box-sdata-max+ #x7fffffffffffb)
(eval-when (:load-toplevel :execute)
  (unless (>= most-positive-fixnum +foam-box-sdata-max+)
    (error "FOAM Box requires a fixnum wide enough for 51-bit SData words")))
(defun |FoamBoxMake| (tag code payload) (vector tag code payload))
(defun |FoamBoxScalarMake| (code payload)
  (logior (ash code 35) (ash (logand payload #xffffffff) 3)
          +foam-box-sdata-tag+))
(defun |FoamBoxScalarCode| (box)
  (and (typep box 'fixnum) (<= 0 box) (<= box +foam-box-sdata-max+)
       (= (logand box 7) +foam-box-sdata-tag+)
       (logand (ash box -35) #xffff)))
(defun |FoamBoxScalarPayload| (box)
  (logand (ash box -3) #xffffffff))
(defun |FoamBoxHasType| (box tag code)
  (if (= tag +foam-box-sdata-tag+)
      (eql (|FoamBoxScalarCode| box) code)
      (and (vectorp box) (= (length box) 3)
           (eql (aref box 0) tag) (eql (aref box 1) code))))
(defun |FoamBoxWrongType| () (error "FOAM Box type mismatch (7201)"))
(defun |BoxBits32| (value) (|FoamBoxScalarMake| +foam-box-code-bits32+ value))
(defun |BoxInt32| (value) (|FoamBoxScalarMake| +foam-box-code-int32+ value))
(defun |BoxFlo32| (value)
  (|FoamBoxScalarMake| +foam-box-code-flo32+ (|FoamFloat32Bits| value)))
(defun |BoxBits128| (value)
  (|FoamBoxMake| 6 4 (logand value (1- (ash 1 128)))))
(defvar +foam-rec-box-marker+ (make-symbol "FOAM-BOX-MNODE-CODE5"))
(defun |BoxRec| (value)
  ;; Existing logical MNode/code5. The record itself remains a cons/vector;
  ;; the Box carrier preserves its identity without confusing it with Pair.
  (if (or (consp value)
          (and (simple-vector-p value)
               (or (zerop (length value)) (>= (length value) 3)))
          (foam-typed-record-p value))
      (vector +foam-rec-box-marker+ value)
      (|FoamBoxWrongType|)))
(defun |FoamHetP| (value)
  (and (vectorp value) (> (length value) 0)
       (eq (aref value 0) +foam-het-marker+)))
(defun |BoxHet| (value) (if (|FoamHetP| value) value (|FoamBoxWrongType|)))
(defun |UnboxHet| (value) (if (|FoamHetP| value) value (|FoamBoxWrongType|)))
(defun |IsBoxHet| (value) (if (|FoamHetP| value) t nil))
(defun |BoxGar| (value) (if (|FoamTRP| value) value (|FoamBoxWrongType|)))
(defun |UnboxGar| (value) (if (|FoamTRP| value) value (|FoamBoxWrongType|)))
(defun |IsBoxGar| (value) (if (|FoamTRP| value) t nil))
(defun |Pair_New| (car cdr) (cons car cdr))
(defun |Pair_Car| (pair) (if (consp pair) (car pair) (|FoamBoxWrongType|)))
(defun |Pair_Cdr| (pair) (if (consp pair) (cdr pair) (|FoamBoxWrongType|)))
(defun |Pair_SetCar| (pair value)
  (if (consp pair) (rplaca pair value) (|FoamBoxWrongType|)))
(defun |Pair_SetCdr| (pair value)
  (if (consp pair) (rplacd pair value) (|FoamBoxWrongType|)))
(defparameter +foam-arr-marker+ (make-symbol "FOAM-ARR"))
(defun |FoamArrNew| (type size)
  (let ((array (make-array (1+ size) :initial-element (type2init type))))
    (setf (aref array 0) +foam-arr-marker+)
    array))
(defun |FoamArrP| (value)
  (or (stringp value)
      (and (vectorp value) (> (length value) 0)
           (eq (aref value 0) +foam-arr-marker+))))
(defun |FoamArrRef| (array index)
  (cond ((and (vectorp array) (= (length array) 2)
              (eq (aref array 0) +foam-raw-slot-marker+))
         (unless (eql index 0) (|FoamBoxWrongType|))
         (aref array 1))
        ((not (|FoamArrP| array)) (|FoamBoxWrongType|))
        ((stringp array) (aref array index))
        (t (aref array (1+ index)))))
(defun |FoamArrSet| (array index value)
  (cond ((and (vectorp array) (= (length array) 2)
              (eq (aref array 0) +foam-raw-slot-marker+))
         (unless (eql index 0) (|FoamBoxWrongType|))
         (setf (aref array 1) value))
        ((not (|FoamArrP| array)) (|FoamBoxWrongType|))
        ((stringp array) (setf (aref array index) value))
        (t (setf (aref array (1+ index)) value))))
(defun |BoxArr| (array) (if (|FoamArrP| array) array (|FoamBoxWrongType|)))
(defun |UnboxArr| (box) (if (|FoamArrP| box) box (|FoamBoxWrongType|)))
(defun |IsBoxArr| (box) (if (|FoamArrP| box) t nil))
(defun |BoxPair| (pair) (if (consp pair) pair (|FoamBoxWrongType|)))
(defun |UnboxPair| (box) (if (consp box) box (|FoamBoxWrongType|)))
(defun |IsBoxPair| (box) (if (consp box) t nil))
(defun |IsBoxBits32| (box) (if (|FoamBoxHasType| box 3 1) t nil))
(defun |IsBoxInt32| (box) (if (|FoamBoxHasType| box 3 2) t nil))
(defun |IsBoxFlo32| (box) (if (|FoamBoxHasType| box 3 3) t nil))
(defun |IsBoxBits128| (box) (if (or (|FoamBoxHasType| box 6 4)
                                    (eql (|FoamBoxScalarCode| box) 4)) t nil))
(defun |IsBoxRec| (box)
  ;; A two-slot tagged carrier cannot collide with an ordinary record: two
  ;; fields use a cons, while ordinary vectors have zero or >=3 fields.
  (and (simple-vector-p box) (= (length box) 2)
       (eq (aref box 0) +foam-rec-box-marker+)))
(defun |UnboxBits32| (box)
  (if (|IsBoxBits32| box) (|FoamBoxScalarPayload| box) (|FoamBoxWrongType|)))
(defun |UnboxInt32| (box)
  (if (|IsBoxInt32| box) (|FoamBoxScalarPayload| box) (|FoamBoxWrongType|)))
(defun |UnboxFlo32| (box)
  (if (|IsBoxFlo32| box)
      (|FoamBitsFloat32| (|FoamBoxScalarPayload| box))
      (|FoamBoxWrongType|)))
(defun |UnboxBits128| (box)
  (if (eql (|FoamBoxScalarCode| box) 4) (|FoamBoxScalarPayload| box)
      (if (|IsBoxBits128| box) (aref box 2) (|FoamBoxWrongType|))))
(defun |UnboxRec| (box)
  (if (|IsBoxRec| box) (aref box 1) (|FoamBoxWrongType|)))

(defun |FoamPointerEQ| (x y)
  ;; Two encodings of the same record pointer are the same logical Box word.
  ;; Other pointer/Pair/array identities retain their existing EQ behavior.
  (or (eq x y)
      (and (|FoamPointerIsNil| x) (|FoamPointerIsNil| y))
      #+sbcl (and (typep x 'sb-sys:system-area-pointer)
                  (typep y 'sb-sys:system-area-pointer)
                  (= (sb-sys:sap-int x) (sb-sys:sap-int y)))
      (and (|IsBoxRec| x) (|IsBoxRec| y) (eq (aref x 1) (aref y 1)))))

;; D072C 64-bit Boxes. Codes 6..9 are new logical identities. Small integer
;; values use SData; full-width payloads use the existing host-managed cell.
(defconstant +foam-box-code-bits64+ 6)
(defconstant +foam-box-code-int64+ 7)
(defconstant +foam-box-code-nat64+ 8)
(defconstant +foam-box-code-flo64+ 9)
(defun |FoamBox64Make| (code value)
  (if (and (= code 7) (<= (- (ash 1 31)) value (1- (ash 1 31))))
      (|FoamBoxScalarMake| code value)
      (let ((v (if (<= 0 value #xffffffffffffffff) value
                   (logand value #xffffffffffffffff))))
        (if (case code (6 (<= v #xffffffff)) (7 (or (<= v #x7fffffff) (>= v #xffffffff80000000))) (8 (<= v #xffffffff)))
            (|FoamBoxScalarMake| code v)
            (|FoamBoxMake| 6 code v)))))
(defun |FoamBox64HasType| (box code)
  (or (eql (|FoamBoxScalarCode| box) code)
      (and (vectorp box) (= (length box) 3) (eql (aref box 0) 6)
           (eql (aref box 1) code) (integerp (aref box 2)))))
(defun |BoxBits64| (v) (|FoamBox64Make| 6 v))
(defun |BoxInt64| (v) (|FoamBox64Make| 7 v))
(defun |BoxNat64| (v) (|FoamBox64Make| 8 v))
(defun |BoxFlo64| (v) v)
(defun |IsBoxBits64| (b) (if (|FoamBox64HasType| b 6) t nil))
(defun |IsBoxInt64| (b) (if (|FoamBox64HasType| b 7) t nil))
(defun |IsBoxNat64| (b) (if (|FoamBox64HasType| b 8) t nil))
(defun |IsBoxFlo64| (b) (typep b 'double-float))
(defun |FoamBox64Payload| (b code)
  (if (eql (|FoamBoxScalarCode| b) code) (|FoamBoxScalarPayload| b)
      (if (|FoamBox64HasType| b code) (aref b 2) (|FoamBoxWrongType|))))
(defun |UnboxBits64| (b) (|FoamBox64Payload| b 6))
(defun |UnboxNat64| (b) (|FoamBox64Payload| b 8))
(defun |UnboxInt64| (b)
  (if (eql (|FoamBoxScalarCode| b) 7)
      (let ((v (|FoamBoxScalarPayload| b)))
        (if (logbitp 31 v) (- v #x100000000) v))
      (let ((v (|FoamBox64Payload| b 7)))
        (if (>= v #xffffffff80000000) (logior v #xffffffff00000000) v))))
(defun |UnboxFlo64| (b) (if (|IsBoxFlo64| b) b (|FoamBoxWrongType|)))

;; D072D bounded constructors. Bits use zero extension; Int64 uses signed
;; two's-complement fit. Existing unbox/isbox routines retain scalar identity.
(defun |FoamBoxBoundError| () (error "FOAM Box bound exceeded (7202)"))
(defun |Box32Bits64| (v)
  (let ((u (logand v #xffffffffffffffff)))
    (if (<= u #xffffffff) (|BoxBits64| u) (|FoamBoxBoundError|))))
(defun |Box32Nat64| (v)
  (let ((u (logand v #xffffffffffffffff)))
    (if (<= u #xffffffff) (|BoxNat64| u) (|FoamBoxBoundError|))))
(defun |Box32Int64| (v)
  (let ((u (logand v #xffffffffffffffff)))
    (if (or (<= (- (ash 1 31)) v (1- (ash 1 31)))
            (and (>= u #xffffffff80000000) (<= u #xffffffffffffffff)))
        (|BoxInt64| v) (|FoamBoxBoundError|))))
(defun |Box32Flo64| (v) (declare (ignore v)) (|FoamBoxBoundError|))
(defun |Box32Bits128| (v)
  (if (<= 0 v #xffffffff) (|FoamBoxScalarMake| 4 v)
      (|FoamBoxBoundError|)))
(defun |Box64Bits128| (v)
  (if (<= 0 v #xffffffffffffffff)
      (if (<= v #xffffffff) (|FoamBoxScalarMake| 4 v) (|BoxBits128| v))
      (|FoamBoxBoundError|)))

;; B41.7a: actual collector, independent of the CommonLisp backend identity.
;; SBCL is the established executable profile; unknown hosts must not become #f.
(defun |Host_UsesBdwGc| ()
  #+sbcl nil
  #-sbcl (error "BDW collector capability is not established for this Lisp host"))

;; B41.7b: distinct logical IData, with caller-selected physical payload width.
;; Int32's existing hosted representation remains interoperable within its range.
(defun |TryBoxIData| (bits bitc)
  (let* ((u (logand bits #xffffffffffffffff))
         (s (if (logbitp 63 u) (- u (ash 1 64)) u)))
    (if (<= (- (ash 1 (1- bitc))) s (1- (ash 1 (1- bitc))))
        (values (if (<= (- (ash 1 31)) s (1- (ash 1 31)))
                    (|BoxInt32| (logand s #xffffffff)) (|FoamBoxMake| 2 0 s)) t)
        (values 0 nil))))
(defun |IsBoxIData| (box)
  (or (|IsBoxInt32| box) (|FoamBoxHasType| box 2 0)))
(defun |UnboxIData| (box)
  (logand (cond ((|IsBoxInt32| box)
                (let ((u (|FoamBoxScalarPayload| box)))
                  (if (logbitp 31 u) (- u (ash 1 32)) u)))
               ((|FoamBoxHasType| box 2 0) (aref box 2))
               (t (|FoamBoxWrongType|))) #xffffffffffffffff))

;; Scalar C/D transport retains protected host values. A logical cell occupies
;; one host slot even when its native representation uses two transport words.
(defun |RepCellLow| (value) value)
(defmacro |DataCall| (mode count expression)
  `(progn ,mode ,count ,expression))
(defun |RepCellHigh| (value) (declare (ignore value)) 0)
(defun |RepCellJoin| (low high) (declare (ignore high)) low)
(defvar *datatype-transfer* (make-array 100 :initial-element nil))
(defun |DataBufferPrepare| (extent)
  (when (> extent (length *datatype-transfer*))
    (setf *datatype-transfer* (adjust-array *datatype-transfer* extent :initial-element nil))))
(defun |DataBufferEnsure| (extent) (|DataBufferPrepare| extent))
(defun |DataBufferGet| (extent index)
  (assert (<= 0 index (1- extent))) (aref *datatype-transfer* index))
(defun |DataBufferSet| (extent index value)
  (assert (<= 0 index (1- extent))) (setf (aref *datatype-transfer* index) value) (values))
(defun |DataBufferCapture| (mode count)
  (let ((extent (if (zerop mode) (max 0 (- count 2)) mode)))
    (assert (and (<= 0 extent (* count 2)) (or (zerop mode) (< count extent))))
    (let ((copy (|FoamArrNew| '|Word| extent)))
      (dotimes (i extent copy) (|FoamArrSet| copy i (aref *datatype-transfer* i))))))
