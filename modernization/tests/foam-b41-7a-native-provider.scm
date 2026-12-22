;; Explicit Foreign Lisp constructor for the tested Guile/native64 profile.
;; This is signed IntW decoding, not a fixnum/bignum representation decision.
(define (|hostIntegerFromIntW| x)
  (if (logbit? 63 x) (- x (expt 2 64)) x))
