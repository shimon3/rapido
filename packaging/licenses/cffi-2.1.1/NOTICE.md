# cffi 2.1.1 — libffi compiled into the Windows module

`_cffi_backend.cp314-win_amd64.pyd` (SHA-256
`9e99b2184c60f21a88cafc374386ded3559e8694ed7cf111f2869e066d303334`) is
checked against the official wheel before packaging
https://files.pythonhosted.org/packages/a7/06/1c3e01e3ba14c39f6d10bfbac52753b7e22259e38088e5cfe1d704918690/cffi-2.1.1-cp314-cp314-win_amd64.whl
(SHA-256 `3222ba5d678f80a030e6afbcc33dc1ae5cb45facabb61cee2c7016b8432fde48`).
It imports no libffi DLL: on Windows x64, cffi's `setup.py` compiles the old
libffi copy in `src/c/libffi_x86_x64` (`ffi.c`, `prep_cif.c`, `types.c` and
headers; `win32.c` is excluded) and links its prebuilt `win64.obj`.

cffi's own `LICENSE` (MIT No Attribution) defers to the notices at the
beginning of each file. Those libffi files carry Red Hat and contributor
copyrights with an MIT-style permission notice that must accompany copies.
`LIBFFI-NOTICES.txt` reproduces verbatim the leading comment of each compiled
C file and header (CRLF normalized to LF).

Sources checked on 2026-10-15:

- sdist https://files.pythonhosted.org/packages/9e/ef/008a1939e372c06329a3fce4279c02f328488f3526744906eeec3da7ad5f/cffi-2.1.1.tar.gz
  (SHA-256 `dd31f52ea1086513bb9df30f8fcee9b8918323ae067a3d5b78bc826a000712be`);
- upstream tag `v2.1.1`, commit `fd33e7700f0ebafe6f30bd5053f13327221b77a2`:
  https://github.com/python-cffi/cffi/tree/fd33e7700f0ebafe6f30bd5053f13327221b77a2/src/c/libffi_x86_x64
  All 10 files of that directory, and `LICENSE`, are identical in the sdist
  and at that commit.

`win64.asm`/`win64.obj` carry no notice; the precise libffi release they come
from is not established (setup.py says "from the CPython distribution"), nor
that the official wheel was built from exactly these files. This file records
evidence. It is not a legal opinion.

## CPython 3.14 wheel review — 2026-12-21

The official PyPI release-file SHA-256 above matched the downloaded wheel.
Its LICENSE SHA-256 `5ba24ddc57067f9249add644c3afc41a5d6dc37e23433ef759d95df370b0af63` is identical to the corresponding
license in the prior validated CPython 3.13 candidate. Package version and
previous source review remain unchanged; the wheel was not independently
rebuilt. Installed candidate modules must match the following raw hashes
before the collector accepts their supplements:

- `_cffi_backend.cp314-win_amd64.pyd`: `9e99b2184c60f21a88cafc374386ded3559e8694ed7cf111f2869e066d303334`

Actual frozen payload and binary provenance require independent review.
