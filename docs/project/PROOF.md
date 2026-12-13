# Proof Register

Verdicts apply only to the named claim and evidence boundary. Lifecycle state remains in [CAPABILITIES.md](CAPABILITIES.md).

| Claim | Required Evidence | Current Evidence | Verdict |
| --- | --- | --- | --- |
| Master Intel is served at `/`, launched by the Windows shell, and Guided Execution remains compatible at `/hud` | Browser and desktop route implementation plus passing tests | `app.py`; `desktop_app.py`; Master Intel and Windows desktop route tests | PROVEN LOCALLY |
| Replay Autopsy is immediately useful while actual SC2 frames render in the background, keeps reconstruction distinct from replay-rendered frames, and withholds unsupported intent and causality | Progressive UI and capture-client source, generated local fallback assets, interaction contract, focused tests, and browser-rendered comparison | Replay route/API/CSS; Replay Autopsy assets; `test_replay_autopsy_is_progressive_interactive_and_evidence_bounded`; browser evidence pending final design QA | PARTIALLY_PROVEN |
| Personal replay coaching requires explicit replay-player identity and shows the action before expert evidence detail | Player-scoped learning contract, API/UI guard, focused tests, and isolated browser observation | `replay_intelligence.py`; replay route; selected-player tests; screenshots 26–27 | PROVEN LOCALLY |
| Observed-replay corrections require calculated anchors before activation; synthetic and unsafe persisted cases cannot enter Guided Execution as replay-derived coaching | Correction contract, provenance-gated versioned storage, Replay/Practice/HUD source, focused tests, and isolated browser denial checks | `replay_intelligence.py`; Replay/Practice/HUD routes; screenshots 42–44; injected legacy-state browser check | PROVEN LOCALLY |
| Future checkpoint reports are blocked while recent missed checkpoints remain recoverable as late | Runtime timing guard, UI preview contract, harness coverage, and isolated browser observation | `static/live-checkpoints.js`; live-checkpoint harness; screenshot 28 and browser checkpoint snapshot | PROVEN LOCALLY |
| Mobile deployment, required focus reporting, and diagnostic overlays keep orientation and primary actions reachable | Responsive/focus source, narrow-viewport screenshots, and isolated browser observation | Guided Execution source and accessibility tests; screenshots 37, 39–41 | PROVEN LOCALLY |
| An interrupted Guided Execution session can recover the same plan and reports without inventing elapsed time or player results | Versioned snapshot, paused recovery, persistence-safe receipt finalization, focused tests, and isolated browser observation | `static/v110-hud.js`; session-continuity test; screenshots 16–18 | PROVEN LOCALLY |
| Practice records an explicit keep or replace decision and counts distinct saved completions for the active target | Versioned local storage and regression coverage for reload, rejected writes, stale selections, and invalid or duplicate receipts | `static/master-intel/app.js`; Practice route; `test_practice_decisions_survive_reload_and_count_only_distinct_finished_sessions` (isolated Windows Node execution) | PROVEN LOCALLY |
| An app-closed manual backup can restore a content-addressed case into isolated storage and reject a corrupted snapshot | Verified snapshot copy, case loader round trip, corruption rejection, and destination collision checks | `scripts/manual_replay_backup.py`; `tests/test_manual_replay_backup.py`; local synthetic case fixture | PROVEN LOCALLY |
| Offline deletion removes one verified library copy and supports retry without deleting a re-imported active case | Matching backup, exact case identity, interruption recovery, original replay preservation, and re-import of the same content-addressed identity | `scripts/manual_replay_backup.py`; `test_delete_case_requires_matching_backup_and_preserves_reimport`; local synthetic case fixture | PROVEN LOCALLY |
| A chronologically later replay evaluates the active criterion only under matching identity, context, complete five-minute coverage, and signal-specific observability; a bounded local receipt survives navigation | Strict fingerprint, chronology, observation-window, and receipt contracts plus focused tests and isolated synthetic UI review | `replay_intelligence.py`; replay/app/practice routes; replay-intelligence and Master Intel tests; screenshot 53 | PROVEN LOCALLY |
| First-five-minute recurrence ignores outcome-dependent total match length, ranks one provisional correction by a disclosed conservative recurrence bound, and advances distinct-session reports only to review readiness with no mastery claim | Opening-compatibility, Wilson-ranking, distinct-session-confidence, graduation, horizon, and negative-state tests plus isolated synthetic UI review | `replay_intelligence.py`; `coach-progression.js`; Practice and Guided Execution; current isolated browser evidence | PROVEN LOCALLY |
| Partial Master Intel resource failures remain distinct from empty libraries and offer bounded recovery | Independent resource states, stale-data preservation, retry behavior, static tests, and isolated injected-failure observation | Master Intel shell/routes; recovery tests; screenshot 21 | PROVEN LOCALLY |
| A local support report is actionable without exposing paths or replay/player identity | Endpoint contract, privacy assertions, download behavior, and isolated browser observation | `master_intel.py:support_report`; support-report test; screenshots 19–20 | PROVEN LOCALLY |
| Replay case storage atomically commits one replay-bound metadata generation, rejects replay or cross-file identity drift, preserves supplied patch and matchup for synthetic contract inputs, and repairs stored-byte tampering only from the authorized source | Persistence and validated-read implementation plus tamper, interruption, restart, and corrupt-copy tests | `case_workspace.py`; case workspace tests | PROVEN LOCALLY |
| Corrupt or pre-1.1 replay metadata cannot supply facts or coaching but remains visible as a privacy-safe re-import placeholder when its stored replay exists | Fail-closed production reads, recovery-only listing, and focused tests | `case_workspace.py:load_case_records`; `master_intel.py:list_recent_cases`; legacy/corrupt-case tests | PROVEN LOCALLY |
| The genuine-replay smoke contract uses production enrichment, requires supported dense 1v1 evidence, validates the persisted generation, withholds proof class for mocked calls, and binds a passing receipt to an exact artifact or the same clean source | Smoke implementation plus adversarial parser-shape, source-drift, artifact-tamper, receipt-privacy, and mocked-call tests | `scripts/real_replay_smoke.py`; `tests/test_real_replay_smoke.py` | PROVEN LOCALLY |
| A genuine `.SC2Replay` preserves parser-derived patch, matchup, and content identity through the case workspace | A consented genuine replay parsed and persisted end to end with attested parser and source identity | 2026-12-07 Windows probe emitted `observed_replay_smoke` with `clean_git_source` and all checks passing. App commit `38fa81b7e35556eb02830195b98742560aabfe21`, parser commit `e10fc9344417d0aa9649e4ed8d6423e38f6af4c9`. The original build manifest remained unavailable. | PROVEN LOCALLY |
| A fresh private Windows installer runs and imports a genuine replay in a clean guest | Exact build manifest, pinned-parser replay smoke, and isolated Windows install, launch, and persisted replay checks | 2026-12-08 local build from `38fa81b7e35556eb02830195b98742560aabfe21`. Installer SHA-256 `0e94ebdd3e48586cd8ca1fb7d99463ca57afb11c1256f42ea775e395a3fff21c`. The pinned replay probe passed with `exact_build_artifact`. Windows Sandbox build `10.0.26100.0` verified the installer digest, exit code zero, both shortcuts, Master Intel over loopback, parser availability, and a digest-identical persisted replay. Capture and voice diagnostics reported their fallbacks. | VERIFIED IN CLEAN GUEST |
| Player-pack import is bounded and identity-aware | Validation/storage implementation plus integrity and path-escape tests | `master_intel.py`; Master Intel tests | PROVEN |
| Missing normalized evidence does not become master comparison | Guard implementation plus passing withheld-calculation test | Compare/practice routes and test | PROVEN |
| Live coaching uses reported evidence rather than hidden game state | Kernel/HUD implementation plus branch and boundary tests; real-session observation for operational proof | Source and local tests only | PARTIALLY_PROVEN |
| Strategy guidance is correct and improves player outcomes | Current-patch expert review, real player trials, methodology, and measured outcomes | Derived benchmarks and explicit expert-review warning | UNVERIFIED |
| Python advice cannot mutate Strategic OS authority | Contract, runtime, and passing non-mutation tests | ADR-002, architecture tests, runtime test | PROVEN |
| Offline voice works on the target machine | Packaged model, real microphone, recognition transcript, and fallback evidence | Mocked/local contract tests and packaging definition | PARTIALLY_PROVEN |
| Real SC2 frames can be captured reliably | Supported replay, exact installed build, successful image artifacts, and fallback record | Capture implementation and boundary tests | UNVERIFIED |
| Runtime rejects non-loopback Host values and cross-origin browser mutation | Configuration, application guard, local request tests, and packaged runtime network observation | CSP, bind configuration, Host/Origin guard, `403` local probe, and local tests | PARTIALLY_PROVEN |
| A Windows package can be built and installed from the current branch | Current exact-SHA CI receipt, artifact checksum, clean install and launch | Hosted run `33228464055` built checksum-matching artifacts for commit `38fa81b7e35556eb02830195b98742560aabfe21`; clean installation and launch were not observed | PARTIALLY_PROVEN |
| The personal installer cannot select a broad existing directory, refuses unsafe uninstall paths, stops on WebView2 bootstrap failure, and does not replace the default `.SC2Replay` association | Installer source plus focused static contract tests | `installer/sc2-master-coach.nsi`; Windows desktop tests | PROVEN LOCALLY |
| Patched protobuf imports the legacy SC2 protocol descriptors through explicit pure-Python compatibility mode | Isolated patched-runtime import plus repository and workflow compatibility tests | `protobuf==5.29.6`; `sc2_frame_capture.py`; protocol tests | PROVEN LOCALLY |
| The private `1.14.0` personal candidate is built | Exact-SHA provider receipt, manifest, dependency inventory, and matching artifact checksums | Hosted run `33228464055`; downloaded installer, portable archive, and dependency inventory match the manifest for commit `38fa81b7e35556eb02830195b98742560aabfe21` | PROVEN |
| The private `1.14.0` personal candidate installs and runs correctly on the owner's Windows machine | Clean-Windows install/launch record plus genuine-replay, microphone, and capture/fallback evidence | No target-machine execution was observed | UNVERIFIED |
| Evidence graph and dependency register are canonical project-state controls | Human graph/register docs, machine ledger sections, checker validation, and passing graph test | `EVIDENCE_GRAPH.md`; `DEPENDENCIES.md`; `.project/state.json`; graph validation test | PROVEN |
| Real players use, retain, or improve with the product | Consented usage cohorts and measured outcome evidence | None inspected | UNVERIFIED |
| The product has commercial demand or revenue | Offer, price, prospect, payment, and retention evidence | The product owner defines this as a personal application | OUT OF SCOPE |

