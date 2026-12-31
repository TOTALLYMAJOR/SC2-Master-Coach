# SC2 Master Coach — Canonical Project State

This file is the human entry point. The machine authority is [`.project/state.json`](.project/state.json); the detailed registers under [`docs/project/`](docs/project/) are evidence views of that ledger. Missing evidence is `UNVERIFIED`, never an implied pass.

## Identity

```text
Project: SC2 Master Coach
Repository: TOTALLYMAJOR/SC2-Master-Coach
Primary Purpose: Local, evidence-bounded StarCraft II replay intelligence and decision coaching
Primary User / Actor: A StarCraft II player seeking structured practice and review
Economic Buyer: Not applicable to the current personal-application scope
Problem Solved: Turn local replay evidence or explicit player reports into one understandable next decision without fabricated certainty
Current Product Stage: Windows v1.15.0 published on GitHub with VL-6. Clean-machine operation and human acceptance remain UNVERIFIED.
Primary Deployment Target: Unsigned per-user Windows desktop app with a loopback-only Flask service
Last Evidence Reconciliation: 2026-12-31 for [Windows v1.15.0](docs/project/PROOF.md#public-windows-release-v1150) and 2026-12-30 for [VL-6](docs/project/PROOF.md#vl-6-everyday-replay-workflow). Earlier evidence from 2026-12-15 for [TEAM-26 crash recovery](docs/project/PROOF.md#team-26-crash-recovery), [TEAM-25 independent validation](docs/project/PROOF.md#team-25-independent-validation), [TEAM-24 calibration](docs/project/PROOF.md#team-24-calibration), [TEAM-23 battle simulation](docs/project/PROOF.md#team-23-battle-simulation), [TEAM-22 counterfactual combat](docs/project/PROOF.md#team-22-counterfactual-combat), [TEAM-21 spatial responses](docs/project/PROOF.md#team-21-spatial-responses), [TEAM-20 decision windows](docs/project/PROOF.md#team-20-decision-windows), [TEAM-19 SVG clip coaching](docs/project/PROOF.md#team-19-clip-coaching), [TEAM-18 independent passes](docs/project/PROOF.md#team-18-independent-passes), [TEAM-17 clips](docs/project/PROOF.md#team-17-clips), [TEAM-16 weekly training](docs/project/PROOF.md#team-16-weekly-training), [TEAM-15 longitudinal report](docs/project/PROOF.md#team-15-longitudinal-report), [TEAM-14 scorecard](docs/project/PROOF.md#team-14-scorecard), [TEAM-13 one objective](docs/project/PROOF.md#team-13-one-objective), [TEAM-12 adaptive teamwork](docs/project/PROOF.md#team-12-adaptive-teamwork), [TEAM-11 cross-game teamwork](docs/project/PROOF.md#team-11-cross-game-teamwork), [TEAM-10 team coordination](docs/project/PROOF.md#team-10-team-coordination), [TEAM-09 postgame review](docs/project/PROOF.md#team-09-postgame-review), [TEAM-08 Performance dashboard](docs/project/PROOF.md#team-08-performance-dashboard), [TEAM-07 training plan](docs/project/PROOF.md#team-07-training-plan), [TEAM-06 cross-game coaching](docs/project/PROOF.md#team-06-cross-game-coaching), [TEAM-05 opening comparison](docs/project/PROOF.md#team-05-opening-comparison), [TEAM-04 worker recovery](docs/project/PROOF.md#team-04-worker-recovery), [TEAM-03 opening timeline](docs/project/PROOF.md#team-03-opening-timeline), [TEAM-02 working tree checks](docs/project/PROOF.md#team-02-comparison) and [3v3 personal practice on 44b4617](docs/project/PROOF.md#personal-3v3-economy-review-on-44b4617). Earlier [Windows continuity evidence](docs/project/PROOF.md#windows-continuity-on-306cc86) remains scoped to 306cc86.
Last Governance Reconciliation: 2026-12-28 UTC for [GOV-01](docs/project/PROOF.md#main-and-recovery-release-controls). Main requires both checks under ruleset 30618686. Local recovery integration is separate from publishing. Player acceptance remains open.
```

Portfolio membership is `UNVERIFIED`; no `.project/portfolio.json` is created without a stable interoperability contract.

## Windows distribution

