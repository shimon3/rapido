# CPython 3.14.11 Windows x64 runtime — incorporated component evidence

Candidate Windows baseline: standard (non-free-threaded) Python 3.14.11 from
the official Windows build. The installed interpreter's LICENSE.txt is copied
as third-party/Python-LICENSE.txt; retain it alongside these upstream texts.

Sources verified 2026-12-21:
- CPython upstream tag v3.14.11, tag object
  6420fbb94085c287032273048a8894732872529b, commit
  28de0e370c679378fe11ef1de8aecc6df1329e99
  (https://github.com/python/cpython/tree/28de0e370c679378fe11ef1de8aecc6df1329e99).
- license.rst: verbatim Doc/license.rst, SHA-256
  8a7329b25131f64b2bea284155f0824876b1af9f4a2f970e6335751d97dfa6dd.
- HACL-LICENSE.txt: first 22 lines of Modules/_hacl/Hacl_Hash_SHA2.c;
  same MIT header verified in MD5, SHA1, SHA3 and HMAC sources at that
  commit. SHA-256 964361468338dbed9e90e896e2f6312140a0ad79ba503df884e0c7a2288b4087.
- Windows external versions from PCbuild/get_externals.bat and python.props
  at the same commit: bzip2 1.0.8, libffi 3.4.4, OpenSSL 3.5.10,
  mpdecimal 4.0.0, SQLite 3.50.4.0, xz 5.2.5, zlib-ng 2.2.5,
  zstd 1.6.0; Tcl/Tk 9.0.5.0 is a build dependency, not assumed to ship.
  PCbuild/python.props also identifies zlib 1.3.1. Modules/expat/expat.h
  identifies Expat 2.11.0. Actual packaged components must be checked.
- OPENSSL-LICENSE.txt: verbatim LICENSE.txt from the CPython source dependency
  tag openssl-3.5.10, commit 552dd19543bec3230e027e6d078954db5336bbd9:
  https://github.com/python/cpython-source-deps/tree/552dd19543bec3230e027e6d078954db5336bbd9.
- ZLIB-NG-LICENSE.md: verbatim LICENSE.md from zlib-ng-2.2.5, commit
  f352c43aabc05ba2de97ab32c27cc9631055b92b:
  https://github.com/python/cpython-source-deps/tree/f352c43aabc05ba2de97ab32c27cc9631055b92b.
- ZSTD-LICENSE.txt: verbatim LICENSE (BSD option) from zstd-1.6.0, commit
  41f39d841d843224e4ba1238ff358d41b4950b27:
  https://github.com/python/cpython-source-deps/tree/41f39d841d843224e4ba1238ff358d41b4950b27.
- SQLite public-domain source: https://github.com/python/cpython-source-deps/tree/sqlite-3.50.4.0;
  xz 5.2.5 liblzma public-domain notice retained in the upstream source.

These source texts are tied to the exact reviewed interpreter version and
individually hash-checked. The runtime gate separately checks observed Python,
OpenSSL, SQLite and Expat versions. This is not proof of every binary's build
provenance, exhaustive CVE coverage, or legal compliance. SQLite remains
3.50.4.0 upstream in the build interpreter. New Rapido packaging policy
excludes its Python modules and standalone/embedded native files; the source
notice is retained because it describes the upstream Windows build. Verify the
actual new frozen payload independently after CI.
The Microsoft redistribution terms, actual bundled native/version inventory
and final signed artifact remain review items.
