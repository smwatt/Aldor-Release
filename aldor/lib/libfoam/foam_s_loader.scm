;; foam_s_loader.scm: Build 43.3: definition loading for a resolved hosted
;; AO dependency plan.
;;
;; This file is part of Aldor.
;;
;; Aldor is licensed under the Apache License, Version 2.0.
;;
;; See legal/LICENSE in the Aldor distribution for details.
;;
;; Copyright (C) 2026 Stephen M. Watt.

;; Build 43.3: definition loading for a resolved hosted AO dependency plan.
;; Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
;; These functions never replace or schedule generated Aldor initializers.
(use-modules (system base compile) (ice-9 rdelim))
(define-once foam-hosted-profile #f)
(define-once foam-hosted-modules (make-hash-table))
(define-once foam-hosted-entries (make-hash-table))
(define-once foam-hosted-module (current-module))

;; Authoritative AO exports may be defined later in a dependency SCC. Declare
;; their bindings without assigning values or executing an initializer.
(define (|FoamHostedDeclare| names)
  (for-each
    (lambda (name)
      (foam-hosted-string name 'global)
      (module-ensure-local-variable! foam-hosted-module (string->symbol name)))
    names))

(define (foam-hosted-string value name)
  (unless (and (string? value) (> (string-length value) 0))
    (error "Invalid hosted string" name value)))

(define (foam-hosted-rethrow record)
  (let ((failure (vector-ref record 2)))
    (apply throw (car failure) (cdr failure))))

(define (foam-hosted-compiled-load path fingerprint profile)
  ;; PROFILE includes the production macro/runtime hashes as well as the
  ;; compiler/record policy. AO identity alone cannot validate expanded code.
  (let* ((compiled (string-append path ".go"))
         (stamp (string-append compiled ".ao-profile"))
         (reuse (and (file-exists? compiled) (file-exists? stamp)
                     (call-with-input-file stamp
                       (lambda (in)
                         (and (equal? (read-line in) fingerprint)
                              (equal? (read-line in) profile)))))))
    (unless reuse
      (when (file-exists? stamp) (delete-file stamp))
      (compile-file path #:output-file compiled #:env foam-hosted-module))
    (load-compiled compiled)
    (unless reuse
      (call-with-output-file stamp
        (lambda (out)
          (display fingerprint out) (newline out)
          (display profile out) (newline out))))))

(define (|FoamHostedLoad| id fingerprint path execution profile)
  (for-each foam-hosted-string
            (list id fingerprint path execution profile)
            '(module fingerprint path execution profile))
  (unless (member execution '("source" "compiled"))
    (error "Unknown hosted execution mode" execution))
  (when (and foam-hosted-profile (not (equal? profile foam-hosted-profile)))
    (error "Incompatible hosted profile" id profile foam-hosted-profile))
  (unless foam-hosted-profile (set! foam-hosted-profile (string-copy profile)))
  (let ((record (hash-ref foam-hosted-modules id)))
    (when (and record (not (equal? fingerprint (vector-ref record 0))))
      (error "Conflicting hosted artifact for module" id))
    (cond
      ((and record (eq? (vector-ref record 1) 'loaded)) #t)
      ((and record (eq? (vector-ref record 1) 'failed)) (foam-hosted-rethrow record))
      ((and record (eq? (vector-ref record 1) 'loading))
       (error "Recursive hosted definition load" id))
      (else
       (set! record (vector (string-copy fingerprint) 'loading #f))
       (hash-set! foam-hosted-modules (string-copy id) record)
       (catch #t
         (lambda ()
           (save-module-excursion
             (lambda ()
               (set-current-module foam-hosted-module)
               (if (equal? execution "compiled")
                   (foam-hosted-compiled-load path fingerprint profile)
                   (primitive-load path))))
           (vector-set! record 1 'loaded)
           #t)
         (lambda (key . arguments)
           (vector-set! record 1 'failed)
           (vector-set! record 2 (cons key arguments))
           (apply throw key arguments)))))))

(define (|FoamHostedEntry| id thunk)
  (foam-hosted-string id 'entry)
  (unless (procedure? thunk) (error "Hosted entry requires a caller thunk" id))
  (let ((module (hash-ref foam-hosted-modules id)))
    (unless (and module (eq? (vector-ref module 1) 'loaded))
      (error "Hosted entry module is not loaded" id)))
  (let ((record (hash-ref foam-hosted-entries id)))
    (cond
      ((and record (eq? (vector-ref record 1) 'done)) #t)
      ((and record (eq? (vector-ref record 1) 'failed)) (foam-hosted-rethrow record))
      ((and record (eq? (vector-ref record 1) 'running))
       (error "Recursive hosted entry request" id))
      (else
       (set! record (vector #f 'running #f))
       (hash-set! foam-hosted-entries (string-copy id) record)
       (catch #t
         (lambda () (thunk) (vector-set! record 1 'done) #t)
         (lambda (key . arguments)
           (vector-set! record 1 'failed)
           (vector-set! record 2 (cons key arguments))
           (apply throw key arguments)))))))
