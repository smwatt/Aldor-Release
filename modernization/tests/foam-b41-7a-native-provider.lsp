;;; Explicit Foreign Lisp constructor for the tested native64 IntW profile.
;;; Arithmetic binds directly to CL + and * for every integer value.
(in-package "FOAM-USER")
(defun |hostIntegerFromIntW| (x)
  (if (logbitp 63 x) (- x (ash 1 64)) x))
