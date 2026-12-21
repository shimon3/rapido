"""Fail Windows builds on any unreviewed interpreter/native runtime baseline."""
import json
import pyexpat
import re
import sqlite3
import ssl
import sys

PYTHON_VERSION = (3, 14, 11)
OPENSSL_VERSION = (3, 5, 10)
# Exact bundled versions at CPython v3.14.11, not a security-clearance claim.
SQLITE_VERSION = (3, 50, 4)
EXPAT_VERSION = (2, 11, 0)


def verify_runtime(python_version, openssl_version, sqlite_version, expat_version):
    if tuple(python_version[:3]) != PYTHON_VERSION:
        raise RuntimeError('Unexpected Python baseline')
    # OPENSSL_VERSION_INFO uses legacy packed-number fields; parse the
    # OpenSSL 3 textual version. A different patch/series needs a new review.
    match = re.fullmatch(r'OpenSSL (\d+)\.(\d+)\.(\d+) \d{1,2} [A-Za-z]{3} \d{4}', openssl_version)
    if not match or tuple(map(int, match.groups())) != OPENSSL_VERSION:
        raise RuntimeError('Unexpected or outdated OpenSSL baseline')
    if tuple(sqlite_version) != SQLITE_VERSION:
        raise RuntimeError('Unexpected SQLite baseline')
    if tuple(expat_version) != EXPAT_VERSION:
        raise RuntimeError('Unexpected Expat baseline')


def main():
    print(json.dumps({'python': sys.version.split()[0], 'openssl': ssl.OPENSSL_VERSION,
                      'sqlite': sqlite3.sqlite_version, 'expat': pyexpat.EXPAT_VERSION}))
    verify_runtime(sys.version_info, ssl.OPENSSL_VERSION, sqlite3.sqlite_version_info,
                   pyexpat.version_info)


if __name__ == '__main__':
    main()
