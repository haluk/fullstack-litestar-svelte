;; Emacs asks you to trust the `eval' form below; it only points the Python
;; language server (ty) at this project's backend.
((python-mode . ((lsp-disabled-clients . (pyright pylsp pyls mspyls))
                 (eval . (let ((cmd (list "uv" "run" "--directory"
                                          (expand-file-name "backend" (locate-dominating-file default-directory ".dir-locals.el"))
                                          "ty" "server")))
                           (setq-local lsp-python-ty-clients-server-command cmd)
                           (when (boundp 'eglot-server-programs)
                             (setq-local eglot-server-programs
                                         (cons (cons '(python-mode python-ts-mode) cmd)
                                               eglot-server-programs)))))))
 (python-ts-mode . ((lsp-disabled-clients . (pyright pylsp pyls mspyls))
                    (eval . (let ((cmd (list "uv" "run" "--directory"
                                             (expand-file-name "backend" (locate-dominating-file default-directory ".dir-locals.el"))
                                             "ty" "server")))
                              (setq-local lsp-python-ty-clients-server-command cmd)
                              (when (boundp 'eglot-server-programs)
                                (setq-local eglot-server-programs
                                            (cons (cons '(python-mode python-ts-mode) cmd)
                                                  eglot-server-programs))))))))
