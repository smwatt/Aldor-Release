;; Source and compiled execution of the actual production Arr operations.
(define (arr-functional-check name value)
  (unless value (error "Arr functional check failed" name))
  (format #t "~a functional=PASS~%" name))
(let ((array (|FoamArrNew| '|SInt| 8)))
  (arr-functional-check "ANew-SInt-8"
    (not (eq? array (|FoamArrNew| '|SInt| 8))))
  (|FoamArrSet| array 3 123)
  (arr-functional-check "AElt-SInt" (= (|FoamArrRef| array 3) 123))
  (|FoamArrSet| array 3 456)
  (arr-functional-check "Set-AElt-SInt" (= (|FoamArrRef| array 3) 456))
  (arr-functional-check "BoxArr-existing" (eq? (|BoxArr| array) array))
  (arr-functional-check "UnboxArr-existing"
    (eq? (|UnboxArr| (|BoxArr| array)) array))
  (arr-functional-check "IsBoxArr-existing" (|IsBoxArr| array)))
