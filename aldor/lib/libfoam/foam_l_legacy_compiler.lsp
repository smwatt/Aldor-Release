;;; foam_l_legacy_compiler.lsp: Historical optional compiler helper;
;;; unsupported on ANSI Common Lisp/SBCL.
;;;
;;; This file is part of Aldor.
;;;
;;; Aldor is licensed under the Apache License, Version 2.0.
;;;
;;; See legal/LICENSE in the Aldor distribution for details.
;;;
;;; Copyright (C) 2026 Stephen M. Watt.

;;; Historical optional compiler helper; unsupported on ANSI Common Lisp/SBCL.
;;; Requires a host-provided FOAM::SYSTEM extension and the old axiomxl tool.
;;; It is deliberately not loaded by the production runtime.
(in-package "FOAM")

(defun compile-as-file (file &optional (opts nil))
  (let* ((path (pathname file))
	 (name (pathname-name path))
	 (dir (pathname-directory path))
	 (type (pathname-type path))
	 (lpath (make-pathname :name name :type "l"))
	 (cpath (make-pathname :name name :type "o")))
    (if (null type)
	(setq path (make-pathname :directory dir :name name :type "as")))
    (if opts
	(system (format nil "axiomxl ~A -Flsp ~A" opts (namestring path)))
	(system (format nil "axiomxl -Flsp ~A" (namestring path))))
    (compile-file (namestring lpath))
    (load (namestring cpath))))
