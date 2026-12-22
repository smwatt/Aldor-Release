;;; Compiled hosted Het allocation probe.
(define het-alloc-n 20000)
(define het-alloc-sink 0)
(define het-alloc-format #(8))
(define het-alloc-value (|FoamRawRecordNew| 1 het-alloc-format))
(define (het-alloc-baseline n)
  (let loop ((i n)) (if (zero? i) #t
      (begin (set! het-alloc-sink i) (loop (- i 1))))))
(define (het-alloc-new n)
  (let loop ((i n)) (if (zero? i) #t
      (begin (set! het-alloc-sink (|FoamRawRecordNew| 1 het-alloc-format)) (loop (- i 1))))))
(define (het-alloc-ref n)
  (let loop ((i n)) (if (zero? i) #t
      (begin (set! het-alloc-sink
                   (|FoamArrRef| (|FoamRawRecordElt| het-alloc-value 0 het-alloc-format) 0))
             (loop (- i 1))))))
(define (het-alloc-set n)
  (let loop ((i n)) (if (zero? i) #t
      (begin (|FoamArrSet| (|FoamRawRecordElt| het-alloc-value 0 het-alloc-format) 0 i)
             (loop (- i 1))))))
(define (het-alloc-box n)
  (let loop ((i n)) (if (zero? i) #t
      (begin (set! het-alloc-sink (|BoxHet| het-alloc-value)) (loop (- i 1))))))
(define (het-alloc-unbox n)
  (let loop ((i n)) (if (zero? i) #t
      (begin (set! het-alloc-sink (|UnboxHet| het-alloc-value)) (loop (- i 1))))))
(define (het-alloc-isbox n)
  (let loop ((i n)) (if (zero? i) #t
      (begin (set! het-alloc-sink (if (|IsBoxHet| het-alloc-value) 1 0)) (loop (- i 1))))))
(define (het-alloc-total) (assoc-ref (gc-stats) 'heap-total-allocated))
(define (het-alloc-median3 a b c) (max (min a b) (min (max a b) c)))
(define (het-alloc-measure name procedure)
  (procedure het-alloc-n)
  (let* ((a (begin (gc) (let ((b (het-alloc-total))) (procedure het-alloc-n) (- (het-alloc-total) b))))
         (b (begin (gc) (let ((v (het-alloc-total))) (procedure het-alloc-n) (- (het-alloc-total) v))))
         (c (begin (gc) (let ((v (het-alloc-total))) (procedure het-alloc-n) (- (het-alloc-total) v))))
         (m (het-alloc-median3 a b c)))
    (format #t "~a samples=~a,~a,~a median=~a bytes/op=~,6f~%"
            name a b c m (/ m het-alloc-n)) m))
(let ((base (het-alloc-measure "baseline" het-alloc-baseline)))
  (for-each (lambda (entry)
    (let ((bytes (het-alloc-measure (car entry) (cdr entry))))
      (format #t "~a adjusted=~a~%" (car entry) (- bytes base))))
    (list (cons "HetNew" het-alloc-new) (cons "RRElt-AElt" het-alloc-ref)
          (cons "Set-RRElt" het-alloc-set) (cons "BoxHet" het-alloc-box)
          (cons "UnboxHet" het-alloc-unbox) (cons "IsBoxHet" het-alloc-isbox))))
