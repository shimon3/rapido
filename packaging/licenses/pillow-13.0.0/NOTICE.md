# Pillow 13.0.0 — bundled native libraries

Pillow's own `LICENSE` (shipped in `third-party/packages/pillow/`) reproduces
the licenses of the libraries in its Windows wheels: brotli 1.2.0, FreeType
2.14.3, HarfBuzz 14.5.0, Little CMS 2.19.1, libavif 1.4.2, libjpeg-turbo
3.2.0, libpng 1.6.58, libwebp 1.6.0, OpenJPEG 2.5.4, LibTIFF 4.7.2, xz 5.8.4
and zlib-ng 2.3.3. These versions are as declared by Pillow in the wheel's
`LICENSE` (SHA-256 `988ffe8ab3480b0f4e9a0ab2702bffd73d9fb6b47198043fb3ba101a62fac236`).
All 8 native `PIL/*.pyd` files in the reviewed Windows x64 candidate wheel
are checked before packaging against the official wheel
https://files.pythonhosted.org/packages/50/e2/7ad17747517e4c813dca78257d6bb593466f8231baf1384bc98d92745edb/pillow-13.0.0-cp314-cp314-win_amd64.whl
(SHA-256 `f7cbb7a64e7ec664775195e4f81923bc8a93d9451b963f844e59118f63147a7a`,
as published by PyPI, checked 2026-12-21); they were not rebuilt or compared
with each library's source.

FreeType is distributed under a choice of the FreeType License (FTL) or GPLv2.
This notice uses the FTL option, which asks for the following credit in the
documentation:

Portions of this software are copyright © 1996-2026 The FreeType Project
(https://freetype.org). All rights reserved.

The year range is taken from `include/freetype/freetype.h` at FreeType tag
`VER-2-14-3` (commit `0a0221a1347e2f1e07c395263540026e9a0aa7c7`):
https://gitlab.freedesktop.org/freetype/freetype/-/blob/VER-2-14-3/include/freetype/freetype.h

This file records evidence. It is not a legal opinion.

## CPython 3.14 wheel review — 2026-12-21

The official PyPI release-file SHA-256 above matched the downloaded wheel.
Its LICENSE SHA-256 `988ffe8ab3480b0f4e9a0ab2702bffd73d9fb6b47198043fb3ba101a62fac236` is identical to the corresponding
license in the prior validated CPython 3.13 candidate. Package version and
previous source review remain unchanged; the wheel was not independently
rebuilt. Installed candidate modules must match the following raw hashes
before the collector accepts their supplements:

- `PIL/_avif.cp314-win_amd64.pyd`: `5a11e1e5a381572355e3ecbcf65ff5a9f4a9876f65c7264a530a3b4d08fbe9e6`
- `PIL/_imaging.cp314-win_amd64.pyd`: `9ca27b1a45178437d9b57e0d3024ed535226f5150ff16fd2363d90171856f0d8`
- `PIL/_imagingcms.cp314-win_amd64.pyd`: `358c2378268f96e283c590e45a4c8864df0f5400814f1b84e555336a15484ee3`
- `PIL/_imagingft.cp314-win_amd64.pyd`: `c999b975a2504bd79543167d9bf3b777041983296c49ab2b8b69328c2a002fe9`
- `PIL/_imagingmath.cp314-win_amd64.pyd`: `6741c4567501c127f78b41814e4bb9f748f4883c9bba4e1d536bae91df239746`
- `PIL/_imagingmorph.cp314-win_amd64.pyd`: `8a37f56a4eac2d1f8b34b6a62935b4701b7165b9a4237bc63a1cc01b802c224c`
- `PIL/_imagingtk.cp314-win_amd64.pyd`: `b4e95439db8008cdede934b11ae8984b48ebf658140cb243d48fe5751dd7b96e`
- `PIL/_webp.cp314-win_amd64.pyd`: `0a52c832b08413721f0bb09b7bdd496ef7b10e5e22a27e64a756f7daa184b425`

Actual frozen payload and binary provenance require independent review.
