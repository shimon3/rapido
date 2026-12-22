# Rapido 1.3.0-beta.2 automation state

Last updated: 2026-12-22

## Identity

- Repository: `shimon3/rapido`
- Dedicated branch: `automation/rapido-beta2-20261027`
- Reference branch: `public/1.3.0-beta.2`
- Reference commit: `5e08c9501492ea1c4fb8b0bc4cccf8940b1b5624`
- Persistent GitHub log: issue #37
- Local isolated clone: `C:\Users\samue\Downloads\rapido-auto-20261027`

## Reference baseline

- GitHub Actions run `39929795694` succeeded on reference commit `5e08c95`.
- Regression suite: 430 passed, 6 skipped, 1 warning, 271 subtests passed.
- Isolated Authenticode fixtures: 15 passed, 39 subtests passed.
- Packaging, graphical self-test, native messaging, installer lifecycle,
  installed/portable coexistence, real Firefox handoff, licence evidence,
  SHA-256 generation and non-publishing artifact upload succeeded.

## Current correction

- Confirmed on 2026-10-27: `setuptools==84.0.0` is affected by
  `GHSA-xmj3-9gf7-h52w` on Windows.
- First patched version: `84.1.0`; PyPI reports it as non-yanked, MIT, with no
  active version-specific advisory at the time of review.
- Change: reviewed build constraint updated to `setuptools==84.1.0`.
- Validation attempt 1: run `40470512836` installed `84.1.0` and passed the
  Authenticode fixtures, then stopped at one stale static assertion; 430 tests
  passed, 6 were skipped, 1 failed, and 271 subtests passed.
- Confirmed cause: the test treated the dated 2026-10-23 build inventory as a
  mutable copy of the current constraints. Historical evidence must remain
  unchanged. Exact candidate versions are already checked against the fresh
  CI inventory by `check_dependency_advisories.py`.
- Validation attempt 2: run `40470899050` succeeded on commit `75d3ddb`.
- Final test counts: 431 passed, 6 skipped, 1 Starlette deprecation
  warning, and 271 subtests passed. Authenticode: 15 passed and 39 subtests.
- The fresh build inventory contained 41 reviewed distributions and the PyPI
  advisory gate verified 41/41 responses successfully.
- Packaging, graphical self-test, native messaging, installer lifecycle,
  installed/portable coexistence and real Firefox 157.0.1 handoff passed.
- Retry counter for this root cause: attempt 2 of 3 succeeded; no third attempt
  was started.

## Current unpublished candidate

- Validated source commit: `98e79211c1a02cd4981f5acb4b306af4d2359846`.
- Workflow run: `40503343084`.
- Artifact: `12734780024`,
  `UNPUBLISHED-Rapido-1.3.0-beta.2-windows`, retained until 2026-11-10.
- Artifact archive digest:
  `09ed1f1ebc67afcff418dff99c85561a4a35941a8ca584ce4dda7c5ca0fc56bf`.
- Installer SHA-256:
  `de1935d565ea20bdba3e044682a0a74f29b5d363445b3f498d63fc48883f11ae`.
- Portable ZIP SHA-256:
  `a9d01a2fd59d67905174dd89a0a77e026d3887b366ed0e6445ee633af806ca9a`.
- The release job was skipped; no release or production signature was created.

## CI reliability follow-up

- Dependabot PR #45 exposed an intermittent test failure in
  `test_sauvegarde_de_progression_ne_bloque_pas_la_boucle_si_le_fichier_est_verrouille`.
- Confirmed cause: the test monkeypatched `engine.time.sleep`, which mutates the
  process-wide standard-library `time` module. A surviving clipboard thread
  could therefore append unrelated 0.8-second sleeps to the test observation.
- The production save path already requests exactly one replacement attempt.
  The regression test now observes that explicit `attempts=1` contract without
  changing global time or running Rapido.
- Retry counter for this root cause: attempt 1 of 3 succeeded in run
  `40503343084`; 431 tests passed, 6 were skipped, 1 warning remained and 271
  subtests passed. No second attempt was started.

