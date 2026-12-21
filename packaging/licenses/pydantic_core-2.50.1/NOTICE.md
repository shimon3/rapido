# pydantic_core 2.50.1 — Rust crates compiled into the native module

`pydantic_core/_pydantic_core.cp314-win_amd64.pyd` is compiled from Rust and
statically links third-party crates. The package's own `LICENSE` (MIT) does not
reproduce their licenses, so this folder adds them.

- The candidate wheel’s `.pyd` (SHA-256
  `9d4534cf8f8bd35b7f5c2e5477c6e1082661b53a7e1930666246ab1375874ff4`) is
  checked against the official wheel before packaging
  https://files.pythonhosted.org/packages/14/4c/350a2415209c43d670eb71d3c040f332c04a30583d39e311b05c7ac15762/pydantic_core-2.50.1-cp314-cp314-win_amd64.whl
  (SHA-256 `d32f3acc081cc3923386d88f422cde8892335e95f034e0104bb4cf9310d9915f`).
- Crate list: `Cargo.lock` of the official sdist
  https://files.pythonhosted.org/packages/a6/24/af4ec4be49fbc810f35b0bdcacc3d433b56bbfa469fd3bfd4ae116cd9bf1/pydantic_core-2.50.1.tar.gz
  (SHA-256 `e50d7b94baac6c7d09927fa5ca5800a0c7ee5015c7fcff65beb3a1931b5a6e09`,
  lockfile SHA-256 `ac24753c2ed315f8dc22d6470fa868970e3705a0888d879704e872d53f21452d`).
- Each of the 99 crates.io packages in that lockfile was downloaded from
  `https://static.crates.io/crates/<name>/<name>-<version>.crate` on 2026-10-15;
  every archive matched the lockfile checksum. Its top-level
  LICENSE/COPYING/NOTICE/COPYRIGHT/UNLICENSE files are stored verbatim (CRLF
  normalized to LF) in `texts/`, named by SHA-256 and indexed per crate in
  `crates.json` with the license declared in the crate's `Cargo.toml`.

The list is a superset: it also contains build-time crates (procedural macros,
build scripts) and crates for other platforms that are not linked into the
Windows module. `r-efi 5.2.0` and `wit-bindgen-rt 0.39.0` (UEFI and WebAssembly
targets only) contain no license file in their published archives; their
declared licenses are listed in `crates.json`.

Not established here: that the official wheel was built from exactly this
lockfile (it is built by the upstream project), which crates are actually
linked, or which option of a dual license applies. This file records evidence.
It is not a legal opinion.

## CPython 3.14 wheel review — 2026-12-21

The official PyPI release-file SHA-256 above matched the downloaded wheel.
Its LICENSE SHA-256 `fbe7f615f18d135c07000e5a86325db27f42c7729699ef166ac1f7a3f4586bf4` is identical to the corresponding
license in the prior validated CPython 3.13 candidate. Package version and
previous source review remain unchanged; the wheel was not independently
rebuilt. Installed candidate modules must match the following raw hashes
before the collector accepts their supplements:

- `pydantic_core/_pydantic_core.cp314-win_amd64.pyd`: `9d4534cf8f8bd35b7f5c2e5477c6e1082661b53a7e1930666246ab1375874ff4`

Actual frozen payload and binary provenance require independent review.
