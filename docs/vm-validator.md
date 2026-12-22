# Rapido VM validator (preflight and evidence)
 
`scripts/Test-Rapido.ps1` unifies the independent distribution hash check,
the read-only `collect_candidate_evidence.ps1` Windows observations and,
when an independently approved manifest and publisher certificate pin exist,
the existing `verify_release_candidate.ps1` procedure. It **never installs,
uninstalls, launches, signs, publishes, or updates Rapido**. It does not disable
SmartScreen or change execution policy. The OS may use its own trust services
while observing Authenticode. Use it only in an authorized disposable VM;
never on a working or customer PC.

## First run: current unpublished candidate
1. Create a clean snapshot of a Windows 11 VM; use an isolated local test
   account, no personal data, no corporate domain. Create separate local
   directories such as `C:\RapidoLab\candidate` and `C:\RapidoLab\reports`.
2. Obtain the source scripts **from the trusted reviewed PR commit** (keep the
   entire scripts folder, including the helper module and signing module).
   Download the current independently checked non-publishing CI artifact
   [17424372890](https://github.com/shimon3/rapido/actions/runs/50769334311/artifacts/17424372890).
   Before extracting, compare the downloaded outer ZIP against
   `fa4af281b693c0915e8fb35b0aefa72dd20c7f79ad2dab468d7673d4eeaaf86c`
   (see PR #56 comment 7907697997). Do not execute anything from the archive.
   This historical artifact expires 2027-01-04 09:29:13 UTC; when using a
   newer artifact, obtain hashes independently from its reviewed CI evidence.
3. Open Windows PowerShell 5.1 in the **reviewed source checkout** in the VM
   and run the following. Both location parameters must be absolute paths on
   fixed local drives; they must exist. No elevation is required.

```powershell
.\scripts\Test-Rapido.ps1 -CandidateDir C:\RapidoLab\candidate `
  -Version 1.3.0-beta.2 -ExpectedSetupSha256 010bd0cf68b02b5a48e4bdf123e5d89d8eb099485f9c20b5adf862b82b54cd76 `
  -ExpectedPortableSha256 e8220e8a0b91cd274b29ae6aa1a4c58e9cb262ae5c987b328c64c76d87b06297 `
  -OutputDir C:\RapidoLab\reports -Phase before -AuthorizedTestMachine
```

The above hashes belong to the exact **unsigned** artifact 17424372890,
not any newly compiled artifact. Do not take expected hashes from the same
untrusted download (including its SHA256SUMS.txt). If Windows blocks script
execution, stop and have the lab policy/approved source reviewed; do not
disable system protections.

4. Open the new run's `report.html` (standalone, no external resources) and
   `report.json`. A separate `environment.json` contains OS build, browser
   and WebView2 version observations, SmartScreen policy values, local
   installed-file evidence, native registrations and observed process names.
   Missing/unsafe registry or OS file paths are not dereferenced; a missing
   browser version means unknown, not necessarily absent. Review local paths
   before sharing reports. Reports never claim that a filled-in observation
   proves a security policy is enforced.
5. Record the 20 manual scenarios from
   [windows-validation-matrix.md](windows-validation-matrix.md) separately.
   If the owner authorizes hands-on execution of the exact unsigned candidate
   in a disposable VM, collect separate evidence for that limited exercise;
   do not bypass SmartScreen or treat the unsigned run as signed acceptance.
   Only the signed final candidate can complete the signed-candidate gate.
   Run the same preflight with `-Phase after` to capture a separate snapshot.
   Repeat on Windows 10 only in an appropriately maintained isolated lab.

## Later: signed mode
Pass **both** `-ApprovedManifest C:\RapidoLab\approved.json` and
`-ExpectedCertificateSha256 <independently verified signer certificate pin>`.
The candidate directory must contain *only* the two exact distributable files;
the approved manifest must come from the independent signed approval
procedure, not from the candidate. The Windows SDK SignTool is required by
the existing verifier. This wrapper never records/approves a manifest or
creates a signature. The signed verifier checks the full payload, signatures
and timestamp and version; it is not a runtime integrity trust anchor (#26).

| Exit | Result | Meaning |
|---|---|---|
| 0 | SIGNED_PREFLIGHT_PASSED | Signed verification passed, manual gates still pending. |
| 1 | REJECTED | File count/name, hash, signature or approval mismatch. Stop. |
| 2 | PROCEDURE_ERROR | Collection or verification failed. Investigate. |
| 3 | SIGNER_VERIFICATION_PENDING | Both hashes matched, observations collected; publisher not verified. Expected for this unsigned CI candidate. |

Invalid parameters or refused input/output paths can fail before reports are
created. All produced reports have `release_eligible=false`, and all 20
manual scenarios are marked NOT_TESTED. The validator does not attest
against an already compromised Windows account, validate malware absence,
or replace the independent Windows 10/11 functional matrix, issue #26,
legal review or owner release decision.

## Automated validation
 
Windows CI exercises inert fixtures for matching and wrong hashes,
tampering, ambiguous files, separate reports, required authorization and
unsafe paths. The existing signing rehearsal additionally checks signed
mode on its disposable signed copies; these copies and their test
certificates are deleted by the rehearsal. CI then produces a separate
preflight report archive from the actual unsigned build. That final
integration intentionally compares same-run hashes only, not proof of an
independent download. It is Windows Server runner evidence, not Windows
10/11 end-user testing, and is never included in the release artifact.
