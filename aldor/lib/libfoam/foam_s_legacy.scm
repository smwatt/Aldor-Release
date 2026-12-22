;; foam_s_legacy.scm: Legacy Machine operations on Guile. Loaded after the
;; fixed-width codecs.
;;
;; This file is part of Aldor.
;;
;; Aldor is licensed under the Apache License, Version 2.0.
;;
;; See legal/LICENSE in the Aldor distribution for details.
;;
;; Copyright (C) 2026 Stephen M. Watt.

;; Legacy Machine operations on Guile. Loaded after the fixed-width codecs.
;; See build43-4c-guile-legacy-primitives.md for native discrepancies/ranges.
;; Multi-operand entry macros impose FOAM's once-only, left-to-right order.

(define (foam-legacy-finite name value single?)
  (unless (and (real? value) (inexact? value)) (error name "expected a flonum" value))
  (let ((x (if single? (foam-round32 value) value)))
    (when (or (nan? x) (inf? x)) (error name "non-finite conversion" x))
    x))
(define (foam-legacy-round name value mode single?)
  (unless (and (exact-integer? mode) (<= 0 mode 4))
    (error name "invalid rounding mode" mode))
  (let* ((x (inexact->exact (foam-legacy-finite name value single?)))
         (q (truncate x)))
    (case mode
      ((1) (+ q (if (> (abs (- x q)) 1/2) (if (negative? x) -1 1) 0)))
      ((2) (ceiling x)) ((3) (floor x)) (else q))))