## Local preparation checks

- `git diff --check`: passed.
- Static workflow and dependency-pin invariants: passed.
- The repository safety wrapper created an isolated profile successfully, but
  the local Python installation has no `pytest`; no package was installed on
  the owner computer. The complete validation is delegated to GitHub Actions.
- Rapido was not installed or executed locally.

## Automation status

- Pushes to `automation/rapido-beta2-*` run the existing complete Windows
  workflow.
- Concurrency prevents simultaneous runs for the same ref.
- The guarded dispatcher is present and active on `main` with cron expression
  `17 */3 * * *` UTC. Manual run `40500457713` dispatched successful beta run
  `40500511039`. No `schedule` event had appeared yet at this checkpoint, so
  unattended periodic execution is configured but not yet empirically proven.
- Dependabot is active and has opened PRs #43 through #46. PR #45 exposed the
  flaky assertion fixed above; action-major updates remain unmerged.
- The guarded Codex workflow remains draft in PR #41 and has no activation
  variable, environment or API secret. It has made no paid API call.
- Each eligible run appends its commit, result and run URL to issue #37.
- CI artifacts remain unsigned, unpublished and retained for 14 days.

## Open tasks

1. Review the exact-candidate licence and payload evidence; CI generation and
   automated gates passed, but they are not a legal compliance verdict.
2. Prepare and execute exact-candidate Windows 10 and Windows 11 VM checklists.
3. Validate Chrome and Edge on authorized isolated profiles. Firefox 157.0.1
   passed the automated real-browser handoff, but manual UX checks remain.
4. Address the non-blocking Node 20 action-runtime and Starlette deprecation
   warnings without widening beta scope.
5. Await owner decisions for issue #26, legal review and production signing.

## Next action

Review the exact-candidate evidence, execute the Windows 10/11 and Chromium
manual gates on authorized disposable machines, and do not publish or sign
without explicit owner approval.


## 2026-12-21 — Dependency gate diagnostic checkpoint

- Pre-change remote head: `105dd961df203e52bbbf1b3e10f1cd16cee1316d`.
- Latest Windows run: `50736891023` (failure), on the exact head above.
  Regression tests, PyInstaller, native host, browser development bundles and
  collection of license evidence succeeded. The advisory gate verified 41/41
  PyPI responses but returned `passed=False`. It then stopped before the
  executable self-test, installer, Firefox test, portable ZIP and artifact.
- The run and the repeated issue #37 reports do not name the blocking package
  or whether the reason is an active advisory or a release/file withdrawal.
  The current gate writes full JSON only into the runner workspace and prints
  no per-package reason before the failed job cleans up. Do not infer a
  particular vulnerable package from this evidence.
- Dependabot PR #55 proposes ten package updates; its Windows run
  `47749668303` failed earlier at license evidence, so it does not establish
  a validated fix. Do not merge it as a speculative correction.
- This commit adds bounded failure diagnostics for validated package names,
  installed versions, pin mismatches, advisory identifiers, withdrawals and
  verification failures; it does not alter the pass/fail logic, constraints,
  release policy or signing policy.
- Five isolated standard-library unittest regressions passed, covering active
  advisories, yanks, pin drift, unverified metadata, bounded/sanitized
  diagnostics and preservation of the failing exit and JSON evidence;
  compileall passed. Full Windows validation remains delegated to CI.
- Retry accounting: no new dependency-version correction attempted. One
  diagnostic-only commit to expose the confirmed failing gate; review the
  resulting CI evidence before any targeted change. Do not rerun blindly or
  exceed three failed correction attempts for the same confirmed root cause.
- Work remains on the existing dedicated automation branch and PR #38;
  no main change, tag, release, production signing or owner-machine execution.


## 2026-12-21 — Confirmed OpenTelemetry API blocker and correction attempt 1

- Owner authorized `fix/rapido-beta2-advisory-diagnostics` and draft PR #56
  targeting the protected beta automation branch. Direct beta branch updates
  remain forbidden by its active PR/status-check ruleset.
