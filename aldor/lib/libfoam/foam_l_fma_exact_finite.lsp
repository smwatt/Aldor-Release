;;; foam_l_fma_exact_finite.lsp: Optional finite-input FMA oracle,
;;; deliberately NOT production default.
;;;
;;; This file is part of Aldor.
;;;
;;; Aldor is licensed under the Apache License, Version 2.0.
;;;
;;; See legal/LICENSE in the Aldor distribution for details.
;;;
;;; Copyright (C) 2026 Stephen M. Watt.

;;; Optional finite-input FMA oracle, deliberately NOT production default.
;;; Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
(in-package "FOAM")
(defun foam-fma-exact-finite (a b c type)
  "Round an exact rational multiply/add once. Finite inputs and representable,
nonzero result only; does not specify zero signs, flags, NaNs or infinities."
  (let ((exact (+ (* (rational a) (rational b)) (rational c))))
    (when (zerop exact) (error "Exact-FMA oracle zero-sign policy is unspecified"))
    ;; Coercing a ratio directly can round through double on SBCL.
    ;; Round once at the target spacing (nearest, ties to even),
    ;; including the fixed spacing below the smallest normal value.
    (let* ((minimum (ecase type
                      (single-float least-positive-normalized-single-float)
                      (double-float least-positive-normalized-double-float)))
           (magnitude (max (abs exact) (rational minimum)))
           (estimate (- (integer-length (numerator magnitude))
                        (integer-length (denominator magnitude))))
           (exponent (if (< magnitude (expt 2 estimate)) (1- estimate) estimate))
           (shift (- (1+ exponent) (float-digits minimum)))
           (significand (round exact (expt 2 shift))))
      (scale-float (float significand minimum) shift))))
(export 'foam-fma-exact-finite)
