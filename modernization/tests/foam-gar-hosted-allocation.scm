;;; Compiled hosted Gar allocation probe.
(define gar-alloc-n 20000)
(define gar-alloc-sink 0)
(define gar-alloc-value (|FoamTRNew| 2 2 2))
(do ((i 0 (+ i 1))) ((= i 6)) (|FoamTRSet| gar-alloc-value i i))
(define (gar-alloc-baseline n)
  (let loop ((i n)) (if (zero? i) #t
      (begin (set! gar-alloc-sink i) (loop (- i 1))))))
(define (gar-alloc-new n)
  (let loop ((i n)) (if (zero? i) #t
      (begin (set! gar-alloc-sink (|FoamTRNew| 2 2 2)) (loop (- i 1))))))
(define (gar-alloc-header-ref n)
  (let loop ((i n)) (if (zero? i) #t
      (begin (set! gar-alloc-sink (|FoamTRGet| gar-alloc-value 0)) (loop (- i 1))))))
(define (gar-alloc-header-set n)
  (let loop ((i n)) (if (zero? i) #t
      (begin (|FoamTRSet| gar-alloc-value 0 i) (loop (- i 1))))))
(define (gar-alloc-tail-ref n)
  (let loop ((i n)) (if (zero? i) #t
      (begin (set! gar-alloc-sink (|FoamTRGet| gar-alloc-value 4)) (loop (- i 1))))))
(define (gar-alloc-tail-set n)
  (let loop ((i n)) (if (zero? i) #t
      (begin (|FoamTRSet| gar-alloc-value 4 i) (loop (- i 1))))))
(define (gar-alloc-box n)
  (let loop ((i n)) (if (zero? i) #t
      (begin (set! gar-alloc-sink (|BoxGar| gar-alloc-value)) (loop (- i 1))))))
(define (gar-alloc-unbox n)
  (let loop ((i n)) (if (zero? i) #t
      (begin (set! gar-alloc-sink (|UnboxGar| gar-alloc-value)) (loop (- i 1))))))
(define (gar-alloc-isbox n)
  (let loop ((i n)) (if (zero? i) #t
      (begin (set! gar-alloc-sink (if (|IsBoxGar| gar-alloc-value) 1 0)) (loop (- i 1))))))
(define (gar-alloc-total) (assoc-ref (gc-stats) 'heap-total-allocated))
(define (gar-alloc-median3 a b c) (max (min a b) (min (max a b) c)))
(define (gar-alloc-measure name procedure)
  (procedure gar-alloc-n)
  (let* ((a (begin (gc) (let ((b (gar-alloc-total))) (procedure gar-alloc-n) (- (gar-alloc-total) b))))
         (b (begin (gc) (let ((v (gar-alloc-total))) (procedure gar-alloc-n) (- (gar-alloc-total) v))))
         (c (begin (gc) (let ((v (gar-alloc-total))) (procedure gar-alloc-n) (- (gar-alloc-total) v))))
         (m (gar-alloc-median3 a b c)))
    (format #t "~a samples=~a,~a,~a median=~a bytes/op=~,6f~%"
            name a b c m (/ m gar-alloc-n)) m))
(let ((base (gar-alloc-measure "baseline" gar-alloc-baseline)))
  (for-each (lambda (entry)
    (let ((bytes (gar-alloc-measure (car entry) (cdr entry))))
      (format #t "~a adjusted=~a~%" (car entry) (- bytes base))))
    (list (cons "GarNew" gar-alloc-new)
          (cons "HeaderGet" gar-alloc-header-ref)
          (cons "HeaderSet" gar-alloc-header-set)
          (cons "TREltGet" gar-alloc-tail-ref)
          (cons "TREltSet" gar-alloc-tail-set)
          (cons "BoxGar" gar-alloc-box)
          (cons "UnboxGar" gar-alloc-unbox)
          (cons "IsBoxGar" gar-alloc-isbox))))