- Verified PR head before this change:
  `6b15e3916bd79b21a19f09be7f4f882679302909`.
- Diagnostic Windows run `50755219206` confirmed 436 passed, 6 skipped,
  1 warning, and 272 subtests passed. Build and license collection succeeded.
  The advisory gate verified 41/41 responses and named exactly one blocker:
  `opentelemetry-api==1.45.1: GHSA-mf5v-w3w3-f6cg`.
- GitHub-reviewed advisory: https://github.com/advisories/GHSA-mf5v-w3w3-f6cg
  (CVE-2026-126360; first patched version 1.45.2).
- Official upstream release:
  https://github.com/open-telemetry/opentelemetry-python/releases/tag/v1.45.2
  and registry release: https://pypi.org/project/opentelemetry-api/1.45.2/.
  Both upstream pyproject versions declare Apache-2.0, Python >=3.10 and
  `typing-extensions >=4.5.0`; the latter is already pinned at 4.16.0.
  Version 1.45.2 is the minimum documented fix; CI must independently verify
  the current PyPI advisory and withdrawal status. The public JSON endpoint
  could not be retrieved from the review environment; no assertion that the
  new version is free of all advisories is made.
- Targeted correction: only the `opentelemetry-api` pin changes from 1.45.1
  to 1.45.2. Confirmed 41 reviewed package names still match the historical
  inventory, which is not modified. No other Dependabot #55 changes,
  licensing identity exceptions, or security gate modifications.
- Root-cause-specific correction counter: attempt 1 of 3 submitted; Windows
  PR workflow must establish the actual outcome before a subsequent attempt.
  Prior diagnostic execution is not a failed version-correction attempt.
- No merge, tag, release, or production signing authorized. Review the
  unpublished installer/portable artifact only if the complete CI succeeds.


## 2026-12-21 — Runtime security refresh, correction attempt 1

- Owner authorized the Python/OpenSSL modernization on
  `fix/rapido-beta2-advisory-diagnostics` / draft PR #56, not the protected
  beta branch or main. Pre-change head `c5f4552627a02e2a46fd5260a0614af69460ce7b`;
  protected beta base `105dd961df203e52bbbf1b3e10f1cd16cee1316d`.
- Previous Windows PR run `50755977732` succeeded (436 tests, 6 skipped,
  272 subtests, 1 warning; 41/41 PyPI checks); OpenTelemetry correction
  attempt 1 succeeded. Unpublished artifact `17419385475` independently
  verified (archive SHA-256
  `8d3083425bbf5b069e8459d71beb553d7337ec6c7b3866ffece16ea3df607053`).
  Audit: https://github.com/shimon3/rapido/pull/56#issuecomment-7905904199.
