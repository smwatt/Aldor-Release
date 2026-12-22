;; Compiled hosted Arr allocation probe.
(define arr-alloc-n 20000)
(define arr-alloc-sink 0)
(define arr-alloc-value (|FoamArrNew| '|SInt| 8))
(|FoamArrSet| arr-alloc-value 3 123)
(define (arr-alloc-baseline n)
  (let loop ((i n))
    (if (zero? i) #t
        (begin (set! arr-alloc-sink i) (loop (- i 1))))))
(define (arr-alloc-new n)
  (let loop ((i n))
    (if (zero? i) #t
        (begin (set! arr-alloc-sink (|FoamArrNew| '|SInt| 8)) (loop (- i 1))))))
(define (arr-alloc-ref n)
  (let loop ((i n))
    (if (zero? i) #t
        (begin (set! arr-alloc-sink (|FoamArrRef| arr-alloc-value 3)) (loop (- i 1))))))
(define (arr-alloc-set n)
  (let loop ((i n))
    (if (zero? i) #t
        (begin (|FoamArrSet| arr-alloc-value 3 i) (loop (- i 1))))))
(define (arr-alloc-box n)
  (let loop ((i n))
    (if (zero? i) #t
        (begin (set! arr-alloc-sink (|BoxArr| arr-alloc-value)) (loop (- i 1))))))
(define (arr-alloc-unbox n)
  (let loop ((i n))
    (if (zero? i) #t
        (begin (set! arr-alloc-sink (|UnboxArr| arr-alloc-value)) (loop (- i 1))))))
(define (arr-alloc-isbox n)
  (let loop ((i n))
    (if (zero? i) #t
        (begin (set! arr-alloc-sink (if (|IsBoxArr| arr-alloc-value) 1 0))
               (loop (- i 1))))))
;; The native test counter reads Boehm's synchronized cumulative byte count
;; without constructing the Scheme alist returned by gc-stats.
(define (arr-alloc-total) (arr-allocation-counter))
(define (arr-alloc-counter-only n)
  (let loop ((i n))
    (if (zero? i) #t
        (begin (set! arr-alloc-sink (arr-alloc-total)) (loop (- i 1))))))
(define (arr-alloc-stats-reader n)
  (let loop ((i n))
    (if (zero? i) #t
        (begin (set! arr-alloc-sink (gc-stats)) (loop (- i 1))))))
(define (arr-alloc-ref-allocating n)
  (let loop ((i n))
    (if (zero? i) #t
        (begin (set! arr-alloc-sink (cons (|FoamArrRef| arr-alloc-value 3) #f))
               (loop (- i 1))))))
(define (arr-alloc-median3 a b c) (max (min a b) (min (max a b) c)))
(define (arr-alloc-measure name procedure)
  (let ((previous #f))
    (dynamic-wind
      (lambda () (set! previous (arr-automatic-finalization! #f)))
      (lambda () (arr-alloc-samples name procedure))
      (lambda () (arr-automatic-finalization! previous)))))
(define (arr-alloc-samples name procedure)
  (procedure arr-alloc-n)
  (gc)
  (let* ((a (begin (gc) (let ((before (arr-alloc-total)))
                         (procedure arr-alloc-n) (- (arr-alloc-total) before))))
         (b (begin (gc) (let ((before (arr-alloc-total)))
                         (procedure arr-alloc-n) (- (arr-alloc-total) before))))
         (c (begin (gc) (let ((before (arr-alloc-total)))
                         (procedure arr-alloc-n) (- (arr-alloc-total) before))))
         (median (arr-alloc-median3 a b c)))
    (format #t "~a samples=~a,~a,~a median=~a bytes/op=~,6f~%"
            name a b c median (/ median arr-alloc-n))
    median))
(let ((baseline (arr-alloc-measure "baseline" arr-alloc-baseline)))
  (for-each
   (lambda (entry)
     (let ((bytes (arr-alloc-measure (car entry) (cdr entry))))
       (format #t "~a adjusted=~a~%" (car entry) (- bytes baseline))))
   (list (cons "Counter-only" arr-alloc-counter-only)
         (cons "Stats-reader-allocation-control" arr-alloc-stats-reader)
         (cons "Allocating-AElt-control" arr-alloc-ref-allocating)
         (cons "ANew-SInt-8" arr-alloc-new)
         (cons "AElt-SInt" arr-alloc-ref)
         (cons "Set-AElt-SInt" arr-alloc-set)
         (cons "BoxArr-existing" arr-alloc-box)
         (cons "UnboxArr-existing" arr-alloc-unbox)
         (cons "IsBoxArr-existing" arr-alloc-isbox))))
