;;; Diagnostic only: expose the next historical runtime incompatibility after
;;; adapting CLtL1 package setup and the obsolete STRING-CHAR type name.
;;; This is not a supported loader or an acceptance-test replacement runtime.
(make-package "FOAM" :use '("COMMON-LISP"))
(make-package "FOAM-USER" :use '("FOAM" "COMMON-LISP"))
(make-package "BOOT" :use '("COMMON-LISP"))
(eval (read-from-string "(deftype foam::string-char () 'character)"))
(defun load-cltl1 (path)
  (let ((*package* *package*))
    (with-open-file (stream path)
      (loop for form = (read stream nil :eof) until (eq form :eof) do
        (if (and (consp form) (eq (car form) 'cl:in-package))
            (setf *package* (find-package (cadr form)))
            (eval form))))))
(let ((arguments (cdr sb-ext:*posix-argv*)))
  (load-cltl1 (first arguments))
  (load-cltl1 (second arguments)))
