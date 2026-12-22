"""Static policy checks; PowerShell behavior is exercised on the Windows runner."""
from pathlib import Path
import unittest
 
ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = (ROOT / "scripts/Test-Rapido.ps1").read_text()
WORKFLOW = (ROOT / ".github/workflows/windows.yml").read_text()
 
 
class VMValidatorPolicyTests(unittest.TestCase):
    def test_validator_never_executes_candidate_or_changes_policy(self):
        for forbidden in ("Start-Process", "Invoke-Expression", "Set-ExecutionPolicy",
                          "-ExecutionPolicy Bypass", "Invoke-RapidoSign", "Invoke-WebRequest"):
            self.assertNotIn(forbidden, VALIDATOR)
        self.assertIn("if (-not $AuthorizedTestMachine)", VALIDATOR)
        self.assertIn("candidate_executed_by_validator=$false", VALIDATOR)
        self.assertIn("release_eligible=$false", VALIDATOR)
 
    def test_independent_hashes_precede_observation_and_signer_verification(self):
        for param in ("ExpectedSetupSha256", "ExpectedPortableSha256"):
            self.assertIn(f"[string]${param}", VALIDATOR)
        self.assertLess(VALIDATOR.index("Get-FileHash -LiteralPath"), VALIDATOR.index("Get-AuthenticodeSignature -LiteralPath"))
        self.assertLess(VALIDATOR.index("Get-FileHash -LiteralPath"), VALIDATOR.index("verify_release_candidate.ps1"))
        self.assertIn("if ([bool]$ApprovedManifest -ne [bool]$ExpectedCertificateSha256)", VALIDATOR)
        self.assertIn("SIGNER_VERIFICATION_PENDING'; $code=3", VALIDATOR)
        self.assertIn("status='NOT_TESTED'", VALIDATOR)
 
    def test_reports_are_local_and_html_escaped(self):
        self.assertIn("[System.Net.WebUtility]::HtmlEncode", VALIDATOR)
        self.assertNotIn("function H(", VALIDATOR)  # h is a PowerShell alias for Get-History
        self.assertIn("$(ConvertTo-RapidoHtmlText $environmentJson)", VALIDATOR)
        self.assertIn("'report.html'", VALIDATOR)
        self.assertIn("'report.json'", VALIDATOR)
        self.assertNotIn("http://", VALIDATOR)
        self.assertNotIn("https://", VALIDATOR)
 
    def test_ci_report_is_separate_and_unpublishable(self):
        build, release = WORKFLOW.split("\n  release:\n", 1)
        self.assertIn("Read-only VM validator regression fixtures", build)
        harness = (ROOT / "scripts/test_rapido_validator.ps1").read_text()
        self.assertTrue(harness.rstrip().endswith("exit 0"))
        self.assertIn("throw $reason", harness)
        self.assertIn("UNPUBLISHED-Rapido-VM-preflight-", build)
        self.assertIn("Expected signer verification pending (3)", build)
        self.assertNotIn("VM-preflight", release)
        self.assertIn('echo "publishable=false"', build)
 
 
if __name__ == "__main__":
    unittest.main()
