"""Regression coverage for the fail-closed CI advisory diagnostics."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts.check_dependency_advisories import audit, blocker_lines, main


def inventory(*names):
    return {'packages': [{'name': name, 'version': '1.2.3'} for name in names]}


def metadata(name, *, advisories=(), release_yanked=False, file_yanked=False):
    return {'info': {'name': name, 'version': '1.2.3', 'yanked': release_yanked},
            'vulnerabilities': [{'id': value, 'withdrawn': None} for value in advisories],
            'urls': [{'yanked': file_yanked}]}


class AdvisoryDiagnosticsTests(unittest.TestCase):
    def test_report_lists_each_blocker_without_untrusted_registry_text(self):
        def fetch(url):
            if '/broken/' in url:
                raise OSError('sensitive exception details')
            if '/demo/' in url:
                return metadata('Demo', advisories=('GHSA-example-1234-5678', '\n::error::injected'),
                                release_yanked=True, file_yanked=True)
            return metadata('clean')

        report = audit(inventory('Clean', 'Demo', 'Broken'),
                       {'clean': '1.2.3', 'demo': '1.2.3', 'broken': '1.2.3'}, fetch=fetch)
        self.assertFalse(report['gate_passed'])
        self.assertEqual(blocker_lines(report), [
            'Blocked dependency: broken==1.2.3: unverified registry response (OSError)',
            'Blocked dependency: demo==1.2.3: active advisories (GHSA-example-1234-5678, '
            '1 identifier(s) omitted); release yanked; one or more release files yanked',
        ])

    def test_advisory_output_is_bounded(self):
        report = audit(inventory('Demo'), {'demo': '1.2.3'},
                       fetch=lambda url: metadata('Demo', advisories=tuple(f'ID-{i}' for i in range(13))))
        self.assertFalse(report['gate_passed'])
        self.assertIn('3 identifier(s) omitted', blocker_lines(report)[0])
        self.assertNotIn('ID-12', blocker_lines(report)[0])

    def test_pin_drift_reports_missing_unreviewed_and_different_packages(self):
        def fetch(url):
            self.fail('Unexpected registry request with unreviewed packages')
        report = audit(inventory('Demo', 'Extra'), {'demo': '2.0', 'missing': '1.2.3'}, fetch=fetch)
        self.assertFalse(report['gate_passed'])
        self.assertEqual(blocker_lines(report), [
            'Blocked pin: demo: different-installed-version',
            'Blocked pin: extra: unreviewed-package-installed',
            'Blocked pin: missing: reviewed-package-missing',
        ])

    def test_clear_gate_has_no_blockers(self):
        report = audit(inventory('Demo'), {'demo': '1.2.3'}, fetch=lambda url: metadata('Demo'))
        self.assertTrue(report['gate_passed'])
        self.assertEqual(blocker_lines(report), [])

    def test_main_preserves_failure_and_json_evidence(self):
        report = audit(inventory('Demo'), {'demo': '1.2.3'},
                       fetch=lambda url: metadata('Demo', advisories=('PYSEC-test',)))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'inventory.json').write_text(json.dumps(inventory('Demo')), encoding='utf-8')
            (root/'constraints.txt').write_text('Demo==1.2.3\n', encoding='utf-8')
            args = ['check_dependency_advisories.py', '--inventory', str(root/'inventory.json'),
                    '--constraints', str(root/'constraints.txt'), '--output', str(root/'report.json')]
            output = io.StringIO()
            with patch.object(sys, 'argv', args), patch('scripts.check_dependency_advisories.audit', return_value=report):
                with contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as exit_result:
                    main()
            self.assertIn('build stopped', str(exit_result.exception))
            self.assertIn('Blocked dependency: demo==1.2.3: active advisories (PYSEC-test)', output.getvalue())
            self.assertFalse(json.loads((root/'report.json').read_text(encoding='utf-8'))['gate_passed'])


if __name__ == '__main__':
    unittest.main()
