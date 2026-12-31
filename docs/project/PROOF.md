# Proof Register

Verdicts apply only to the named claim and evidence boundary. Lifecycle state remains in [CAPABILITIES.md](CAPABILITIES.md).

## Public Windows release v1.15.0

[Windows run 52904639908](https://github.com/TOTALLYMAJOR/SC2-Master-Coach/actions/runs/52904639908)
built the owner-requested release from tag `v1.15.0` at
`5e758069dd320ed45637fd2891caeec996f9dbad`. GitHub published
[release 504930330](https://github.com/TOTALLYMAJOR/SC2-Master-Coach/releases/tag/v1.15.0)
on 2026-12-31 at 05:16:45 UTC. The Latest endpoint returned that release,
its notes and five assets. The tag build left main at `cebf856`. The
control integrity check still blocks the separate integration in PR #9.

All five public downloads matched the draft and the Actions files by
SHA-256. The manifest matched the commit, workflow run, dependency list,
installer and portable ZIP. The installer reports 1.15.0.0 and carries
all nine gold icon sizes. The ZIP passed CRC checks on 972 files. Its
108 static assets matched the tagged files after text line ending conversion.

| Windows download | SHA-256 |
| --- | --- |
| Setup.exe | `21509e2a9419cb6d23c636e14e31fbe97e37853702014d327378dee267eb3629` |
| Portable.zip | `0ceea42968fc6a126853f60d330dcb10b245f690b92ed1e56c8024f7dd553502` |

The clean source run passed 539 Python tests, 20 subtests and 58 JavaScript
tests. The eight guard tests passed. The tagged source passed all 15 checks
on a genuine local replay with each artifact matched to the build manifest.
This validates the source behavior and artifact identity separately.

The running desktop app held its fixed port. It stayed open. A separate
loopback service ran the tagged backend with the ZIP's UI in headless
Edge, with recording disabled. The short lesson switched to a saved
2,040-pair match. At 1:39.1 the observer showed a Probe hidden from
the player. At 3:16.7 the player could see a Zealot. Both comparison
clocks matched the selected time at six sampled points through 4:15.1.
The walkthrough exercised slow motion, keyboard stepping, marks and all
three lenses. It reported no page errors or external requests.

The public executables are unsigned. The new installer and native launch,
real game interruption, drive reconnection and unaided player acceptance
remain unverified in this release check. Preserve both data folders from
Settings and the previous installer for rollback. PROOF-NEXT-001 remains
the single next proof event.

## Public Windows release v1.14.0

On 2026-12-29 the owner requested a GitHub release. The recovery branch and
tag pointed to `cf59e130b01b3333b47b3ba7f31c5b8212f48917` at publication.
[Windows run 52551584110](https://github.com/TOTALLYMAJOR/SC2-Master-Coach/actions/runs/52551584110)
built the draft. After checksum review, [release 502604085](https://github.com/TOTALLYMAJOR/SC2-Master-Coach/releases/tag/v1.14.0)
was published at 15:34:50 UTC and read back as Latest. Main stayed at
`cebf856`. Its pull-request safeguards remain separate from this tag build.

The first local test run timed out exercising the pre-push hook. The
unchanged isolated suite then passed all eight guard tests. The complete
rerun passed 464 Python tests and 20 subtests with one optional real-replay
skip. All 26 JavaScript tests passed. No SC2 rendering was requested.

All five published downloads matched the Actions artifact by SHA-256.
The installer digest was `3e88002f312b3a006fcd31a6aadd41bd66899d44285ad1a5a8a61775bacd9d85`.
The portable ZIP digest was `59ffd3282e8d6f2223f622d14ad4b623cedcd9bdea7fa1693edfef5fc400bada`.
The ZIP passed CRC checks and contained the 104 tagged static assets,
including the 18-page public guide. The guide uses replay-data charts in
place of private frames. The package excludes the private example video.

This is distribution evidence only. Native startup, capture interruption,
playback through the result and player understanding remain open for the
published build. The desktop requires an extended second monitor.
[v1.13.0](https://github.com/TOTALLYMAJOR/SC2-Master-Coach/releases/tag/v1.13.0)
remains available for rollback with a matching backup.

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

## TEAM-26 crash recovery

2026-12-15. Local checkpoint on build 98745. 8 independent player-view matches yielded 159 eligible six-second forecasts. The frozen model got 126 correct (79.2%), with 8 missed losses and 25 false alarms. This includes the two earlier independent matches. Player Brier error was 0.133 versus 0.208 for hold alone. Sampling favored shorter matches from one player. Partial or misaligned captures were excluded. The target of 10 to 20 player-view matches remains open.

Two additional matches completed as full-vision diagnostics with 150 and 293 snapshots. The hold model scored 24/29 and 14/18 respectively. These runs used the observer controller directly before the CLI integration. Their metadata was labeled explicitly before scoring. Native player-view access violations persist. Neither disabling score and selection updates nor using a teammate prevented them. The cause remains unknown.

Use `python -m scripts.calibrate_battle REPLAY NEW_FOLDER --capture-player PID --independent --observer` to avoid the crashing player pass. Independent player runs also retry a disconnected session in observer mode. The validator rejects observer inputs. Only the offline audit changed. No desktop build, release or recommendation promotion. The full suite passed 393 tests with two skips before the final retry change. Both focused suites passed 26 tests after it.

## TEAM-25 independent validation

2026-12-15 | Local research, TESTED. The current audit reads the observed game loop after each step, advances only the remainder of a short step, and rejects terminal, stale, backward or overshooting observations. A synchronization error or PySC2 disconnect triggers one fresh rendered attempt in a separate directory. No frames are spliced. Rendering is the default for new captures.

The original training replay completed 626 scheduled samples through loop 28045, including both previously failing offsets. All 367 overlapping snapshots matched the previous capture on visible owned unit tags, types and positions rounded to three decimals. The previously inspected loss at loop 22063 was present in the tracker and visible in the preceding sample. This replay was used only for synchronization and the original frozen fit. Its new samples did not enter independent scoring. The cause of the earlier clock mismatch remains uncertain.

### Independent test results

Two distinct 3v3 matches from the same Protoss player completed all eligible samples. One used raw capture and one used rendered capture. Two additional matches were excluded after repeated native SC2 access violations and socket disconnects. This creates a possible selection bias. No data from interrupted runs contributed to scores.

| Test | Scheduled | Contact episodes | Predictions | Recorded losses | Correct | Missed | False alarms | Brier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 205 | 3 | 10 | 2 | 10 | 0 | 0 | 0.046 |
| B | 445 | 9 | 20 | 9 | 18 | 1 | 1 | 0.143 |
| Pooled | 650 | 12 | 30 | 11 | 28 | 1 | 1 | 0.110 |

Of 650 snapshots, 538 lacked eligible contact, 55 overlapped a previous horizon and 27 were unsupported. Each prediction concerns one selected ground unit or structure within six seconds. Tracker owner, tag and death loop were checked for every label. No sampled visible owned unit persisted beyond its recorded death. Both errors involved Stalkers in B. Focused targeting caught the missed loss but raised additional false alarms.

The training set stayed at 30 examples with six deaths. Frozen risks at a 0.5 threshold gave 90.9% precision and recall. Hold alone also got 28/30 with lower Brier error (0.067). Focused targeting got 26/30 (0.133). Predicting survival got 19/30 (0.367), and constant training prevalence scored 0.260. These are correlated observations within two matches. They do not establish counterfactual outcomes, general accuracy or improved recommendations.

Run `python -m scripts.calibrate_battle REPLAY NEW_FOLDER --capture-player PID --independent` per test replay and `python -m scripts.validate_matches TRAIN TEST_A TEST_B` against the frozen training audit. The latter checks distinct replay digests, schedule coverage, original training risk arithmetic and absence of test fitting or filtering. Legacy training uses its metadata digest. Keep local files private. The Python suite passed 391 tests with two skips (filesystem links and optional replay fixture). Next research work is to isolate the native crashes and replicate on more players before changing advice.

## TEAM-24 calibration

2026-12-15. Research-only audit of a single local 3v3 replay. The initial SC2 pass stopped on a loop mismatch after 367 aligned two-second snapshots through loop 16442. The verified prefix included 208 snapshots without contact and 112 overlapping or too close to the preceding prediction. That left 47 forecasts across 10 contact episodes. No previously reviewed warning fell in this prefix.

Each sample selects the closest completed, visible ground unit of the selected player within eight map units of a visible enemy with a ground attack or a flying Locust. Non-overlapping six-second windows predict a tracker death of that unit. A gap over 12 seconds starts a new episode. The two simulation policies retain the initial target or prefer the selected unit. Fit a death rate per pair of binary forecasts using only the first six episodes (30 forecasts, six deaths). Add two pseudo-observations at the training prevalence, also used for unseen pairs. A risk of at least 50% predicts death.

### Chronological holdout

A retry yielded loop 15846 instead of 16397 and was rejected before merging. Every forecast label was independently matched to the original tracker. Agreement on loop numbers alone cannot rule out simulation drift. The 370 passing tests (two skips, 100 warnings) include checks for target eligibility, scoring and partition isolation. The skips concern filesystem link permissions and an optional external replay fixture. No lifecycle promotion or change to the next proof event.

Four later episodes, 17 predictions, seven deaths. Lower Brier scores indicate lower mean squared probability error. Hard predictions are scored as 0 or 1.

| Model | Correct | Deaths caught | False alarms | Brier |
| --- | ---: | ---: | ---: | ---: |
| Always survives | 10/17 | 0/7 | 0 | 0.412 |
| Training death rate (20%) | 10/17 | 0/7 | 0 | 0.287 |
| Hold | 13/17 | 7/7 | 4 | 0.235 |
| Focus fire | 11/17 | 7/7 | 6 | 0.353 |
| Calibrated | 13/17 | 7/7 | 4 | 0.158 |

Precision for the calibrated model was 7/11. The classification matched hold, with lower probability error on this small split. Twelve of 17 forecasts came from one episode and 15 selected buildings. These are correlated observations from one match and a single player. This measures factual loss prediction under model assumptions, not whether a different action would have saved a unit. No recommendation expansion or production calibration.

### Reproduce locally

Run `python -m scripts.calibrate_battle REPLAY PRIVATE_FOLDER --capture-player PID --rate 22.4` from the checkout with the compatible SC2 runtime. Supply the actual game rate and a fresh private folder outside source control. Pass `--exclude-loop LOOP` for each previously studied event. Rerun without the capture flag against the same folder to score recorded snapshots. The digest check binds each dataset to its replay. Keep telemetry and per-unit outputs local.

## TEAM-23 battle simulation

2026-12-15. Clip cache v7. Six-second local direct-fire scenarios use up to 48 visible units within 12 map units. Alternatives vary the selected unit's route, enemy target priority and eligible support. Ground pursuit stops at blocked terrain. Hits resolve together after targeting. Base damage, attribute bonuses, armor, shields and cooldowns are modeled. No spell, projectile, upgrade-damage, collision or spawning simulation. Flying Locusts attempt to land at 0.75 seconds.

Reparsed a private replay against stored SC2 player observations, grid and build data. The earlier warning lacked a visible modeled attack. The later snapshot contained 35 participants. Standard targeting left the Probe intact against an observed loss at 1.12 seconds. Focus fire produced a loss at 1.16 seconds holding and 2.86 seconds pulling back. The close timing in one scenario is not forecast validation. Headless Edge checked both warnings, 350 frame bindings, toggle, playback and responsive widths. The suite passed 367 tests with 100 warnings and two skips for link permissions and an optional replay fixture. No fresh installer verification or owner acceptance. Existing lifecycle, blockers and NEXT proof unchanged.

## TEAM-22 counterfactual combat

2026-12-15. Clip cache v6. Compare unique personal enemy-attributed losses within 12 map units and 10 seconds of the first loss. Require a completed, visible owner, type and tag match for potential savings. Allow 0.5 seconds to react. Reject ground pullbacks ending inside visible ground attack range. Support requires an additional second to intervene against the same opponent within six units of the initial loss. Compare scenarios separately. These timing and exposure checks cannot prove a kill prevented, income recovered or a change to match outcome.

Reparsed a local replay and used saved SC2 unit data, pathing and player observations. Eight Probes and one Gateway cost 550 minerals and zero gas. Eight of nine units matched each warning snapshot. Pullback ceilings were five and four Probes respectively. Both support options counted the same Gateway. Edge checked 350 frames, controls, both estimates and responsive layouts. Python suite passed 363 tests, with 100 warnings and two skips for filesystem link permission and an optional replay fixture. Fresh installation, actual counterfactual survival and owner acceptance remain unverified. Registered lifecycle, blockers and NEXT proof unchanged.

## TEAM-21 spatial responses

2026-12-15. Clip cache v5. At each warning jump, match the selected ground unit by owner and tracker tag. Search eight-way SC2 pathing cells with no blocked diagonal cuts. Compare a short pullback gaining four units of clearance from the visible enemy sample with direct air travel and ground travel within 32 pathing units. Base speed uses 16 simulation loops per second, converted to the clip clock. Support is a modeled arrival at the starting position. It does not establish attack range, readiness, reaction time, buffs, dynamic collisions, enemy response or survival.

A local SC2 player pass sampled the map, units and build data at the warning loops. The earlier frame placed 163 of 167 mobile friendly ground units on walkable cells compared with 68 using reversed rows. The selected Probe matched both samples. With 3.12 seconds to its recorded loss, a 4.7-unit route took an estimated 1.19 seconds. With 1.12 seconds remaining the estimate was 1.30 seconds. Carrier and allied Zergling travel estimates were 6.24 and 7.61 seconds. Damage onset remains unknown.

Python suite passed 359 tests with 100 warnings. Two skipped for filesystem link permission and the optional replay fixture. The local Edge viewer paired the new snapshot estimates with the previously captured 350 frames. Both jumps, route clearing, timing, keyboard controls and narrow layouts passed. The private replay and diagnostic files remain outside Git. No new installer run or owner acceptance. Lifecycle, registered blockers and NEXT proof unchanged.

## TEAM-20 decision windows

2026-12-15. Cache v4. Estimate scout, reposition and retreat windows using one-second bands ending 6, 3 and 1 seconds before the first personal enemy-attributed loss in a clip. Require an on-camera estimate within 12 world units of the loss and matching enemy owner. This is retrospective. The unit need not be the killer. Engagement onset, available routes and the last safe instant remain unknown.

Local Ujari replay parse placed the first Probe loss at loop 22063. Saved team-visible observations supported reposition at 21993 and retreat at 22038. Scout withheld. Isolated Edge viewer using the production module and saved data checked 350 frame bindings, both jumps, keyboard stepping, toggle, playback and widths 320/390/1280. Synthetic tests cover all three leads and exclusions. Python suite 353 passed, 2 skipped (link privilege and optional real replay smoke fixture), 100 warnings. No fresh installed-app capture or owner acceptance. Registered blockers and NEXT proof unchanged.

## TEAM-19 clip coaching

2026-12-15. Local SC2 Ujari diagnostic captured 350 paired frames with separate player and observer observations at loops 21744 to 22720. Reprocessed saved JPEG channel bytes and raw unit samples through the updated render passes. This was a diagnostic replay of captured data, not a fresh in-app capture on the final code. Raw lossless player sample decoded identically via clip and still functions. BGR correction restored blue player markings. Old still and clip cache keys retired. Exact case and replay files stay outside Git.

65 observer-only stationary cues, 47 visible moving cues and 117 visible stationary cues. At 22080 a burrowed Swarm Host near the upper left suggested a detection check. Movement while hidden covered synthetically only. Locations approximate at default camera settings. Visibility cannot establish attention. Headless Edge loaded the corrected local viewer, sought by keyboard, played, paused and jumped back. The overlay was still pending at that checkpoint. Python tests 347 passed, 2 skipped (filesystem link permission and optional replay fixture), 100 warnings. No installer or owner acceptance claim. Existing blockers and next proof remain unchanged.

2026-12-15 SVG follow-up. The local Ujari viewer ran the production clip module with saved paired frames and cue JSON substituted for the capture API. Headless Edge checked all 350 image filenames, ring counts, coordinates and question text against loop keys. At 22080 the observer-only ring covers the burrowed Swarm Host group. Visible movement tracked across frames 81 and 90. The Locust area at 180 is approximate. Playback, seek, jump and toggle passed. Independent keyboard and layout checks at 320, 390 and 1280 CSS pixels found no horizontal overflow. This checks presentation against the stored data. Fresh capture via the installed app and owner acceptance remain unverified.

## TEAM-18 independent passes

Working tree on 44b4617, 2026-12-15. CAP-012 uses a selected-player replay with fog and a separate observer replay with fog disabled for TEAM-17 clips. Both follow the last recorded camera center strictly before the sampled game loop. The player pass stages lossless frames locally. The observer pass pairs them by exact loop. Cache version 2 prevents reuse of old single-pass clips. Standalone still capture remains separate.

Python suite 344 passed, 100 warnings. Two skips required filesystem-link privileges and an optional smoke fixture. A local camera jump recorded at loop 1173 took effect in player telemetry at 1174. Prior capture telemetry matched the corrected rule for all 350 samples. On the authorized local replay, build 98745, the new renderer produced 350 pairs at 8 fps over loops 21744 through 22720. All 350 simulation loop IDs matched between passes. Player telemetry agreed with recorded coordinates for all samples, including 29 changes. Phase correlation of cropped luminance edges peaked at zero horizontal and vertical displacement in every pair. In a separate fixed-camera control at loop 1200 the observer revealed a Hatchery and workers hidden from the player. The control used a deliberately chosen position, outside the recorded player camera path.

This evidence applies to the tested replay and runtime. It does not demonstrate original HUD or zoom reproduction, every replay build, installer behavior or owner acceptance. No change to the registered lifecycle state, blockers or NEXT proof.

## TEAM-17 clips

2026-12-15 on 44b4617, local working tree. Replay Autopsy requests each deduplicated qualifying 3v3 window in sequence. The server rechecks case identity and derives the interval. Local rendering samples at 8 fps and pairs two 640 by 360 RGB observations at the same simulation loop before publishing a JPEG sequence. Recorded camera centers do not recover original HUD, pitch, zoom or desktop footage. Tracker timestamps use whole seconds. Missing camera, build or map support may prevent capture. Replay edges can shorten the lead or tail.

The authorized local replay yielded four windows and 2,072 recorded camera centers without starting SC2. Python suite 340 passed, 100 warnings, two skipped for filesystem link permissions and an unset optional replay fixture. Simulated controller tests covered timing drift and RGB pairing. Local route tests checked selection changes, cache reuse, frame retrieval and rendering failure. Edge used synthetic frames for keyboard expansion, playback, pause, scrubbing, event jump, mobile width and reload. The first browser probe used a blocked evaluation method. The rerun used accessible controls without changing security settings.

Real SC2 visual output, camera alignment, fog differences, rendering cost, packaged operation and owner acceptance remain UNVERIFIED. Check the first completed pair on an installed exact build and compare the same loop against replay playback before relying on it.

## TEAM-16 weekly training

2026-12-15, working tree on 44b4617. Performance summarizes matching reports through the displayed case for the local Monday–Sunday week. The first weekly attempt anchors the check. Before that attempt, unresolved prior setbacks take precedence over the current recommendation. Two misses qualify a setback and two consecutive completions clear it. Only reports for that focus count. Missing or missed checks break the streak. Two consecutive completions suggest a different available priority or maintenance. Tracking stays explicit and saved objectives remain locked.

Seven Node tests passed for attribution, local date boundaries, rollover, prior setbacks, missing reports, retries and advancement. Synthetic Edge flow used five games with a fixed clock. Changing an unknown report to completed yielded two consecutive completions, survived reload and allowed keyboard access and mobile navigation back to Replay Autopsy. The weekly goal measures reported checks. Actual practice, effectiveness and packaged behavior remain unverified.

## TEAM-15 longitudinal report

Local working tree on 44b4617. Performance pairs each tracked objective with the immediately following comparable replay through the dashboard game. Completed divided by completed plus missed gives the reported rate. Unknown responses break that objective's completion streak. Two misses flag a recurring setback. Two consecutive completed attempts on the same objective show sustained reported progress. Priorities favor unresolved repeated misses, then recent misses. Player reports cannot establish gameplay impact. Storage remains capped at 100 tracked objectives. The timeline shows the latest 20 follow-ups with all paired results in the table.

Eleven focused API tests passed, including nine comparable games alongside an unchanged eight-game trend. Three Node tests passed for attribution, ordering, rates and streaks. Synthetic Edge checks showed 33% rising to 50% after a report, persistence after reload and a four-row table at 390 pixels. The first navigation check timed out on the latest row. After adding the dashboard case ID fallback, the rerun verified the latest link and opened the corresponding Replay Autopsy. Human and packaged acceptance remain open.

## TEAM-14 scorecard

Local working tree on 44b4617. Tracking saves up to 100 objective snapshots in browser storage. A later matching case can show an earlier tracked check, including retrospective comparisons. Matching uses the immediate prior compatible case, selected player and play time. This cannot establish that the objective was practiced before the game. A repeated measured cue initially retains the check. Reported misses retry, completion returns to ranked advice and uncertainty leaves accomplishment unconfirmed. Tracking the new objective locks its previous report.

38 replay tests and eight focused API tests passed. Synthetic Edge flow checked tracking, missed and completed reports, persistence across Performance and Replay Autopsy, and narrow layout. A subsequent Node check exercised repeated economy and teamwork cues, changing answers, uncertainty and locking. Human benefit, installation and gameplay remain unverified.

## TEAM-13 one objective

Local working tree on 44b4617. The selected player's current recurring economic correction takes precedence over an actionable teamwork drill, then a composition review (one type accounts for at least 75% of four or more army losses in a ranked window), engagement review (three or more losses), a single opening correction and a baseline. This order is a heuristic. The success check is a prompt for the player. Loss composition cannot establish the full army mix or explain a defeat.

Python suite 330 passed, two skipped, 100 warnings. Synthetic tests exercised all four domains, baseline, player selection and conflicting signals. Headless Edge at 1280 and 390 pixels confirmed one visible objective in each primary panel, the same economic title after keyboard navigation and reload, success checks and page width. Packaged behavior and player benefit remain unverified.

## TEAM-12 adaptive teamwork

Local working tree on 44b4617, 2026-12-14. Performance recomputes a suggested drill from up to eight comparable matches. The second occurrence starts a focus. Simultaneous qualifying cues prefer split, timing, then isolation. A missing opportunity interrupts the streak. Two consecutive eligible games without the cue trigger review. The next suggestion requires recurrence and a hit in the latest game.

Independent eight-match API test covered start, interrupted progress, relapse and advancement. Headless Edge with five synthetic games at 1280 and 390 pixels showed the switch from isolation to attack timing, keyboard history expansion, missing evidence and correct replay navigation. Python suite 325 passed, two skipped, 100 warnings. These observations do not establish drill adherence, player improvement or packaged behavior.

## TEAM-11 cross-game teamwork

2026-12-14, local changes on 44b4617. Performance ranks repeated possible isolation, split fighting and delayed nearby allied kills by matching games in the last eight comparable reports. Split fighting requires possible isolation, a personal kill and an allied kill over 50 units from the first casualty. Timing review requires a personal loss and first nearby allied kill at least ten tracker seconds after the exchange starts. These are review thresholds, not validated measures of coordination.

Python suite 324 passed, two skipped, 100 warnings. A synthetic case API test checked two matching games around one missing combat record. Headless Edge checked three recurring cues, keyboard expansion, width and links to both synthetic cases at 1280 and 390 pixels. Human benefit and packaged behavior remain unverified.

## TEAM-10 team coordination

2026-12-14, local changes on 44b4617. Replay Autopsy ranks exchanges by personal casualty events (kills and losses, minimum two) within 25 map units of the first casualty and 20 tracker seconds. Each personal event contributes to one ranked group. The same interval can contain nearby allied kills or losses and separate activity over 50 units away. The middle distance stays unclassified. Missing streams withhold analysis and missing positions in the interval suppress possible isolation. A reinforcement observation requires an army unit born since the start with a unique matching tag and owner credited for a nearby kill within 60 tracker seconds after the exchange.

The local Python suite passed 323 tests with 100 warnings. Two skipped checks required filesystem link support and an optional genuine replay configuration. Synthetic API tests cover win, loss and unknown results, incomplete evidence, ambiguous tags and time and distance boundaries. Headless Edge exercised synthetic cases at 1280 and 390 pixels, keyboard focus, disclosure controls, reload and page width. The authorized local replay returned three windows. In tracker seconds 1380–1399 the selected player lost 22 units, with 11 allied kills and four allied losses elsewhere and no nearby allied casualties or credited kills. No reinforcement link was found in the three windows.

Locations describe deaths. They do not establish ally presence, attack orders, vision, exact arrival, responsibility or the cause of a loss. Gameplay, packaged behavior and player benefit remain UNVERIFIED. CAP-001 retains its lifecycle state and existing next proof.

## TEAM-09 postgame review

2026-12-14, working tree based on 44b4617. The pinned suite returned 311 passed, 100 warnings and two skips (filesystem links unavailable and the separate optional replay smoke unset). Synthetic parser and API checks covered friendly fire, attribution, late events, recovery, unknown and conflicting outcomes, absent tracker data and short games. Headless Edge exercised the report jump, keyboard disclosure and reload at 1280 and 390 pixels. The synthetic confirmed defeat and neutral review were labeled separately.

A fresh, isolated parse of the authorized private replay verified the neutral path and late-game tracker coverage. Its outcome was unknown. This is not confirmation of the defeat path on a real match. No replay file was added to the repository or installer.

The report ranks up to three groups of at least two personal opponent-attributed losses in 20 tracker seconds by count, then earliest occurrence. It flags locations more than 25 map units from the first loss. Before and recovery readings must be within 15 tracker seconds of their reference points. Production uses up to 60 tracker seconds on each side. These are review heuristics. Unit births and casualties can miss morphs and unsupported types, concurrent fights can overlap, and match times derived from clock ratios are approximate. No trade valuation, team blame, causal diagnosis, deployment or player benefit is established. Existing blockers and the next proof event are unchanged.

## TEAM-08 Performance dashboard

2026-12-14, working tree based on 44b4617. Pinned suite returned 301 passed, 100 warnings and two skips (filesystem links unavailable and opt-in genuine replay unset). The API fixtures checked selection, play order, ties, missing observations and an eight-game chart with a longer underlying history. JavaScript syntax and whitespace checks passed.

Headless Edge used isolated synthetic cases. The empty library offered import. Five games showed three worker plateaus followed by two absences, three mineral bank observations and no supply measurements. All three SVG text equivalents matched the table. The log contained the source and four follow-ups. Keyboard review returned to Practice and opened the suggested replay after reload. Desktop and phone captures were reviewed. The mobile table was adjusted to keep words intact. Page widths from 360 to 1440 pixels were sampled.

Local screenshots are in output/personal-windows-candidate/team-qa/perf.png and perf-mobile.png. No installer rebuild, playtesting, genuine multi-game validation, owner visual acceptance or outcome claim. CAP-001 and CAP-016 remain TESTED. Blockers and the next proof event are unchanged.

## TEAM-07 training plan

2026-12-14, working tree based on 44b4617. The pinned suite returned 299 passed, 100 warnings and two skips (filesystem links unavailable and optional genuine replay smoke unset). Node assertions covered five stages, duplicates, invalid receipts and tied times. API checks confirmed a competing issue in 2/5 games did not trigger a switch, 3/5 qualified, and changing the selected player invalidated the suggestion.

Headless Edge at 390px walked five synthetic games. A worker plateau prompted repetition and then a narrower drill. Two subsequent comparable games without a plateau opened review of a recurring mineral bank. Reload preserved the worker drill. Following the suggestion and explicitly selecting the new target started the mineral drill with fresh progress. No horizontal overflow was observed at this width.

Two consecutive absences are a review heuristic. The plan uses evaluated follow-ups for this drill. Mastery, player benefit and packaged acceptance remain unverified. No lifecycle promotion, blocker change or next proof change.

## TEAM-06 cross-game coaching

2026-12-14, local working tree based on 44b4617. The pinned tests directory returned 296 passed, 100 warnings and two skips (filesystem link unavailable and optional real replay smoke unset). Four new API tests cover chronological selection, team swaps, incompatible cases, missing measurements, conflicting timestamps and priority changes. An earlier recurring plateau outranked a new mineral bank. When the plateau was absent and the bank repeated, the bank became the target.

Headless Edge at 390px used three isolated synthetic cases after first-run dismissal. Keyboard navigation opened the timeline with no comparison, then a 2/2 plateau and then 2/3 with the plateau absent in the latest game. The second game's target persisted through Practice reload. The comparison fit the viewport. A single authorized local team analysis separately produced a calculated index. No private game was used to simulate a second observation.

History searches the 100 recent cases for distinct, strictly earlier games. Each signal requires at least two appearances in at least half of its measurable games to count as recurring. Ambiguous previous observations are withheld. Display names are player reports and can collide across accounts. Genuine matched-history validation, packaged checks and coaching outcomes remain UNVERIFIED. No promotion or change to the next proof event.

## TEAM-05 opening comparison

2026-12-13, local working tree based on 44b4617. The pinned environment ran the tests directory with 292 passed, 100 warnings and two skips (filesystem link unavailable and opt-in replay unset). Independent fixtures cover ordered starts by player and race, same-side timing pairs, intervening shortfalls and missing readings. The replay route passed Node syntax checking.

An isolated fresh 3v3 import in headless Edge showed a Forge at 0:58 followed by a Photon Cannon at 2:48, with opening structures 24 seconds apart on one side and 3 seconds on the other. The 30-second threshold is a display heuristic. The report shows observed starts only. Keyboard navigation opened the comparison at 390px without page overflow. At 780px the expanded report showed both teams and all six builders. The selected drill retained its recovery time and construction context after reload.

The 3:40 sample left 265 minerals after a hypothetical 50-mineral reserve. The comparison used a later reading of 335 minerals at 4:10. This arithmetic assumes unchanged other spending and does not establish actual production availability, additional income or a better outcome.

Separately, running the opt-in genuine replay smoke with this team game failed its 1v1, participant, dense stats and application identity checks. Parser, enrichment and case integrity checks passed. This is outside the 1v1 acceptance case. No change to that gate, packaged proof, live coaching authority or player acceptance.

## TEAM-04 worker recovery

On 2026-12-13 the working tree based on `44b4617` passed 289 tests with 100 warnings. The host filesystem link and optional genuine replay smoke test skipped. The independent Master Intel run passed 42 tests after reproducing and correcting a fallback that could offer a drill for an invalid roster or digest. Both changed route modules passed Node syntax checks.

In a separate isolated fresh import of the consented 3v3 replay, automated Edge checks confirmed a selected-player loss, later training command and later birth on the tracker clock. The budget scenario matched the observed sample and showed the remaining minerals and supply. The construction summary separated the player, allies and opponents. Keyboard activation saved the timed drill, including its recovery explanation, through reload. Checked at 390 CSS pixels and inspected the expanded team summary at 780 CSS pixels. The replay and captures stayed outside Git.

The events cannot link a particular order to a birth or prove idle time. Reserving resources does not simulate build feasibility, production queues or the match outcome. Team construction is retrospective evidence. The changed code has no new installer, playtest or owner acceptance.

## TEAM-03 opening timeline

On 2026-12-13 the working tree based on `44b4617` passed the focused parser and timeline checks and the full tests directory (284 passed, 2 skipped for the filesystem link and opt-in smoke check). The local check used a fresh isolated parse of the authorized 3v3 replay. Edge opened Event timeline by keyboard at 390 CSS pixels. The selected player's worker death appeared beside same-second economy samples. A simulated older response without the new records displayed the missing-evidence explanation. These checks do not establish the cause of a plateau or player improvement. The installer remains unchanged.

## TEAM-02 comparison

Opening context, 2026-12-13. The working tree passed 282 tests. The host filesystem link and opt-in real replay smoke checks skipped. Pytest covered worker count, mineral bank, fractional supply and gaps in observed data. A separate automated Edge check opened the authorized isolated case at 390 CSS pixels. The worker recommendation displayed the preceding and opening readings, and its explanation survived saving and reloading Practice. The test establishes display and persistence only. Gameplay, cause and effectiveness remain unverified.

Recent recommendations, 2026-12-13. The working tree passed 281 tests with two skips (filesystem link and opt-in genuine replay smoke). Node under pytest checked the three-game limit, duplicate and unrelated observations, repeated and absent patterns, and mixed outcomes for the active drill. After a navigation timeout, an automated Edge check opened the isolated source case directly. One simulated follow-up showed timing details. After a second simulated observation and reload, Practice showed a plateau in one of two games and suggested comparing the openings. The card fit at 390 CSS pixels. No gameplay or real multi-game outcome was evaluated.

Mismatch recovery, 2026-12-13. The regression test first returned a generic map warning. It now covers both values, mode, lineup differences, duplicate content, missing evidence, and the player and source actions. In Edge at 390 CSS pixels, a simulated later match with a different player selected produced zero practice observations. Keyboard activation opened the roster and focused the selected player. Correcting the selection restored the comparison in Practice after reload. After an initial navigation timeout, the isolated Edge check used the direct replay route. Keyboard activation of Open original replay returned to the source case after a simulated source selection mismatch. Practice still counted zero observations.

Selection recovery, 2026-12-13. The saved comparison originally remained visible after changing players. The regression test now checks both replay selections, missing selections, reload and restoration. In headless Edge at 390 CSS pixels, keyboard selection of a different player in the simulated follow-up hid the result after reload. Returning to the original player restored it after reload. The browser uses its last known selections and refreshes them when opening the corresponding six-player reports. Changes made in another profile can remain unknown until the reports reopen.

On 2026-12-13 the working tree based on `44b4617` passed 280 tests under `python -m pytest -q tests`. The host link check and opt-in real replay smoke test skipped. Node syntax checks passed for the three changed JavaScript modules. The regression test compares distinct windows and exercises player, chronology, digest, lineup and coverage guards.

Headless Edge used an isolated authorized local case and a simulated later API response with team numbers reversed and roster order changed. Replay and Practice showed the same comparison after reload at 390 CSS pixels. This verifies the interface with simulated follow-up data only. Display names cannot authenticate accounts. No installer rebuild, genuine second match, owner acceptance or improvement claim.

## Personal 3v3 economy review on 44b4617

On 2026-12-13 the private Windows build checkout at `44b46175814817cba884daa1431a047e0e810d5e` passed JavaScript syntax checks and `python -m pytest -q` with the genuine replay opt-in enabled (281 passed, 100 warnings).

The owner-authorized team replay and a private copy of its older saved case both returned a personal worker check at 3:40 and 4:50. Eight tracker samples in that interval showed 15 workers, followed by 16 at 5:00. This establishes a flat count. Production pauses, losses and intent require further evidence. No stored case migration is required.

Local Edge displayed both team lineups and the selected player's tracker sample. Keyboard activation saved the drill. Practice retained it on reload and offered a later 3v3 import. At 390 CSS pixels the document fit the viewport. The navigation strip scrolls separately. The full team coaching experience, actual frames, strategic conclusions and better player outcomes remain outside this proof.

### Installed 3v3 walkthrough

The installer in `output/Windows-44b4617/` had SHA-256 `83ccfc5f399777dd549cba0970a8bcac9ff6645d0d66d5053c08d9109c853a0f`. The package manifest matched all three artifacts. The portable ZIP passed integrity testing. The separate opt-in 1v1 smoke passed with exact artifact identity.

On 2026-12-13 a fresh offline Windows Sandbox 10.0.26100.0 with WebView2 present verified the installer hash, installed both shortcuts, launched the packaged parser and persisted the team replay with matching bytes. Windows UI Automation selected the player and checked the lineup, reconstruction label, 3:40 tracker sample, worker-growth drill and next 3v3 import action. The driver confirmed the normal close dialog and recorded exit 0. Practice retained the target and import action after relaunch. Local evidence lives in `output/personal-windows-candidate/guest-evidence-44b4617/` and `team-qa/duel.json` under the same candidate root. Owner installation, a second comparable team replay and human acceptance remain unverified. No lifecycle promotion.

## Windows continuity on 306cc86

On 2026-12-13 the isolated checkout at `306cc860aa7e93f5ecf31cea4a25a997089fdebd` produced a private Windows installer and portable ZIP. Installer SHA-256 was `46a4852a293b9ace0eba73142c72830676a6727c9b4e4a3677912bbf3a9028e2`. The manifest, hashes and dependency inventory are in local `output/Windows-306cc86/`.

- Python 3.12.10 ran `python -m pytest -q --disable-warnings --junitxml=<local report>` with the consented replay enabled. All 264 tests passed with 100 warnings. All 105 ledger test references matched passing file and test names. These dates cover local tests only.
- `scripts/real_replay_smoke.py` passed with the exact installer and manifest, pinned parser, observed patch 5.0.17.98745, five-minute sampling and case integrity.
- A fresh offline Windows Sandbox 10.0.26100.0 with WebView2 present checked the installer hash, installed both shortcuts and persisted identical replay bytes. Master Intel showed reconstruction and the 0:40 tracker sample. The selected target was `Protect supply headroom for five minutes`.
- The initial driver could not establish the exit code. A second check missed the confirmation dialog. Resolving the installed window's active popup identified its OK button. A repeat Guided Execution session recorded one manual intel report. Normal close with confirmation exited 0. After relaunch, Practice displayed the same drill and the same Dec 13, 2:35 AM receipt. The earlier 2:34 AM receipt was distinguishable.
- Local evidence under `output/personal-windows-candidate/guest-evidence-306cc86/` includes `results.xml`, `exact-smoke.json`, `install-smoke.json`, `packaged-ui-acceptance.json`, `repeat.json` and `continuity.json`. Preserve the failed attempts alongside the successful repeat.
- Voice readiness was reported. Microphone recognition, actual SC2 frames, missing-WebView2 installation and human comprehension remain unverified. BLK-001 stays open. No lifecycle promotion.

## Main and recovery release controls

GitHub readback on 2026-12-27 UTC supersedes the earlier pending main status
for GOV-01. PR #7 merged at da586c3 before #5 at cebf856. Main's strict
ruleset 30618686 requires SC2 Domain Laws and SC2 control integrity. On closed
proof PR #8, 264e9de and 4ff53fa failed integrity, 31dc1ad failed Domain Laws,
and both passed at ee631bd. The classic protection endpoint alone missed
the ruleset. This evidence does not certify a later workflow change.

The local integration of cebf856 into 9e56021 initially lost the
draft, provenance and module checks. Three contract failures reproduced this.
Two additional failures came from missing pywebview in the default interpreter.
The reconciled working workflow retains main's read-only build, isolated
write jobs and push-only version-tag condition. It restores the application
version check, JS parsing, manifest, checksums and draft creation. All 42
release, desktop, architecture, shadow and project tests passed locally in
the Windows build environment. No publication or hosted qualification of
the changed workflow is claimed. The four-file staged tree
`58a294cd9325e3c170f18909289e214ec32bc467` also passed those 42 tests
in an isolated export. The checker from main accepted its own control
objects and rejected the candidate's changed windows-release.yml.

The owner separately approved that local repair and a temporary review.
Merge `1b0d0d1` has the tested tree and the two expected parents. The
temporary review was restored. The owner then approved requalification of
this recovery checkout and branch for the merged workflows. Only its
registered control fingerprint and the corresponding registry digest in
the Windows handler changed. The matching checkout reached the native
gate. Nine negative checks rejected another checkout, another branch,
old or altered workflows, a staged control edit, a failed index check,
detached HEAD, an unrecognized target and a mismatched hook. The eight
native rejection and hook tests passed. No push or publication followed.

## Per-replay video lessons

### VL-6 everyday replay workflow

Local Windows work on `recovery/wsl/sc2-master-coach`, based on `884840f`
with VL-5 retained. Evidence collected 2026-12-30. The public v1.14.0
downloads have different behavior. No lifecycle promotion is implied.

- **Recording and interruption (VL-6A).** A real 4:17 PvP replay produced
  2,040 synchronized player and observer pairs at 8 fps on the pinned D:
  volume. The SC2 result at loop 5,715 ended playback at 4:15.1.
  The archive clock continues past that result. Controlled pauses retained
  136 player frames across a fresh process and later 125 observer frames.
  All final pairs passed their digest and decode checks. The Windows guard
  also stopped a real short capture when a harmless test process was
  registered as a game. Capture continued after ten clear seconds. The
  controlled process and window observations cannot establish uninterrupted
  play for every game, driver or hot unplug.
- **Library (VL-6B).** Of 43 local imports, 15 already identified a player.
  Saved short videos rose from two to 14. A saved-only read checked player
  binding and decoded 2,478 paired images. One 69:23 custom game lacked the
  local map. Its full data timeline worked without starting a capture.
  Three reports needed a player choice. All 25 earlier reports rebuilt
  with backups on disposable copies. Their originals were left alone.
  A real file import queued nothing before player selection and one short
  lesson afterwards. Reloading kept one job. Stopping the request removed
  it from the durable queue. Both kinds of cancellation were exercised.
- **Coach Lens and activity (VL-6C).** Local Edge opened the saved match,
  sought to six positions through the result and played at both speeds.
  Economy pointed to 0:28.5. Attention showed an observer-only Probe at
  1:39.1 and Positioning a visible Zealot at 3:16.7. Switching views
  preserved time. The selected player's match average stayed at 89 APM
  while the trailing 15 seconds changed from five actions at 0:28.5 to
  twelve at 3:07.7. Recent rate excludes camera movement. Neither number
  measures the quality of a decision.
- **Local comparisons (VL-6D).** Two matching 3v3 replays showed 26 versus
  22 workers at tracker time 5:00. An incompatible 1v1 was withheld.
  Both saved player choices were unchanged. This checks a local comparison,
  without resolving expert identity or benchmark validation (BLK-002/003).
- **Practice (VL-6E).** In an isolated session the saved Pylon reminder
  appeared at game time 0:28.5. A manual No natural report took priority.
  Reload restored a paused, approximate clock. Controlled later-game
  fixtures compared the same first qualifying interval even when another
  issue ranked first. These checks cannot demonstrate personal improvement
  or repeated use (BLK-004).
- **Help and acceptance (VL-6F).** Help paused video, opened contextually
  and preserved the cursor. Its 17 topics shared one source with an offline
  18-page PDF. Verify the exact packaged bytes on a clean supported Windows
  machine. Keep the private recordings, local receipts and personal answers
  outside Git. BLK-001 remains open and PROOF-NEXT-001 remains the only NEXT
  event. Ask the player to explain the drill, clocks, views and sources
  without prompting. Record any help separately.

### VL-5 Coach Lens A

Working tree based on `6011f2d`. The first checks used an isolated copy.
In isolated Windows Edge, Sanctuary player 2 showed a conditional Probe
defense suggestion, a Pylon check and a 0:28.5 reminder. Saving, reloading
Practice and starting the synchronized 1v1 build showed the reminder in the
briefing and HUD. A manual No natural report hid it. The rebuilt Help PDF
had 18 illustrated pages and 17 contents links. These checks do not show
unaided player comprehension.

The owner selected on-demand local 8 fps playback with D: staging. The
separate-file test reached 40 samples in 259 seconds. Buffered capture
reached 2,040 in 326 seconds, then SC2 ended before the archive duration.
Independent player and observer probes both reported a game result at
loop 5715 against 5774 archive loops. The 40 Python and 11 Node checks
preceded the result-boundary change. The later live retry was interrupted
at the owner's request because rendering interfered with gaming. The
capture process exited, temporary output cleared and the volume receipt
was restored. No final video or updated installation was accepted.

#### Gameplay interruption and second display · 2026-12-29

Before the change, a render interfered with the owner's game. Coach
now checks known game processes including the League client, full-screen
windows and display availability before rendering and between engine
calls. An interruption releases the owned replay and preserves one
in-progress full match for manual resume in the same Coach session.
Unknown windowed games may escape detection. A running client or a
full-screen non-game app can also delay rendering.

Windows identified DISPLAY1 as primary and DISPLAY2 at x=1920. The
launch options placed Coach at (2100, 26) with focus disabled. A detected
game blocked the pre-launch check. No live replay was started for these
checks. Simulated tests covered interruption, both camera passes,
disconnection and closing with unfinished frames. The focused run passed
102 Python tests, 20 subtests and 11 JavaScript tests. The staged and
working Domain Laws checks and eight negative and hook tests passed.

The private desktop launcher `1D5E6F02` points to `Lessons-CD2115A2`
(SHA-256 prefixes). The previous launcher `524DAB32` and previous build
`BFBEC0D2` were retained. All 1,324 copied files matched the candidate.
Six embedded Python modules matched the working sources. Headless Edge
loaded installed assets with an isolated local server, cached Sanctuary
footage and simulated pause responses. The views stayed at 0:28.5, all
three lenses were present, and survival, main-base advice, the timed
reminder, Resume match and the revised 18-page guide were accessible.
Separate browser checks waited past 30 seconds for each pause and saw
no timed restart. This does not establish native window or engine behavior.

Keep live rendering paused pending explicit owner resumption. Outside
gameplay verify the physical display and focus, stop and resume both
passes, drive recovery and playback through the game result. A render
continuing during detected play or appearing on the primary monitor
would fail the check. BLK-001 and PROOF-NEXT-001 remain open. No
lifecycle promotion or publication.

#### VL-5 · Automatic full-match continuation · 2026-12-29

The owner superseded the manual resume instruction for full matches.
The local build from the working tree based on `884840f` waits for ten clear
seconds after interruption, checks the selected replay and original drive
again and resumes the same job. Windows display 2 must be secondary.
The published v1.14.0 downloads are unchanged.

Before implementation, the guard accepted display 3 and the idle wait
test failed. After implementation, the focused 33 pytest checks passed.
The full suite passed 470 tests and 20 subtests with one skip. All 33 Node
tests, both JavaScript syntax checks and eight Domain Laws tests passed.
The native Windows preflight refused engine launch with StarCraft II open.

Isolated Edge at 1544×940 and 1050×700 showed the wait, kept the paired
views usable and cancelled the request. A single request with a simulated
renderer paused twice, reused checkpoint counts 1 and 2 and reached a
paused 4:17 timeline. This tests the interface and request lifecycle only.
The regenerated Help PDF had 18 pages and 17 contents links.

The locally installed executable had SHA-256
`c51ae1fd95c0cc71d361d4bd3d34d6d4b0ab6518a660f8c595a5b5a1c7b4e3bc`.
All 104 static files matched the working tree. The app recognized the
local SC2 build. The queued Sanctuary III request reported paused for
gameplay and exposed Cancel wait on display 2. There was one existing
SC2 process and no SC2 child of Coach. The foreground stayed unchanged
at launch, changed to Coach during explicit UI navigation and returned
to its previous window by the next check.

The display and foreground checks are snapshots. A game not recognized by
the guard can still be missed. Closing Coach discards unfinished work.
Verify live interruption during both passes, focus and playback through the
game result separately. No change to PROOF-NEXT-001 or BLK-001.

### Player guide and clip timing

On the Sanctuary walkthrough the player reported “its only 40 secs”.
For the tested player, the lesson ends at game time 0:40.5 in a 4:17
match. The observation leaves the learning goal, view comparison and APM
interpretation unanswered. Keep BLK-001 open and PROOF-NEXT-001 NEXT.
Record whether the player used Help before answering.

Local working tree based on `6011f2d` with the VL-4 edits. In isolated
Windows Edge, Help selected the topic for all eight tested routes. All
17 topics and their screenshots opened. Escape returned focus to Help.
Opening Help paused playback and the frame index remained 84 through
topic and window changes. The dialog fit widths from 320 to 1920 pixels.
Browser download bytes matched the guide. The PDF had 18 pages, one
screenshot per page and 17 internal contents links. The waiting screen
uses a simulated game-open response. The short live-coaching example uses
one manual report. Neither is a live game test.

The private gold MC install retained its executable and prior index backup.
All 23 Help assets matched the working copy via the installed loopback
server. After restart the same five-minute supply drill was visible on
Home. Help opened Quick start. Windows refused a save in a protected
folder. Choosing a different file in the project output folder succeeded.
The desktop download, installed PDF and working copy matched at 2,421,937
bytes, SHA-256 `bc315abfc42a52c4df8020e1a378e938c51cbc6d03627b11da7f17a2de471e5d`.
Video & timing showed both the clip end and match length. This check
covers the private install. No new installer or release was produced.

The subsequent styling pass removed the side stripe from the chapter tips
and cover. Rendered checks covered all 17 Help topics and 18 printable
tips. All 18 pages retained their text and screenshots. After copying the
revised styles, PDF and local test copy, a fresh Edge session against the
installed server showed the revised tip and downloaded the same 2,427,303
bytes as the working copy (SHA-256 `eca1193007d75721409edb35b4370a31be0d4be230810fcad034bf655c36e5a5`).
The native Save As check above used the earlier PDF.

After correcting two stylesheet URLs, the guide delivery, architecture,
shadow, lesson and APM checks passed (48 Python tests and 20 subtests),
as did six video JavaScript tests and eight Domain Laws tests. The staged
index excludes the guide changes. No capability promotion.

For a future guide revision, print the local `/master-intel/help/guide.html`
from the Coach server in Chromium. Load and decode all 18 screenshots
before printing with CSS page size, backgrounds, tags and document outline
enabled. Recheck the contents links, page breaks and native download against
the new file before replacing the local copy.

### VL-4 Coach lenses and match APM

At base 6011f2d the clip had a single switchable image and no match APM.
The local working copy adds paired views, three coaching lenses, timed
evidence, interpretation and a practice action. Only an explicit save of a
revalidated case, player and moment can activate the existing drill.
The app reads the optional SC2 match metadata from the digest-matched
local replay without editing stored analysis. A missing or unsupported
member leaves APM unavailable. No momentary APM is inferred.

In isolated Edge with cached engine frames, Sanctuary player 2 showed
15/15 supply at 0:28.5 and 89 match APM. Ujari player 2 showed 106 APM
and player 3 showed 86. At 2:42.1 a hidden flying structure was marked
only in the observer image. Switching the camera preserved game time.
The active supply drill was still present in Practice after reload.
The rehearsal used existing local frames. It does not establish initial
render speed, clean installation or player comprehension.

Windows build BFBEC0D2, 2026-12-28. An isolated Edge session against the
packaged loopback server re-imported Sanctuary and reused its paired
capture. Player switching, same-time view changes, step jumps, half speed,
keyboard playback, fullscreen and practice reload passed. Desktop checks
included 1366 × 768 and 1920 × 1080. At narrower widths the panels stack.
The private install matched 1,301 candidate files. The previous install
and launcher backup were retained. No release or proof promotion.

The installed server was rechecked with an isolated profile. Fault checks
rejected a changed player on save, recovered a missing frame via retry and
resumed at 0:40.5 after a simulated game-open response cleared on the
30-second retry. A live game exit was not exercised. Local checks included
the JS suite, six focused video tests, 19 APM tests, the Python suite
(435 passed, one skipped), working and staged Domain Laws, eight control
tests and the project-state checker. The index did not contain these edits.
Human acceptance stays under PROOF-NEXT-001.

### Prior import checks

2026-12-28 UTC. Previously, the desktop Video route always loaded the private
Ujari example. Two imports named acceptance.SC2Replay now open distinct
lessons. In isolated Windows Edge, Sanctuary III LE player 2 had a supply
cue at loop 640 and Ujari player 2 a worker cue at loop 3520. Selecting
another player requested a third clip. A deliberately saved Sanctuary
practice target survived the Ujari review and reload. Zero external browser
requests and no JavaScript errors were observed. Both desktop test sizes
kept playback controls and the retry action visible after the layout fix.

StarCraft II was open. These checks exercised the labeled replay-data
fallback. No fresh engine frames or human acceptance are inferred.
The UI uses game time for playback and converts tracker timestamps at 16
loops per tracker second. Only case-bound observed records can request
a lesson. The player perspective is a player report, and a practice cue is
a suggestion. BLK-001 remains open and PROOF-NEXT-001 remains NEXT.

The private Windows build (backend SHA-256 prefix `8c7f01abd2ece004`,
desktop launcher `291b6d71abb4ad3b`) was copied alongside the previous
installation. All 1,301 files matched. In a local browser test using the
packaged HTML and modules with an isolated source backend, the separate
Ujari example loaded. Synthetic paired frames exercised scrubbing and
switching views without advancing time on both real imports. This does
not prove engine capture or a clean Windows install. The previous launcher,
build and profile were retained. These files are not public release assets.

2026-12-28 UTC, live follow-up. The gold MC launcher opened the installed
1.14.0 Windows app with the hashes above and an isolated profile. Edge
exercised its packaged UI and loopback service. Local SC2 rendered 177
paired frames at 8 fps per selection. Each source replay matched the
digest in its case. All 531 JPEGs decoded at 1280 × 360, with distinct
halves and strictly increasing loop numbers within each clip.

| Replay | Player | Game loops | Coaching moment |
| --- | --- | --- | --- |
| Sanctuary III LE | 2 | 416–909 | Supply at 0:28.5 |
| Ujari | 2 | 3296–3789 | Worker count at 2:37.1 |
| Ujari | 1 | 2656–3149 | Separate player clip |

The second Ujari selection initially reported a busy game. Reopening it
produced the third clip. The unattended retry timer was not isolated in
this run. First captures took minutes. In one local repeat, cached
Sanctuary and Ujari opened in 1.97 and 1.90 seconds respectively, with
unchanged clip metadata timestamps. Playback advanced and switching
views held the time. The saved Sanctuary target survived Ujari and reload.
These results apply to this PC, build and inputs. Clean-machine operation
and unaided player comprehension remain open under PROOF-NEXT-001.

### Automatic retry and first render on Windows

2026-12-28 UTC. On this host the two-process renderer took 152 seconds
for Sanctuary III LE player 2, loops 416–909, from an empty output
directory to clip metadata. The revised renderer starts the observer
replay from the beginning inside the existing SC2 process. It checks
the replay bytes and duration again. The player and observer keep
separate fog settings and identical sample loops. Two new renders took
99.65 and 96.75 seconds. Each produced 177 distinct pairs at 8 fps.
All loop numbers, dimensions, camera metadata, warnings and cues matched
the baseline. Individual pixels varied. These source timings cover one
workload and do not include import or guarantee a particular wait time.

The earlier app retried a simulated busy response after 30.06 seconds.
With a real SC2 process running, its Ujari player 3 request retried but
eventually returned HTTP 422. The cause of that response is unknown.
The new private package (backend SHA-256 prefix `713a6d215f868785`)
repeated the same test while a separate SC2 capture ran. The open
lesson received three busy responses and then HTTP 200 for the same
clip without a click, reload or navigation. Ujari remained at 0:14.2
for player 3. The entire wait including the competing render took
203 seconds. The test used a real local render as the busy process.
It did not exercise a live match. All four saved clips decoded, 708
paired images in total. Cached Sanctuary and Ujari each reopened in
1.38 seconds in a separate browser run. Playback advanced and switching
views preserved the time. Clip timestamps stayed unchanged.
This is technical evidence only.
The owner still needs to explain the lesson unaided for PROOF-NEXT-001.

## Private Windows Coach integration

The gold MC desktop executable previously opened only the Ujari lesson. The private Windows launcher (SHA-256 prefix `872392e46e07c1be`) now starts a separate local copy of Master Coach 1.14.0 with an integrated Video route. The backend executable matches the original installation. All 1,300 copied files matched the tested build. The running desktop window exposed Home, Video, Players, Practice, Performance, Build orders and Settings. The local status endpoint reported offline mode and the existing Coach data root. Home offered to continue the active drill.

Playwright tested the local app in an isolated profile. A real replay imported from Video opened its own report and appeared on Home. After player selection, the report's practice target survived a timed Ujari attempt and a page reload. Guided Execution opened. The test withheld engine capture while StarCraft II was running. Fresh game rendering, migration of standalone lesson scores, player acceptance and public distribution are unverified. The local integration files and private frames are outside the tracked release. The original installation and lesson-only executable were retained. No lifecycle change or closure of PROOF-NEXT-001.

## Player walkthrough on 306cc86

On 2026-12-27 the owner reviewed a real 4:17 PvP replay on the Windows host using the retained private 1.14.0 bundle in an isolated profile. The build manifest matched the December 13 installer manifest. This was a separate host run. The two new Sandbox attempts produced no install receipt.

- The tracker showed 15/15 supply at 0:40. After an explanation, the owner suggested an earlier Pylon. The inferred interval does not establish production delay.
- The app first showed tactical reconstruction, then local SC2 engine frames at game loop 640. The renderer used its default camera. The two final 1280 × 720 views differed at only two pixels. This sample cannot demonstrate a meaningful fog difference.
- The owner attributed the instruction to hold the expansion to their manual report. The 17-second study session recorded one intel report. After closing and reopening without the replay argument, Practice still showed the same supply drill and one receipt at 11:43 AM. Microphone recognition was not tested.
- The owner was unsure they saw the change of scenes and found the UI complicated. Human acceptance is outstanding. BLK-001 remains open and PROOF-NEXT-001 remains NEXT. Retain the player's responses and case artifacts privately under the local walkthrough output.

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
