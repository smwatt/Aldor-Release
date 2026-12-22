;;; Exercise the installed production Common Lisp runtime, including its
;;; actual package, strict-FMA dependencies and companion implementation.
;;; S1 supports direct runtime loading on SBCL; no selective-form adapter.
(defvar *foam-source*)
(load *foam-source*)
(in-package "FOAM-USER")

(defun signed-case (a b)
  (multiple-value-bind (dq dr) (|SIntDivide| a b)
    (format t "S ~D ~D ~D ~D ~D ~D ~D~%"
            a b (|SIntQuo| a b) (|SIntRem| a b) dq dr (|SIntMod| a b)))
  (multiple-value-bind (dq dr) (|BIntDivide| a b)
    (format t "B ~D ~D ~D ~D ~D ~D ~D~%"
            a b (|BIntQuo| a b) (|BIntRem| a b) dq dr (|BIntMod| a b))))
(dolist (pair '((13 5) (-13 5) (13 -5) (-13 -5)
               (10 5) (-10 5) (10 -5) (-10 -5)
               (0 5) (0 -5) (3 5) (-3 5) (3 -5) (-3 -5)))
  (apply #'signed-case pair))

(defun single-case (a b c expected)
  (format t "F single ~A~%" (if (= (|SFloTimesPlus| a b c) expected) "true" "false"))
  (let ((product (* a b)))
    (format t "U single ~A~%" (if (zerop (+ product c)) "true" "false"))))
(defun double-case (a b c expected)
  (format t "F double ~A~%" (if (= (|DFloTimesPlus| a b c) expected) "true" "false"))
  (let ((product (* a b)))
    (format t "U double ~A~%" (if (zerop (+ product c)) "true" "false"))))
(if (eq (car (macroexpand-1 '(|SFloTimesPlus| 1.0s0 1.0s0 0.0s0))) 'error)
    (format t "SKIP single fused TimesPlus unsupported by runtime~%")
    (if (= (float-digits 1.0s0) 24)
    (single-case (/ 8193.0s0 8192.0s0) (/ 8191.0s0 8192.0s0)
                 -1.0s0 (/ -1.0s0 67108864.0s0))
    (format t "SKIP single runtime short-float is not binary32~%")))
(if (eq (car (macroexpand-1 '(|DFloTimesPlus| 1.0l0 1.0l0 0.0l0))) 'error)
    (format t "SKIP double fused TimesPlus unsupported by runtime~%")
    (if (= (float-digits 1.0l0) 53)
    (double-case (/ 134217729.0l0 134217728.0l0)
                 (/ 134217727.0l0 134217728.0l0)
                 -1.0l0 (/ -1.0l0 18014398509481984.0l0))
    (format t "SKIP double runtime long-float is not binary64~%")))
;;; Exercise the already-loaded companion implementation, preserving Word bits.
(dolist (input '((0 13 5) (1 0 1) (1 0 2) (1 1 2) (3 7 2)
                 (1 0 3) (-1 -1 2) (-1 -1 -1) (0 -1 2) (0 -1 -1)))
  (destructuring-bind (h l d) input
    (multiple-value-bind (qh ql r)
        (funcall (find-symbol "WordDivideDouble" "FOAM") h l d)
      (format t "W 64 ~D ~D ~D ~D ~D ~D~%" h l d qh ql r))))