The [public v1.15.0 release](https://github.com/TOTALLYMAJOR/SC2-Master-Coach/releases/tag/v1.15.0)
uses commit `5e75806` from the recovery branch. The [release receipt](docs/project/PROOF.md#public-windows-release-v1150)
identifies the downloads and the saved replay check. Keep the previous
installer and a matching data backup for rollback. PROOF-NEXT-001 remains open.

## North-Star Goal

SC2 Master Coach succeeds when a player can install the local Windows app, supply a real replay or explicit battlefield report, understand the evidence and uncertainty behind one recommended practice decision, act without developer help, and return often enough to demonstrate measurable improvement.

- Technical success: local inputs produce bounded, reproducible outputs while privacy and authority contracts hold.
- User success: the player understands what to do next and why.
- Operational success: a clean Windows installation completes the journey with current artifact and acceptance evidence.
- Personal success: the owner voluntarily returns to the workflow and finds that its evidence and practice guidance improve decision quality. Commercial success is outside the current scope.

## Current Product Priority

Replay Autopsy is the next Master Intel delivery priority under `DEC-015`.
On 2026-12-13 the private installer from 306cc86 passed clean offline Windows Sandbox install, genuine replay import, reconstruction fallback, manual reporting and normal close with exit 0. The same drill and receipt timestamp appeared on relaunch. On 2026-12-27 the owner tried the same build on the Windows host. The drill and 11:43 AM receipt survived restart. The owner identified the manual report, was unsure they saw the change from reconstruction to rendered frames and requested a simpler screen. Human acceptance remains open.
The first milestone is one short window from a supported real 1v1 replay. The
player can compare the recorded camera and player visibility with an observer
view at the same game time, inspect the evidence behind one coaching judgment,
and explicitly save one provisional drill. A labeled reconstruction remains
usable when local capture is unavailable. Full-match rendered playback and
claims about player attention, causation, or improvement require separate work
and evidence.

The [Replay Autopsy backlog](docs/python-strategy-science-backlog.md#replay-autopsy-delivery-program)
owns acceptance criteria, parallel streams, and the branch workflow. The existing
real-replay Windows walkthrough remains the sole `NEXT` proof. The integrated
Autopsy milestone is queued as `PROOF-AUTOPSY-001`.
Resume the paused acceptance run from the [next session checkpoint](docs/python-strategy-science-backlog.md#next-session-checkpoint).

The [private lesson review](docs/project/PROOF.md#per-replay-video-lessons) now
uses the imported case and the chosen player. The installed Windows app
rendered three distinct lessons across two real replays in an isolated
profile. The unaided player retest remains open under PROOF-NEXT-001.

The Video lesson now pairs player and observer views with Economy, Attention
and Positioning. When available, APM comes from the imported replay’s SC2
match metadata for the selected player. It is a match average, independent
of the clip cursor. The evidence and limits are in the
[VL-4 checks](docs/project/PROOF.md#vl-4-coach-lenses-and-match-apm).

The [offline player guide](docs/project/PROOF.md#player-guide-and-clip-timing)
opens from Help and includes a downloadable PDF. The
[VL-6 update](docs/project/PROOF.md#vl-6-everyday-replay-workflow)
adds My replays, recent activity, synchronized match highlights, compatible
local comparisons and a later-game check for one saved goal. It keeps
[VL-5](docs/project/PROOF.md#vl-5-coach-lens-a) timed build reminders.

Coach and replay capture require Windows display 2 as a secondary display.
A requested match on D: waits through detected gameplay, resumes after
ten clear seconds and can continue after Coach reopens. **Stop recording**
cancels the request. The local Windows run recovered both camera passes
and played through the game result. Real player interruption, monitor
changes and unaided understanding still need a separate acceptance run.
The previous public release, v1.14.0, required manual resume.

## Evidence Semantics

`IDEA ≠ SPECIFIED ≠ DESIGNED ≠ IMPLEMENTED ≠ TESTED ≠ VERIFIED ≠ DEPLOYED ≠ USED ≠ COMMERCIALLY_PROVEN`.

The current repository has source, local-test, and exact-SHA hosted-build evidence. That does not prove clean-machine installation, real hardware behavior, genuine-replay operation, or player improvement. See [PROOF.md](docs/project/PROOF.md), [EVIDENCE_GRAPH.md](docs/project/EVIDENCE_GRAPH.md), and [DEPENDENCIES.md](docs/project/DEPENDENCIES.md).

## Canonical Journey

The executable default at `/` makes the current primary journey:

```text
Local app launch
→ StarCraft II player
→ import a local replay or explicitly synthetic demo
→ persist a content-addressed local case
→ replay parser output + case manifest establish authority
→ normalize observed facts once and calculate explicitly derived local signals
→ explicitly identify which replay player is the user; withhold personal coaching until selected
→ inspect player-scoped evidence and activate one versioned local practice drill
→ use the drill focus to constrain an experimental Guided Execution plan while live player reports retain authority
→ recover an interruption paused with the clock marked approximate until resynchronized
→ save a bounded local session receipt and return to the same drill for later replay or checkpoint review
```

The supporting live journey is:

```text
Deploy experimental practice operation
→ player synchronizes time and reports battlefield evidence
→ Strategic OS updates Intel and chooses CONTINUE / MODIFY / HOLD / ABORT
→ Combat HUD shows one question, one action, and one reason
→ player acts while uncertainty remains explicit
→ interruption recovery preserves the plan and reports without inventing elapsed time or results
```

## Current Reality

- [TEAM-27 A6](docs/python-strategy-science-backlog.md#a6--player-and-sample-identity-2026-12-27)
  tested the replay checkpoint locally on 2026-12-27. The scorecard withholds
  disputed personal samples and keeps the player's own data visible when only
  the opponent comparison is uncertain. CAP-004 remains TESTED. The installed
  Windows walkthrough is still open.
- Practice records the player's latest explicit keep or replace decision with the active target in local browser storage. Its completed-session count uses distinct saved completion receipts for that target. Later replay observations and the player's decision are displayed separately. The local decision contract passed; target-machine use and player outcomes remain `UNVERIFIED`.
- The offline maintenance script backs up two operator-supplied folders, rehearses restoration into a separate new directory, and removes a selected library case only after checking its matching backup. Local tests cover a content-addressed case round trip, corrupt-backup rejection, interrupted removal, and re-import. Applying a snapshot to active storage remains open. See the [implementation packet](docs/project/REPLAY_PRACTICE_IMPLEMENTATION.md).

- `app.py` serves Master Intel at `/`; the Windows desktop shell also launches `/`, and Guided Execution remains compatible at `/hud`.
- Master Intel consumes associated-replay launch context before onboarding and withholds personal replay coaching until the user explicitly selects their replay player.
- Replay-player identity is now durable case-local player-report authority. Cross-replay recurrence admits only explicitly owned, strictly compatible player-scoped indexes; selecting the opponent replaces ownership instead of contaminating the personal cohort.
- Master Intel persists exactly one versioned active drill locally. Replay-derived persistence now requires observed-replay authority, a calculated correction-specific anchor, explicit player identity, and provisional status; legacy unsafe drills and interrupted sessions fail closed. Synthetic cases remain tutorial-only across Home, Replay, and Practice.
- Replay reports are decision-first: the next practice target precedes collapsed normalized evidence, replay-observed facts remain separate from player-only reports, and a chronologically later replay reports one criterion as met, recurred, player-report-required, or withheld only when identity, race, matchup, patch, map, field-specific observability, and five-minute coverage align. A bounded local follow-up receipt preserves that observation for Practice, but one observation never becomes an automatic improvement claim.
- Replay review uses one patch fallback contract across summaries, reference readiness, drill activation, and follow-up comparison. Missing supply-timing evidence is labeled not observed; it is not translated into a parser or provider conclusion.
- Replay Autopsy now makes the selected replay immediately inspectable through a labeled tactical reconstruction, a draggable player-visibility versus observer-truth comparison, a bounded verdict, and a decision chain that keeps observed facts, derived timing, player-only intent, and outcome separate. When local SC2 rendering is available, one background capture replaces the reconstruction with cached replay frames without blocking the report; clean-Windows capture speed and fidelity remain `UNVERIFIED`.
- Guided Execution previews future checkpoints without accepting reports, preserves a recently missed checkpoint as late, keeps mobile setup and scout actions reachable, constrains replay-derived targets to 1v1, guards clock synchronization, and preserves keyboard focus across rerenders.
- Guided Execution asks the replay focus once near its five-minute observation window and distinguishes `condition did not occur` from met, missed, or uncertain. Unknown, missing, or malformed legacy report status fails closed and cannot inflate progression. Two latest met reports from distinct sessions create only `reported_ready_for_replay_review`; a later uncertain or missed report blocks that state. Progression reports player-reported consistency rather than mastery, and evidence confidence requires both report volume and distinct sessions while coaching validity remains `UNVERIFIED`. The UI exposes that basis plus the bounded 240-event retention and 20-observation analysis horizons. Plan-status reports remain separate, reports for other targets remain history, and Practice scopes receipts to the active focus, case, and player. Voice reports use the same semantic persistence path as manual reports, and current-HUD diagnostics are reachable, open at their titles, expose an immediate close action, trap focus, close with Escape, and restore the trigger.
- Guided Execution persists one versioned interrupted session, resumes it paused with an explicitly approximate clock, and saves bounded receipts only after local persistence succeeds. Those receipts summarize UI and player-reported evidence; they do not claim gameplay execution or improvement.
- Master Intel tracks replay, player, pack, and readiness resources independently. A failed resource is labeled unavailable rather than empty, stale values remain visible, and bounded retries do not require a full-page reload.
- Settings provides an actual local system check, a privacy-bounded support report, allowlisted folder-open actions, and explicit manual-backup guidance. Local update selection reports filename, type, and size only; publisher authenticity and automated archive restore remain explicitly unverified.
- Compare remains reachable for compatibility, but it is no longer primary navigation; replay review now exposes exact race, matchup, and patch reference readiness inline while withholding unsupported calculations.
- Imported player packs may declare an identity claim, but the product labels it publisher-declared and never upgrades a pack's self-assertion into independent verification. Persisted packs are revalidated at read time, and ambiguous cross-pack player identifiers fail closed.
- The loopback service rejects non-loopback remote and Host values, cross-site browser requests, and cross-origin mutations while allowing the dynamic local port used by the desktop shell. Packaged-runtime network observation remains `UNVERIFIED`.
- Replay parsing, local case persistence, player packs, the compatibility gate, the Combat HUD, adaptive checkpoints, Strategic OS, Strategy Compiler, 2v2 Team Composer, the bounded Python Digital Twin, offline voice contracts, frame-capture boundaries, Windows release definitions, and loopback security have local test coverage.
- Replay case persistence now compares stored bytes with the authorized source digest and commits manifest, analysis, and learning data as one hash-bound generation. Production reads reject replay or cross-file identity drift. Corrupt and pre-1.1 cases cannot supply facts or coaching, but remain visible as privacy-safe re-import placeholders when their stored replay exists. Re-importing the original authorized replay creates a trusted generation; there is no automatic trust migration.
- The opt-in smoke probe passed on 2026-12-07 for a consented supported 1v1 using the pinned parser and clean Git source `38fa81b7e35556eb02830195b98742560aabfe21`. Replay parsing, dense first-five-minute evidence, patch consistency, and content-addressed case persistence passed. The original build manifest could not be retrieved, so artifact-bound smoke and clean Windows acceptance remain `UNVERIFIED`.
- On 2026-12-08 a fresh private local build from `38fa81b7e35556eb02830195b98742560aabfe21` passed the manifest-bound real-replay smoke and installed in a clean Windows Sandbox. Master Intel served over loopback and persisted the consented replay with a matching digest. Capture and voice diagnostics reported fallbacks. Human comprehension, exercise of those fallback controls, and practice continuity after relaunch remain `UNVERIFIED`.
- The `1.14.0` personal candidate source is frozen on a dedicated branch. Direct desktop dependencies and parser sources are pinned; patched protobuf `5.29.6` loads the legacy generated SC2 descriptors through its explicit pure-Python compatibility path; primary Master Intel modules receive recursive syntax checks. The installer is fixed to the dedicated per-user directory, refuses an unexpected uninstall path, stops if WebView2 bootstrap fails, and adds a non-default replay Open With command without replacing the player's association. Private GitHub Actions run `33228464055` built and uploaded exact-SHA artifacts for commit `38fa81b7e35556eb02830195b98742560aabfe21`; the downloaded installer, portable archive, and dependency inventory match the recorded checksums. No tag or public release is required for this personal app. Clean-Windows installation and genuine-replay operation remain `UNVERIFIED`.
- The Python runtime implements the bounded PvT three-base Digital Twin. Most registered Strategy Science capabilities remain design-only.
- `DEC-014` adopts the local PySC2/`s2clientprotocol` replay-rendering hardening portfolio into the existing Python Strategy Science backlog. “StarCraft API” is limited to postgame rendering through the installed game binary; Battle.net web integration, browser-direct credentials, live-process telemetry, input automation, and unreported battlefield truth remain out of scope. `SC2API-001` is accepted as the governing decision; `SC2API-002` through `SC2API-013` are not started. No capability lifecycle state was promoted by adoption.
- The hard-data engine produces versioned per-player fact envelopes, compatibility fingerprints, compact second-resolution worker continuity, mineral-threshold exposure, and supply-block windows.
- The replay observation model now attaches conservative information-before-commitment windows, separates outcome from decision reasonableness, grades expansion evidence coverage, and exposes attention-gap and repeated-phase proxies.
- Each newly persisted case receives a compact player-scoped learning index. Personal macro vectors exclude win/loss; opponent vectors exclude intent; first-five-minute recurrence admits only chronologically prior replays with exact race, matchup, patch, map, game-mode, and observation-window compatibility. Total game duration remains descriptive because match length is outcome-dependent and does not determine whether the opening was comparable. Recurrence denominators include only games in which that specific signal was observable. Provisional correction ranking uses the 95% Wilson lower bound, then recurrence count, whether the drill has one direct cue, and the earliest current evidence anchor. The practice-cue rule is a coaching heuristic. Expert priority remains `UNVERIFIED`.
- Replay Autopsy displays the supported start and end of the selected derived signal and an optional first-five-minute evidence strip. Missing timing stays unavailable. The visual fallback is an illustrative reconstruction, and actual paired StarCraft II frames still require target-environment proof.
- The offline Build orders library contains 51 sourced references. Replay Autopsy shows corroborated opening economy windows and compares observed first structure starts with a selected race- and matchup-compatible reference. Local tests and a genuine replay browser check passed. Clean Windows installation and player acceptance remain `UNVERIFIED`.
- The canonical state now includes an evidence graph and dependency graph. These records organize source, test, decision, blocker, capability, journey, and proof-event relationships without promoting target-environment, user-outcome, or commercial claims.
- Production utilization is calculated only when producer identity and cycle start/end facts exist; current real-replay parsing withholds that metric rather than estimating it.
- Exact private knowledge and strategic expansion safety without policy remain withheld; cross-replay recurrence is withheld unless at least two explicitly owned compatible case indexes exist.
- Real multi-replay cohort acceptance and the correction mapping's expert/player outcome validity remain `UNVERIFIED`.
- The comparison surface still withholds replay-to-master calculations because provenance-backed compatible references and the calculation engine do not exist.
- GitHub Actions run `33228464055` and its matching checksums prove the private candidate was built; they do not prove installation or correct operation on the owner's Windows machine.
- Owner-machine acceptance, repeated personal use, and outcome evidence are `UNVERIFIED`; commercial evidence is outside the current scope.

## Repository State at Reconciliation

Windows v1.15.0 was tagged on 2026-12-31 at `5e75806` on
`recovery/wsl/sc2-master-coach`. It includes the VL-6 work from
`6fc1e45`. The release did not merge the branch into main.
The records below are historical.

The 2026-12-09 governance update is based on the Windows recovery worktree,
branch `recovery/wsl/sc2-master-coach` at
`f698d42c345bf1d8f2c8b77ac0db9cbf203953a7`, with pre-existing local changes.
Review those changes before creating the clean integration base.

The following records describe the earlier WSL backlog adoption:

- Active checkout: `/home/administrator/projects_new/SC2-Master-Coach`
- Active branch: `personal/v1.14.0-candidate`
- Reconciled source base: `f78c0a65a76b327202ae1a9e7b48fa60fd7564fd` plus the current canonical backlog-adoption worktree slice
- Remote tracking branch: `origin/personal/v1.14.0-candidate`
- Two worktrees were present: this active checkout and a detached release worktree at `/mnt/c/Users/Administrator/AppData/Local/Temp/sc2-master-coach-release-6b533a5` on `862f1677543231730f58b631c36a37101975a05b`.
- Local `main` was 28 commits behind `origin/main`; it is not the authority for this reconciliation. The active candidate branch matched its remote before this uncommitted adoption slice.
- Pre-existing untracked `.agents/`, `.playwright-cli/`, `artifacts/`, and `output/` content was preserved and is not evidence of committed product state. The saved proposal inside `artifacts/` is the reviewed adoption input, not canonical product state.

Branch, remote, workflow, and deployment facts are time-sensitive and must be refreshed before release claims.

## External Verification Requirements

- Clean supported Windows environment and a real compatible `.SC2Replay` file.
- Installed StarCraft II binary for successful frame-capture proof.
- Real microphone and bundled Vosk model for voice acceptance.
- GitHub Actions/release access for exact-SHA workflow and artifact receipts; the runtime itself requires no provider credential.
- Named expert and player testers for coaching correctness, comprehension, and outcome evidence.

## Product Hierarchy Decision

The 2026-08-27 user-directed implementation adopts one primary improvement loop: Master Intel owns replay review, evidence boundaries, and the persistent active drill; Guided Execution at `/hud` is the supporting live mode. This resolves the former executable-versus-release-positioning contradiction recorded as `BLK-005`. Historical release notes remain historical evidence, not current product authority.

## Adopted StarCraft API Scope

On 2026-09-14 the project owner adopted the saved Proofloom proposal into
`docs/python-strategy-science-backlog.md` and selected the existing local
PySC2/`s2clientprotocol` replay renderer as the meaning of “StarCraft API.”
`DEC-014` governs the portfolio. The integration remains postgame, local,
case-bound, and evidence-labeled. Strategic OS and explicit player reports remain
live authority. Battle.net web APIs and live-process access require a future
superseding decision; they are not latent parts of this backlog.

Adoption is a planning and authority event. It does not establish new source,
test, clean-Windows, genuine-replay, usage, or outcome evidence. The current
`CAP-012` and `INT-002` states therefore remain unchanged.

## NEXT PROOF EVENT

**Proof Event:** `PROOF-NEXT-001 — Clean Windows real-replay coaching loop`

**Why It Matters:** It is the smallest event crossing source, packaging, installation, real replay parsing, persistence, capture/voice fallback behavior, UX comprehension, and human acceptance.

**Prerequisites:** An exact-SHA private Windows artifact, a clean supported Windows environment, a supported real replay, and a named human acceptance owner.

**Acceptance Criteria:** Install and launch without developer tools; persist one real replay case; show patch, matchup, observed evidence, uncertainty, and one provisional practice focus; exercise frame capture or its explicit fallback; exercise voice or its manual fallback; close and relaunch to check the active target and saved session; record that the tester understood the next action and evidence boundary.

**Required Evidence:** Exact commit and workflow run; build manifest, dependency inventory, and artifact checksums; install/launch record; sanitized case manifest; capture and voice result; and human acceptance record.

**Current Blocker:** `BLK-001`.

## Next Actions

1. Retain the private `1.14.0` exact-SHA artifact, manifest, checksums, dependency inventory, and provider receipt; do not require a tag or public release for personal use.
2. On the clean Windows candidate, repeat the [VL-6 checks](docs/project/PROOF.md#vl-6-everyday-replay-workflow) during game transitions. Revisit the original replay and a second import. Have the player explain the drill and distinguish data, engine frames and manual reports unaided.
3. Record human comprehension and acceptance.
4. In parallel with the walkthrough, prepare the replay acceptance rubric, labeled synthetic fixtures, and reviewed Git baseline for the Autopsy streams.
5. After `PROOF-NEXT-001` is reconciled and the bounded implementation packet is approved, land the shared contract and run the [parallel Autopsy streams](docs/python-strategy-science-backlog.md#parallel-streams-and-ownership). Integrate and qualify one exact-SHA candidate against `PROOF-AUTOPSY-001`.

## Control Plane Operation

Run `python3 scripts/check_project_state.py` before declaring a capability-state change complete. The checker validates file and test references, verification freshness, lifecycle ceilings, duplicate IDs, blocker links, evidence-graph and dependency-graph references, deprecated/current contradictions, unresolved verified placeholders, and the single next proof event. Semantic promotion remains a human or explicitly authorized maintainer decision.
