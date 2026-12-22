;;; foam_l_records.lsp: Build 42.1 experimental ordinary records. Structural
;;; records remain default.
;;;
;;; This file is part of Aldor.
;;;
;;; Aldor is licensed under the Apache License, Version 2.0.
;;;
;;; See legal/LICENSE in the Aldor distribution for details.
;;;
;;; Copyright (C) 2026 Stephen M. Watt.

;;; Build 42.1 experimental ordinary records. Structural records remain default.
;;; Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
(in-package "FOAM")

(export '(|RecordModule| |TypedRecDDecl| |TypedRNew| |TypedRElt| |TypedSetRElt|))

(defvar *foam-record-mode* nil)
(defvar *foam-record-types* (make-hash-table :test 'equal))
(defvar *foam-record-classes* (make-hash-table :test 'eq))
#+sb-thread (defvar *foam-record-lock* (sb-thread:make-mutex :name "FOAM record types"))
(defmacro with-foam-record-lock (&body body)
  #+sb-thread `(sb-thread:with-mutex (*foam-record-lock*) ,@body)
  #-sb-thread `(progn ,@body))

(defstruct (foam-record-descriptor (:constructor make-foam-record-descriptor))
  identity types layout fields strategy class constructor predicate accessors setters)

(defun foam-record-module (name mode)
  (unless (member mode '("structural" "typed") :test #'equal)
    (error "Unknown FOAM record mode ~S" mode))
  (with-foam-record-lock
    (when (and *foam-record-mode* (not (equal mode *foam-record-mode*)))
      (error "Incompatible FOAM record module ~S: ~A versus ~A; rebuild hosted modules"
             name mode *foam-record-mode*))
    (setf *foam-record-mode* mode))
  mode)

(defmacro |RecordModule| (name mode)
  `(eval-when (:compile-toplevel :load-toplevel :execute)
     (foam-record-module ,name ,mode)))

;; Names are exact logical carrier/view tokens, not equal-width aliases.
;; view:* is an explicit host-client annotation; genlisp emits only foam:*.
(defun foam-record-field (tag)
  (unless (stringp tag) (error "Invalid FOAM record field type ~S" tag))
  (let ((bits (and (<= 9 (length tag)) (string= "foam:Bits" tag :end2 9)
                   (ignore-errors (parse-integer tag :start 9)))))
    (cond
      ((member bits '(1 2 4 8 16 32 64 128))
       (list :type `(unsigned-byte ,bits) :width bits :trace nil))
      ((member tag '("view:Int32" "view:Int64") :test #'equal)
       (let ((w (if (equal tag "view:Int32") 32 64)))
         (list :type `(signed-byte ,w) :width w :trace nil)))
      ((member tag '("view:Nat32" "view:Nat64") :test #'equal)
       (let ((w (if (equal tag "view:Nat32") 32 64)))
         (list :type `(unsigned-byte ,w) :width w :trace nil)))
      ((member tag '("foam:SFlo" "view:Flo32") :test #'equal)
       (list :type 'single-float :width 32 :trace nil))
      ((member tag '("foam:DFlo" "view:Flo64") :test #'equal)
       (list :type 'double-float :width 64 :trace nil))
      ((equal tag "foam:SInt") (list :type 'fixnum :width :word :trace nil))
      ((equal tag "foam:HInt") (list :type '(signed-byte 16) :width 16 :trace nil))
      ((equal tag "foam:Int32") ; established hosted bit carrier, not signed inference
       (list :type '(unsigned-byte 32) :width 32 :trace nil))
      ((member tag '("foam:Int8" "foam:Int16" "foam:Int64" "foam:Int128") :test #'equal)
       ;; Legacy field tokens without an established hosted scalar declaration.
       (list :type t :width (parse-integer tag :start 8) :trace nil))
      ((equal tag "foam:Byte") (list :type 'unsigned-byte :width 8 :trace nil))
      ((equal tag "foam:Char") (list :type 'character :width 8 :trace nil))
      ((equal tag "foam:Bool") (list :type '(member t nil) :width :word :trace nil))
      ((equal tag "foam:BInt") (list :type 'integer :width :variable :trace t))
      ((member tag '("foam:Word" "foam:Box" "foam:Rec" "foam:Record" "foam:Ptr"
                     "foam:Arr" "foam:Clos" "foam:Prog" "foam:Env" "foam:Level"
                     "foam:Arb" "foam:Nil" "foam:CProg" "foam:CEnv" "foam:RRec"
                     "foam:TR") :test #'equal)
       (list :type t :width :word :trace t))
      (t (error "Unsupported FOAM record field type ~S" tag)))))

(defun foam-record-key (identity types)
  (cond ((equal identity '("structural")) (list "structural" (mapcar #'copy-seq types)))
        ((and (listp identity) (= (length identity) 2)
              (equal (first identity) "nominal") (stringp (second identity))
              (plusp (length (second identity))))
         (list "nominal" (copy-seq (second identity))))
        (t (error "Invalid FOAM record identity ~S" identity))))

(defun foam-record-class-name (key)
  ;; Full encoding, not a hash: no collision or process-specific SXHASH identity.
  (let ((text (with-standard-io-syntax (write-to-string key))))
    (intern (with-output-to-string (s)
              (write-string "FOAM-RT/" s)
              (loop for c across text do (format s "~6,'0X" (char-code c)))) "FOAM")))

(defun foam-record-structural-p (descriptor)
  (equal (first (foam-record-descriptor-identity descriptor)) "structural"))

(defun foam-record-ensure (identity types &optional (layout "foam-fields-v1"))
  (unless (and (listp types) (every #'stringp types)
               (equal layout "foam-fields-v1"))
    (error "Invalid FOAM record declaration/layout ~S ~S" types layout))
  (let* ((fields (mapcar #'foam-record-field types))
         (key (foam-record-key identity types)))
    (with-foam-record-lock
      (let ((old (gethash key *foam-record-types*)))
        (when old
          (unless (and (equal types (foam-record-descriptor-types old))
                       (equal layout (foam-record-descriptor-layout old)))
            (error "Incompatible declaration of FOAM record identity ~S" identity))
          (return-from foam-record-ensure old)))
      (let* ((fallback (and (equal (first key) "structural")
                            (intersection types '("foam:Word" "foam:Box") :test #'equal)))
             (class (unless fallback (foam-record-class-name key)))
             (ctor (when class (intern (concatenate 'string (symbol-name class) "/NEW") "FOAM")))
             (pred (when class (intern (concatenate 'string (symbol-name class) "/P") "FOAM")))
             (prefix (when class (concatenate 'string (symbol-name class) "/")))
             (slots (loop for i below (length types) collect (intern (format nil "F~D" i) "FOAM")))
             (accessors (when class (mapcar (lambda (s) (intern (concatenate 'string prefix (symbol-name s)) "FOAM")) slots))))
        (when class
          #-sbcl (error "Experimental typed FOAM records require SBCL")
          ;; DEFSTRUCT interns concatenated accessor names in *PACKAGE*, which
          ;; may be FOAM-USER when a generated module requests registration.
          (let ((*package* (find-package "FOAM")))
            (eval `(declaim (inline ,ctor)))
            (eval `(defstruct (,class (:constructor ,ctor ,slots) (:predicate ,pred)
                                   (:copier nil) (:conc-name ,prefix))
                   ,@(loop for s in slots for f in fields
                           collect `(,s ,(let ((ty (getf f :type)))
                                          (cond ((equal ty 'single-float) 0.0f0)
                                                ((equal ty 'double-float) 0.0d0)
                                                ((subtypep ty 'number) 0)
                                                ((eq ty 'character) #\Space)
                                                (t nil))) :type ,(getf f :type)))))))
        (setf fields (mapcar (lambda (f) (list* :host-trace t f)) fields))
        #+sbcl
        (when class
          (setf fields
            (loop for f in fields
                  for slot in (sb-kernel:dd-slots (sb-kernel:layout-info (sb-kernel:find-layout class)))
                  collect (list* :host-slot-index (sb-kernel:dsd-index slot)
                                 :host-raw-type (sb-kernel:dsd-raw-type slot)
                                 :host-trace (eq (sb-kernel:dsd-raw-type slot) t) f))))
        (let ((descriptor (make-foam-record-descriptor
                           :identity key :types (mapcar #'copy-seq types) :layout (copy-seq layout)
                           :fields fields :strategy (if fallback :structural :defstruct)
                           :class class :constructor ctor :predicate pred
                           :accessors (coerce accessors 'vector)
                           :setters (coerce (mapcar (lambda (a) (fdefinition `(setf ,a))) accessors) 'vector))))
          (when class (setf (gethash class *foam-record-classes*) descriptor))
          (setf (gethash key *foam-record-types*) descriptor))))))

(defun foam-typed-record-descriptor (value)
  (when (typep value 'structure-object)
    (with-foam-record-lock (gethash (type-of value) *foam-record-classes*))))
(defun foam-typed-record-p (value) (not (null (foam-typed-record-descriptor value))))

;; Word is an explicit erasure boundary, not proof that all equal widths agree.
(defun foam-record-word-view-p (tag)
  (member tag '("foam:SInt" "foam:BInt" "foam:Rec" "foam:Record" "foam:Ptr"
                "foam:Arr" "foam:Clos" "foam:Prog" "foam:Env" "foam:Arb") :test #'equal))
(defun foam-record-compatible-p (a b)
  (and (foam-record-structural-p a) (foam-record-structural-p b)
       (= (length (foam-record-descriptor-types a)) (length (foam-record-descriptor-types b)))
       (every (lambda (x y) (or (equal x y)
                              (and (equal x "foam:Word") (foam-record-word-view-p y))
                              (and (equal y "foam:Word") (foam-record-word-view-p x))))
              (foam-record-descriptor-types a) (foam-record-descriptor-types b))))

(defun foam-record-check-field (descriptor index)
  (unless (and (integerp index) (<= 0 index) (< index (length (foam-record-descriptor-types descriptor))))
    (error "Invalid FOAM record field ~S" index)))
(defun foam-record-check-value (descriptor index value)
  (unless (typep value (getf (nth index (foam-record-descriptor-fields descriptor)) :type))
    (error "FOAM record field value/type mismatch at ~D" index))
  value)

(defun foam-record-read (expected record index)
  (foam-record-check-field expected index)
  (let ((actual (foam-typed-record-descriptor record)))
    (foam-record-check-value expected index
      (cond (actual
             (unless (or (eq actual expected) (foam-record-compatible-p expected actual))
               (error "FOAM record identity/layout mismatch"))
             (funcall (aref (foam-record-descriptor-accessors actual) index) record))
            ((not (foam-record-structural-p expected)) (error "FOAM nominal record identity mismatch"))
            ((consp record) (if (zerop index) (car record) (if (= index 1) (cdr record) (error "FOAM record shape mismatch"))))
            ((and (simple-vector-p record) (< index (length record))) (svref record index))
            (t (error "FOAM record representation mismatch"))))))

(defun foam-record-write (expected record index value)
  (foam-record-check-field expected index)
  (foam-record-check-value expected index value)
  (let ((actual (foam-typed-record-descriptor record)))
    (cond (actual
           (unless (or (eq actual expected) (foam-record-compatible-p expected actual))
             (error "FOAM record identity/layout mismatch"))
           (foam-record-check-value actual index value)
           (funcall (aref (foam-record-descriptor-setters actual) index) value record))
          ((not (foam-record-structural-p expected)) (error "FOAM nominal record identity mismatch"))
          ((consp record) (cond ((zerop index) (rplaca record value))
                               ((= index 1) (rplacd record value))
                               (t (error "FOAM record shape mismatch"))))
          ((and (simple-vector-p record) (< index (length record))) (setf (svref record index) value))
          (t (error "FOAM record representation mismatch"))))
  value)

(defmacro |TypedRecDDecl| (name &rest args)
  (foam-record-module (symbol-name name) "typed")
  (let* ((types (mapcar #'third args))
         (descriptor (foam-record-ensure '("structural") types)))
    (setf (get name 'struct-args) args (get name 'typed-record) descriptor)
    `(eval-when (:compile-toplevel :load-toplevel :execute)
       (foam-record-module ,(symbol-name name) "typed")
       (setf (get ',name 'struct-args) ',args
             (get ',name 'typed-record) (foam-record-ensure '("structural") ',types)))))

(defmacro |TypedRNew| (name)
  (let ((d (or (get name 'typed-record) (error "Unknown typed FOAM record ~S" name))))
    (if (eq (foam-record-descriptor-strategy d) :structural)
        `(|RNew| ,name)
        `(,(foam-record-descriptor-constructor d)
           ,@(mapcar (lambda (a) (type2init (second a))) (get name 'struct-args))))))

(defmacro |TypedRElt| (name field index record)
  (declare (ignore field))
  (let* ((d (or (get name 'typed-record) (error "Unknown typed FOAM record ~S" name)))
         (r (gensym "record")) (class (foam-record-descriptor-class d))
         (slow `(foam-record-read (load-time-value (foam-record-ensure '("structural") ',(foam-record-descriptor-types d))) ,r ,index)))
    (foam-record-check-field d index)
    ;; The checked slow path has the same field result type. Preserve this
    ;; information at the join so a numeric raw slot need not become a box.
    `(the ,(getf (nth index (foam-record-descriptor-fields d)) :type)
      (let ((,r ,record))
       ,(if class `(if (typep ,r ',class)
                       (,(aref (foam-record-descriptor-accessors d) index) (the ,class ,r))
                       ,slow)
            `(if (typep ,r 'structure-object) ,slow (|RElt| ,name ignored ,index ,r)))))))

(defmacro |TypedSetRElt| (name field index record value)
  (declare (ignore field))
  (let* ((d (or (get name 'typed-record) (error "Unknown typed FOAM record ~S" name)))
         (r (gensym "record")) (v (gensym "value")) (class (foam-record-descriptor-class d))
         (slow `(foam-record-write (load-time-value (foam-record-ensure '("structural") ',(foam-record-descriptor-types d))) ,r ,index ,v)))
    (foam-record-check-field d index)
    `(let* ((,r ,record)
            (,v (the ,(getf (nth index (foam-record-descriptor-fields d)) :type) ,value)))
       ,(if class `(if (typep ,r ',class)
                       (setf (,(aref (foam-record-descriptor-accessors d) index) (the ,class ,r)) ,v)
                       ,slow)
            `(if (typep ,r 'structure-object) ,slow (|SetRElt| ,name ignored ,index ,r ,v))))))
