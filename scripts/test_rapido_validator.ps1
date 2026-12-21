# Isolated Windows fixture tests. Never launch any EXE.
$ErrorActionPreference='Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted' -or $env:RUNNER_OS -ne 'Windows') {
  throw 'Run on a disposable GitHub-hosted Windows runner only.'
}
$work=Join-Path $env:RUNNER_TEMP ('rapido-validator-test-' + [guid]::NewGuid().ToString('N'))
$root=New-Item -ItemType Directory -Path $work
$candidate=(New-Item -ItemType Directory -Path (Join-Path $root.FullName 'candidate')).FullName
$out=(New-Item -ItemType Directory -Path (Join-Path $root.FullName 'reports')).FullName
$version='1.3.0-beta.2'
$setup=Join-Path $candidate "Rapido-Setup-$version.exe"
$zip=Join-Path $candidate "Rapido-$version-portable.zip"
# No Rapido binary is required. A Windows file is only hashed, never executed.
Copy-Item -LiteralPath (Join-Path $env:SystemRoot 'System32\ping.exe') -Destination $setup
$fixture=Join-Path $work 'fixture.txt'
Set-Content -LiteralPath $fixture -Value 'inert zip fixture' -Encoding ASCII
Compress-Archive -LiteralPath $fixture -DestinationPath $zip
$setupHash=(Get-FileHash -LiteralPath $setup).Hash
$zipHash=(Get-FileHash -LiteralPath $zip).Hash
$script=Join-Path $PSScriptRoot 'Test-Rapido.ps1'
$ps=Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$testCount=0
function Assert-True($value,[string]$reason) { if (-not $value) { throw $reason } }
function Invoke-Case([string]$name,[string]$expectedHash,[int]$expectedCode,[string]$expectedResult,[string]$phase='before') {
  $before=@(Get-ChildItem -LiteralPath $out -Directory | ForEach-Object FullName)
  & $ps -NoProfile -NonInteractive -File $script -CandidateDir $candidate -Version $version `
    -ExpectedSetupSha256 $expectedHash -ExpectedPortableSha256 $zipHash -OutputDir $out -Phase $phase -AuthorizedTestMachine | Out-Host
  $code=$LASTEXITCODE
  Assert-True ($code -eq $expectedCode) "$name exit was $code, expected $expectedCode"
  $reports=@(Get-ChildItem -LiteralPath $out -Directory)
  Assert-True ($reports.Count -eq $before.Count+1) "$name must produce a new report directory"
  $reportDir=($reports | Where-Object { $_.FullName -notin $before } | Select-Object -First 1).FullName
  $r=Get-Content -LiteralPath (Join-Path $reportDir 'report.json') -Raw | ConvertFrom-Json
  $html=Get-Content -LiteralPath (Join-Path $reportDir 'report.html') -Raw
  Assert-True ($r.schema -eq 1 -and $r.result -ceq $expectedResult -and $r.exit_code -eq $expectedCode -and $r.phase -ceq $phase) "$name JSON status mismatch"
  Assert-True ($r.release_eligible -eq $false -and $r.candidate_executed_by_validator -eq $false) "$name incorrectly authorizes execution/publication"
  Assert-True (@($r.manual_scenarios).Count -eq 20 -and @($r.manual_scenarios | Where-Object status -ne 'NOT_TESTED').Count -eq 0) "$name misrepresents manual tests"
  Assert-True ($html.Contains($expectedResult) -and -not $html.Contains('<script')) "$name HTML is wrong"
  Write-Host "PASS: $name"
  $script:testCount++
  return $r
}
try {
  $r=Invoke-Case 'matching bytes, unverified publisher' $setupHash 3 'SIGNER_VERIFICATION_PENDING'
  Assert-True (@($r.candidate_files).Count -eq 2 -and @($r.candidate_files | Where-Object { -not $_.matches }).Count -eq 0) 'hash comparisons incomplete'
  Assert-True ($r.environment.schema -eq 1 -and $r.environment.os.build) 'environment evidence absent'
  $r=Invoke-Case 'wrong installer hash rejected before collection' ('0'*64) 1 'REJECTED'
  Assert-True ($null -eq $r.environment -and $r.installer_signature_observation -eq 'NOT_CHECKED') 'wrong hash proceeded to observation'
  $r=Invoke-Case 'after phase creates separate report' $setupHash 3 'SIGNER_VERIFICATION_PENDING' 'after'
  Assert-True ($r.environment.phase -eq 'after') 'phase not forwarded'
  Copy-Item -LiteralPath $setup -Destination (Join-Path $candidate 'Rapido-Setup-9.9.9.exe')
  $r=Invoke-Case 'ambiguous installers rejected' $setupHash 1 'REJECTED'
  Assert-True (@($r.candidate_files).Count -eq 0) 'ambiguous files were hashed'
  Remove-Item -LiteralPath (Join-Path $candidate 'Rapido-Setup-9.9.9.exe')
  $rCount=@(Get-ChildItem -LiteralPath $out -Directory).Count
  $ErrorActionPreference='Continue'
  & $ps -NoProfile -NonInteractive -File $script -CandidateDir $candidate -Version $version -ExpectedSetupSha256 $setupHash -ExpectedPortableSha256 $zipHash -OutputDir $out 2>&1 | Out-Host
  $exit=$LASTEXITCODE; $ErrorActionPreference='Stop'
  Assert-True ($exit -ne 0 -and @(Get-ChildItem -LiteralPath $out -Directory).Count -eq $rCount) 'missing consent not rejected'
  $testCount++; Write-Host 'PASS: authorization required'
  $ErrorActionPreference='Continue'
  & $ps -NoProfile -NonInteractive -File $script -CandidateDir $candidate -Version $version -ExpectedSetupSha256 $setupHash -ExpectedPortableSha256 $zipHash -OutputDir $candidate -AuthorizedTestMachine 2>&1 | Out-Host
  $exit=$LASTEXITCODE; $ErrorActionPreference='Stop'
  Assert-True ($exit -ne 0 -and @(Get-ChildItem -LiteralPath $candidate -Directory).Count -eq 0) 'output in candidate accepted'
  $testCount++; Write-Host 'PASS: candidate directory not modified'
  Import-Module (Join-Path $PSScriptRoot 'RapidoValidationPaths.psm1') -Force
  foreach ($bad in @('\\invalid.invalid\share\file.exe','C:relative.exe','C:\example.exe:stream','\\?\C:\example.exe')) {
    $refused=$false
    try { Get-RapidoLocalItem -Path $bad -Kind File | Out-Null } catch { $refused=$true }
    Assert-True $refused 'unsafe path was not rejected'
    $testCount++; Write-Host 'PASS: unsafe path rejected'
  }
  # Change the portable fixture, keeping its original expected digest.
  Add-Content -LiteralPath $zip -Value 'changed'
  $r=Invoke-Case 'portable tampering rejected' $setupHash 1 'REJECTED'
  Assert-True (@($r.candidate_files | Where-Object { -not $_.matches }).Count -eq 1 -and $null -eq $r.environment) 'tampering not isolated'
  Write-Host "Validator regression tests: $testCount passed"
} finally {
  Remove-Item -LiteralPath $work -Recurse -Force
}
# The last child was deliberately rejected. Only after every assertion and
# fixture cleanup succeeded, return the test harness's own success status.
exit 0
