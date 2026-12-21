from pathlib import Path
import unittest

from scripts.check_build_runtime import verify_runtime


class BuildRuntimeTests(unittest.TestCase):
    def verify(self, python=(3, 14, 11), openssl='OpenSSL 3.5.10 1 Dec 2026',
               sqlite=(3, 50, 4), expat=(2, 11, 0)):
        verify_runtime(python, openssl, sqlite, expat)

    def test_reviewed_release_and_actual_openssl3_format(self):
        self.verify()
        self.verify(openssl='OpenSSL 3.5.10 01 Dec 2026')

    def test_older_and_unreviewed_openssl_versions_fail(self):
        for value in ('OpenSSL 3.0.16 11 Feb 2025', 'OpenSSL 3.4.99 1 Oct 2026',
                      'OpenSSL 3.5.9 29 Sep 2026', 'OpenSSL 3.5.11 1 Jan 2027',
                      'OpenSSL 3.6.0 1 Oct 2026'):
            with self.subTest(value=value), self.assertRaisesRegex(RuntimeError, 'OpenSSL'):
                self.verify(openssl=value)

    def test_different_unknown_or_prerelease_implementations_fail(self):
        for value in ('LibreSSL 4.0.0', 'OpenSSL 3.5.10-dev 1 Dec 2026', 'unknown', ''):
            with self.subTest(value=value), self.assertRaisesRegex(RuntimeError, 'OpenSSL'):
                self.verify(openssl=value)

    def test_unreviewed_python_version_fails_even_with_reviewed_openssl(self):
        for version in ((3, 12, 10), (3, 13, 16), (3, 14, 10), (3, 14, 12), (3, 15, 3)):
            with self.subTest(version=version), self.assertRaisesRegex(RuntimeError, 'Python'):
                self.verify(python=version)

    def test_unreviewed_native_versions_fail(self):
        for version in ((3, 50, 3), (3, 54, 0)):
            with self.subTest(sqlite=version), self.assertRaisesRegex(RuntimeError, 'SQLite'):
                self.verify(sqlite=version)
        for version in ((2, 9, 0), (2, 11, 1)):
            with self.subTest(expat=version), self.assertRaisesRegex(RuntimeError, 'Expat'):
                self.verify(expat=version)

    def test_ci_pin_matches_reviewed_baseline(self):
        workflow = (Path(__file__).resolve().parents[1] / '.github/workflows/windows.yml').read_text()
        from scripts.check_build_runtime import PYTHON_VERSION
        self.assertIn('python-version: "' + '.'.join(map(str, PYTHON_VERSION)) + '"', workflow)
        self.assertIn('architecture: x64', workflow)
        self.assertIn('run: python scripts/check_build_runtime.py', workflow)