## Replay Autopsy proof sequence

1. **`PROOF-NEXT-001` — NEXT.** Complete the existing clean-Windows coaching
   walkthrough. The ledger records install and genuine replay import on the
   earlier private artifact. Fallback interaction, active-target and session
   persistence after relaunch, and named human comprehension are still open.
2. **`PROOF-AUTOPSY-001` — PLANNED.** Use the exact integrated private Windows
   artifact and record a verdict for each
   [Autopsy criterion](../python-strategy-science-backlog.md#first-milestone-and-acceptance).
   Require the actual same-loop frame pair, independently check camera and
   visibility against SC2, exercise the labeled fallback separately, and verify
   the Practice handoff after relaunch. The earlier artifact's evidence does
   not transfer to this candidate.

Keep the replay and raw captures local. Record the source and artifact
identifiers, Windows and game versions, sanitized case and frame provenance,
and the named human acceptance outcome. Mark unavailable observations
`UNVERIFIED` with the failed or missing prerequisite.

### Baseline walkthrough preflight

On 2026-12-09 the existing Windows Sandbox guest (build `10.0.26100.0`)
reported the private app running, the consented replay mapped, and the mapped
installer matching the recorded SHA-256 for source `38fa81b7`. The existing
manifest-bound genuine-replay smoke receipt still reports a pass. The
sanitized guest preflight is stored locally with the earlier install receipt.

The human walkthrough showed a manual intel report changing the HUD
recommendation and a local session receipt at 2:16 with one intel report.
After the owner confirmed a normal app close and relaunch, Practice displayed
`No active drill yet`. **Active-drill continuity failed** on this artifact.
The post-relaunch receipt state, capture fallback interaction, voice
recognition, and independent comprehension remain unverified.

The packaged source selected a free port at startup and used origin-scoped
browser storage for Practice. The walkthrough did not record both ports.
Commit `712cc15` binds one exclusive loopback port and fails visibly on a
conflict. The developer host served two successive launches at the same
origin, rejected a second listener, and passed the focused desktop tests.
Existing profiles remain on disk. Recovery from historical dynamic origins
and packaged Windows persistence are still unverified.

The simplified HUD was exercised in a 1050 × 700 isolated browser. All
manual report buttons and End session & review were in view without scroll.
Reporting No natural changed the recommendation and the session receipt
recorded one intel report. At 390 CSS pixels, the Practice target and start
action were visible after choosing a generic fixture drill. This does not
carry target-environment or real-replay visual proof.

### Remediation candidate

- Exact clean source `46b71c6a52765e31dd93d9161637d9ff3a56c77d` passed 254
  tests with one opt-in skip. The private installer and portable ZIP were
  built with a manifest and matching recorded digests.
- The manifest-bound genuine replay smoke passed all checks against the
  installer. In an isolated Chromium profile, the same replay opened with
  an explicit reconstruction and the timeline disclosure took focus. The
  selected drill and one completed receipt survived restarting the local
  server and reloading Practice on the same origin. This exercised the real
  browser flow through the candidate source, with actual SC2 rendering
  unavailable in that run.
- The exact candidate's portable app launched from a guest-local copy in the
  existing offline Windows Sandbox with a separate profile. The candidate
  owned the loopback listener, reported parser readiness, and imported the
  consented genuine replay with identical stored bytes. Capture and voice
  reported explicit fallbacks. The original installation and walkthrough
  profile were preserved.
- Packaged WebView2 relaunch remains `UNVERIFIED`. The accessibility driver
  could not reach the replay-player picker, and the app exposed no WebView2
  debugging target. The installer, actual frame capture, fallback interaction
  and independent human acceptance remain open. Windows permits only one
  Sandbox guest at a time in this environment.

## Current Local Proof Record

On 2026-12-09 the correction ranking used a direct practice cue to break a
tie in recurrence evidence. In the isolated local Chromium replay flow, the
consented real replay rendered one supply-headroom recommendation with its
derived 0:40–0:50 evidence window. The timeline disclosure opened and received
focus. Recurrence was withheld without an eligible cohort, and the comparison
remained an illustrative reconstruction. This did not exercise actual SC2
frame capture or packaged Windows acceptance.

- Date: 2026-08-28
- Scope: active local checkout only
- Command: `.venv/bin/python -m pytest -q --disable-warnings`
- Result: `249 passed, 1 skipped, 100 warnings` in the current local reconciliation run. The skipped test requires an explicitly supplied genuine replay; the warnings are dependency deprecations and do not establish target-runtime failure.
- Non-claims: no Windows package, real microphone, real SC2 process, or provider was exercised by that local command.

## Private Windows Build Record

- Date: 2026-08-28 local / 2026-08-29 UTC
- Scope: private GitHub-hosted Windows build and downloaded artifact integrity only
- Workflow: `workflow_dispatch` run `33228464055`
- Source: branch `personal/v1.14.0-candidate`, commit `38fa81b7e35556eb02830195b98742560aabfe21`
- Result: protocol compatibility, JavaScript syntax, 249-test suite, PyInstaller bundle, NSIS installer, exact-SHA provenance, and artifact upload passed. The release-marking and tag-publication steps were skipped.
- Downloaded artifacts: installer SHA-256 `0558de59cae5e60f0e2484c1672ce04faa3996adc51c56a1a0cfa22d3e8619cd`; portable ZIP SHA-256 `64da7bec14013b9748cd2716c9d7690744544d30d344cd5d4836ab2ddf8c269e`; dependency inventory SHA-256 `b87d1ff5daadd8164c9b21c723fe589824deec16dd791cc9784d85e8222779b8`.
- Verdict: personal Windows artifacts are `BUILT` with matching provenance. Installation, launch, genuine-replay behavior, microphone, capture, and coaching value remain `UNVERIFIED`.
- Publication boundary: no tag, GitHub Release, or public/commercial launch was created or required.

## Control-Plane Proof Record

- Date: 2026-08-28
- Scope: evidence graph and dependency register controls only
- Commands:
  - `python3 scripts/check_project_state.py`
  - `.venv/bin/python -m pytest tests/test_project_state_control.py -q`
- Result: canonical state check passed with 20 capabilities, 4 blockers, and 1 NEXT proof event; the final full suite passed 249 tests with one intentionally skipped genuine-replay test.
- Non-claims: this validates graph/reference controls only. It does not prove clean Windows operation, replay capture, microphone behavior, player improvement, release availability, usage, or revenue.

## Evidence Required for External Truth

- Deployment: provider workflow/release receipt tied to exact commit and artifact checksum.
- Windows operation: clean-machine install, launch, replay, capture/voice result, and logs.
- Usage: consented product events or a named acceptance record.
- Outcome: defined baseline, post-use measurement, sample, and method.
- Commercial proof: outside the current personal-application scope; transaction evidence would be required only if that scope intentionally changes.
