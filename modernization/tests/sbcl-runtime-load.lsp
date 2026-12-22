;;; S1: load the entire production runtime, without package/type/declaration
;;; adapters. Later forms deliberately use packages created by that runtime.
(handler-bind ((warning (lambda (condition)
                          (unless (typep condition 'style-warning)
                            (error "Runtime load warning: ~A" condition)))))
  (load (second sb-ext:*posix-argv*)))
(format t "S1 PASS runtime-load~%")

(defun s1-check (name value)
  (if value (format t "S1 PASS ~A~%" name)
      (error "S1 assertion failed: ~A" name)))

(s1-check "no-BOOT-load-dependency" (null (find-package "BOOT")))
(s1-check "FOAM-package" (find-package "FOAM"))
(s1-check "FOAM-USER-package" (find-package "FOAM-USER"))
(multiple-value-bind (symbol status) (find-symbol "SInt" "FOAM-USER")
  (s1-check "FOAM-USER-inherits-runtime"
            (and (eq status :inherited) (eq symbol 'foam:|SInt|))))
(s1-check "SInt-type" (typep 42 'foam:|SInt|))
(s1-check "BInt-type" (typep (expt 2 128) 'foam:|BInt|))
(s1-check "Char-initializer" (char= foam:|CharInit| #\Space))
(s1-check "Bool-initializer" (null foam:|BoolInit|))
(s1-check "Bool-boundaries" (and (foam:|BoolTrue|) (not (foam:|BoolFalse|))))
(s1-check "Ptr-nil" (foam:|PtrIsNil| (foam:|PtrNil|)))

;; Real protected storage and a real collector invocation, not native-address
;; guesses. A SAP object is allocated by Lisp but denotes a foreign target.
(let ((record (cons 42 nil)) (collected (sb-thread:make-semaphore)))
  (s1-check "StoInHeap-live-record" (foam:|StoInHeap| record))
  (s1-check "StoIsWritable-live-record" (= (foam:|StoIsWritable| record) 1))
  (setf (car record) 99)
  ;; Modern threaded SBCL runs this hook in its finalizer thread. Wait before
  ;; unregistering it; GC does not promise synchronous execution of callbacks.
  (let ((hook (lambda () (sb-thread:signal-semaphore collected))))
    (unwind-protect
        (progn (push hook sb-ext:*after-gc-hooks*) (foam:|StoForceGC|)
               (s1-check "StoForceGC-executes-collector"
                         (sb-thread:wait-on-semaphore collected :timeout 5)))
      (setf sb-ext:*after-gc-hooks*
            (remove hook sb-ext:*after-gc-hooks* :test #'eq))))
  (s1-check "StoForceGC-preserves-mutable-record" (= (car record) 99)))
(s1-check "StoInHeap-null" (not (foam:|StoInHeap| nil)))
(s1-check "StoIsWritable-null" (= (foam:|StoIsWritable| nil) -1))
(let ((pointer (foam:|SIntToPtr| 1)))
  (s1-check "StoInHeap-foreign-address" (not (foam:|StoInHeap| pointer)))
  (s1-check "StoIsWritable-foreign-unknown" (= (foam:|StoIsWritable| pointer) 0)))

;; Existing byte-character values only; no Unicode policy is introduced.
(dolist (code '(0 1 65 127 255))
  (let ((character (foam:|CharNum| code)))
    (s1-check (format nil "Char-byte-roundtrip-~D" code)
              (and (typep character 'foam:|Char|)
                   (= (foam:|CharOrd| character) code)))))
(s1-check "Char-letter-case" (char= (foam:|CharUpper| #\a) #\A))
(s1-check "Char-digit" (foam:|CharIsDigit| #\7))

(loop for entry in (list (cons "" 0) (cons "abc" 3)
                        (cons (coerce (list #\a (code-char 0) #\b) 'string) 1)
                        (cons (string (code-char 0)) 0))
      for number from 0
      do (s1-check (format nil "C-string-length-~D" number)
                   (= (foam:|strLength| (car entry)) (cdr entry))))

;; Build42.1: user-approved alias to PtrEQ, including NIL identity. This
;; deliberately replaces the old structural-cons/nil-disagreement policy.
(s1-check "magic-nil" (foam:|PtrMagicEQ| nil nil))
(s1-check "magic-identical-number" (foam:|PtrMagicEQ| 17 17))
(s1-check "magic-distinct-number" (not (foam:|PtrMagicEQ| 17 18)))
(s1-check "magic-numeric-type" (not (foam:|PtrMagicEQ| 1 1.0)))
(s1-check "magic-atom-cons" (not (foam:|PtrMagicEQ| 'a '(a))))
(s1-check "magic-flat-distinct" (not (foam:|PtrMagicEQ| (list 'a 17) (list 'a 17))))
(s1-check "magic-flat-unequal" (not (foam:|PtrMagicEQ| '(a 17) '(a 18))))
(s1-check "magic-length-mismatch" (not (foam:|PtrMagicEQ| '(a) '(a b))))
(let ((shared (list 'a)))
  (s1-check "magic-shared-entry-distinct-records" (not (foam:|PtrMagicEQ| (list shared) (list shared)))))
(s1-check "magic-distinct-nested-entry"
          (not (foam:|PtrMagicEQ| (list (list 'a)) (list (list 'a)))))
;; These are one-result primitives even in tail position. READ-FROM-STRING's
;; secondary position must not violate DEFPROG's exact result-count contract.
(dolist (entry '((foam:|ArrToSFlo| "1.5f0" 1.5f0)
                 (foam:|ArrToDFlo| "1.5d0" 1.5d0)
                 (foam:|ArrToSInt| "42" 42)
                 (foam:|ArrToBInt| "123456789012345678901234567890" 123456789012345678901234567890)))
  (let* ((reader (compile nil `(lambda (s) (,(first entry) s))))
         (actual (multiple-value-list (funcall reader (second entry)))))
    (s1-check (format nil "~A-one-result" (first entry))
              (and (= (length actual) 1) (= (car actual) (third entry))))))
;; The extension-generation repair must not widen Clos to accept a Word vector.
(let ((checked (compile nil '(lambda (x) (declare (optimize (safety 3)))
                             (the foam:|Clos| x)))))
  (s1-check "Clos-rejects-Word-vector"
            (handler-case (progn (funcall checked (vector 'domain)) nil)
              (type-error () t)))
  (s1-check "Clos-retains-list-carrier" (null (funcall checked nil))))
(let* ((tail (vector 1 2 3)) (x (cons 'tag tail)) (y (cons 'tag tail)))
  (s1-check "magic-dotted-alias" (foam:|PtrMagicEQ| x x))
  (s1-check "magic-dotted-distinct" (not (foam:|PtrMagicEQ| x y))))
(let ((x (list 'cycle)) (y (list 'cycle)))
  (setf (cdr x) x (cdr y) y)
  (s1-check "magic-cyclic-alias" (foam:|PtrMagicEQ| x x))
  (s1-check "magic-cyclic-distinct" (not (foam:|PtrMagicEQ| x y))))

(let ((buffer (make-string 8 :initial-element #\.)))
  (s1-check "FormatNumber-position" (= (foam:|FormatSInt| 42 buffer 2) 4))
  ;; Native fiFormatSInt copies the terminator too (memmove length+1).
  (s1-check "FormatNumber-content"
    (string= buffer (concatenate 'string "..42" (string (code-char 0)) "..."))))
(s1-check "FormatNumber-no-STR-global" (not (boundp (intern "STR" "FOAM"))))
(s1-check "output-globals"
          (and foam:|G-stdoutVar| foam:|G-stdinVar| foam:|G-stderrVar|))
(s1-check "optional-hash-missing-is-explicit"
          (handler-case (progn (foam:|fiStrHash| (foam:|MakeLit| "abc")) nil)
            (error (condition)
              (search "requires optional BOOT" (princ-to-string condition)))))
(s1-check "optional-hash-does-not-create-BOOT" (null (find-package "BOOT")))

(s1-check "SFloTimesPlus-fused"
          (= (foam:|SFloTimesPlus| 1.00000011920928955078125s0 0.99999988079071044921875s0 -1.0s0)
             (- (expt 2.0s0 -46))))
(s1-check "DFloTimesPlus-fused"
          (= (foam:|DFloTimesPlus| 1.000000000000000222044605d0 0.999999999999999777955395d0 -1.0d0)
             (- (expt 2.0d0 -104))))

;; B41.7b: saturation still returns the declared unsigned Bits carrier.
;; The infinity early return must normalize just like the finite path.
(dolist (fw '(32 64))
  (let* ((bits-float (symbol-function
                     (find-symbol (format nil "FoamBitsFloat~D" fw) "FOAM")))
         (positive-inf (funcall bits-float (if (= fw 32) #x7f800000 #x7ff0000000000000)))
         (negative-inf (funcall bits-float (if (= fw 32) #xff800000 #xfff0000000000000)))
         (quiet-nan (funcall bits-float (if (= fw 32) #x7fc00000 #x7ff8000000000000)))
         (ftype (if (= fw 32) 'single-float 'double-float)))
    (dolist (iw '(16 32 64 128))
      (dolist (signed '(t nil))
        (let* ((name (format nil "Flo~DTo~A~DSat" fw (if signed "Int" "Nat") iw))
               (op (symbol-function (find-symbol name "FOAM")))
               (lo (if signed (- (ash 1 (1- iw))) 0))
               (hi (1- (ash 1 (if signed (1- iw) iw))))
               (mask (1- (ash 1 iw))))
          (dolist (entry (list (list "negative-infinity" negative-inf lo)
                              (list "positive-infinity" positive-inf hi)
                              (list "negative-finite" (coerce -3.5d0 ftype) (if signed -3 0))
                              (list "positive-finite" (coerce 3.5d0 ftype) 3)
                              (list "negative-zero" (coerce -0.0d0 ftype) 0)
                              (list "positive-zero" (coerce 0.0d0 ftype) 0)))
            (let ((actual (funcall op (second entry))))
              (s1-check (format nil "~A-raw-~A" name (first entry))
                        (and (typep actual `(unsigned-byte ,iw))
                             (= actual (logand mask (third entry)))))))
          (s1-check (format nil "~A-NaN-still-raises" name)
                    (handler-case (progn (funcall op quiet-nan) nil)
                      (error (condition)
                        (search "FOAM-CONVERSION-ERROR: NaN" (princ-to-string condition))))))))))