(define-syntax |SFloRound|
  (syntax-rules () ((_ x m) (let* ((v x) (mode m)) (foam-legacy-round "SFloRound" v mode #t)))))
(define-syntax |DFloRound|
  (syntax-rules () ((_ x m) (let* ((v x) (mode m)) (foam-legacy-round "DFloRound" v mode #f)))))
(define (|SFloTruncate| x) (foam-legacy-round "SFloTruncate" x 0 #t))
(define (|DFloTruncate| x) (foam-legacy-round "DFloTruncate" x 0 #f))
(define (foam-legacy-fraction name value single?)
  (let* ((x (inexact->exact (foam-legacy-finite name value single?)))
         (r (- x (truncate x))))
    ;; Integral inputs, including -0, produce +0 as in the native runtime.
    (exact->inexact r)))
(define (|SFloFraction| x) (foam-legacy-fraction "SFloFraction" x #t))
(define (|DFloFraction| x) (foam-legacy-fraction "DFloFraction" x #f))

(define (foam-legacy-format name text buffer offset)
  (unless (and (string? buffer) (exact-integer? offset) (<= 0 offset))
    (error name "invalid buffer or offset"))
  (let* ((end (+ offset (string-length text)))
         (capacity (or (string-index buffer #\nul) (- (string-length buffer) 1))))
    (unless (<= end capacity) (error name "the array given is not big enough"))
    (string-copy! buffer offset text)
    (string-set! buffer end #\nul)
    end))
(define (foam-legacy-format-bint x buffer offset)
  (unless (exact-integer? x) (error "FormatBInt: expected an exact integer" x))
  (foam-legacy-format "FormatBInt" (number->string x 10) buffer offset))
(define (foam-legacy-format-sflo x buffer offset)
  (unless (and (real? x) (inexact? x)) (error "FormatSFlo: expected a flonum" x))
  (foam-legacy-format "FormatSFlo" (foam-format-float (foam-round32 x) 9) buffer offset))
(define-syntax |FormatBInt|
  (syntax-rules () ((_ x b i) (let* ((v x) (buffer b) (offset i))
                               (foam-legacy-format-bint v buffer offset)))))
(define-syntax |FormatSFlo|
  (syntax-rules () ((_ x b i) (let* ((v x) (buffer b) (offset i))
                               (foam-legacy-format-sflo v buffer offset)))))

;; The supported native boundary is C long, not Guile's narrower fixnum range.
(define foam-legacy-word-bits (* 8 (sizeof long)))
(define foam-legacy-sint-limit (ash 1 (- foam-legacy-word-bits 1)))
(define (foam-legacy-suffix name buffer offset)
  (unless (and (string? buffer) (exact-integer? offset) (<= 0 offset (string-length buffer)))
    (error name "invalid buffer or offset"))
  (let ((end (or (string-index buffer #\nul offset) (string-length buffer))))
    (let ((text (substring buffer offset end)))
      (string-for-each (lambda (c) (when (> (char->integer c) 255)
                                    (error name "expected byte characters"))) text)
      text)))
(define (foam-legacy-space? c) (memv c '(#\space #\tab #\newline #\return #\vtab #\page)))
(define (foam-legacy-digit c)
  (let ((v (- (char->integer c) 48))) (and (<= 0 v 9) v)))
(define (foam-legacy-scan-integer name buffer offset small?)
  (let* ((text (foam-legacy-suffix name buffer offset)) (size (string-length text))
         (start (let loop ((i 0))
                  (if (and (< i size) (foam-legacy-space? (string-ref text i)))
                      (loop (+ i 1)) i)))
         (negative (and (< start size) (char=? (string-ref text start) #\-)))
         (digits (if (and (< start size)
                          (or negative (and small? (char=? (string-ref text start) #\+))))
                     (+ start 1) start)))
    (let loop ((i digits) (n 0))
      (let ((d (and (< i size) (foam-legacy-digit (string-ref text i)))))
        (if d (loop (+ i 1) (if small?
                                (min foam-legacy-sint-limit (+ (* n 10) d))
                                (+ (* n 10) d)))
            (let* ((value (if negative (- n) n))
                   (value (if small? (max (- foam-legacy-sint-limit)
                              (min (- foam-legacy-sint-limit 1) value)) value))
                   ;; strtol rolls back whitespace/sign if no digits; built-in
                   ;; bintScanFrString consumes whitespace and a minus anyway.
                   (end (if (and small? (= i digits)) 0 i)))
              (values value (+ offset end))))))))
(define foam-legacy-atof
  (delay
    (let ((libc (if (string-suffix? "-cygwin" %host-type)
                    (dynamic-link "/usr/bin/cygwin1.dll")
                    (dynamic-link))))
      (pointer->procedure double (dynamic-func "atof" libc) (list '*)))))
(define (foam-legacy-scan-float name buffer offset single?)
  (let* ((text (foam-legacy-suffix name buffer offset)) (size (string-length text))
         (bytes (make-bytevector (+ size 1) 0)))
    (do ((i 0 (+ i 1))) ((= i size))
      (bytevector-u8-set! bytes i (char->integer (string-ref text i))))
    ;; A real FFI pointer to an owned byte buffer; it does not escape this call.
    (let ((x ((force foam-legacy-atof) (bytevector->pointer bytes))))
      ;; Preserve the native legacy full-suffix position, including junk.
      (values (if single? (foam-round32 x) x) (+ offset size)))))
(define-syntax |ScanSInt|
  (syntax-rules () ((_ b i) (let* ((buffer b) (offset i))
                             (foam-legacy-scan-integer "ScanSInt" buffer offset #t)))))
(define-syntax |ScanBInt|
  (syntax-rules () ((_ b i) (let* ((buffer b) (offset i))
                             (foam-legacy-scan-integer "ScanBInt" buffer offset #f)))))
(define-syntax |ScanSFlo|
  (syntax-rules () ((_ b i) (let* ((buffer b) (offset i))
                             (foam-legacy-scan-float "ScanSFlo" buffer offset #t)))))
(define-syntax |ScanDFlo|
  (syntax-rules () ((_ b i) (let* ((buffer b) (offset i))
                             (foam-legacy-scan-float "ScanDFlo" buffer offset #f)))))

(define (foam-legacy-pointer-width)
  (unless (= (sizeof long) (sizeof '*))
    (error "Pointer/integer conversion requires matching C long and pointer widths")))
(define (|PtrToSInt| pointer)
  (foam-legacy-pointer-width)
  (cond ((null? pointer) 0)
        ((pointer? pointer)
         (let ((address (pointer-address pointer)))
           (if (>= address foam-legacy-sint-limit)
               (- address (* 2 foam-legacy-sint-limit)) address)))
        (else (error "PtrToSInt: protected Scheme objects have no numeric address"))))
(define (|SIntToPtr| value)
  (foam-legacy-pointer-width)
  (unless (and (exact-integer? value) (<= (- foam-legacy-sint-limit) value)
               (< value foam-legacy-sint-limit))
    (error "SIntToPtr: value outside native signed address range" value))
  (if (zero? value) nil (make-pointer (modulo value (* 2 foam-legacy-sint-limit)))))

(define (|PlatformRTE|)
  ;; The public enumeration assigns 1 to C applications and 2 to Common Lisp.
  ;; No Scheme code is assigned; 0 is the documented unclassified environment.
  0)
(define (|PlatformOS|)
  (let ((system (utsname:sysname (uname))))
    (cond ((string-prefix? "CYGWIN" system) 1000)
          ((member system '("Darwin" "Linux" "FreeBSD" "OpenBSD" "NetBSD"
                            "DragonFly" "SunOS" "AIX" "HP-UX" "GNU")) 1000)
          ((or (string-prefix? "MINGW" system) (string-prefix? "MSYS" system)
               (string-prefix? "Windows" system)) 5000)
          (else 0))))

(define (foam-legacy-times-mod-inv a b modulus inverse)
  ;; foam_c.cpp::fiSIntTimesModInv is explicitly not implemented (returns 0).
  ;; No supported preinverse algorithm/range is specified. Reject computation;
  ;; neither the native placeholder nor a different modular algorithm is valid.
  (unless (and (exact-integer? a) (exact-integer? b) (exact-integer? modulus)
               (real? inverse) (inexact? inverse))
    (error "SIntTimesModInv: invalid operands"))
  (error "SIntTimesModInv: unsupported native preinverse operation"))
(define-syntax |SIntTimesModInv|
  (syntax-rules () ((_ a b m mi) (let* ((x a) (y b) (modulus m) (inverse mi))
                                 (foam-legacy-times-mod-inv x y modulus inverse)))))
