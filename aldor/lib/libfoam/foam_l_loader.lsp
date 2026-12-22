;;; foam_l_loader.lsp: Build 43.3: definition loading for a resolved hosted
;;; AO dependency plan.
;;;
;;; This file is part of Aldor.
;;;
;;; Aldor is licensed under the Apache License, Version 2.0.
;;;
;;; See legal/LICENSE in the Aldor distribution for details.
;;;
;;; Copyright (C) 2026 Stephen M. Watt.

;;; Build 43.3: definition loading for a resolved hosted AO dependency plan.
;;; Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
;;; The linker verifies artifacts; these adapters never schedule Aldor initializers.
(in-package "FOAM")

(export '(|FoamHostedLoad| |FoamHostedEntry|))
(defvar *foam-hosted-profile* nil)
(defvar *foam-hosted-modules* (make-hash-table :test #'equal))
(defvar *foam-hosted-entries* (make-hash-table :test #'equal))

(defun foam-hosted-string (value name)
  (unless (and (stringp value) (plusp (length value)))
    (error "Invalid hosted ~a: ~s" name value)))

(defun foam-hosted-rethrow (record)
  (error (aref record 2)))

(defun foam-hosted-compiled-load (path fingerprint profile)
  ;; The caller verifies immutable generated source. Macro/runtime changes
  ;; invalidate this compiled image through PROFILE, independently of the AO.
  (let* ((compiled (compile-file-pathname path))
         (stamp (concatenate 'string (namestring compiled) ".ao-profile"))
         (reuse (and (probe-file compiled) (probe-file stamp)
                     (with-open-file (in stamp :direction :input)
                       (and (equal (read-line in nil nil) fingerprint)
                            (equal (read-line in nil nil) profile))))))
    (unless reuse
      (when (probe-file stamp) (delete-file stamp))
      (multiple-value-bind (output warnings failure)
          (compile-file path :verbose nil :print nil)
        (declare (ignore warnings))
        (when (or failure (null output))
          (error "Hosted compilation failed: ~a" path))
        (setf compiled output)))
    (load compiled :verbose nil :print nil)
    ;; Never bless a failed compilation or failed load, and avoid writes on
    ;; successful reuse (which also permits a read-only completed cache).
    (unless reuse
      (with-open-file (out stamp :direction :output :if-exists :supersede
                                :if-does-not-exist :create)
        (write-line fingerprint out)
        (write-line profile out)))))

(defun |FoamHostedLoad| (id fingerprint path execution profile)
  (mapc #'foam-hosted-string
        (list id fingerprint path execution profile)
        '(module fingerprint path execution profile))
  (unless (member execution '("source" "compiled") :test #'equal)
    (error "Unknown hosted execution mode: ~s" execution))
  (when (and *foam-hosted-profile* (not (equal profile *foam-hosted-profile*)))
    (error "Incompatible hosted profile for ~a: ~a / ~a"
           id profile *foam-hosted-profile*))
  (unless *foam-hosted-profile* (setf *foam-hosted-profile* (copy-seq profile)))
  (let ((record (gethash id *foam-hosted-modules*)))
    (when record
      (unless (equal fingerprint (aref record 0))
        (error "Conflicting hosted artifact for module ~a" id))
      (case (aref record 1)
        (:loaded (return-from |FoamHostedLoad| t))
        (:failed (foam-hosted-rethrow record))
        (:loading (error "Recursive hosted definition load: ~a" id))))
    ;; The table entry is installed before LOAD, so a recursive loader request
    ;; cannot reload top-level definitions. Dependency SCCs are resolved earlier.
    (setf record (vector (copy-seq fingerprint) :loading nil)
          (gethash (copy-seq id) *foam-hosted-modules*) record)
    (handler-case
        (progn
          (if (equal execution "compiled")
              (foam-hosted-compiled-load path fingerprint profile)
              (load path :verbose nil :print nil))
          (setf (aref record 1) :loaded)
          t)
      (error (condition)
        (setf (aref record 1) :failed (aref record 2) condition)
        (error condition)))))

(defun |FoamHostedEntry| (id thunk)
  (foam-hosted-string id 'entry)
  (unless (functionp thunk) (error "Hosted entry requires a caller thunk: ~a" id))
  (let ((module (gethash id *foam-hosted-modules*)))
    (unless (and module (eq (aref module 1) :loaded))
      (error "Hosted entry module is not loaded: ~a" id)))
  (let ((record (gethash id *foam-hosted-entries*)))
    (when record
      (case (aref record 1)
        (:done (return-from |FoamHostedEntry| t))
        (:failed (foam-hosted-rethrow record))
        (:running (error "Recursive hosted entry request: ~a" id))))
    (setf record (vector nil :running nil)
          (gethash (copy-seq id) *foam-hosted-entries*) record)
    ;; The thunk invokes the actual generated entry closure. Generated guards
    ;; and lazy calls, including runtime initialization, remain authoritative.
    (handler-case
        (progn (funcall thunk) (setf (aref record 1) :done) t)
      (error (condition)
        (setf (aref record 1) :failed (aref record 2) condition)
        (error condition)))))
