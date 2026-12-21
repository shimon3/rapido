# Read-only, local VM preflight. Never runs or installs the candidate.
# Hashes MUST come from independent reviewed CI evidence, not from the ZIP.
# Exit 0: signed preflight passed; 1: rejected; 2: procedure error;
# 3: byte integrity/evidence passed but approved signer verification pending.
# None of these outcomes authorizes publication.
[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)][string]$CandidateDir,
  [Parameter(Mandatory=$true)][ValidatePattern('^[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}(?:-beta\.[0-9]{1,5})?$')][string]$Version,
  [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedSetupSha256,
  [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedPortableSha256,
  [Parameter(Mandatory=$true)][string]$OutputDir,
  [ValidateSet('before','after')][string]$Phase='before',
  [string]$ApprovedManifest,
  [ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedCertificateSha256,
  [switch]$AuthorizedTestMachine
)
$ErrorActionPreference = 'Stop'
if (-not $AuthorizedTestMachine) { throw 'Use only an authorized disposable Windows test machine.' }
if ([bool]$ApprovedManifest -ne [bool]$ExpectedCertificateSha256) {
  throw 'Supply both the independently approved manifest and the expected signer pin, or neither.'
}
Import-Module (Join-Path $PSScriptRoot 'RapidoValidationPaths.psm1') -Force
$candidate = Get-RapidoLocalItem -Path $CandidateDir -Kind Directory
$output = Get-RapidoLocalItem -Path $OutputDir -Kind Directory
if ($ApprovedManifest) { $ApprovedManifest = (Get-RapidoLocalItem -Path $ApprovedManifest -Kind File).FullName }
# New directory per run; never overwrite an old report or write into the candidate.
if ($output.FullName.TrimEnd('\').Equals($candidate.FullName.TrimEnd('\'), [StringComparison]::OrdinalIgnoreCase) -or
    $output.FullName.StartsWith($candidate.FullName.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)) {
  throw 'Report directory must be separate from candidate directory.'
}
$runDir = Join-Path $output.FullName ('rapido-' + $Phase + '-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $runDir -ErrorAction Stop | Out-Null
$checks = New-Object 'System.Collections.Generic.List[object]'
function Add-Check([string]$Id,[string]$Status,[string]$Detail) {
  $checks.Add([pscustomobject]@{ id=$Id; status=$Status; detail=$Detail })
}
$scenarios = @(
  'Clean install (standard user)', 'First launch', 'Interactive WebView2',
  'Notification-area icon', 'Browser integration install', 'Native Messaging round trip (all browsers)',
  'Simple download and hash', 'Concurrent downloads', 'Resume after interruption',
  'Upgrade from 1.2.x', 'Reinstall', 'Repair', 'Uninstall', 'Browser registration cleanup',
  'User data preserved', 'Portable coexistence', 'Authenticode with pinned signer',
  'Independent SHA-256 validation', 'SmartScreen observation', 'Modified/untrusted file behaviour (#26)'
)
$manual = for ($i=0; $i -lt $scenarios.Count; $i++) {
  [pscustomobject]@{ id=$i+1; scenario=$scenarios[$i]; status='NOT_TESTED'; note='See docs/windows-validation-matrix.md.' }
}
$result='PROCEDURE_ERROR'
$code=2
$signature='NOT_CHECKED'
$files=@()
$environment=$null
$signatureEvidence=$null
try {
  $expected = @(
    @{name="Rapido-Setup-$Version.exe"; sha=$ExpectedSetupSha256.ToLowerInvariant()},
    @{name="Rapido-$Version-portable.zip"; sha=$ExpectedPortableSha256.ToLowerInvariant()}
  )
  $setups = @(Get-ChildItem -LiteralPath $candidate.FullName -File -Filter 'Rapido-Setup-*.exe')
  $portables = @(Get-ChildItem -LiteralPath $candidate.FullName -File -Filter 'Rapido-*-portable.zip')
  if ($setups.Count -ne 1 -or $portables.Count -ne 1 -or
      $setups[0].Name -cne $expected[0].name -or $portables[0].Name -cne $expected[1].name) {
    Add-Check 'candidate-files' 'FAIL' 'Expected exactly the requested installer and portable ZIP.'
    $result='REJECTED'; $code=1
  } else {
    Add-Check 'candidate-files' 'PASS' 'Exact filenames and file count match.'
    foreach ($f in $expected) {
      $item=Get-RapidoLocalItem -Path (Join-Path $candidate.FullName $f.name) -Kind File
      $digest=(Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
      $match=$digest -ceq $f.sha
      $files += [pscustomobject]@{ name=$f.name; size=$item.Length; expected_sha256=$f.sha; sha256=$digest; matches=$match }
      Add-Check ('sha256-' + $f.name) $(if ($match) {'PASS'} else {'FAIL'}) $(if ($match) {'Independent expected hash matches.'} else {'Hash mismatch; do not execute.'})
    }
    if (@($files | Where-Object { -not $_.matches }).Count) {
      $result='REJECTED'; $code=1
    } else {
      # Collect only after provenance hashes match. Authenticode is an
      # observation, not a publisher decision or a runtime trust guarantee.
      $signature=(Get-AuthenticodeSignature -LiteralPath (Join-Path $candidate.FullName $expected[0].name)).Status.ToString()
      $evidenceFile=Join-Path $runDir 'environment.json'
      $collectArgs=@{Phase=$Phase;OutputPath=$evidenceFile;AuthorizedTestMachine=$true}
      if ($ExpectedCertificateSha256) { $collectArgs.ExpectedCertificateSha256=$ExpectedCertificateSha256 }
      & (Join-Path $PSScriptRoot 'collect_candidate_evidence.ps1') @collectArgs
      $environment=Get-Content -LiteralPath $evidenceFile -Raw | ConvertFrom-Json
      if ($environment.schema -ne 1 -or $environment.phase -cne $Phase -or
          $environment.computer_is_test_machine_confirmed -ne $true) { throw 'Invalid collection evidence.' }
      Add-Check 'environment' 'PASS' 'Environment observations collected; not a functional or security verdict.'
      if ($ApprovedManifest) {
        # Existing verifier inventories its input folder recursively. Limit it
        # to exactly the two already hash-checked files in signed mode.
        if (@(Get-ChildItem -LiteralPath $candidate.FullName -Force).Count -ne 2) {
          throw 'Signed verification requires a clean folder containing only the two distributables.'
        }
        # Existing verifier exits its process deliberately. Run it in a child
        # Windows PowerShell process, not with a relaxed execution policy.
        $verifiedPath=Join-Path $runDir 'signed-verification.json'
        $windowsPowerShell=Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
        $verify=Join-Path $PSScriptRoot 'verify_release_candidate.ps1'
        & $windowsPowerShell -NoProfile -NonInteractive -File $verify -CandidateDir $candidate.FullName `
          -ApprovedManifest $ApprovedManifest -ExpectedCertificateSha256 $ExpectedCertificateSha256 -ReportPath $verifiedPath | Out-Host
        $verifyCode=$LASTEXITCODE
        if (Test-Path -LiteralPath $verifiedPath -PathType Leaf) {
          $signatureEvidence=Get-Content -LiteralPath $verifiedPath -Raw | ConvertFrom-Json
        }
        if ($verifyCode -eq 0 -and $signatureEvidence -and
            $signatureEvidence.candidate_matches_approved -eq $true -and $signatureEvidence.approved_version -ceq $Version) {
          Add-Check 'approved-signatures' 'PASS' 'Existing verifier accepted exact manifest and pinned publisher.'
          $result='SIGNED_PREFLIGHT_PASSED'; $code=0
        } elseif ($verifyCode -eq 1 -or ($verifyCode -eq 0 -and $signatureEvidence)) {
          Add-Check 'approved-signatures' 'FAIL' 'Approved manifest/version or publisher did not match.'
          $result='REJECTED'; $code=1
        } else { throw 'Signed verification did not complete successfully.' }
      } else {
        Add-Check 'approved-signatures' 'PENDING' 'No independently approved manifest and certificate pin. Unsigned CI candidate is not trusted for release.'
        $result='SIGNER_VERIFICATION_PENDING'; $code=3
      }
    }
  }
} catch {
  # Avoid embedding arbitrary exceptions (paths, registry data) in HTML.
  Write-Warning "Validation procedure error: $($_.Exception.Message)"
  Add-Check 'procedure' 'ERROR' 'Validation did not complete. See local console; no approval implied.'
  $result='PROCEDURE_ERROR'; $code=2
}
if ($result -in @('REJECTED','PROCEDURE_ERROR')) {
  Add-Check 'release-gate' 'BLOCKED' 'Do not execute or publish this candidate.'
} else {
  Add-Check 'release-gate' 'NOT_TESTED' 'Manual matrix, issue #26, legal review and owner approval remain separate.'
}
# No outcome from this tool authorizes production distribution.
$report=[ordered]@{
  schema=1; generated_utc=[DateTime]::UtcNow.ToString('o'); phase=$Phase
  version=$Version; result=$result; exit_code=$code; release_eligible=$false
  candidate_executed_by_validator=$false; installer_signature_observation=$signature
  candidate_files=$files; checks=$checks.ToArray(); environment=$environment
  signed_verification=$signatureEvidence; manual_scenarios=@($manual)
}
$report | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $runDir 'report.json') -Encoding UTF8
function ConvertTo-RapidoHtmlText($value) { [System.Net.WebUtility]::HtmlEncode([string]$value) }
$rows=@(foreach ($c in $report.checks) {
  '<tr><td>{0}</td><td>{1}</td><td>{2}</td></tr>' -f (ConvertTo-RapidoHtmlText $c.id),(ConvertTo-RapidoHtmlText $c.status),(ConvertTo-RapidoHtmlText $c.detail)
})
$hashRows=@(foreach ($f in $files) {
  '<tr><td>{0}</td><td>{1}</td><td><code>{2}</code></td><td><code>{3}</code></td></tr>' -f (ConvertTo-RapidoHtmlText $f.name),(ConvertTo-RapidoHtmlText $f.matches),(ConvertTo-RapidoHtmlText $f.sha256),(ConvertTo-RapidoHtmlText $f.expected_sha256)
})
$manualRows=@(foreach ($m in $manual) {
  '<tr><td>{0}</td><td>{1}</td><td>{2}</td></tr>' -f (ConvertTo-RapidoHtmlText $m.id),(ConvertTo-RapidoHtmlText $m.scenario),(ConvertTo-RapidoHtmlText $m.status)
})
$environmentJson=if ($environment) { $environment | ConvertTo-Json -Depth 12 } else { 'Not collected.' }
$body=@"
<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rapido VM validation report</title>
<style>body{font:16px system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#17212c} table{border-collapse:collapse;width:100%;margin:1rem 0}th,td{text-align:left;border:1px solid #cbd5e1;padding:.55rem;vertical-align:top}th{background:#eef2f7}code,pre{overflow-wrap:anywhere;white-space:pre-wrap}aside{background:#fff3cd;padding:1rem;border-left:4px solid #a86400}</style>
<h1>Rapido VM validation</h1>
<p>Version: $(ConvertTo-RapidoHtmlText $Version) | Phase: $(ConvertTo-RapidoHtmlText $Phase) | UTC: $(ConvertTo-RapidoHtmlText $report.generated_utc)</p>
<aside><strong>$(ConvertTo-RapidoHtmlText $result)</strong> (exit $(ConvertTo-RapidoHtmlText $code)). Publication is not authorized. Candidate was not executed by this tool.</aside>
<h2>Automated checks</h2><table><thead><tr><th>Check</th><th>Status</th><th>Evidence</th></tr></thead><tbody>$($rows -join "`n")</tbody></table>
<h2>Independent SHA-256 comparison</h2><table><thead><tr><th>File</th><th>Match</th><th>Observed</th><th>Expected</th></tr></thead><tbody>$($hashRows -join "`n")</tbody></table>
<p>Installer Authenticode observation: $(ConvertTo-RapidoHtmlText $signature). This is not runtime integrity attestation.</p>
<h2>Environment observations</h2><pre>$(ConvertTo-RapidoHtmlText $environmentJson)</pre>
<h2>Manual matrix: not executed by this tool</h2><table><thead><tr><th>#</th><th>Scenario</th><th>Status</th></tr></thead><tbody>$($manualRows -join "`n")</tbody></table>
<p>See report.json and docs/windows-validation-matrix.md. Review local paths before sharing reports.</p>
</html>
"@
$body | Set-Content -LiteralPath (Join-Path $runDir 'report.html') -Encoding UTF8
Write-Host "Rapido validation: $result (exit $code). Reports: $runDir"
exit $code
