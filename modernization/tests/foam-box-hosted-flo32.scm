(load (list-ref (command-line) (- (length (command-line)) 1)))
(for-each
 (lambda (bits)
   (let* ((value (|FoamBitsFloat32| bits))
          (boxed (|BoxFlo32| value))
          (roundtrip (|UnboxFlo32| boxed)))
     (unless (= (|FoamFloat32Bits| roundtrip) bits)
       (error "Flo32 Box bit mismatch" bits))))
 '(#x00000000 #x80000000 #x7f800000 #xff800000
   #x7fc01234 #x7f801234 #xff801234 #x7fffffff))
