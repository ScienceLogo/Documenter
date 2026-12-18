#lang racket/base

(require json racket/port racket/runtime-path
         rackunit
         "../../src/sciencelogo_documenter/racket/main.rkt")

(define-runtime-path required-call "../fixtures/required-call.rkt")

(define (run/quiet args)
  (parameterize ([current-error-port (open-output-nowhere)]
                 [current-output-port (open-output-nowhere)])
    (run args)))

(test-case "no command is a usage error"
  (check-equal? (run/quiet '()) 2))

(test-case "an unknown command is a usage error"
  (check-equal? (run/quiet '("no-such-command")) 2))

(test-case "a missing workflow is reported as a failure"
  (check-equal? (run/quiet '("extract" "no-such-file.rkt")) 1))

(test-case "must do passes the path check and identifies the procedure by name"
  (define out (open-output-string))
  (define err (open-output-string))
  (define status
    (parameterize ([current-output-port out] [current-error-port err])
      (run (list "extract" (path->string required-call)))))
  (check-equal? status 0 (get-output-string err))
  (define doc (string->jsexpr (get-output-string out)))
  (check-equal? (hash-ref (car (hash-ref doc 'stages)) 'calls)
                (list (hasheq 'procedure "review" 'performer 'null 'inputs '() 'into 'null)))
  (check-equal? (for/list ([r (in-list (hash-ref doc 'requirements))])
                  (hash-ref r 'targets))
                '(("review"))))