- Runtime upstream evidence: Python 3.13.18 is a source-only security update
  (https://www.python.org/downloads/release/python-31318/); after the prior
  candidate, OpenSSL 3.5.10 was released with fixes on 2026-12-01
  (https://www.openssl-library.org/news/openssl-3.5-notes/index.html).
  Chosen maintained official Windows x64 runtime Python 3.14.11
  (https://www.python.org/downloads/release/python-31411/).
  Upstream CPython tag v3.14.11 commit
  `28de0e370c679378fe11ef1de8aecc6df1329e99`: PCbuild/get_externals.bat
  and python.props pin OpenSSL 3.5.10 and SQLite 3.50.4.0; Modules/expat/expat.h
  specifies Expat 2.11.0. The new fail-closed baseline requires exact Python,
  OpenSSL, SQLite, Expat versions; no allowance for unknown TLS versions.
- SQLite remains at upstream 3.50.4; documented SQLite advisories
  (https://www.sqlite.org/cves.html) must be assessed separately before
  distribution. No direct SQLite imports found in Rapido's top-level Python
  sources during the review; transitive usage/exposure is not established.
  A pinned native version is identity evidence, not a complete security verdict.
- Independently downloaded and checked all 3 official CPython 3.14 Windows
  amd64 wheels against the PyPI release-file SHA-256; their LICENSE texts
  match the preceding portable candidate. No package version changes:
  Pillow 13.0.0 (8 native hashes), CFFI 2.1.1 (1), Pydantic Core 2.50.1
  (1). Collector checks exact raw binary hashes; unchanged crate/libffi/FTL
  sources and evidence are retained. New CPython notices are copied from
  upstream exact revisions and hash-checked; zlib-ng, zstd, OpenSSL texts
  added. Previous CPython notices and dated inventories are preserved.
- Local validation (isolated review workspace; no execution of candidate
  Windows binaries): 6 runtime, 13 license and 2 workflow-policy tests
  succeeded; the collector accepted the 10 real CPython 3.14 wheel module
  hashes and 6 CPython notice files, and rejected a tampered native module.
- Reconciled current license report, stale certifi reference, prior frozen
  packaging/Pygments/setuptools observations, and README beta browser video
  claims. The legal review and manual Windows/browser gates remain open.
- New root-cause-specific attempt 1 of 3: submit this focused runtime update
  once, then inspect the actual Windows PR workflow. Do not retry a failing
  build blindly or relax the runtime/license/advisory checks. The exact
  artifact will require independent review if the full workflow succeeds.
- No tag, release, main update, merge, production signing, or owner-machine
  execution authorized or performed.


## 2026-12-21 — Exclude optional SQLite from the distributed beta, attempt 1

- Owner authorized the SQLite packaging review/fix on draft PR #56
  `fix/rapido-beta2-advisory-diagnostics`. Verified pre-change head
  `669b3e9651b7caa1ec9bee674b22b190abad61d7`, unchanged protected base
  `105dd961df203e52bbbf1b3e10f1cd16cee1316d`.
- Runtime refresh attempt 1 completed successfully in run `50759996455`:
  439 passed, 6 skipped, 2 warnings, 277 subtests; 15 Authenticode fixtures,
  39 subtests; 41/41 PyPI advisory checks; all packaging, native messaging,
  graphical self-tests, install/uninstall, installed/portable coexistence,
  Firefox and nonproduction signing rehearsal passed. Release job skipped.
  Candidate artifact `17421080027` independently checked (archive SHA-256
  `e83f4a415857d51d735aada1d9faf7291ab5fd69ff16bbf07698a260456e17d4`,
  155/155 payload and 205/205 evidence hashes, 41 package licence records).
  Retain it as the known-good unsigned and unpublished reference; full audit:
  https://github.com/shimon3/rapido/pull/56#issuecomment-7906427743.
- SQLite 3.50.4 in official CPython remains subject to upstream fixes
  (https://www.sqlite.org/cves.html). The exact reference artifact contains
  sqlite3 Python modules and _sqlite3.pyd/sqlite3.dll in desktop payload only.
  Reviewed official yt-dlp 2026.8.19 wheel
  (https://pypi.org/project/yt-dlp/2026.8.19/; SHA-256
  `1d57897e94c6665a0a6f9bc54b34e584284e32c034ffab3a7df25d8f7b24eedf`).
  Its sqlite3 import is optional (handles ImportError); direct downloads and
  Netscape-format text cookies do not require browser SQLite-cookie import.
  Rapido does not request cookiesfrombrowser, and the new options explicitly
  set it to None. This is a reduction of avoidable bundled attack surface,
  not a claim that prior reported SQLite defects were exploitable in Rapido.
- Targeted changes: exclude sqlite3/_sqlite3 from both PyInstaller builds;
  fail closed if SQLite module roots or standalone/embedded SQLite native
  basenames (including ABI-tagged files) remain; also inventory native files
  embedded as data. Keep existing pytest and all licence/advisory/runtime
  gates, 41 package-version pins, and build-time SQLite identity check.
  Frozen desktop self-test requires yt-dlp's optional SQLite dependency
  unavailable. Source notices remain because they describe the reviewed
  official build interpreter. No new browser-cookie import functionality.
- Local standard-library tests: 14 passed, including negative payload/embedded
  native guards and workflow release policy. A subprocess using the verified
  official yt-dlp wheel with SQLite imports blocked downloaded synthetic
  public media and text-cookie-protected media from localhost; expected
  bytes matched. The new gates directly rejected the prior candidate's
  real SQLite module and native file evidence. Compileall passed. The
  engine cookie-option/desktop self-test changes require full Windows CI.
- SQLite packaging correction attempt 1 of 3; do not retry a failure blindly
  or remove/relax the exclusion guard to obtain an artifact. Confirm the
  actual new payload is SQLite-free before claiming this mitigation.
- No merge, release, tag, main modification, production signing, or
  owner-machine execution. Manual Windows/Chromium checks, trust model,
  final legal review and publication decisions remain separate gates.


## 2026-12-21 — Stable update notification metadata hardening (attempt 1)

- Verified draft PR #56 on the only authorized working branch
  `fix/rapido-beta2-advisory-diagnostics`: pre-change head
  `b697eb103011ab9df2fd693b6194c5ab621db24e`, unchanged protected base
  `105dd961df203e52bbbf1b3e10f1cd16cee1316d`. Latest Windows PR run
  `50762584337` succeeded: 444 passed, 6 skipped, 1 warning, 289 subtests;
  15 disposable Authenticode tests + 39 subtests; 41/41 PyPI checks;
  portable/installer, Native Messaging, graphical self-tests and Firefox
  succeeded. Both frozen self-tests confirmed yt-dlp SQLite absent.
  SQLite correction attempt 1 succeeded.
- Known-good unsigned, unpublished reference retained: artifact
  `17420764173`, expiration 2027-01-04 08:49:30 UTC; independently
  verified hash `037d48d81cafa4e38042dc2841c661e139c496cd52e4fe354aa093e69ec53716`;
  installer `3eaff6a9d083858d8eb78087ab78149e0e439d00ffdcefe4b2a362fc3ef3d47a`,
  portable `3a1064de1621a9ab21fa35f70f6c0aa2f8a031bacf26d0203bb90d3793c66461`.
  Full audit in PR #56 comment 7906824711; 362 portable files accounted
  for, 58 actual embedded native hashes checked, all four distributable
  hashes matched. No SQLite modules/native files in the recorded inventories.
- Review found a precise defense-in-depth gap: the read-only update check
  trusts GitHub's latest endpoint to exclude draft/prerelease releases but
  does not explicitly validate those flags. The installer selection also
  does not check asset upload state/positive integer size, allows URL
  normalization, and accepts unbounded/noncanonical numeric tag text before
  version comparison. This is not evidence of a compromised GitHub release
  or an exploited flaw. GitHub official API:
  https://docs.github.com/en/rest/releases/releases#get-the-latest-release.
- Targeted change: require explicit false draft/prerelease booleans and
  canonical ASCII final version components within the existing numeric
  comparator's five-digit limit; require exact final API URL; use literal
  official installer URL only for an uploaded, positive integer-size,
  exactly named asset. Otherwise fall back to the official release page;
  malformed/contradictory release metadata fails closed. No routes, privileges,
  package pins, native trust policy, publication or signing gates relaxed.
  The update path remains notification-only; no download/execution added.
- Five focused independent standard-library regression tests passed (with
  subcases), existing metadata regression passed, compileall passed.
  Local tests executed only the exact extracted metadata function and mocks,
  not the full Rapido application. Verified the actual stable v1.2.2 GitHub
  response still points to its official setup file. Full Windows integration
  coverage is delegated to CI.
- Attempt 1 of 3 for this metadata-hardening task; inspect actual CI evidence
  before another change. Preserve the previous exact artifact even if the
  next build fails. No tag, release, merge, main/base change, production
  signature, automatic installation or owner-PC execution. Issue #26 remains
  open: neither this patch nor the green CI establishes the independently
  protected managed Windows trust boundary. Manual Windows 10/11 and
  reviewer/owner decisions are still required.

## 2026-12-21 — Owner-authorized read-only VM validator (attempt 1)

- Authorized only on `fix/rapido-beta2-advisory-diagnostics` / PR #56.
  Checked pre-change head `99fedaeffcdfb3e73521789e9faede881c408bee`,
  protected base `105dd961df203e52bbbf1b3e10f1cd16cee1316d`, and latest
  exact-head Windows run `50769334311` (success: 449 tests, 6 skipped,
  1 warning, 326 subtests; 15 Authenticode fixtures, 39 subtests;
  41/41 PyPI checks). Stable metadata hardening attempt 1 succeeded.
- Previous known-good unsigned/nonpublishing artifact `17424372890` expires
  2027-01-04 09:29:13 UTC. Independently checked actual archive SHA-256
  `fa4af281b693c0915e8fb35b0aefa72dd20c7f79ad2dab468d7673d4eeaaf86c`,
  installer `010bd0cf68b02b5a48e4bdf123e5d89d8eb099485f9c20b5adf862b82b54cd76`,
  portable `e8220e8a0b91cd274b29ae6aa1a4c58e9cb262ae5c987b328c64c76d87b06297`;
  see PR #56 comment 7907697997. Retain previous artifact while testing
  this tools-only change. No application code/dependency changes requested.
- Add `scripts/Test-Rapido.ps1` and local fixed-drive/reparse guards,
  before/after evidence collection, standalone HTML plus structured JSON.
  Require authorization and externally obtained exact installer/ZIP hashes
  before observing signatures or collecting Windows evidence. Reuse existing
  signed verifier only with independent approved manifest and signer pin;
  never record approval, execute candidate, install, publish, sign, or
  change execution policy. All 20 manual cases remain NOT_TESTED and
  release_eligible=false even for signed preflight success. File mismatch
  blocks further collection; exit 3 means publisher verification pending.
  Collector declines unsafe/nonlocal registry-controlled paths and reports
  observations rather than treating allowed paths as attestation.
- Local seven standard-library policy tests passed, including original
  release predicate and SQLite guard; YAML parsed and unchanged publication
  hard gate checked. Local environment is Linux without PowerShell; no
  assertion of successful Windows execution yet. CI will exercise matching,
  wrong hash, ambiguity, phase/isolation, unsafe paths and tampered ZIP fixtures;
  existing signing rehearsal also tests the wrapper using only its temporary
  approved/test-signed copy. Actual unsigned build generates separate report
  artifact; same-run hashes there are integration, not independent trust.
- Attempt 1 of 3 for this new validator. Review actual Windows results
  before another corrective push; never weaken the preflight or security
  gates to obtain a passing result. No main/base update, merge, tag, release,
  purchases, production signing or owner-PC execution. Actual Windows 10/11
  matrix, Chrome/Edge, issue #26, legal review and publication remain open.


## 2026-12-21 — Validator HTML alias collision, correction 2 of 3

- Pre-change head `307c36e3cdce487958b1668352c5d9d44c112c17` on authorized
  PR #56; protected base unchanged. Windows run `50773122165` failed at
  `Read-only VM validator regression fixtures` after the initial candidate
  hashes, environment evidence collection and previous Authenticode fixtures
  succeeded. Exact error: Cannot bind parameter Id; cannot convert value
  "candidate-files" to System.Int64. This is the PowerShell built-in alias
  `h` (Get-History) taking precedence over our short HTML helper function H.
- Rename the helper uniquely to ConvertTo-RapidoHtmlText at every call and
  preserve HtmlEncode. Add static guard against reintroducing H. All seven
  local policy tests passed again. No other security or workflow change.
- Correction attempt 2 of 3 for the validator; inspect next runner result.
  The earlier validated unsigned candidate remains unchanged and retained.
  Nothing installed or executed on owner PC; no publication/signing/merge.


## 2026-12-21 — Validator fixture harness exit status (submission 3)

- Verified head `26600cf232a385b0030199bbb05a0f99fde0099c`; protected base
  unchanged. Run `50773436617` logs explicitly show all 11 validator
  regressions PASS and "Validator regression tests: 11 passed". Both JSON
  and HTML reports were generated and checked; alias correction succeeded.
  The workflow nonetheless reported process exit 1 after the last test
  (portable tampering correctly rejected with exit 1). Confirmed cause:
  the PowerShell CI wrapper propagated the last native child exit code.
- Explicit exit 0 only after all assertions and test-fixture cleanup succeed;
  thrown assertion/cleanup errors still fail. This is a separate harness
  cause, not a change to the validator's fail-closed rejection or signing
  logic. Local 7 policy tests passed again. Third submission overall; first
  correction for this particular stale exit code, previous alias fixed.
- Await exact CI result, including existing disposable-signer verification
  and real unsigned build report. Retain prior known-good artifact. No
  deployment, merge, tag, publish, production signing or owner execution.


## 2026-12-21 — Existing artifact-order regression (new cause, attempt 1)

- Verified authorized head `0bbe8c583562fbde9afac91cd6dbfa24d6ce82d3`, base
  `105dd961df203e52bbbf1b3e10f1cd16cee1316d`, run `50773760093`.
  Read-only VM validator regression fixtures succeeded: 11/11 cases passed,
  including correct rejection codes and both report formats. PowerShell
  parser test also passed. General regression: 452 passed, 6 skipped,
  1 warning, 327 subtests; one confirmed failing static assertion in
  tests/test_release_signing_scripts.py::test_workflow_runs_rehearsal_after_installer_and_uploads_only_its_report.
- Cause: existing policy tests inspect the FIRST upload-artifact invocation
  and require the original distributable upload with signing-rehearsal.json.
  New separate VM report upload preceded it; no failure of actual signing
  or of the validator. Move only the VM report upload step after the existing
  distribution upload. Keep original regression assertion, artifact path,
  exact production publication gate and all checks unchanged.
- Local 7 existing signing policy tests (including exact failing assertion)
  plus 7 VM/release policy tests passed; YAML parsed and two upload scopes
  independently checked. New distinct cause, correction attempt 1 of 3.
  Earlier helper alias and harness-exit causes each resolved.
- No change to candidate binaries, no production signing/merge/publication,
  no execution on owner PC. Full signed rehearsal and the real unsigned
  candidate report generation still need the new Windows run.

## 2026-12-22 — Exact-head validation and Firefox diagnostic integration

- Verified PR #56 head `51dea8982eaf5d9d28b38ab35d9097b362afb8b8`, protected beta
  base `105dd961df203e52bbbf1b3e10f1cd16cee1316d`, and exact-head PR run
  [50774408597](https://github.com/shimon3/rapido/actions/runs/50774408597).
  The full Windows build succeeded: 453 passed, 6 skipped, 2 warnings and
  327 subtests; 15 Authenticode fixture tests + 39 subtests; all 11 read-only
  PowerShell validator regression cases passed. 41/41 current PyPI responses
  verified and the advisory gate passed. Installer/uninstaller, installed
  and portable coexistence, Native Messaging, real Firefox handoff, signing
  rehearsal using disposable certificates, and actual unsigned VM preflight
  report generation were successful. Release job skipped. The three preceding
  validator/fixture/artifact-order failures are resolved in this CI run.
- Artifact 17425783113 (unsigned Windows distribution) and 17426346908
  (CI-only VM preflight) exist and are unexpired as of 2026-12-22; both expire
  2027-01-04. That new archive has not been independently downloaded and
  audited in this session; retain independently reviewed artifact 17424372890
  as historical reference. Same-run preflight hashes are integration evidence,
  not independent trust. The exact Windows 10/11 manual checks remain pending.
- Periodic protected-base run [51030867211](https://github.com/shimon3/rapido/actions/runs/51030867211)
  failed at the PyPI advisory gate (41/41 responses, passed=False) after
  431 tests passed. The base does not contain PR #56's diagnostic or pin
  fixes. This run itself does not identify a specific advisory; do not
  infer its exact current cause or rerun blindly.
- Comparative review confirmed PR #51's independently CI-validated Firefox
  diagnostic (issue #52) is missing from PR #56. Bring across only the
  exact two reviewed files from `8e9d69dde59493bfd917867352ef0e1ffddecacf`:
  scripts/firefox_native_probe.js and tests/test_firefox_smoke_contract.py.
  The disposable CI-only probe now records up to eight allowlisted state
  transitions on handoff failure; the mocked browser regression explicitly
  requires completion in Firefox to remain a failure. No timeout, retry,
  production extension, IPC, signing, dependencies or publication gate change.
  The original intermittent failure's cause remains unproven; #52 is open.
- Local isolated validation: node --check passed; all 7 standard-library
  Firefox contract tests passed (including the Node-backed probe test and
  local HTTP fixture). Full Windows regression still requires the new PR run.
  Diagnostic integration only, not a root-cause correction attempt for #52.
- Update the Windows matrix with the latest verified historical CI checkpoint.
  No merge, tag, release, production signature, base/main update, purchase,
  or owner-machine execution. Owner decisions on #26, final signer and
  legal review, plus exact signed W10/W11 acceptance are still pending.

## 2026-12-22 — Authorized isolated native Windows notification-area experiment

- Parent: draft PR #56 exact head `4c26a0b3ac179d0b007dd51768d6ed5ce85c3c66`.
  Its run [51068290910](https://github.com/shimon3/rapido/actions/runs/51068290910)
  passed 453 regression tests, 6 skipped, 1 warning, 327 subtests and the
  build/license-collection phases; the full advisory gate stopped on
  Pillow 13.0.0, GHSA-rr9w-vmjp-9cg9 (CVE-2026-137940). The reviewed upstream
  advisory lists no patched released version as of 2026-12-22. No exception,
  unreviewed pin or source fork is used.
- Owner explicitly authorized a separate experiment branch, not a merge.
  Rapido imports Pillow and pystray only for its notification-area icon in
  app.py; the existing application ICO is reused. New standard-library
  Win32 implementation uses a hidden top-level message window and version-4
  Shell_NotifyIconW with a bounded asynchronous action queue, all five menu
  commands, checked clipboard state, notification balloons, TaskbarCreated
  re-registration and owner-thread cleanup. The desktop stays visible or
  exits normally if the icon is unavailable; no unreachable hidden UI.
  Legacy opt-in non-Windows developer mode retains conditional dependencies.
  No new third-party library, privilege, network or IPC API.
- Remove only Pillow, pystray and their retired six dependency from the
  41-entry Windows pins (38 expected). Preserve the immutable historical
  inventory and explicit equality test with exactly these three removals.
  Fail on any removed installed distribution/import root, retain the exact
  inventory/advisory gate, exclude all three in both PyInstaller commands,
  and fail on their module roots, native decoders, or retired payload paths.
  The legacy LGPL source verification is retained when pystray is present,
  certifi remains mandatory, and other license and release controls remain.
- Local Linux verification: 10 new focused tests ran (8 passed, 2 Windows-CI
  only skipped); existing workflow policy 3/3 and payload evidence 10/10
  passed. Python parse/compile and YAML parse checks passed. Real Win32 test
  requires the Windows runner, and if its Explorer taskbar is unavailable
  the actual shell registration testcase explicitly skips; test of actual
  hidden Win32 window and the packaged icon/lifecycle use a local shell
  fixture (not real notification presentation). Windows 10/11 GUI/menu/balloon
  and start-minimized scenarios still require manual VM acceptance.
- One new isolated remediation attempt for the confirmed Pillow blocker.
  Review actual fresh exact-head run and independently audit resulting
  artifact if successful. Never waive the advisory gate; retain issue #26,
  legal review, final signing, exact Windows 10/11 acceptance and all
  publication decisions. No merge, production, release, tag, owner-PC
  execution or signing authorized.
