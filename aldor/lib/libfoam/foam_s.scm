;; FOAM Scheme runtime; tested with GNU Guile 3.0.11.
;; Guile supplies defmacro and format; no historical Axiom installation needed.
(use-modules (ice-9 format) (srfi srfi-9) (rnrs io ports))

;; (in-package "FOAM-USER" :use '("FOAM" "LISP"))

;; TagBody

;; Portable, and nasty, tagbody macro
;; Originally written by Keith Playford, re-hacked by Peter Broadbery

;;  Go for serious continuation abuse here in order to limit stack
;;  use in a compiler that can't deal with tail in general.
;;
(provide 'tagbody)

(define *tagbody-dispatcher-name* 'prog:dispatch-name)

;; actually: before end, or unconditional go
(define (tagbody-until-label forms)
  (cond ((null? forms) '())
	((symbol? (car forms)) (tagbody-until-label (cdr forms)))
	((and (pair? (car forms)) (eq? (car (car forms)) 'go))
	 (list (car forms)))
	(else (cons (car forms) (tagbody-until-label (cdr forms))))))

(define (tagbody-forms-before-a-label forms)
  (cond ((null? forms) '())
	((symbol? (car forms)) '())
	(else (cons (car forms) (tagbody-forms-before-a-label (cdr forms))))))


(define (tagbody-label-forms forms)
    (cond ((null? forms) '())
          ((symbol? (car forms))
           (cons
            (cons (car forms) (cons '() (tagbody-until-label (cdr forms))))
            (tagbody-label-forms (cdr forms))))
          (else (tagbody-label-forms (cdr forms)))))

(define (tagbody-first-label forms)
    (cond ((null? forms) '())
          ((symbol? (car forms)) (car forms))
          (else (tagbody-first-label (cdr forms)))))

(defmacro tagbody forms
    (let ((tag-label-forms (tagbody-label-forms forms)))
      (if (null? tag-label-forms) ; No labels at all
        `(let/cc return ,@forms)
        `(let/cc return
           (let* ((,*tagbody-dispatcher-name* '())
		 (go (lambda (f) (,*tagbody-dispatcher-name* f))))
             (labels
               ,tag-label-forms
               (let/cc dropped-out
                 (labels
                   ((dispatcher (fn)
                      (dispatcher
                        (let/cc called
                          (set! ,*tagbody-dispatcher-name* called)
                          (dropped-out (fn))))))
                   ; these must see the tags
                   (dispatcher
                     (let/cc panic
                       (set! ,*tagbody-dispatcher-name* panic)
                       ,@(tagbody-forms-before-a-label forms)
                       ,(tagbody-first-label forms)))))))))))

(defmacro let/cc (var . forms)
  `(call-with-current-continuation (lambda (,var) ,@forms)))

(defmacro labels (fns . forms)
  `(letrec ,(map (lambda (fn)
		   (list (car fn)
			 (cons 'lambda (cdr fn))))
		 fns)
     ,@forms))


;; other junk...
(defmacro when (condition . forms)
  `(if ,condition (begin ,@forms)))


;; FOAM null is the empty list, distinct from Scheme Boolean #f.

(define nil '())

(defmacro in-package toto nil)

;; Silly debugging junk

(define debug #f)
(define args nil)
(define stack nil)

;; Different words for lisp and scheme
(defmacro eq (a b) `(eq? ,a ,b))

(defmacro setq (var value) `(set! ,var ,value))

(defmacro the (type value)
  (if (eq? type '|Bool|)
      (cond ((eq? value 'nil) #f) ((eq? value 't) #t) (else value))
      value))
(defmacro code-char (n) `(integer->char ,n))
(defmacro schar (s i) `(string-ref ,s ,i))
(defmacro char (s i) `(string-ref ,s ,i))
(defmacro setf (a b) `(set! ,a ,b))
(defmacro null (x) `(null? ,x))
(defmacro mod (a b) `(modulo ,a ,b))

(define (maybe-cdr x)
  (if (pair? x) (cdr x) x))

;; for formats and that
;; format is imported from the production Guile module above.


(defmacro cases (var . cases)
  `(case ,var ,@(map (lambda (the-case) `(( ,(car the-case)) ,@(cdr the-case)))
		    cases)))

;; (file-imports --> 
;; (file-exports -->
;; these are functions to relate with axiom, do nothing in scheme

(defmacro unit-header () #f)

;; Type metadata has no executable declaration in Scheme.
(defmacro declare-prog (name-result params) #f)

(defmacro declare-type (name type) #f)

(defmacro defspecials lst
   `(begin ,@(map (lambda (name) `(define ,name nil)) lst)))

(defmacro ignore-var (var) #f)
(defmacro block-return (obj value)
  `(call-with-values (lambda () ,value) return))

;; for values

;; Use Scheme native values, including zero values; do not box results as lists.

(defmacro multiple-value-setq (targets producer)
  (let ((temps (map (lambda (x) (gensym "result")) targets)))
    `(call-with-values (lambda () ,producer)
       (lambda ,temps
         ,@(if (null? targets) '((values))
               (map (lambda (target temp) `(set! ,target ,temp)) targets temps))))))

;; For defprog
;; Closure hashcodes
(define foam-function-list '())

(define (alloc-progn-info fun val)
  (set! foam-function-list (cons (cons fun val) foam-function-list))
  val)

(define (foam-function-info fun)
   (let ((xx (assoc fun foam-function-list)))
        (if (not xx) 
	    (alloc-progn-info fun (vector nil 0))
            (cdr xx))))

(define (|ProgHashCode| x)
   (let ((aa (foam-function-info x)))
        (if (null? aa) 0
            (vector-ref aa 1))))

(define (|SetProgHashCode| x y)
   (let ((aa (foam-function-info x)))
        (if (null? aa) 0
            (vector-set! aa 1 y))))

;; only to abreviate
(define call/cc call-with-current-continuation)

(defmacro defprog (type temps . body)
  `(begin
     (define ,(caar type)
       (lambda ,(map car (cadr type))
         (let ((saved-stack stack))
           (dynamic-wind
             (lambda ()
               (set! args (list ,@(map car (cadr type))))
               (set! stack (cons (list ',(caar type) args) saved-stack)))
             (lambda () (typed-let ,temps (call/cc (lambda (return) ,@body))))
             (lambda () (set! stack saved-stack))))))
     (alloc-progn-info ,(caar type) (vector nil 0))))

(defmacro typed-let (letvars . forms)
  `(let ,(map (lambda (var) (list (car var) (type2init (cadr var)))) letvars)
     ,@forms))

;; Return initializer expressions, not quoted names or mutable shared records.
(define (type2init type)
  (cond ((eq? type '|Char|) #\space)
        ((eq? type '|Bool|) #f)
        ((memq type '(|Byte| |HInt| |SInt| |BInt| |Bits1| |Bits2| |Bits4| |Bits8| |Bits16| |Bits32| |Bits64| |Bits128|)) 0)
        ((memq type '(|SFlo| |DFlo|)) 0.0)
        (else '(quote ()))))

;; file-exports and file-imports are only for axiom
;; nothing to do in scheme

(defmacro file-imports (imports) #f)
(defmacro file-exports (exports) #f)

;; Well.. We have a garbage collector
(defmacro |FoamFree| (o)  #f)

;; For CCall, the same as in lsp
(defmacro |CCall| (closure . args)
  (let ((c (gensym "closure")) (fun (gensym "program")) (env (gensym "env"))
        (temps (map (lambda (x) (gensym "arg")) args)))
    `(let* ((,c ,closure)
            (,fun (|FunProg| (|ClosFun| ,c))) (,env (|ClosEnv| ,c))
            ,@(map (lambda (temp arg) (list temp arg)) temps args))
       (,fun ,@temps ,env))))

(defmacro funcall (fun . args) `(,fun ,@args))

(defmacro |FunProg| (x) x)
(defmacro |Clos| (x y) `(cons ,y ,x))
(defmacro |ClosFun| (x) `(car ,x))
(defmacro |ClosEnv| (x) `(cdr ,x))
(defmacro |SetClosFun| (x y) `(set-car! ,x ,y))
(defmacro |SetClosEnv| (x y) `(set-cdr! ,x ,y))

;; Dynamic scope uses Guile's traced fluid cells, keyed by FOAM's cross-unit
;; identity. No ordinary call establishes a fluid binding or catch marker.
(define foam-fluid-cells (make-hash-table))
(define foam-catch-target (make-fluid #f))
(define (foam-fluid-cell name)
  (or (hash-ref foam-fluid-cells name)
      (let ((cell (make-fluid '())))
        (hash-set! foam-fluid-cells name cell)
        cell)))
(defmacro |FoamDeclareFluid| (id name)
  `(define ,id (foam-fluid-cell ,name)))
(define (|FoamFluidValue| cell) (fluid-ref cell))
(define (|SetFoamFluidValue| cell value) (fluid-set! cell value))
(defmacro |FoamFluidScope| (cells . body)
  `(with-fluids ,(map (lambda (cell) `(,cell '())) cells) ,@body))

(define (foam-catch-core closure)
  (let ((target (gensym "foam-catch")))
    (with-fluids ((foam-catch-target target))
      (catch target
        (lambda ()
          (call-with-values (lambda () (|CCall| closure))
            (lambda result (values #t (if (null? result) 0 (car result)) 0))))
        (lambda (key value) (values #f 0 value))))))
(defmacro |FoamCatchValue| (closure ignored)
  (let ((saved (gensym "closure")) (unused (gensym "ignored")))
    `(let* ((,saved ,closure) (,unused ,ignored))
       (foam-catch-core ,saved))))
(defmacro |FoamCatchVoid| (closure ignored)
  `(call-with-values (lambda () (|FoamCatchValue| ,closure ,ignored))
     (lambda (ok value exception) (values ok exception))))
(defmacro |FoamThrow| (target value)
  (let ((tag (gensym "target")) (saved (gensym "value")))
    `(let* ((,tag ,target) (,saved ,value))
       (throw (if (or (null? ,tag) (eqv? ,tag 0))
                  (fluid-ref foam-catch-target) ,tag)
              ,saved))))
(defmacro |FoamProtect| (body after)
  `(dynamic-wind (lambda () #t) (lambda () ,body) (lambda () ,after)))



(defmacro |MakeEnv| (x y) `(cons ,y (cons ,x nil)))
(defmacro |EnvLevel| (x) `(car ,x))
(defmacro |EnvNext| (x) `(cadr ,x))
(defmacro |EnvInfo| (x) `(cddr ,x))
(defmacro |SetEnvInfo| (x val) `(set-cdr! (cdr ,x) ,val))

;; Environment-info callbacks are used by ordinary generated runtime.as code.
;; Nil is (), which is true in Scheme: test it explicitly, and evaluate the
;; environment operand once. A nil environment has no callback either.
(defmacro |FoamEnvEnsure| (environment)
  (let ((env (gensym "foam-env-")) (info (gensym "foam-env-info-")))
    `(let ((,env ,environment))
       (if (and (pair? ,env) (pair? (cdr ,env)))
           (let ((,info (cddr ,env)))
             (if (null? ,info) nil (|CCall| ,info)))
           nil))))

;; Native runtime.as installs debugger callbacks during initialization. Keep
;; the same stored-object semantics as foam_c.cpp; no debugger UI is implied.
(define foam-debug-var nil)
(define foam-debuggers (make-vector 10 nil)) ; FI_DBG_START .. FI_DBG_LIMIT-1
(define (|fiSetDebugVar| value) (set! foam-debug-var value) (values))
(define (|fiGetDebugVar|) foam-debug-var)
(define (|fiSetDebugger| event value)
  (if (and (integer? event) (<= 0 event) (< event (vector-length foam-debuggers)))
      (vector-set! foam-debuggers event value))
  (values))
(define (|fiGetDebugger| event)
  (if (and (integer? event) (<= 0 event) (< event (vector-length foam-debuggers)))
      (vector-ref foam-debuggers event)
      nil))

(define null-char-string (string (integer->char 0)))

(defmacro |MakeLit| (x) 
    `(string-append ,x null-char-string))
(define (|MakeByteLit| . codes)
  (string-append (list->string (map integer->char codes)) null-char-string))
(define  (lit->string l)
    (define (aux n)
       (if (equal? (string-ref l n) (integer->char 0)) nil
           (cons (string-ref l n) (aux (+ n 1)))))
    (list->string (aux 0)))

(defmacro |puts| (x) `(display ,x))

(define foam-struct-formats '())
(define-macro (|DDecl| name . args)
  (set! foam-struct-formats (acons name args foam-struct-formats))
  #f)

(define-macro (|RecDDecl| name . args)
  (foam-record-module (symbol->string name) "structural")
  ;; Names describe only layout/initialization, not nominal runtime types.
  (set! foam-struct-formats (acons name args foam-struct-formats))
  `(foam-record-module ,(symbol->string name) "structural"))
 
(defmacro |RNew| (name)
  (let ((format (assq name foam-struct-formats)))
    (if (not format) (error "unknown FOAM record format" name))
    (let* ((init-args (map (lambda (field) (type2init (cadr field))) (cdr format)))
           (count (length init-args)))
      (cond ((zero? count) `(make-vector 0))
            ((= count 1) `(cons ,(car init-args) '()))
            ((= count 2) `(cons ,@init-args))
            (else `(vector ,@init-args))))))

(defmacro |RElt| (name field index rec)
  (let ((format (assq name foam-struct-formats)))
    (if (not format) (error "unknown FOAM record format" name))
    (let ((count (length (cdr format))))
      (if (not (and (integer? index) (<= 0 index) (< index count)))
          (error "invalid FOAM record field" index name))
      (cond ((> count 2) `(vector-ref ,rec ,index))
            ((zero? index) `(car ,rec))
            (else `(cdr ,rec))))))

(defmacro |SetRElt| (name field index rec val)
  (let ((format (assq name foam-struct-formats)))
    (if (not format) (error "unknown FOAM record format" name))
    (let ((count (length (cdr format))))
      (if (not (and (integer? index) (<= 0 index) (< index count)))
          (error "invalid FOAM record field" index name))
      (cond ((> count 2) `(vector-set! ,rec ,index ,val))
            ((zero? index) `(set-car! ,rec ,val))
            (else `(set-cdr! ,rec ,val))))))

(defmacro |ANew| (type size)
   (if (eq type '|Char|)
       `(make-string ,size)
       `(|FoamArrNew| ',type ,size)))

(defmacro |AElt| (name index)
          `(|FoamArrRef| ,name ,index))

(defmacro |SetAElt| (name index val)
   `(|FoamArrSet| ,name ,index ,val))

;; Each raw field is a traced one-element vector. RRElt returns this vector
;; as the hosted address consumed by generated PackedRecordGet/Set routines.
(define foam-het-marker (list 'foam-het-marker))
(define foam-raw-slot-marker (list 'foam-raw-slot-marker))

(define (|FoamRawRecordFormat| sizes)
  (if (and (list? sizes)
           (let loop ((rest sizes))
             (or (null? rest)
                 (and (integer? (car rest)) (>= (car rest) 0)
                      (loop (cdr rest))))))
      (list->vector sizes)
      (error "invalid FOAM raw-record field sizes" sizes)))

(define (|FoamRawRecordNew| count format)
  (if (and (integer? count) (>= count 0) (vector? format)
           (= count (vector-length format)))
      (let ((record (make-vector (+ count 1))))
        (vector-set! record 0 foam-het-marker)
        (do ((i 0 (+ i 1))) ((= i count) record)
          (vector-set! record (+ i 1) (vector foam-raw-slot-marker #f))))
      (error "invalid FOAM raw-record format/count" count format)))

(define (|FoamRawRecordElt| record field format)
  (if (and (vector? record) (> (vector-length record) 0)
           (eq? (vector-ref record 0) foam-het-marker)
           (vector? format) (= (- (vector-length record) 1) (vector-length format))
           (integer? field) (<= 0 field) (< field (vector-length format)))
      (vector-ref record (+ field 1))
      (error "FOAM raw-record field index out of range" field)))

(define foam-tr-marker (list 'foam-tr-marker))
(define foam-tr-slot-marker (list 'foam-tr-slot-marker))

(define (|FoamTRNew| headers stride size)
  (if (and (integer? headers) (>= headers 0)
           (integer? stride) (>= stride 0)
           (integer? size) (>= size 0))
      (let* ((count (+ headers (* stride size)))
             (record (make-vector (+ count 1))))
        (vector-set! record 0 foam-tr-marker)
        (do ((i 0 (+ i 1))) ((= i count) record)
          (vector-set! record (+ i 1) (vector foam-tr-slot-marker #f))))
      (error "invalid FOAM trailing-record size" headers stride size)))

(define (|FoamTRP| value)
  (and (vector? value) (> (vector-length value) 0)
       (eq? (vector-ref value 0) foam-tr-marker)))

(define (|FoamTRGet| record slot)
  (if (and (|FoamTRP| record) (integer? slot)
           (<= 0 slot) (< slot (- (vector-length record) 1)))
      (vector-ref (vector-ref record (+ slot 1)) 1)
      (error "FOAM trailing-record field index out of range" slot)))

(define (|FoamTRSet| record slot value)
  (if (and (|FoamTRP| record) (integer? slot)
           (<= 0 slot) (< slot (- (vector-length record) 1)))
      (vector-set! (vector-ref record (+ slot 1)) 1 value)
      (error "FOAM trailing-record field index out of range" slot)))

;; Match the historical interpreter/C99 advisory BVal on Guile.
(define (|StoForceGC|) (gc))

;; These protected reference families are non-immediate Guile heap objects.
;; Their pair/vector/string storage is GC-owned writable memory. A foreign
;; pointer denotes its target address instead of the Guile wrapper: do not
;; guess that target's ownership or accessibility. Unknown writability is 0.
(define (|StoInHeap| pointer)
  (or (pair? pointer) (vector? pointer) (string? pointer)))

(define (|StoIsWritable| pointer)
  (cond ((|FoamPointerIsNil| pointer) -1)
        ((|StoInHeap| pointer) 1)
        (else 0)))


(define (|RawRepSize| type)
  (if (integer? type)
      (if (= type -5) 16 8)
      (error "invalid FOAM raw-record type code" type)))

(define (|SizeOfInt8|) 1)
(define (|SizeOfInt16|) 2)
(define (|SizeOfInt32|) 4)
(define (|SizeOfInt64|) 8)
(define (|SizeOfInt128|) 16)
(define (|SizeOfNil|) 8)
(define (|SizeOfChar|) 1)
(define (|SizeOfBool|) 8)
(define (|SizeOfByte|) 1)
(define (|SizeOfHInt|) 2)
(define (|SizeOfSInt|) 8)
(define (|SizeOfBInt|) 8)
(define (|SizeOfSFlo|) 4)
(define (|SizeOfDFlo|) 8)
(define (|SizeOfWord|) 8)
(define (|SizeOfClos|) 8)
(define (|SizeOfPtr|) 8)
(define (|SizeOfRec|) 8)
(define (|SizeOfArr|) 8)
(define (|SizeOfTR|) 8)

(define (thing-ref thing index)
   (if (string? thing) (string-ref thing index)
     (vector-ref thing index)))

(define (thing-set! thing index val)
   (if (string? thing) (string-set! thing index val)
      (vector-set! thing index val)))
   	 
(defmacro |MakeLevel| (builder struct)
  ;; Lexical environments retain their existing vector layout. RNew is for
  ;; ordinary records and now uses cons cells for one/two fields.
  (let ((format (assq struct foam-struct-formats)))
    (if (not format) (error "unknown FOAM environment format" struct))
    `(vector ,@(map (lambda (field) (type2init (cadr field))) (cdr format)))))

(defmacro |EElt| (accessor n var)
	  `(vector-ref ,var ,n))

 (defmacro |SetEElt| (accessor n var val)
    `(vector-set! ,var ,n ,val))

(defmacro |Lex| (accessor n var)
	  `(vector-ref ,var ,n))

 (defmacro |SetLex| (accessor n var val)
        `(vector-set! ,var ,n ,val))


(defmacro |stdinFile| () '(current-input-port))
(defmacro |stdoutFile| () '(current-output-port))
(defmacro |stderrFile| () '(current-output-port))

(define (|strLength| s)
  (let ((len (string-length s)))
    (let loop ((i 0))
      (if (or (= i len) (char=? (string-ref s i) |CharCode0|))
          i
          (loop (+ i 1))))))
           
(define (|formatSInt| n) (|MakeLit| (format #f "~d" n)))
(define (|formatBInt| n) (|MakeLit| (format #f "~d" n)))
(define (|formatSFloat| x) (|MakeLit| (format #f "~f" x)))
(define (|formatDFloat| x) (|MakeLit| (format #f "~f" x)))

;; Printing functions
(define (foam-write-byte-character c stream)
  ;; Guile ports support raw byte output as well as character output. Preserve
  ;; the FOAM byte across the host encoder, including split UTF-8 sequences.
  (if (<= (char->integer c) 255)
      (put-u8 stream (char->integer c))
      (write-char c stream)))
(define (|printNewLine| cs) (newline cs))
(define (|printChar|  cs c) (foam-write-byte-character c cs))

;needs to stop when it gets a null character
(define (|printString| cs s)
  (let ((len (string-length s)))
    (let loop ((i 0))
      (cond ((= i len) nil)
            ((char=? (string-ref s i) |CharCode0|) i)
            (else (foam-write-byte-character (string-ref s i) cs) (loop (+ i 1)))))))

(define (|printSInt| cs n) (format cs "~d" n))
(define (|printBInt| cs n) (format cs "~d" n))
(define (|printSFloat| cs x) (format cs "~f" x))
(define (|printDFloat| cs x) (format cs "~f" x))

(define (|fputc| si cs)
  (|printChar| cs (code-char si))
  si)

(define (|fputs| s cs)
  (|printString| cs s))

;; Foreign runtime entries referenced by the real runtime/library AO units.
;; These implement the native operations; generated modules need no adapters.
(define |G-mainArgv| (list->vector (map (lambda (text) (|MakeLit| text)) (command-line))))
(define |G-mainArgc| (vector-length |G-mainArgv|))
(define (|fiFopen| name mode)
  ;; A successful fopen is a real hosted port. Only the native open failure
  ;; maps to Nil; type/representation errors remain visible.
  (catch 'system-error
    (lambda () (open-file (lit->string name) (lit->string mode)))
    (lambda args nil)))
(define (|fiFputc| character stream)
  (let ((byte (logand character 255)))
    (foam-write-byte-character (integer->char byte) stream)
    byte))
(define (|fiFputs| text stream)
  (let ((text (lit->string text)))
    (|printString| stream text)
    (string-length text)))
(define (|FormatSInt| value buffer offset)
  (let* ((text (number->string value)) (end (+ offset (string-length text))))
    (unless (and (integer? offset) (<= 0 offset) (< end (string-length buffer)))
      (error "FormatSInt: the array given is not big enough"))
    (string-copy! buffer offset text)
    (string-set! buffer end (integer->char 0))
    end))
(define (foam-format-float value precision)
  (let ((negative (not (= 0 (logand (|FoamFloat64Bits| value) #x8000000000000000)))))
    (define (signed text) (if negative (string-append "-" text) text))
    (cond ((nan? value) (if (string=? (utsname:sysname (uname)) "Darwin") "nan" (signed "nan")))
          ((inf? value) (signed "inf"))
          ((zero? value) (signed "0"))
          (else
           (let* ((x (abs (inexact->exact value)))
                  (exponent (- (string-length (number->string (numerator x)))
                               (string-length (number->string (denominator x)))))
                  (exponent (if (< x (expt 10 exponent)) (- exponent 1) exponent))
                  (digits (round (/ x (expt 10 (- exponent (- precision 1)))))))
             (when (= digits (expt 10 precision))
               (set! digits (/ digits 10)) (set! exponent (+ exponent 1)))
             (let* ((raw (number->string digits))
                    (text (string-trim-right raw #\0))
                    (count (string-length text))
                    (point (+ exponent 1)))
               (signed
                 (if (or (< exponent -4) (>= exponent precision))
                     (let ((power (number->string (abs exponent))))
                       (string-append (substring text 0 1)
                         (if (> count 1) (string-append "." (substring text 1)) "")
                         "e" (if (< exponent 0) "-" "+")
                         (if (< (string-length power) 2) "0" "") power))
                     (cond ((<= point 0) (string-append "0." (make-string (- point) #\0) text))
                           ((>= point count) (string-append text (make-string (- point count) #\0)))
                           (else (string-append (substring text 0 point) "." (substring text point))))))))))))
(define (foam-format-dfloat value) (foam-format-float value 17))
(define (|FormatDFlo| value buffer offset)
  (let* ((text (foam-format-dfloat value)) (end (+ offset (string-length text)))
         (capacity (or (string-index buffer (integer->char 0)) (- (string-length buffer) 1))))
    (unless (and (integer? offset) (<= 0 offset) (<= end capacity))
      (error "FormatDFlo: the array given is not big enough"))
    (string-copy! buffer offset text)
    (string-set! buffer end (integer->char 0))
    end))
(define (|fiRaiseException| message)
  (let ((name (string->symbol "|G-aldorRuntimeException|")))
    (if (module-defined? (current-module) name)
        (|CCall| (module-ref (current-module) name) message nil)
        (error "Aldor runtime exception" (lit->string message)))))
(define (|fiStrHash| text)
  ;; foam_c.cpp::localStrHash, including native byte-char sign extension.
  (let loop ((i 0) (hash 0))
    (let ((byte (char->integer (string-ref text i))))
      (if (= byte 0) hash
          (begin
            (unless (<= byte 255) (error "fiStrHash requires byte characters"))
            (loop (+ i 1) (logand #x3fffffff
              (+ (logxor hash (ash hash 8))
                 (if (>= byte 128) (- byte 256) byte) 200041))))))))

;; read a string into s starting at pos i1, ending at i2
;; we should probably macro-out cases where args are constant

;; fill s[i1..i2] with a null terminated string read from
;; the given input stream
(define (|fgetss| s i1 i2 f)
   (letrec ((aux (lambda (n)
		   (if (= n i2)
		       (begin (string-set! s n (code-char 0))
			      (- n i1))
		       (let ((c (read-char f))) 
			 (string-set! s n c)
			 (if (equal? c #\newline)
			     (begin (string-set! s (+ n 1)
						 (code-char 0))
				    (- n i1))
			     (aux (+ n 1))))))))
     (aux i1)))

;; write s[i1..i2] to the output stream f
;; stop on any null characters

(define (|fputss| s i1 i2 f)
  (letrec ((aux (lambda (n)
		  (if (= n i2) (- n i1)
		      (let ((c (schar s n)))
			(if  (equal? c (code-char 0))
			     (- n i1)
			     (begin (foam-write-byte-character c f)
				    (aux (+ n 1))))))))
	   (aux2 (lambda (n)
		   (let ((c (schar s n)))
		     (if (equal? c (code-char 0))
			 (- n i1)
			 (begin (foam-write-byte-character c f)
				(aux2 (+ n 1))))))))
    (if (< i2 0) (aux2 i1) (aux i1))))



;; type defs for Foam types
(define |Char|  'string-char)
(define |Bool|  '(member t nil))
(define |Byte|  'unsigned-byte)
(define |HInt|  '(-32768 32767))
(define |SInt|  'fixnum)
(define |BInt|  'integer)
(define |SFlo|  'short-float)
(define |DFlo|  'long-float)
(define |Arr|   #t)
(define |Record| #t)
(define |Env|   #t)  ; (or cons nil)
;;(define |Clos|  'list)
(define |Ptr|   #t)
(define |Word|  #t)
(define |Arb|   #t)
(define |Level| #t) ;; structure??

;; 16 default values for types.  Used as initializers in lets.
(define |CharInit|    '#\Space)
(define |BoolInit|    #f)
(define |ByteInit|    0)
(define |HIntInit|    0)
(define |SIntInit|    0)
(define |BIntInit|    0)
(define |SFloInit|    0.0e0)
(define |DFloInit|    0.0e0)
(define |ArrInit|     nil)
(define |RecordInit|  nil)
(define |EnvInit|     nil)
;;(define |ClosInit|  nil)
(define |PtrInit|     nil)
(define |WordInit|    nil)
(define |BoxInit|     nil)
(define |ArbInit|     nil)
(define |LevelInit|   nil)

;; FOAM Bool is canonical Scheme #f/#t; Nil remains a separate empty list.
(defmacro |BoolFalse|     () #f)
(defmacro |BoolTrue| () #t)
(defmacro |BoolNot| (x) `(not ,x))
(defmacro |BoolAnd| (x y)
  (let ((a (gensym "bool")) (b (gensym "bool")))
    `(let* ((,a ,x) (,b ,y)) (and ,a ,b)))) ;; force evaluation of both args
(defmacro |BoolOr| (x y)
  (let ((a (gensym "bool")) (b (gensym "bool")))
    `(let* ((,a ,x) (,b ,y)) (or ,a ,b)))) ;; force evaluation of both args
(defmacro |BoolEQ| (x y) `(eq? ,x ,y))
(defmacro |BoolNE| (x y) `(not (|BoolEQ| ,x ,y)))

(define |CharCode0| (integer->char 0))

(defmacro |CharSpace|    () '#\Space)
(defmacro |CharNewline|  () '#\Newline)
(defmacro |CharTab| () #\tab)
(defmacro |CharMin|      ()  |CharCode0|)
(defmacro |CharMax| () (integer->char 255))
(defmacro |CharIsDigit| (x) `(char-numeric? ,x))
(defmacro |CharIsLetter| (x) `(char-alphabetic? ,x))
(defmacro |CharLT|    (x y) `(char<?  (the |Char| ,x) (the |Char| ,y)))
(defmacro |CharLE|    (x y) `(char<=? (the |Char| ,x) (the |Char| ,y)))
(defmacro |CharEQ|    (x y) `(char=?  (the |Char| ,x) (the |Char| ,y)))
(defmacro |CharNE|    (x y) `(not (|CharEQ| ,x ,y)))
(defmacro |CharLower|   (x) `(the |Char| (char-downcase (the |Char| ,x))))
(defmacro |CharUpper|   (x) `(the |Char| (char-upcase (the |Char| ,x))))
(defmacro |CharOrd|     (x) `(char->integer ,x))
(defmacro |CharNum|     (x) `(integer->char ,x))

(define most-positive-long-float  3.402823e38)
(define most-negative-long-float -3.402823e38)
(define most-positive-short-float  3.402823e38)
(define most-negative-short-float -3.402823e38)

;; Guile supplies its actual hosted fixnum bounds. These are not native C long
;; overflow semantics and do not implement fixed-width BitsN arithmetic.

(define long-float-epsilon 6.258487e-8)
(define short-float-epsilon 6.258487e-8)

;; Generated Word-to-Bool casts use this historical spelling. A Word may
;; transport a machine Bool or a traced reference as well as a native number.
;; Numeric operations below retain their typed operands and numeric zero?.
(define (foam-word-zero? value)
  (or (null? value) (eq? value #f) (and (number? value) (zero? value))))
(defmacro zerop (x) `(foam-word-zero? ,x))
(defmacro minusp (x) `(negative? ,x))
(defmacro plusp (x) `(positive? ,x))

(defmacro |SFlo0|        () 0.0e0)
(defmacro |SFlo1|        () 1.0e0)
(defmacro |SFloMin| () `(|FoamBitsFloat32| #x00800000))
(defmacro |SFloMax| () `(|FoamBitsFloat32| #x7f7fffff))
(defmacro |SFloEpsilon| () `(|FoamBitsFloat32| #x34000000))
(defmacro |SFloIsZero|  (x) `(zerop (the |SFlo| ,x)))
(defmacro |SFloIsNeg|   (x) `(minusp (the |SFlo| ,x)))
(defmacro |SFloIsPos|   (x) `(plusp (the |SFlo| ,x)))
(defmacro |SFloLT|    (x y) `(< (the |SFlo| ,x) (the |SFlo| ,y)))
(defmacro |SFloLE|    (x y) `(<= (the |SFlo| ,x) (the |SFlo| ,y)))
(defmacro |SFloEQ|    (x y) `(= (the |SFlo| ,x) (the |SFlo| ,y)))
(defmacro |SFloNE|    (x y) `(not (|SFloEQ| ,x ,y)))
(defmacro |SFloNegate|  (x) `(the |SFlo| (- (the |SFlo| ,x))))
(defmacro |SFloMinus| (x y) `(the |SFlo| (- (the |SFlo| ,x) (the |SFlo| ,y))))
(defmacro |SFloTimes| (x y) `(the |SFlo| (* (the |SFlo| ,x) (the |SFlo| ,y))))
(defmacro |SFloTimesPlus| (x y z)
  `(|Flo32_MulAdd| ,x ,y ,z))
(defmacro |SFloDivide|  (x y) `(the |SFlo| (/ (the |SFlo| ,x) (the |SFlo| ,y))))
(defmacro |SFloRPlus| (x y r) (let ((a (gensym "round-operand")) (b (gensym "round-operand")) (d (gensym "round-operand"))) `(let* ((,a ,x) (,b ,y) (,d ,r)) (foam-legacy-rounded 32 '+ ,a ,b #f ,d))))
(defmacro |SFloRMinus| (x y r) (let ((a (gensym "round-operand")) (b (gensym "round-operand")) (d (gensym "round-operand"))) `(let* ((,a ,x) (,b ,y) (,d ,r)) (foam-legacy-rounded 32 '- ,a ,b #f ,d))))
(defmacro |SFloRTimes| (x y r) (let ((a (gensym "round-operand")) (b (gensym "round-operand")) (d (gensym "round-operand"))) `(let* ((,a ,x) (,b ,y) (,d ,r)) (foam-legacy-rounded 32 '* ,a ,b #f ,d))))
(defmacro |SFloRTimesPlus| (x y z r) (let ((a (gensym "round-operand")) (b (gensym "round-operand")) (c (gensym "round-operand")) (d (gensym "round-operand"))) `(let* ((,a ,x) (,b ,y) (,c ,z) (,d ,r)) (foam-legacy-rounded 32 'times-plus ,a ,b ,c ,d))))
(defmacro |SFloRDivide| (x y r) (let ((a (gensym "round-operand")) (b (gensym "round-operand")) (d (gensym "round-operand"))) `(let* ((,a ,x) (,b ,y) (,d ,r)) (foam-legacy-rounded 32 '/ ,a ,b #f ,d))))

(defmacro |DFlo0|         () 0.0e0)
(defmacro |DFlo1|         () 1.0e0)
(defmacro |DFloMin| () `(|FoamBitsFloat64| #x0010000000000000))
(defmacro |DFloMax| () `(|FoamBitsFloat64| #x7fefffffffffffff))
(defmacro |DFloEpsilon| () `(|FoamBitsFloat64| #x3cb0000000000000))
(defmacro |DFloIsZero|   (x) `(zerop (the |DFlo| ,x)))
(defmacro |DFloIsNeg|    (x) `(minusp (the |DFlo| ,x)))
(defmacro |DFloIsPos|    (x) `(plusp (the |DFlo| ,x)))
(defmacro |DFloLE|     (x y) `(<= (the |DFlo| ,x) (the |DFlo| ,y)))
(defmacro |DFloEQ|     (x y) `(= (the |DFlo| ,x) (the |DFlo| ,y)))
(defmacro |DFloLT|     (x y) `(< (the |DFlo| ,x) (the |DFlo| ,y)))
(defmacro |DFloNE|     (x y) `(not (|DFloEQ| ,x ,y)))
(defmacro |DFloNegate|   (x) `(the |DFlo| (- (the |DFlo| ,x))))
(defmacro |DFloPlus|   (x y) `(the |DFlo| (+ (the |DFlo| ,x) (the |DFlo| ,y))))
(defmacro |DFloMinus|  (x y) `(the |DFlo| (- (the |DFlo| ,x) (the |DFlo| ,y))))
(defmacro |DFloTimes|  (x y) `(the |DFlo| (* (the |DFlo| ,x) (the |DFlo| ,y))))
(defmacro |DFloDivide| (x y) `(the |DFlo| (/ (the |DFlo| ,x) (the |DFlo| ,y))))
(defmacro |DFloTimesPlus| (x y z)
  `(|Flo64_MulAdd| ,x ,y ,z))
(defmacro |DFloRPlus| (x y r) (let ((a (gensym "round-operand")) (b (gensym "round-operand")) (d (gensym "round-operand"))) `(let* ((,a ,x) (,b ,y) (,d ,r)) (foam-legacy-rounded 64 '+ ,a ,b #f ,d))))
(defmacro |DFloRMinus| (x y r) (let ((a (gensym "round-operand")) (b (gensym "round-operand")) (d (gensym "round-operand"))) `(let* ((,a ,x) (,b ,y) (,d ,r)) (foam-legacy-rounded 64 '- ,a ,b #f ,d))))
(defmacro |DFloRTimes| (x y r) (let ((a (gensym "round-operand")) (b (gensym "round-operand")) (d (gensym "round-operand"))) `(let* ((,a ,x) (,b ,y) (,d ,r)) (foam-legacy-rounded 64 '* ,a ,b #f ,d))))
(defmacro |DFloRTimesPlus| (x y z r) (let ((a (gensym "round-operand")) (b (gensym "round-operand")) (c (gensym "round-operand")) (d (gensym "round-operand"))) `(let* ((,a ,x) (,b ,y) (,c ,z) (,d ,r)) (foam-legacy-rounded 64 'times-plus ,a ,b ,c ,d))))
(defmacro |DFloRDivide| (x y r) (let ((a (gensym "round-operand")) (b (gensym "round-operand")) (d (gensym "round-operand"))) `(let* ((,a ,x) (,b ,y) (,d ,r)) (foam-legacy-rounded 64 '/ ,a ,b #f ,d))))

(defmacro |Byte0|         () 0)
(defmacro |Byte1|         () 1)
(defmacro |ByteMin|       () 0)
(defmacro |ByteMax|       () 255)

(defmacro |HInt0|         () 0)
(defmacro |HInt1|         () 1)
(defmacro |HIntMin|       () -32768)
(defmacro |HIntMax|       () 32767)

(defmacro evenp (x) `(even? ,x))
(defmacro oddp (x) `(odd? ,x))
(defmacro mod (n1 n2) `(modulo ,n1 ,n2))
(defmacro rem (n1 n2) `(remainder ,n1 ,n2))
(defmacro declare toto #f)
(defmacro type toto #f)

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
(defmacro |SIntNE|     (x y) `(not (|SIntEQ| ,x ,y)))
(defmacro |SIntNegate|   (x) `(the |SInt| (- (the |SInt| ,x))))
(defmacro |SIntPrev|      (x) `(the |SInt| (- (the |SInt| ,x) 1)))
(defmacro |SIntNext|      (x) `(the |SInt| (+ (the |SInt| ,x) 1)))
(defmacro |SIntPlus|   (x y) `(the |SInt| (+ (the |SInt| ,x) (the |SInt| ,y))))
(defmacro |SIntMinus|  (x y) `(the |SInt| (- (the |SInt| ,x) (the |SInt| ,y))))
(defmacro |SIntTimes|  (x y) `(the |SInt| (* (the |SInt| ,x) (the |SInt| ,y))))
(defmacro |SIntTimesPlus| (x y z)
  `(the |SInt| (+ (* (the |SInt| ,x) (the |SInt| ,y)) (the |SInt| ,z))))
(defmacro |SIntMod|    (x y) `(the |SInt| (mod (the |SInt| ,x) (abs (the |SInt| ,y)))))
(defmacro |SIntQuo|    (x y)
  `(the |SInt| (quotient (the |SInt| ,x) (the |SInt| ,y))))
(defmacro |SIntRem|    (x y) 
  `(the |SInt| (remainder (the |SInt| ,x) (the |SInt| ,y))))
;;! declare all let variables
(defmacro |SIntDivide| (x y)
  (let ((a (gensym "dividend")) (b (gensym "divisor")))
    `(let* ((,a ,x) (,b ,y)) (values (quotient ,a ,b) (remainder ,a ,b)))))
(defmacro |SIntGcd|  (x y) `(the |SInt| (gcd (the |SInt| ,x) (the |SInt| ,y))))

 (defmacro |SIntPlusMod|  (a b c)
  `(the |SInt| (mod (+ (the |SInt| ,a) (the |SInt| ,b)) (the |SInt| ,c))))
(defmacro |SIntMinusMod| (a b c)
  `(the |SInt| (mod (- (the |SInt| ,a) (the |SInt| ,b)) (the |SInt| ,c))))
(defmacro |SIntTimesMod| (a b c)
  `(the |SInt| (mod (* (the |SInt| ,a) (the |SInt| ,b)) (the |SInt| ,c))))
(defmacro |SIntLength|  (x) `(the |SInt| (integer-length (the |SInt| ,x))))
(defmacro |SIntShiftUp| (x y) `(the |SInt| (ash (the |SInt| ,x) (the |SInt| ,y))))
(defmacro |SIntShiftDn| (x y) `(the |SInt| (ash (the |SInt| ,x) (the |SInt| (- (the |SInt| ,y))))))

;; OJO
;; (defmacro |SIntBit|   (x i)
;;  `(let ((xx ,x) (ii ,i)) (declare (type |SInt| xx ii)) (logbitp ii xx)))

(defmacro |SIntNot|     (a) `(the |SInt| (lognot (the |SInt| ,a))))
(defmacro |SIntAnd|   (a b)
  `(the |SInt| (my-logand (the |SInt| ,a) (the |SInt| ,b))))
(defmacro |SIntOr|    (a b)
  `(the |SInt| (my-logior (the |SInt| ,a) (the |SInt| ,b))))

(define (my-logand a b) (logand a b))
(define (my-logior a b) (logior a b))

(define (|SIntToBInt| x) x)
(define (|BIntToSInt| x) x)
(define (|ArrToSInt| a) (string->number (lit->string a)))
(define (|ArrToBInt| a) (string->number (lit->string a)))
;; Legacy native conversion is atof, followed by narrowing for SFlo. ArrTo*
;; returns one value; the suffix position belongs only to Scan*.
(define (|ArrToSFlo| a)
  (call-with-values (lambda () (foam-legacy-scan-float "ArrToSFlo" a 0 #t))
    (lambda (value end) value)))
(define (|ArrToDFlo| a)
  (call-with-values (lambda () (foam-legacy-scan-float "ArrToDFlo" a 0 #f))
    (lambda (value end) value)))

(define (|SIntToDFlo| x)  (exact->inexact x))

(define (|SIntToSFlo| x)  (exact->inexact x))

(define (|BIntToDFlo| x)  (exact->inexact x))

(define (|BIntToSFlo| x)  (exact->inexact x))


(defmacro |BInt0|        () 0)
(defmacro |BInt1|        () 1)
(defmacro |BIntIsZero|  (x) `(zerop (the |BInt| ,x)))
(defmacro |BIntIsNeg|   (x) `(minusp(the |BInt| ,x)))
(defmacro |BIntIsPos|   (x) `(plusp (the |BInt| ,x)))
(defmacro |BIntIsEven|  (x) `(evenp (the |BInt| ,x)))
(defmacro |BIntIsOdd|   (x) `(oddp  (the |BInt| ,x)))
;;(defmacro |BIntIsSingle| (x) `(typep ,x '|SInt|))
(defmacro |BIntLE|    (x y) `(<= (the |BInt| ,x) (the |BInt| ,y)))
(defmacro |BIntEQ|    (x y) `(=  (the |BInt| ,x) (the |BInt| ,y)))
(defmacro |BIntLT|    (x y) `(<  (the |BInt| ,x) (the |BInt| ,y)))
(defmacro |BIntNE|    (x y) `(not (|BIntEQ| ,x ,y)))
(defmacro |BIntNegate|  (x) `(the |BInt| (-   (the |BInt| ,x))))
(defmacro |BIntPrev|     (x) `(the |BInt| (1-  (the |BInt| ,x))))
(defmacro |BIntNext|     (x) `(the |BInt| (1+  (the |BInt| ,x))))
(defmacro |BIntPlus|  (x y) `(the |BInt| (+ (the |BInt| ,x) (the |BInt| ,y))))
(defmacro |BIntMinus| (x y) `(the |BInt| (- (the |BInt| ,x) (the |BInt| ,y))))
(defmacro |BIntTimes| (x y) `(the |BInt| (* (the |BInt| ,x) (the |BInt| ,y))))
(defmacro |BIntTimesPlus| (x y z)
  `(the |BInt| (+ (* (the |BInt| ,x) (the |BInt| ,y)) (the |BInt| ,z))))
(defmacro |BIntMod|   (x y)
	 `(the |BInt| (mod (the |BInt| ,x) (abs (the |BInt| ,y)))))
(defmacro |BIntQuo|   (x y)
  `(the |BInt| (quotient (the |BInt| ,x) (the |BInt| ,y))))

(defmacro |BIntRem|   (x y)
  `(the |BInt| (remainder (the |BInt| ,x) (the |BInt| ,y))))
(defmacro |BIntDivide| (x y)
  (let ((a (gensym "dividend")) (b (gensym "divisor")))
    `(let* ((,a ,x) (,b ,y)) (values (quotient ,a ,b) (remainder ,a ,b)))))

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
(defmacro |BIntShiftDn| (x y) 
   `(the |BInt| (ash (the |BInt| ,x) (- (the |SInt| ,y)))))

;; OJO logbitp
;;(defmacro |BIntBit|   (x i)
;;  `(let ((xx ,x) (ii ,i)) (declare (type |BInt| xx) (type |SInt| ii))
;;        (logbitp ii xx)))

(defmacro |PtrNil| () '(quote ()))
(defmacro |PtrIsNil|   (x) `(|FoamPointerIsNil| ,x))
(defmacro |PtrEQ|    (x y) `(|FoamPointerEQ| ,x ,y))
(defmacro |PtrNE|    (x y) `(not (|FoamPointerEQ| ,x ,y)))
(define (|PtrMagicEQ| x y) (|PtrEQ| x y))


;; Failure must remain observable to external execution gates.
(define (|Halt| code) (error "FOAM Halt" code))

;; Resolve installed companion beside this production runtime.
(include "foam_s_primitives.scm")
(include "foam_s_legacy.scm")
(include "foam_s_records.scm")

;; Legacy scalar names exposed by the frozen 263-entry registry.
(defmacro |SFloPlus| (x y) `(|Flo32_Add| ,x ,y))
(define (|ByteToSInt| x) x)
(define (|SIntToByte| x) (foam-mask 8 x))
(define (|HIntToSInt| x) x)
(define (|SIntToHInt| x) (foam-signed 16 x))
(define (|SIntXOr| x y) (logxor x y))
(define (|SIntBit| x i) (logbit? i x))
(define (|BIntBit| x i) (logbit? i x))


;; Hosted 32-bit scalar Boxes use SData in a host fixnum. Codes 1 and 2 retain
;; the former UData/IData type identities; Flo32 keeps its established Code 3.
;; SData layout: [Code:16][payload:32][tag:3]. Bits128 and Rec remain vectors.
(define foam-box-sdata-tag 3)
(define foam-box-code-bits32 1)
(define foam-box-code-int32 2)
(define foam-box-code-flo32 3)
(define foam-box-sdata-max #x7fffffffffffb)
(define foam-box-float-buffers (make-fluid))
(define foam-box-nan-tag-low (logand foam-f32-nan-tagged #xffffffff))
(define foam-box-nan-tag-high (logand (ash foam-f32-nan-tagged -32) #x7ffff))
(unless (>= most-positive-fixnum foam-box-sdata-max)
  (error "FOAM Box requires a fixnum wide enough for 51-bit SData words"))
(define (foam-box-float-buffers*)
  (or (fluid-ref foam-box-float-buffers)
      (let ((buffers (vector (make-bytevector 8) (make-bytevector 4))))
        (fluid-set! foam-box-float-buffers buffers)
        buffers)))
(define (foam-box-tagged-nan? high low)
  (and (= (logand (ash high -20) #x7ff) #x7ff)
       (= (logand low #xff800000) (logand foam-box-nan-tag-low #xff800000))
       (= (logand high #x7ffff) foam-box-nan-tag-high)))
(define (|FoamBoxFloat32Bits| value)
  (let* ((buffers (foam-box-float-buffers*))
         (b64 (vector-ref buffers 0))
         (b32 (vector-ref buffers 1)))
    (bytevector-ieee-double-set! b64 0 value 'little)
    (let ((low (bytevector-u32-ref b64 0 'little))
          (high (bytevector-u32-ref b64 4 'little)))
      (if (foam-box-tagged-nan? high low)
          (+ (ash (ash high -31) 31)
             (+ #x7f800000 (logand low #x7fffff)))
          (begin
            (bytevector-ieee-single-set! b32 0 value 'little)
            (bytevector-u32-ref b32 0 'little))))))
(define (|FoamBoxBitsFloat32| raw)
  (let* ((raw (logand raw #xffffffff))
         (ex (logand (ash raw -23) #xff))
         (fr (logand raw #x7fffff))
         (buffers (foam-box-float-buffers*)))
    (if (and (= ex #xff) (> fr 0))
        (let* ((sign (ash raw -31))
               (low (+ foam-box-nan-tag-low fr))
               (high (+ (ash sign 31)
                        (+ #x7ff00000 foam-box-nan-tag-high)))
               (b64 (vector-ref buffers 0)))
          (bytevector-u32-set! b64 0 low 'little)
          (bytevector-u32-set! b64 4 high 'little)
          (bytevector-ieee-double-ref b64 0 'little))
        (let ((b32 (vector-ref buffers 1)))
          (bytevector-u32-set! b32 0 raw 'little)
          (bytevector-ieee-single-ref b32 0 'little)))))
(define (|FoamBoxMake| tag code payload) (vector tag code payload))
(define (|FoamBoxScalarMake| code payload)
  (+ (ash code 35) (ash (logand payload #xffffffff) 3)
     foam-box-sdata-tag))
(define (|FoamBoxScalarCode| box)
  (and (integer? box) (<= 0 box) (<= box most-positive-fixnum)
       (<= box foam-box-sdata-max)
       (= (logand box 7) foam-box-sdata-tag)
       (logand (ash box -35) #xffff)))
(define (|FoamBoxScalarPayload| box)
  (logand (ash box -3) #xffffffff))
(define (|FoamBoxHasType| box tag code)
  (if (= tag foam-box-sdata-tag)
      (eqv? (|FoamBoxScalarCode| box) code)
      (and (vector? box) (= (vector-length box) 3)
           (eqv? (vector-ref box 0) tag) (eqv? (vector-ref box 1) code))))
(define (|FoamBoxWrongType|) (error "FOAM Box type mismatch" 7201))
(define (|BoxBits32| value) (|FoamBoxScalarMake| foam-box-code-bits32 value))
(define (|BoxInt32| value) (|FoamBoxScalarMake| foam-box-code-int32 value))
(define (|BoxFlo32| value)
  (|FoamBoxScalarMake| foam-box-code-flo32 (|FoamBoxFloat32Bits| value)))
(define (|BoxBits128| value)
  (|FoamBoxMake| 6 4 (logand value (- (ash 1 128) 1))))
(define foam-rec-box-marker (list 'foam-box-mnode-code5))
(define (|BoxRec| value)
  ;; Same logical MNode/code5 as native; no nominal record predicate/table.
  (if (or (pair? value)
          (and (vector? value)
               (or (= (vector-length value) 0) (>= (vector-length value) 3)))
          (foam-typed-record? value))
      (vector foam-rec-box-marker value) (|FoamBoxWrongType|)))
(define (|Pair_New| car cdr) (cons car cdr))
(define (|Pair_Car| pair) (if (pair? pair) (car pair) (|FoamBoxWrongType|)))
(define (|Pair_Cdr| pair) (if (pair? pair) (cdr pair) (|FoamBoxWrongType|)))
(define (|Pair_SetCar| pair value)
  (if (pair? pair) (set-car! pair value) (|FoamBoxWrongType|)))
(define (|Pair_SetCdr| pair value)
  (if (pair? pair) (set-cdr! pair value) (|FoamBoxWrongType|)))
(define foam-arr-marker (list 'foam-arr-marker))
(define (|FoamArrNew| type size)
  (let ((array (make-vector (+ size 1) (type2init type))))
    (vector-set! array 0 foam-arr-marker)
    array))
(define (|FoamArrP| value)
  (or (string? value)
      (and (vector? value) (> (vector-length value) 0)
           (eq? (vector-ref value 0) foam-arr-marker))))
(define (|FoamArrRef| array index)
  (cond ((and (vector? array) (= (vector-length array) 2)
              (eq? (vector-ref array 0) foam-raw-slot-marker))
         (if (= index 0) (vector-ref array 1) (|FoamBoxWrongType|)))
        ((not (|FoamArrP| array)) (|FoamBoxWrongType|))
        ((string? array) (string-ref array index))
        (else (vector-ref array (+ index 1)))))
(define (|FoamArrSet| array index value)
  (cond ((and (vector? array) (= (vector-length array) 2)
              (eq? (vector-ref array 0) foam-raw-slot-marker))
         (if (= index 0) (vector-set! array 1 value) (|FoamBoxWrongType|)))
        ((not (|FoamArrP| array)) (|FoamBoxWrongType|))
        ((string? array) (string-set! array index value))
        (else (vector-set! array (+ index 1) value))))
(define (|BoxArr| array) (if (|FoamArrP| array) array (|FoamBoxWrongType|)))
(define (|UnboxArr| box) (if (|FoamArrP| box) box (|FoamBoxWrongType|)))
(define (|IsBoxArr| box) (if (|FoamArrP| box) #t #f))
(define (|FoamHetP| value)
  (and (vector? value) (> (vector-length value) 0)
       (eq? (vector-ref value 0) foam-het-marker)))
(define (|BoxHet| value) (if (|FoamHetP| value) value (|FoamBoxWrongType|)))
(define (|UnboxHet| value) (if (|FoamHetP| value) value (|FoamBoxWrongType|)))
(define (|IsBoxHet| value) (if (|FoamHetP| value) #t #f))
(define (|BoxGar| value) (if (|FoamTRP| value) value (|FoamBoxWrongType|)))
(define (|UnboxGar| value) (if (|FoamTRP| value) value (|FoamBoxWrongType|)))
(define (|IsBoxGar| value) (if (|FoamTRP| value) #t #f))
(define (|BoxPair| pair) (if (pair? pair) pair (|FoamBoxWrongType|)))
(define (|UnboxPair| box) (if (pair? box) box (|FoamBoxWrongType|)))
(define (|IsBoxPair| box) (if (pair? box) #t #f))
(define (|IsBoxBits32| box) (if (|FoamBoxHasType| box 3 1) #t #f))
(define (|IsBoxInt32| box) (if (|FoamBoxHasType| box 3 2) #t #f))
(define (|IsBoxFlo32| box) (if (|FoamBoxHasType| box 3 3) #t #f))
(define (|IsBoxBits128| box)
  (if (or (|FoamBoxHasType| box 6 4) (eqv? (|FoamBoxScalarCode| box) 4)) #t #f))
(define (|IsBoxRec| box)
  (and (vector? box) (= (vector-length box) 2)
       (eq? (vector-ref box 0) foam-rec-box-marker)))
(define (|UnboxBits32| box)
  (if (|IsBoxBits32| box) (|FoamBoxScalarPayload| box) (|FoamBoxWrongType|)))
(define (|UnboxInt32| box)
  (if (|IsBoxInt32| box) (|FoamBoxScalarPayload| box) (|FoamBoxWrongType|)))
(define (|UnboxFlo32| box)
  (if (|IsBoxFlo32| box) (|FoamBoxBitsFloat32| (|FoamBoxScalarPayload| box))
      (|FoamBoxWrongType|)))
(define (|UnboxBits128| box)
  (if (eqv? (|FoamBoxScalarCode| box) 4) (|FoamBoxScalarPayload| box)
      (if (|IsBoxBits128| box) (vector-ref box 2) (|FoamBoxWrongType|))))
(define (|UnboxRec| box)
  (if (|IsBoxRec| box) (vector-ref box 1) (|FoamBoxWrongType|)))

(define (|FoamPointerIsNil| x)
  (or (null? x) (and (pointer? x) (zero? (pointer-address x)))))
(define (|FoamPointerEQ| x y)
  (or (eq? x y)
      (and (pointer? x) (pointer? y) (= (pointer-address x) (pointer-address y)))
      (and (null? x) (pointer? y) (zero? (pointer-address y)))
      (and (pointer? x) (null? y) (zero? (pointer-address x)))
      (and (|IsBoxRec| x) (|IsBoxRec| y)
           (eq? (vector-ref x 1) (vector-ref y 1)))))

;; D072C hosted 64-bit Boxes. Codes 6..9 are logical identities; full-width
;; integers use host-managed vectors, and Flo64 is represented by a native flonum.
(define foam-box-code-bits64 6)
(define foam-box-code-int64 7)
(define foam-box-code-nat64 8)
(define foam-box-code-flo64 9)
(define (|FoamBox64Make| code value)
  (if (and (= code 7) (<= (- (ash 1 31)) value (1- (ash 1 31))))
      (|FoamBoxScalarMake| code value)
      (let ((v (if (<= 0 value #xffffffffffffffff) value
                   (logand value #xffffffffffffffff))))
        (if (case code ((6) (<= v #xffffffff)) ((7) (or (<= v #x7fffffff) (>= v #xffffffff80000000))) ((8) (<= v #xffffffff)))
            (|FoamBoxScalarMake| code v)
            (|FoamBoxMake| 6 code v)))))
(define (|FoamBox64HasType| box code)
  (or (eqv? (|FoamBoxScalarCode| box) code)
      (and (vector? box) (= (vector-length box) 3) (eqv? (vector-ref box 0) 6)
           (eqv? (vector-ref box 1) code) (integer? (vector-ref box 2)))))
(define (|BoxBits64| v) (|FoamBox64Make| 6 v))
(define (|BoxInt64| v) (|FoamBox64Make| 7 v))
(define (|BoxNat64| v) (|FoamBox64Make| 8 v))
(define (|BoxFlo64| v) v)
(define (|IsBoxBits64| b) (if (|FoamBox64HasType| b 6) #t #f))
(define (|IsBoxInt64| b) (if (|FoamBox64HasType| b 7) #t #f))
(define (|IsBoxNat64| b) (if (|FoamBox64HasType| b 8) #t #f))
(define (|IsBoxFlo64| b) (and (real? b) (inexact? b)))
(define (|FoamBox64Payload| b code)
  (if (eqv? (|FoamBoxScalarCode| b) code) (|FoamBoxScalarPayload| b)
      (if (|FoamBox64HasType| b code) (vector-ref b 2) (|FoamBoxWrongType|))))
(define (|UnboxBits64| b) (|FoamBox64Payload| b 6))
(define (|UnboxNat64| b) (|FoamBox64Payload| b 8))
(define (|UnboxInt64| b)
  (if (eqv? (|FoamBoxScalarCode| b) 7)
      (let ((v (|FoamBoxScalarPayload| b)))
        (if (logbit? 31 v) (- v #x100000000) v))
      (let ((v (|FoamBox64Payload| b 7)))
        (if (>= v #xffffffff80000000) (logior v #xffffffff00000000) v))))
(define (|UnboxFlo64| b) (if (|IsBoxFlo64| b) b (|FoamBoxWrongType|)))

;; D072D bounded constructors. Bits use zero extension; Int64 uses signed
;; two's-complement fit. Existing unbox/isbox routines retain scalar identity.
(define (|FoamBoxBoundError|) (error "FOAM Box bound exceeded" 7202))
(define (|Box32Bits64| v)
  (let ((u (logand v #xffffffffffffffff)))
    (if (<= u #xffffffff) (|BoxBits64| u) (|FoamBoxBoundError|))))
(define (|Box32Nat64| v)
  (let ((u (logand v #xffffffffffffffff)))
    (if (<= u #xffffffff) (|BoxNat64| u) (|FoamBoxBoundError|))))
(define (|Box32Int64| v)
  (let ((u (logand v #xffffffffffffffff)))
    (if (or (<= (- (ash 1 31)) v (1- (ash 1 31)))
            (and (>= u #xffffffff80000000) (<= u #xffffffffffffffff)))
        (|BoxInt64| v) (|FoamBoxBoundError|))))
(define (|Box32Flo64| v) (|FoamBoxBoundError|))
(define (|Box32Bits128| v)
  (if (<= 0 v #xffffffff) (|FoamBoxScalarMake| 4 v)
      (|FoamBoxBoundError|)))
(define (|Box64Bits128| v)
  (if (<= 0 v #xffffffffffffffff)
      (if (<= v #xffffffff) (|FoamBoxScalarMake| 4 v) (|BoxBits128| v))
      (|FoamBoxBoundError|)))

;; B41.7a: supported Guile3 uses BDW for managed objects. This is not a fact
;; about generic Scheme. Other implementation/version profiles require proof.
(define (|Host_UsesBdwGc|)
  (if (string=? (effective-version) "3.0") #t
      (error "BDW collector capability is not established for this Scheme host")))

;; Scheme does not universally promise unbounded exact integers. Resolve the
;; supported Guile3 profile; never turn an unknown implementation into #f/#t.
(define (|Host_HasNativeIntegers|)
  (if (string=? (effective-version) "3.0") #t
      (error "native exact-integer capability is not established for this Scheme host")))

;; B41.7b: IData is distinct from generic boxed Int64 cells.
(define (|TryBoxIData| bits bitc)
  (let* ((u (logand bits #xffffffffffffffff))
         (s (if (logbit? 63 u) (- u (ash 1 64)) u)))
    (if (<= (- (ash 1 (- bitc 1))) s (- (ash 1 (- bitc 1)) 1))
        (values (if (<= (- (ash 1 31)) s (- (ash 1 31) 1))
                    (|BoxInt32| (logand s #xffffffff)) (|FoamBoxMake| 2 0 s)) #t)
        (values 0 #f))))
(define (|IsBoxIData| box)
  (or (|IsBoxInt32| box) (|FoamBoxHasType| box 2 0)))
(define (|UnboxIData| box)
  (logand (cond ((|IsBoxInt32| box)
                (let ((u (|FoamBoxScalarPayload| box)))
                  (if (logbit? 31 u) (- u (ash 1 32)) u)))
               ((|FoamBoxHasType| box 2 0) (vector-ref box 2))
               (else (|FoamBoxWrongType|))) #xffffffffffffffff))

;; Protected Guile values implement logical RepCells without address forging.
(define (|RepCellLow| value) value)
(define-syntax |DataCall|
  (syntax-rules () ((_ mode count expression) (begin mode count expression))))
(define (|RepCellHigh| value) 0)
(define (|RepCellJoin| low high) low)
(define datatype-transfer (make-vector 100 #f))
(define (|DataBufferPrepare| extent)
  (when (> extent (vector-length datatype-transfer))
    (let ((fresh (make-vector extent #f)))
      (vector-move-left! datatype-transfer 0 (vector-length datatype-transfer) fresh 0)
      (set! datatype-transfer fresh))))
(define (|DataBufferEnsure| extent) (|DataBufferPrepare| extent))
(define (|DataBufferGet| extent index)
  (unless (and (<= 0 index) (< index extent)) (error "Invalid DataType transfer offset"))
  (vector-ref datatype-transfer index))
(define (|DataBufferSet| extent index value)
  (unless (and (<= 0 index) (< index extent)) (error "Invalid DataType transfer offset"))
  (vector-set! datatype-transfer index value) (values))
(define (|DataBufferCapture| mode count)
  (let ((extent (if (zero? mode) (max 0 (- count 2)) mode)))
    (unless (and (<= 0 extent (* count 2)) (or (zero? mode) (< count extent)))
      (error "Invalid DataType incoming transfer extent"))
    (let ((copy (|FoamArrNew| '|Word| extent)))
      (do ((i 0 (+ i 1))) ((= i extent) copy)
        (|FoamArrSet| copy i (vector-ref datatype-transfer i))))))
