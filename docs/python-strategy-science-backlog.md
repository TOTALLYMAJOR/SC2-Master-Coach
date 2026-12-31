# SC2 Master Coach — Python Strategy Science Backlog

**Program code:** PSS  
**Target architecture:** `docs/python-strategy-science-architecture.md`  
**Delivery rule:** Python advises; Strategic OS owns canonical state.  
**Patch baseline:** 5.0.16b  
**Planning horizon:** Foundation through research-grade beta

The [Replay Autopsy delivery program](#replay-autopsy-delivery-program) is the
current product priority after baseline Windows acceptance.

## 1. Program objective

Build a local Python Strategy Science Runtime that can simulate, validate, discover, explain, test, and teach StarCraft strategy while preserving the Strategic OS live cognitive-load contract:

```text
ONE QUESTION
ONE ACTION
ONE REASON
MAXIMUM THREE UPCOMING WINDOWS
```

## 2. Priority definitions

| Priority | Meaning |
|---|---|
| P0 | Required before any science capability can ship |
| P1 | Core strategic intelligence |
| P2 | Teaching and knowledge governance |
| P3 | Research expansion and optimization |

## Backlog governance

Before starting a new or materially revised backlog item, record:

- **Acceptance and proof.** Give each criterion an ID, an observable pass
  condition, and the test, walkthrough, or artifact that will prove it.
  Specify the relevant failure and unavailable states and identify the target
  environment when local evidence cannot prove acceptance.
- **Dependencies.** List prerequisite work by existing ID where possible,
  including required data, artifacts, approvals, or environment access.
  Distinguish dependencies for development, integration, and acceptance.
  Record `None` when there are no dependencies. A blocked prerequisite
  applies only to the work that needs it.
- **Tools and domains.** Select the domain expertise and tools or skills that
  best fit the intended product outcome and the evidence needed to verify it.
  Record why each choice fits, what it will produce or validate, and the
  fallback if an important capability is unavailable. Existing native tools
  are a valid selection when they provide the needed evidence.

Use the existing [branch workflow](#branch-workflow) and execution records for
assignment, integration order, and proof. At review, record actual tools used,
checks run, evidence limits, and any changed dependencies. Apply these fields
when creating or materially revising work so historical delivery records stay
intact. This is a backlog and review requirement.

## GOV-01 - Native Domain Laws enrollment

Codex owns implementation and verification on recovery base `9111d553`. Use a
separate branch from `bbc2b8f8` for public changes to exclude private recovery work.

| ID | Acceptance | Evidence |
| --- | --- | --- |
| GOV-01a | Loopback servers, offline connections, bounded replays and advisory Python remain intact. | Check both launcher variants and reject a mutation per boundary. |
| GOV-01b | Local hooks check the staged tree and outgoing revisions. | Test index drift, tampering and failing and passing snapshots. |
| GOV-01c | Only reviewed Windows checkouts route SC2 laws and approval-only specialists. | Repeat the original diagnostic and test denied targets and missing controls. |
| GOV-01d | Mandatory CI blocks a violating PR and accepts a correction. | Read back required checks, exact SHAs, job results and merge state. |

Use Python for source contracts and Git for exact snapshots. Integration needs
reviewed control hashes and authorization for Windows hook registration.
Acceptance needs GitHub administration and approved publication for hosted proof.
Use native tests for authority and evidence and GitHub Actions for PR checks.
Record local results separately if hosted access is blocked. Keep the current
player acceptance event unchanged.

### GOV-01 verification on 2026-12-26

**Initial local qualification.** The isolated public-base tree
`dc549eee7d28` contains the enforcement files and instructions only. The recovery
branch keeps the canonical records. No application files changed.

- **GOV-01a/b.** On both bases, `python -I -B tests/test_domain_laws.py` passed
  eight tests under native Windows, including real Git hooks in disposable repos.
  `python -I -B scripts/domain_laws.py --staged` accepted the candidate, rejected
  six independent temporary-index changes (debug mode, desktop binding, browser
  connections, upload budget, shadow write and unknown evidence) and accepted
  the restored tree. The sandbox could not start Git Bash. Native runs supplied
  the hook evidence. The two coaching test files listed in AGENTS.md passed
  23 cases on the public base. Those files plus the state tests passed 30 cases
  on recovery. The canonical checker retained one NEXT event.
- **GOV-01c.** Both inactive Windows candidates preserved the existing 27
  registry entries and passed 30 guard tests each. With hook configuration
  modeled, the accessibility review matched a specialist requiring approval.
  Missing configuration withheld both routes. Activation needs owner approval,
  a fresh review of both index trees and live hook readback.
- **GOV-01d.** Local metadata checks accepted unchanged controls and ordinary
  application changes. They rejected an altered workflow, incomplete tree and
  missing checker. Hosted failure, repair and merge protection are UNVERIFIED.
  The existing Windows workflow can replace public assets on main. Hold that
  integration for an explicit release decision.

### GOV-01 Windows activation and hosted qualification on 2026-12-26

The owner approved Windows enrollment and GitHub verification, reserving the
merge decision. This entry supersedes the pending activation and publication
items above. Default-branch adoption remains open.

- **GOV-01a/b.** The actual pre-commit hooks accepted `789ad987` on recovery
  and `f421294e` on the isolated public branch. The public pre-push hook passed.
  Both revisions and indexes passed the native checker. Recovery stays local.
- **GOV-01c.** The installed Windows handler retained all 27 earlier routes and
  added two checkout bindings. All 30 existing guard tests passed. Replaying
  the accessibility review through the installed handler selected five laws
  and one approval-only specialist on both reviewed checkouts. The detached
  candidate at `46b71c6a` selected no laws or specialist. No skill executed.
- **GOV-01d.** [Draft PR #5](https://github.com/TOTALLYMAJOR/SC2-Master-Coach/pull/5)
  passed [SC2 Domain Laws](https://github.com/TOTALLYMAJOR/SC2-Master-Coach/actions/runs/52008880204/job/160806305425).
  Ruleset `30584066` requires that check from GitHub Actions, app `15368`, on
  `codex/sc2-domain-laws-bbc2b8f8` only. [Proof PR #6](https://github.com/TOTALLYMAJOR/SC2-Master-Coach/pull/6)
  had no merge conflicts. Misclassifying `PSS-AC-01-SAFETY` at `fdb96c10`
  passed the lightweight local guard but [failed the required category test](https://github.com/TOTALLYMAJOR/SC2-Master-Coach/actions/runs/52009176983/job/160807254844).
  GitHub reported `blocked`. Restoring the exact original tree at `688142a1`
  [passed the required job](https://github.com/TOTALLYMAJOR/SC2-Master-Coach/actions/runs/52009276631/job/160807568697)
  and changed the merge state to `clean`. The proof PR was closed unmerged.

**Pending** — `main` remains at `bbc2b8f8` without required checks. The trusted
base integrity status still needs a base containing its workflow, followed by
failure and recovery evidence. Recheck the Windows release effect, outstanding
PRs and job availability before changing main. Player acceptance is unchanged.

## 3. Delivery lanes

| Lane | Scope |
|---|---|
| Kernel | Contracts, provenance, model execution, SQLite, API |
| Rules | Patch registry, unit/building/economy/production rules |
| Simulation | Twin, counterfactuals, fragility, synthetic sessions |
| Discovery | Candidate generation and strategy research |
| Learning | Scenarios, misconceptions, curriculum, calibration |
| Knowledge | Sources, conflicts, patch migration, strategy packs |
| Narrative | SVG, timelines, stories, accessible explanations |
| Cognition | Attention metrics and cue optimization |
| Product | Strategic OS adapter, feature flags, diagnostics |
| Quality | Invariants, fixtures, packaging, performance, security |

## 4. Milestones

### M0 — Design pack complete

- architecture;
- schemas;
- capability registry;
- acceptance manifest;
- backlog;
- architecture tests.

### M1 — Python advisory transaction

A Strategic OS snapshot is sent to Python and returns a proof-carrying advisory without mutating canonical state.

### M2 — Digital Twin beta

PvT three-base operation can be validated for prerequisites, resource feasibility, production capacity, and timing ranges.

### M3 — Strategy Laboratory beta

Counterfactual, fragility, synthetic-session, and discovery capabilities operate from the same twin.

### M4 — Teaching Science beta

Generated scenarios, misconception hypotheses, and curriculum plans share concept IDs and evidence.

### M5 — Knowledge Governance beta

Patch migration, source conflicts, and strategy-pack validation are operational.

### M6 — Research-grade local platform

Narrative generation, cognitive optimization, reproducible experiments, packaging, and diagnostics are complete.

## TEAM-01 - Personal economy review in 3v3

Owner requested this correction after the Ujari walkthrough. It is independent of paired frame capture and the 1v1 acceptance gate. Use the existing dark replay report, selectable roster, evidence window and Practice controls.

- TEAM-01a: Derive both lineups from six distinct players on two teams of three. Check recent games, saved reports and fresh imports. Never use a teammate as the sole opponent.
- TEAM-01b: Require explicit selection and digest-bound observed personal economy samples. Withhold on unsupported inputs. Distinguish a flat worker count from a production pause or a loss. Use Python parser checks and pytest negative fixtures to verify these boundaries.
- TEAM-01c: Save one provisional drill and recover it after reload. Keep duel benchmarks and unsupported live modes separate. Check keyboard activation and narrow layouts in a local browser, then validate a private package. Use an isolated copy of the authorized replay. No player data in version control.

Dependencies are existing validated cases, the pinned parser and the current practice store. Test with the consented case and synthetic failures. Human usefulness remains a separate acceptance step.

TEAM-01a through TEAM-01c reached local testing on 2026-12-13 in `44b4617`. The saved case and fresh import agreed. Edge showed the personal target, accepted keyboard activation and retained the drill after reload. The isolated build suite passed 281 tests. See [test boundaries](project/PROOF.md#personal-3v3-economy-review-on-44b4617). Owner acceptance and evidence of player improvement remain open.

The checksum-matched installer also passed the TEAM-01c normal-close and relaunch check in a fresh offline Windows guest. The 3v3 flow uses replay review. It does not enable a live 3v3 HUD or change the separate 1v1 acceptance gate.

## TEAM-02 - Compare personal 3v3 openings

Give the player the last recorded reading before the chosen window and the reading at its start. Use the existing personal sample and timing checks. Keep the original recommendation when the pair is missing, unverified or more than 30 seconds apart. Check all three economy measures with pytest and the saved explanation with automated Edge. The player must still review the cause.

Use the latest three distinct comparable follow-ups in played order for the Practice recommendation. Preserve a single game's timing details. For repeated, mixed and absent signals give one review step without changing the target or inferring improvement. Depend on the existing selection-filtered history. Check digest deduplication and coaching branches in Node under pytest and verify the saved mixed case after reload in Edge. The three-game window is a display choice, not a statistical threshold.

Explain a withheld comparison without counting it. Show the original and current map, race, patch or lineup when they differ. Route player mismatches to the roster and original drill issues to the source replay. Exercise keyboard recovery and reload in the existing Edge check.

Only count saved comparisons while both local player selections match. Preserve the observation when switching players and restore it on reselecting both original players. Check both cases in Node and the simulated follow-up in Edge after reload.

Build on TEAM-01, the saved player selection in each case and local Practice history. Match the player's side and opposing races regardless of roster order. Require a later distinct replay, the same selected name, race, map and patch, and evidence for the saved drill. Show both observed windows or explain why comparison is unavailable. Never score an absent signal as sustained improvement.

Use Python replay calculations for qualifying windows, pytest and Node for identity, timing and mismatch cases, and headless Edge for reload and narrow layout. [Local checks](project/PROOF.md#team-02-comparison) passed on 2026-12-13. Acceptance awaits a packaged run with a genuine comparable pair and owner review.

## TEAM-03 - Personal opening timeline

Use the selected 3v3 player's observed tracker records to align worker deaths, worker counts, supply and minerals from 30 seconds before the selected window through its end. Limit the view to five minutes. Require the existing player and digest checks. Keep event-only seconds distinct from samples, exclude other players and explain missing records on older reports. Avoid causal claims.

Use sc2reader for owner and unit identity, pytest for parser isolation, Node for ordering and missing values and local Edge for keyboard access and narrow layout. Acceptance depends on a fresh import for death records and the deferred owner walkthrough. See [local checks](project/PROOF.md#team-03-opening-timeline).

## TEAM-04 - Worker recovery and team spending

Extend TEAM-03 with the selected player's next recorded training input and next worker birth after a loss. Keep those events separate and retain the older-report fallback. Show what reserving 50 minerals and one supply would leave at the first qualifying sample within the drill. Compare construction starts by side through the end of the selected window and give one timed spending decision to rehearse. Use recovery details from a later comparable observation only when they belong to that drill.

Development depends on TEAM-01 through TEAM-03 and the existing local case and Practice contracts. Parallel ownership on the recovery branch was replay parsing, budget arithmetic and independent regression tests, with the integrator owning observer context, drill selection, persistence and records. Use sc2reader to distinguish command actors from tracker owners, Python for observed resource checks, pytest and Node for negative fixtures, and Edge for keyboard and saved state checks. No additional dependency or live authority.

Acceptance requires a fresh 3v3 parse, no cross-player attribution, no inferred queue state or opponent intent, an explicitly hypothetical budget, and persistence after reload. [Local checks](project/PROOF.md#team-04-worker-recovery) passed. Packaged acceptance and usefulness remain open. This scope does not close the broader Strategy Science simulation or paired frame programs.

## TEAM-05 - Opening patterns and timing alternatives

Extend TEAM-04 with one ordered construction pattern per eligible player, close starts on each side and a reserve-now versus wait comparison. Show the underlying starts. Require two different builders from one side within 30 seconds for a timing pair. Treat this threshold as a review aid. Do not infer scouting, intent or coordination. Require continuous enough samples to show whether a worker reserve would have fit between readings under unchanged spending.

Development depends on TEAM-04 owner attribution, construction events and resource samples. Parallel work on the recovery branch split JavaScript sequence matching, Python budget calculations and independent pytest/Node fixtures. Integration owns team grouping, the existing report and Edge keyboard and reload checks. Acceptance requires evidence of ordering, isolation, gap handling and a fresh team replay in the local report. See [local evidence and limits](project/PROOF.md#team-05-opening-comparison). Packaged verification and player benefit remain open.

## TEAM-06 - Cross-game 3v3 coaching

Use TEAM-02 through TEAM-05 and CAP-016 to rank one current opening issue against earlier selected 3v3 games. Reuse the existing 100-case search and conservative recurrence ranking. Count each signal only in measurable games. Require the same normalized player name, personal race, race mix per side, map and patch. Show counts and the previous measurable result in Replay Autopsy. A historical issue alone cannot activate a drill.

Parallel work split Python evidence matching from independent pytest API cases. Integration owns the case loader, timeline, priority transition test and headless Edge flow. Local acceptance requires play-order filtering, incompatible case exclusion, per-signal gaps, conflict handling and a recommendation that changes as evidence changes. [Checks and limits](project/PROOF.md#team-06-cross-game-coaching). Genuine matched games and packaged player acceptance remain open.

## TEAM-07 - Adaptive 3v3 training plan

Use TEAM-02 follow-up receipts, TEAM-06 rankings and CAP-018 explicit drill choices. In Practice, give one next step for the active drill. Narrow repeated issues to one decision. Require two consecutive distinct comparable follow-ups without the issue before reviewing an alternative. Recheck both games and offer a different current recurring target only through the existing replay confirmation. Preserve the active target until the player chooses.

The integrator owns the Practice route and replay handoff, with independent agent coverage of the progression rules. Use Node for receipt ordering and deduplication, pytest with the local API for selection changes and recurrence thresholds, and headless Edge for persistence and explicit switching. [Local evidence](project/PROOF.md#team-07-training-plan). Packaged and human acceptance remain open.

## TEAM-08 - Personal Performance dashboard

Design brief, 2026-12-14. The owner selected a dedicated Performance tab with a link to Practice, inline SVG charts and accessible tables. Keep Master Intel colors, keyboard navigation and offline operation. The chart adds rendering and maintenance work without a chart download or hosted service. The current drill and suggested change have separate labels. Use up to eight comparable openings in play order, show missing readings explicitly, and let each dated row open the replay. The active drill anchors the log. Without one, prefer the latest played selected 3v3 among 100 recent imports.

Depends on TEAM-06 observations and TEAM-07 recommendations. Agent ownership split Python chronology and independent pytest fixtures. Integration owns the local API, shared plan resolver, navigation and presentation. Acceptance requires signal isolation, correct game order, counts excluding missing readings, text equivalents, keyboard access and return to Practice. First visual evidence came from five synthetic games in Edge. See [local checks and limits](project/PROOF.md#team-08-performance-dashboard).

## TEAM-09 - Personal 3v3 postgame review

Extend Replay Autopsy with an ordered review of engagement losses, economy, army production and recovery. Depend on verified case records, explicit player selection, observed tracker events and TEAM-01 personal economy evidence. Split parser ownership and independent API checks across agents. Integration owns the Python ranking rules, existing replay presentation, short-game boundaries and keyboard checks in Edge.

Acceptance requires consistent roster results before calling a game a defeat, owner and enemy checks on deaths, independent visibility of missing samples and an understandable next action. A short game may support combat review while the five-minute drill remains withheld. Pytest checks time, attribution and outcomes. The local browser and parser checks are recorded in [TEAM-09 evidence](project/PROOF.md#team-09-postgame-review). Genuine confirmed-loss validation and player benefit remain open.

## TEAM-10 - 3v3 team coordination

Extend TEAM-09 in Replay Autopsy for an explicitly selected player with six combat streams. Rank up to three exchanges, distinguish nearby allied kills from casualties and simultaneous activity elsewhere, and prompt review of possible isolation only with sufficient evidence. Require a unique army birth and matching owner and full unit tag for a follow-up kill. Keep these observations available independently of match outcome and separate from saved drills.

The replay agent owns spatial and timing rules. The independent test agent uses pytest through the case API to check attribution, uncertainty and boundaries. The integrator owns tracker parsing, report wording and headless Edge checks for keyboard and narrow layouts. [Local evidence](project/PROOF.md#team-10-team-coordination) covers automated validation. Review the cues against observed replay footage before judging coaching usefulness.

## TEAM-11 - Cross-game teamwork

Use TEAM-08 compatible history and TEAM-10 exchanges. Require two distinct games per cue, exclude unavailable combat records and link recommendations to the source reports. Use pytest to check attribution and missing data, then Edge to check keyboard access and replay navigation. [Local evidence](project/PROOF.md#team-11-cross-game-teamwork). Player acceptance remains open.

## TEAM-12 - Adaptive teamwork drills

Use TEAM-11 cues and TEAM-08 history. Require recurrence, a narrower retry on relapse and two consecutive eligible games without the cue before suggesting another current recurring weakness. Preserve saved Practice choices. The progression agent owns chronology, the independent pytest agent checks API transitions and integration uses Edge for history navigation. [Local proof](project/PROOF.md#team-12-adaptive-teamwork). Human acceptance remains open.

## TEAM-13 - One 3v3 objective

Combine personal economic cues, TEAM-09 loss windows and TEAM-12 teamwork progress. The ranking agent owns deterministic selection and the test agent uses pytest to isolate conflicting evidence and identity. Integration uses Edge to check one consistent action and success check across Performance and Replay Autopsy. Preserve saved plans and withhold personalization without player selection. [Local evidence](project/PROOF.md#team-13-one-objective). Coaching usefulness awaits playtesting.

## TEAM-14 - Postgame improvement scorecard

Use TEAM-13 objectives and the existing ordered compatibility cohort. Capture an explicit local choice. Compare only the immediate prior matching game, distinguish replay cues from reported execution and carry a miss forward. The evidence agent owns eligibility and objective codes. The independent agent uses pytest for identity boundaries. Integration checks local transitions with Node and navigation in Edge. [Local evidence](project/PROOF.md#team-14-scorecard). Gameplay acceptance remains open.

## TEAM-15 - Longitudinal 3v3 report

Extend TEAM-14 scorecards in Performance. Require an ordered compatible cohort beyond eight games, confirmed-answer rates, separate unknowns, repeated misses, sustained completions, a review priority and accessible source links. The timeline agent checks cohort boundaries via pytest. Independent Node tests check answer attribution and streaks. Integration uses Edge to check score updates and navigation. [Evidence](project/PROOF.md#team-15-longitudinal-report). Player benefit remains open.

## TEAM-16 - Weekly 3v3 training

Use TEAM-15 history and TEAM-14 tracked objectives to propose replay rehearsal and two practice games. Keep one focus, respond to missing or missed reports and offer advancement after consecutive successes. The planning agent owns local calendar and selection rules. Independent Node tests cover boundaries and the integrator checks score updates in Edge. [Evidence](project/PROOF.md#team-16-weekly-training). Human assessment remains open.

## TEAM-17 - Synchronized 3v3 replay clips

Design brief, 2026-12-15. The owner chose small tracked markers with a hide toggle and one coaching question below the paired footage. The owner selected responsive inline SVG with a text equivalent. Use one area ring per eligible pane and one question per marked frame. The toggle must survive seeking. Verify loop binding against local Ujari data with Playwright, plus independent checks of placement and small screen keyboard behavior. No new dependencies. Keep the frame controls and local-only workflow. Show hidden enemies only on the observer side. Use questions for potential scouting gaps because an observation cannot establish player attention.

Design brief, 2026-12-15. The owner chose an expandable player inside each flagged moment and local synchronized frame sequences with one play/pause control and a keyboard scrubber. Use existing Master Intel disclosures. Automatic local rendering starts when Replay Autopsy opens for a selected eligible player. Pad the supported event by 15 seconds on each side where possible. Use the recorded camera center with normal and observer vision. Retain explicit unavailable states and label the existing reconstruction separately. Local JPEG sequences require more files but no new codec. No cloud capture, live telemetry or automatic playback.

TEAM-09 and TEAM-10 provide observed windows. CAP-012 and DEC-014 govern the local renderer. The planner agent checks game clocks, the renderer agent checks paired RGB and another agent tests case attribution, caching and failure boundaries. Integration owns automatic requests and keyboard playback. [First local evidence](project/PROOF.md#team-17-clips) uses synthetic images. Exact-build engine playback and human acceptance remain open.

## TEAM-18 - Independent replay perspectives

Extend TEAM-17 with separate SC2 replay starts, a shared camera schedule, exact loop checks and fresh cache keys. Keep the existing side-by-side controls. The renderer test agent checks protocol requests, timing and drift. The cache agent checks rejection of stale single-pass data. Integration owns actual engine verification using the authorized local replay, with raw footage kept outside Git. [Evidence](project/PROOF.md#team-18-independent-passes).

## TEAM-27 - League-aware replay checkpoints

### A6 — Player and sample identity (2026-12-27)

Codex owns this local follow-up on recovery base `9e56021`. Development uses
CAP-004 and the A1 fixtures. Integration uses the existing offline checkpoint
and opening models. Leave the staged release work separate.

- A6a. Withhold a personal checkpoint if the selected player is ambiguous,
  their analysis names another player, or their latest tick conflicts.
- A6b. Withhold the enemy median for a conflicting opponent identity or tick.
  Keep valid personal evidence, legacy records without embedded IDs and
  unique aligned samples usable. A later sample cannot change an earlier result.

Use Node replay fixtures to isolate each failure and check the valid result.
Use Playwright to check the rendered comparison with controlled inputs. If
the browser is unavailable, record the model results separately. Installed
acceptance still needs the Windows candidate, a genuine replay and owner review.

Local results on 2026-12-27, working changes over `9e56021` (CAP-004, TESTED).
Three new regression tests failed before the fix. The opening fallback also
accepted a duplicate roster ID after the scorecard stopped accepting it.
Both now use the same player check. A disputed tick breaks a run of capped
samples. The next unique tick remains usable.

- `node --test tests/js/league-coach.test.mjs` passed 15 tests for A6a, A6b
  and existing behavior. The league, Terran benchmark, replay clip and
  Master Intel M0 pytest suites passed 104 tests with isolated Flask dependencies.
- Playwright rendered the source component in Chromium with controlled 3v3
  fixtures at 1280 and 390 pixels. A conflicting tick had changed supply from
  20 to 99. Now the scorecard is unavailable. With an opponent ID mismatch,
  supply stays 20 and the enemy median is withheld. Valid data still shows
  20 versus 50. Changing league by keyboard preserved the values. The notices
  use the existing `--soft` text color on the dark background at both widths.
- The five working-file laws, eight Domain Laws tests and 23 architecture
  and shadow tests passed. The staged check covered the separate, pre-existing
  index. No installed-build or player acceptance claim. PROOF-NEXT-001 stays next.

### Prior work

A4 (owner request, 2026-12-26): compare at loop 6720 against same-build US Faster Terran ladder 3v3 player medians. Exclude self, current and later matches. Require reviewed, date- and roster-linked 3v3 ladder evidence for each ranked sample. Withhold thin or missing groups; display local unmatched context separately. Check with sc2reader for loop accuracy, independent cohort audit and synthetic rejection tests. A5: verify installed files against the tested candidate, preserve rollback, open the actual report and check clip jumps in Chrome on the desktop service. Depends on TEAM-19, CAP-004, local installation and independent rank evidence for numerical league results.

Owner request, 2026-12-26. Extend CAP-004 and TEAM-19. A1: Node tests compare the selected player's supply, workers, income and bank with aligned opponent medians at replay time, withholding incomplete samples and synthetic inputs. A2: distinguish recorded births, deaths and sampled supply pressure from idle queues and player intent. Verify against raw sc2reader events. A3: verify league-specific coaching and the evidence link on an imported match in the installed loopback app with browser checks. Require player confirmation for rank, a compatible reference set for peer percentiles and owner review for visual acceptance. No calibrated rank benchmarks or practice-state changes. Use native JS for offline derivation, ad-design for hierarchy and ad-visual-qa for rendered proof. If timing or clip coverage is missing, withhold the affected result.

A1 and A2 local model checks: node --test tests/js/league-coach.test.mjs (3 passed). Raw tracker cross-check on one local 3v3 replay matched the five-minute sample, births and losses. No causal or league percentile claim. A3 local browser flow verified on the source app using the separate local profile copy. Owner selected performance first, offline JavaScript and Gold for Terran 3v3. Use a bright comparison table and adjacent advice, stacked below 960px. Save only league preference by player, race and format. Keep the opponent median separate from coaching. A fresh Chrome profile showed the five-minute comparison before the clips. Mouse and keyboard opened the cap and loss events. A league change persisted without changing metrics. Three Node and 117 Python tests passed. A4 partial: offline same-build sample checked at loop 6720 with independent median recalculation. One player per median, minimum 10 per cohort as a reporting policy. Initially withheld league values. Follow-up A4: independently reviewed local comparison via SC2 Pulse (https://sc2pulse.nephest.com/sc2), US Season 69, random 3v3. Preselected seasonal Gold and Platinum profiles. Matched player IDs locally to same-build Terran stats, Dec 3–16 UTC. Adjacent observations must straddle the game, within seven days before its end and ten minutes after. Require one extra game, unchanged division and league, no conflicting arranged activity or cross-league players. Snapshot times are polling observations, not direct match IDs. A local sample with 16 Gold and 11 Platinum players meets the display rule; five games contribute to both groups. Independent median calculation and replay of the private evidence digest agreed. Aggregated snapshot only, no ongoing synchronization. Separate history-linked evidence from official match-ID records. Installed report and comparison view verified against served file digests with rollback. Population representativeness remains unverified. No ladder membership derived from preferences, 1v1, MMR or match results. A5 installed locally with rollback files. All eight served file digests matched the candidate. Installed loopback report verified in Chrome at 1440 and 1050 pixels, clip jumps and league persistence passed. Native WebView refresh and owner acceptance unverified. Tests passed: four Node, 119 pytest and eight Domain Laws. CAP-004 lifecycle and next proof unchanged.

## TEAM-26 - Crash recovery and broader validation

Open. Require complete Canyon and Voracity captures and 10 to 20 independent player-view matches. Use installed SC2 for native telemetry, replay trackers for observed outcomes and pytest for perspective isolation. Keep observer diagnostics out of calibrated results. [Checkpoint](project/PROOF.md#team-26-crash-recovery)

## TEAM-25 - Replay synchronization and independent validation

Require exact observed loops and complete two-second schedules. Reject stale frames, incomplete tests and duplicate matches. Validate the frozen TEAM-24 fit on two other local 3v3 matches, measure six-second loss errors against baselines and keep recommendations unchanged. Use local SC2 for observations, sc2reader for outcome labels and pytest for timing and data separation checks. Requires installed replay support, local matches and the original training audit. [Evidence](project/PROOF.md#team-25-independent-validation)

## TEAM-24 - Battle calibration

Audit six-second mortality using local player observations, existing simulator policies and tracker outcomes. Split by chronological contact episode. Include survivors and deaths. Compare accuracy, missed losses, false alarms and Brier scores against simple baselines. Preserve held-out evidence and disclose missing coverage. Use deterministic Python checks and a local SC2 telemetry pass. No changes to advice or scorecards. [Results](project/PROOF.md#team-24-calibration)

## TEAM-23 - Local battle simulator

Design brief, 2026-12-15. Extend TEAM-22 warning details with labeled, independent simulations. Keep the accepted player, visibility and recorded scorecard boundaries. Require visible unit state, build data and local terrain. Exercise shield spill, simultaneous attacks, cooldowns, targeting, pursuit and retreat with deterministic Python fixtures. Use local replay snapshots and headless Edge to compare targeting assumptions and confirm unsupported states. [Proof](project/PROOF.md#team-23-battle-simulation)

## TEAM-22 - Counterfactual combat

Design brief, 2026-12-15. Extend TEAM-21 warning details with recorded losses and independent upper bounds for pullback, own support and allied support. Require exact snapshot matches for estimates, game-build costs and separate mineral and gas values. Test timing, missing data, duplicate tags, range exposure and resource accounting. Verify both warning jumps against local replay evidence in Edge. Independent agents check the tracker and regression fixtures. [Evidence](project/PROOF.md#team-22-counterfactual-combat)

## TEAM-21 - Spatial responses

Design brief, 2026-12-15. Extend the approved SVG warning jumps with a player-side route, destination and text equivalents. Keep the toggle and manual playback. Compare a mobile ground unit's escape with nearby ground and air support at the warning frame. Require matching player observation, tracker identity, pathing data and build-specific speeds. Withhold missing evidence and exclude observer-only information. Independent agents check death attribution, blocked paths and release notes. Verify a genuine local SC2 snapshot and both timing outcomes in Edge. [Proof](project/PROOF.md#team-21-spatial-responses)

## TEAM-20 - Pre-loss decision windows

Design brief, 2026-12-15. Extend the approved TEAM-19 SVG player and toggle with dashed area marks, one question and keyboard jumps to the last qualifying samples. Keep playback manual. Require selected-player deaths attributed to an opponent by sc2reader and matching prior visible telemetry from the player pass. Verify unsupported warnings stay absent with synthetic tests and check real Ujari timing with Playwright. Parallel checks cover replay evidence and negative cases. [Proof](project/PROOF.md#team-20-decision-windows)

## TEAM-19 - Clip coaching and capture color

Extend TEAM-18. Accept a corrected local color decode and stale cache rejection for both image paths. Bind approximate areas to recorded camera centers and enemy unit samples in the same loop. Require world displacement for movement and observer evidence for hidden information. Verify against local Ujari and automated negative controls. Capture and cache agents own decoder and invalidation checks. Integration compares SC2 raw telemetry with paired frames and the coaching output. [Evidence](project/PROOF.md#team-19-clip-coaching)

## Replay Autopsy delivery program

### Economy and build timing

`TESTED` locally on 2026-12-09. The offline catalog contains all 51 builds
listed by [StarCraft2.ai](https://www.starcraft2.ai/en/build-orders), including
1,052 timed rows. The snapshot omits 26 untimed instructions and publisher
imagery. Reference timings depend on the game, build variant, and patch.

- The first replay screen shows one practice target. **Economy and build timing**
  expands on request and shows supply blocks, worker count plateaus, and
  mineral-bank windows through 5:00 where replay samples corroborate them.
- The build picker offers references matching the selected player's race and
  matchup. It uses observed first construction starts and comparable published
  single-structure steps. It withholds missing starts and ambiguous steps.
- Local browser proof used a genuine PvP replay. The first supply block was
  0:40–0:50. Against the selected 4-Gate reference, the first Gateway started
  at 1:14 versus 0:41. The library opened the requested ZvZ build and showed
  its Spire at 4:05.
- The portable Windows package built from `5861ff53db259d7377040c86b6c31beecf57d298`
  served all 51 builds and imported a genuine PvP replay as observed evidence
  with isolated application data on the development host. Clean Windows
  installation, WebView relaunch, and player acceptance remain `UNVERIFIED`.

**Priority:** First Master Intel product milestone after the existing baseline
acceptance. [DEC-015](project/DECISIONS.md#dec-015--prioritize-a-real-replay-autopsy-to-practice-milestone)
sets the product objective. SC2API below remains the capture workstream, with
its existing task IDs, prerequisites, and execution gate. Review the existing
Replay and Practice worktree changes when selecting the delivery baseline.

### Windows continuity and simpler coaching delivery

The owner confirmed a normal relaunch returned to an empty active drill after
the manual report and session receipt were visible. Resolve this baseline
failure before current-candidate Windows acceptance. Keep the supplied dark
visual treatment and use the existing shell, replay route, Practice route, and
Guided Execution. Preserve replay provenance and Strategic OS decision authority.

| Work order | Owned area and scope | Acceptance and validation |
| --- | --- | --- |
| MC-01 Desktop continuity | Desktop launcher and desktop tests. Keep one local browser origin across launches. A bind conflict must surface a clear startup error without silently choosing a second origin or opening another process's page. Leave prior browser data on disk. | Two launches of the same profile use the same URL. A conflicting bind fails safely. In packaged Windows, activate the replay-derived drill, save a session, close the app normally, and find the same target and receipt after reopening. Exercise legacy-profile handling separately. |
| MC-02 Live Coach and review | Guided Execution HUD, its style sheet, and focused tests. The immediate action and short reason lead. Manual reporting and end-session stay visible without scrolling at the supported desktop minimum. Review leads with the saved session and next action. | Use the observed No natural report. One click updates the recommendation, reports remain separate from checkpoint outcomes, and an empty checkpoint denominator reads as no reports. Keyboard traversal reaches primary controls and review returns to Practice. |
| MC-03 Replay and Practice | Existing Replay and Practice UI streams. Put one replay moment and one recommended drill first. Practice opens on the active target or one clear selection prompt. Keep detailed provenance, measurements and alternate targets accessible on demand. | Keyboard and rendered checks at desktop minimum and narrow browser layouts. Selecting the target updates Practice, the same target survives relaunch, and unsupported or unavailable evidence remains explicit. |

MC-01 is the first delivery slice. MC-02 presentation work and MC-03 contract
fixtures can advance independently of packaged Windows reacceptance. Any
actual new capture work follows the SC2API execution gate and stream order
below. Verify combined changes in an isolated candidate before promoting any
proof. Use short commits confined to a slice and preserve the current private
artifact for rollback. Historical browser state should be recovered only from
an identified local origin with a validated migration.

The simpler screens reuse the current theme and components. The design intent
is one next action, a reason where it changes the decision, and details
available on demand. No new frontend dependency is needed. Validate what a
player can find and understand in a rendered walkthrough before claiming the
information-density goal is met.

**Replay Autopsy presentation.** The first redesign slice keeps the supplied
dark navy and cyan treatment in the existing HTML and CSS. Once the player has
selected their identity, the first view pairs one replay moment with one
practice target. The split view has a visible handle and keyboard control.
Replay metadata and player selection share one disclosure below the comparison.
Frame provenance, the event timeline, and economy and build timing remain
available on demand. In a genuine PvP replay at 1280 × 800 and 420 × 820,
the practice action fits in the first view. Browser checks confirmed pointer
drag, keyboard control, timeline disclosure, and activation into Practice.
Clean Windows acceptance remains open.

**Remediation implementation.** MC-01 landed in `712cc15`, the HUD and review
slice in `81f3aa1`, and the Replay and Practice slice in `46b71c6`. The
[proof register](project/PROOF.md#remediation-candidate) records the clean
build, genuine replay, and Chromium relaunch proof. Packaged Windows
reacceptance remains open. The later same-loop actual SC2 capture work stays
queued under RA-02 and its SC2API prerequisites.

### First milestone and acceptance

Open one consented supported real 1v1 in Master Intel, identify the replay
player, and review one short event window. Compare the player and observer
perspectives on one replay clock, open the evidence for one coaching judgment,
then explicitly save a provisional drill and find it again after relaunch.
Use the existing reconstruction as an immediate labeled fallback. Full-match
rendering, inferred intent, and claims that a response changed the match or
improved the player are outside this milestone.

| ID | Pass condition | Required evidence |
| --- | --- | --- |
| RA-AC-01 | A supported genuine replay imports into one trusted case generation. Patch, matchup, and the explicitly selected player agree with replay metadata. Demo, wrong-player, corrupt, and unbound legacy inputs cannot save a personal replay-derived drill. | Sanitized production import record plus targeted negative tests. |
| RA-AC-02 | At the selected anchor, each actual frame identifies the same replay digest, compatible BaseBuild, and exact game loop. The player view corresponds to the recorded camera and fog setting. The observer view has explicit observer provenance. A mismatch or missing half withholds the rendered pair. | Both frame checksums, manifest, and an independent comparison against SC2 replay playback for camera, fog visibility, and observer state. |
| RA-AC-03 | The timeline distinguishes observer movement, visibility through fog, camera coverage, first relevant recorded action, and outcome. It displays only supported markers. Unavailable or sampled boundaries show unknown or an interval. Derived delay names its two endpoints. The verdict makes no claim that the player noticed a cue, intended an action, or caused the result. | One independently annotated genuine window plus fixtures for hidden, visible off-screen, visible on-screen, ambiguous action, and missing evidence. |
| RA-AC-04 | The report is usable while capture is pending. Timeout, cancellation, incompatible game build, missing frames, and stale results retain a labeled reconstruction or explicit unavailability. Retry stays bounded. Late frames from another case/player cannot attach. The timeline and comparison work with keyboard, visible focus, non-color labels, 390px width, 200% zoom, and reduced motion. | Focused contract tests plus rendered success and fallback checks on desktop and narrow layouts. Record actual time to usable report and to paired capture on the target. |
| RA-AC-05 | One explicit save persists the player-scoped practice target, criterion, and source anchor. Replaying a save does not duplicate it. A failed write preserves the previous target. After packaged-app close and relaunch, the target and one completed practice receipt are still present. | Focused persistence checks and a recorded same-install Windows walkthrough. |
| RA-AC-06 | Analysis, artifacts, and Practice operate locally. The existing loopback and Strategic OS authority boundaries hold. Sanitized receipts exclude raw replay data, personal paths, and private player identifiers. | Existing loopback/integrity regression checks, target offline run after prerequisites are installed, and one sanitized receipt review. |
| RA-AC-07 | Using the exact integrated Windows artifact, a named human can explain what the two views prove, identify one unknown, and save the next practice target without coaching from the tester. Record actual capture and separately exercise fallback. | Commit and artifact checksum, build manifest, Windows/SC2 versions, per-criterion verdict, and human acceptance. A passing fallback alone leaves rendered capture UNVERIFIED. |

### RA-STATS-01 — Post-match replay stats overlay

Add one optional stats overlay to the existing Replay Autopsy moment. The
player can inspect sampled economy and army value alongside the comparison
while the recommended practice action remains primary. Scope is the local
post-match report, with no live keyboard or game-input collection.

**Dependencies.** Development uses the existing Replay Autopsy comparison and
review anchor, explicit player selection, and locally stored observed replay
resource samples. The replay evidence stream owns optional tracker-backed
army mineral and gas value fields. The Replay UI stream can work from a
fixture matching that agreed sample contract, then integrate after the
provider passes its checks. Review uses the [branch workflow](#branch-workflow)
and combines the data and UI evidence before qualification. Clean-Windows
acceptance requires an exact-SHA candidate and a consented real replay.
Both the labeled reconstruction and rendered frames must support the overlay.
New SC2API capture work is independent of this item.

**Tools and domains.** Replay forensics and quantitative measurement use
the existing replay parser, normalization, and focused Python tests to
verify timestamps, player scope, sample means, and missing values. Accessible
interaction design uses existing Replay Autopsy HTML/CSS and browser DevTools
to verify the toggle, focus, comparison, and narrow layout against a real
replay. Use labeled fixtures for development when an approved replay is
unavailable and keep genuine-replay acceptance open. Packaging verification
uses the existing exact-build Windows acceptance workflow.

| ID | Pass condition | Required evidence |
| --- | --- | --- |
| RA-STATS-AC-01 | With a trusted observed case and an explicitly selected player, choose that player's nearest observed sample within 15 game seconds of the review window start. Break ties toward the earlier sample. Show the sample timestamp. A missing anchor or eligible sample displays unavailable; changing the player or case clears the previous result. Synthetic and unbound cases cannot produce observed overlay values. | Focused parser and sample-selection checks for the distance limit, ties, absent anchors, missing or stale data, and a genuine case with two selectable players. |
| RA-STATS-AC-02 | The snapshot identifies unspent minerals and gas, worker count, used and maximum supply, and the recorded mineral and gas value of the army where available. A recorded zero is shown as zero; absent fields are unavailable. The overlay labels the army figures as resource value. | Compare labeled fields and timestamp to the normalized samples for a genuine replay. Exercise missing army fields in an older saved case and a fixture with real zero values. |
| RA-STATS-AC-03 | Any opening average is labeled as an arithmetic mean of recorded samples through 5:00 or the end of available opening evidence, whichever occurs first. Show the covered interval and count for each displayed average. Omit unavailable values from the denominator, retain zeros, and show unavailable where no observations support a metric. | Fixture with uneven spacing, zeros, and missing fields; manually recompute one shown average from the displayed window and eligible samples. |
| RA-STATS-AC-04 | The overlay starts off. A visible keyboard-accessible toggle shows and hides the stats, with its state exposed to assistive technology. At desktop and narrow widths, the overlay leaves the split comparison, frame provenance, and practice action usable. It respects the route's 390px, 200% zoom, and reduced-motion checks. | Browser checks for toggle state, keyboard, narrow and desktop layouts, both frame sources, and preservation of the practice handoff. Record exact-artifact Windows acceptance separately. |
| RA-STATS-AC-05 | The feature reads the existing local selected-player case. It does not add external data transfer, input capture, or a change to practice persistence. | Diff and network review plus a local browser walkthrough with a consented replay. |

**Local proof, 2026-12-09.** The genuine fixture produced a 0:40 tracker sample
with 75 minerals, 0 gas, 14 workers, and 15/15 supply. An independent replay
parse reproduced the opening means of 421.9 minerals and 32.9 gas from 31
samples. An older case showed unavailable army values and retained its other
stats. Re-import restored the tracker fields under the same case ID. Switching
players reset the overlay and changed the displayed values.

The renderer now accepts a game loop for sc2reader review anchors. The browser
loaded the genuine 0:30 comparison at loop 480. A native check reached loop
640 for a 0:40 tracker anchor, and a repeat reused its distinct cache entry.
The snapshot uses the tracker clock, which can differ from the match
duration shown in the header. Browser checks exercised the default-off toggle,
keyboard operation at 390 pixels with reduced motion, the reconstruction and
rendered frame states, and no overlay-triggered network request.

**Acceptance continuation, 2026-12-09.** Against source `5c1aa0f`, native
Chrome zoom doubled the device pixel ratio and reduced the same browser
window's CSS viewport from 1,264 to 632 pixels. The overlay opened by
keyboard in normal document flow with no horizontal overflow, and the
practice action opened the active drill at both zoom levels.

The exact-source private installer (SHA-256
`cf4d21e924f6489caf56f1836d326fe2bad51623c34feb57ad5548acd9ae3c11`)
installed and launched in a clean Windows Sandbox with networking disabled.
The service stayed on loopback, the parser was ready, and the imported replay
matched the input bytes. The guest reported an unavailable SC2 renderer with a
reason and an available offline voice model. In the installed WebView, the
overlay showed a tracker sample, the practice action opened the supply-headroom
drill, and Guided Execution produced a visible saved receipt. The automated
normal-close check could not observe process exit after requesting close.
A controlled process restart in the same guest profile retained both the drill
and the receipt with its original saved timestamp. The focused, exact-source
test run passed 44 tests.
Normal-close persistence, microphone recognition, and the owner walkthrough
remain unverified under `PROOF-NEXT-001`.

### Next session checkpoint

On 2026-12-13 the private installer from 306cc86 passed clean offline Windows Sandbox install, genuine replay import, reconstruction fallback, manual reporting and normal close with exit 0. The same drill and receipt timestamp appeared on relaunch. On 2026-12-27 the owner tried the same build on the Windows host. The drill and 11:43 AM receipt survived restart. The owner identified the manual report, was unsure they saw the change from reconstruction to rendered frames and requested a simpler screen. Human acceptance remains open. See the [Windows proof record](project/PROOF.md#windows-continuity-on-306cc86).

Retest the 306cc86 replay scenario with a simpler review. Have the player explain the drill and distinguish reconstruction, engine frames and manual reports without coaching. Record the player's own explanation and any confusion before reconciling PROOF-NEXT-001. Keep the Autopsy implementation gate in place.

#### PROOF-NEXT-001 player review

The [27 December walkthrough](project/PROOF.md#player-walkthrough-on-306cc86) exposed a clarity problem. The player could choose a drill after a prompt but was unsure they saw the image source change. The owner requested a simpler interface with minimal navigation and a Meshy 3D illustration. Review a labeled synthetic example first, keeping the illustration distinct from replay evidence. Keep the next action and its reason visible together. Let the player inspect the source without leaving the review.

Use a local browser to check keyboard access and the number of steps. Use the packaged Windows app with a consented replay for the human retest. Check that the player can explain the source and action unaided, that a manual report is still attributed to the player, and that the same drill and receipt survive restart. The example alone cannot clear BLK-001.

The owner chose one screen with the action and reason first, then a short interactive timeline. The offline preview embeds a still of one original Meshy supply beacon to avoid a live 3D renderer and a picture change. Startup time and battery use were not measured. All four times and supply counts are illustrative. Selecting a time updates the count and explanation. One click opens a timing exercise in place, with no saved practice plan.

Local preview `Supply-review/index.html` (SHA-256 `6c73aadc083096f14cbf8579cf37c822f0faeec3178ccd319aab9ce9731c8c42`) is separate from the Windows build. In offline Edge, Playwright checked ten viewport sizes, including 320 × 640 and 1280 × 768. The action and timeline fit on screen. Moving from 0:40 to 0:20 changed 15/15 to 13/15 and updated the explanation while the labeled illustration stayed fixed. Keyboard selection, touch input, source disclosure and return to the selected time passed. No external requests were observed. If the player still needs help to identify the action or mistakes the illustration for replay evidence, the clarity problem remains open.

For the next private preview, the owner chose one large replay with the action above and event jumps below. Switching between player and observer keeps the same moment. The suggested route is optional and estimated. `Video-review/index.html` reviews the existing [TEAM-18 capture](project/PROOF.md#team-18-independent-passes) at 8 fps using exact paired frames. This avoids conversion and requires the adjacent local frame folder (41.7 MB). Keep the capture and practice data private. The browser saves only the drill and last valid response for this clip.

Offline Edge checks with Playwright on the private preview (review.js SHA-256 prefix `b58e8abeb05624ca`) covered ten viewport sizes, all 350 frame decodes, normal and half speed, keyboard and touch input, missing-frame recovery and trial comparison. At loop 22080, switching views revealed the observer-only Swarm Host without advancing time. The drill returned to the selected frame. These are checks of a standalone 3v3 review. Timing differences between attempts do not establish match improvement or a prevented loss. The 1v1 Windows retest and player acceptance remain open.

The owner requested access to the full feature set from the gold MC icon. The [private Windows integration](project/PROOF.md#private-windows-coach-integration) starts at Home, keeps the Ujari lesson under Video and shows its last timing separately in Practice and Performance. The acceptance check is to import a different real replay, select its drill, try the video lesson and confirm the original target remains selected after reload. Retain the existing backend and profile. Keep private footage outside the repository. Generalizing the lesson to every replay is outside this integration.

#### Per-replay video lessons

**VL-5 · Coach Lens A and guided timing.** The owner selected the battlefield
composition in mock A, the three lenses, annotated replay and same-clock
views beside evidence, meaning and the next action. Add two short suggestions
for survival and production at the main. Use the selected player's evidence,
distinguish advice from observations and never use a hidden enemy for a
player cue. Carry a supported focus time into the existing guided build
without replacing build steps or inferring live scouting.

The owner chose on-demand capture at 8 fps on removable D: for smoother
playback over the lower-cost 4 fps alternative. The app, original replays,
history and short lessons stay on their existing drive. No cloud or paid
assets. Development depends on VL-4's integrity-checked player, replay clock,
local SC2 runtime, recorded camera and existing drill persistence. Check
playback past the lesson to the last game loop, synchronized visibility,
bounded storage, unavailable-drive recovery and replay-to-build timing.
Use SC2 and Pillow for authentic frames, Flask and pytest for storage and
selection boundaries, JavaScript tests for game-clock conversion and fog,
and offline Edge for the one-screen journey. Test renderer and build reminder
independently before integration in the recovery working tree. The owner's
walkthrough and target Windows evidence remain separate from mock selection.
Retain PROOF-NEXT-001 as the only next proof.

**VL-5 gameplay protection.** The owner reported interference during live
capture. Keep the primary display clear while playing. Depend on Windows
display, process and window metadata plus the existing SC2 controller.
Check the second monitor before launch, stop only the owned replay when a
game appears or the monitor changes, and keep completed short videos usable.
Test both camera passes with fake controllers and the local Flask client.
Use headless Edge to check the waiting state, cancellation and view switching.
Keep one interrupted capture in the current process to avoid trusting loose
frames on removable D:. Outside gameplay, separately verify focus, actual
engine shutdown, restart and playback through the result on Windows with
the owner's permission. Record evidence under VL-5 in the proof register.

**VL-5 · Automatic full-match continuation.** The owner superseded manual
resume for requested full matches. Keep short lessons and new imports separate.
Development depends on the existing VL-5 checkpoint, capture lock and Windows
guard. Integration requires the original D: volume and the same selected player.
Acceptance requires two extended displays, local SC2 and a compatible replay.

- VL-5A. Queue once, interrupt twice and finish both views from saved frames.
  Use Flask tests with controlled engine calls and an interrupted observer pass.
- VL-5B. Never fall back to display 1 or 3. Check processes, full-screen
  windows and display 2 through ten continuous clear seconds after each pause.
  Use Windows guard tests for disconnects, failed probes and new game starts.
- VL-5C. Show the wait and let the player cancel it. Check in Edge and
  the Windows app. Verify real interruption, focus and playback separately.
  If live capture is unsafe, record the gap and use isolated controller tests.

**VL-6 · Finish the everyday replay workflow.** Integrate on the existing
recovery checkout starting at `884840f` with the tested VL-5 continuation
patch. Keep one writer in this checkout. Review independent draft files
from private scratch directories before incorporating them. This extends
the current product, without starting the separate Autopsy packet branches.

| ID | Outcome and failure check | Evidence, tools and dependencies |
| --- | --- | --- |
| VL-6A | A requested match recovers on reopening Coach. Stop on game start, wrong disk, changed player, changed replay or missing display 2. Never rely on an unverified partial frame. | Integrator. Extend VL-5 capture and storage. Use Python checkpoint and interruption tests, real Windows guard checks and a compatible two-view SC2 recording on D: through the result. |
| VL-6B | Show the state of saved lessons and allow recovery for eligible imports. Never choose a player for the owner. Keep short clips separate from the full-match request. | Integrator. Check real library coverage locally and use isolated browser fixtures to test waiting, failure and recovery. Depends on supported camera data and the selected player. |
| VL-6C | Show activity over time and the correct match-average APM. Changing time or player must not mix evidence or suggest speed proves skill. | APM draft and integrator. Check sc2reader event attribution against the stored replay, boundaries with pytest and the cursor in Edge. Depends on recorded commands and replay time. |
| VL-6D | Compare compatible local references with source and timing visible. Withhold missing or incompatible evidence and never treat a demo as a real master. | Comparison draft and integrator. Use existing case records, compatibility checks and negative fixtures. Genuine master claims require a traceable compatible source under BLK-002. |
| VL-6E | Take one saved lesson into practice and check the same measure in a later replay. Show what changed and why unmatched games are excluded. | Practice draft and integrator. Use browser-owned practice records, controlled replay pairs and reload tests. BLK-003/004 require separate expert review and repeated real use. |
| VL-6F | A private Windows build can reopen the workflow, present its limits and preserve user data. | Integrator. Run native safeguards, regression suites, offline Edge, packaging and a bounded Windows check. Record untested hardware behavior and PROOF-NEXT-001 separately. No new publication or human acceptance is implied. |

**VL-6 checkpoint · 2026-12-30.** See the [local evidence and limitations](project/PROOF.md#vl-6-everyday-replay-workflow).
VL-6A–E have implementation and local checks. VL-6F includes the
illustrated manual, export and Windows package qualification. Python, Node
and isolated Edge replay checks precede the exact-build test. The genuine
smoke test refused an uncommitted source tree even though parsing and
persistence passed. Repeat it against a clean copy of the exact commit
and artifact. Preserve unrelated files in the working checkout.
Leave the owner test, microphone or explicit manual fallback and a live
game transition on the target machine under PROOF-NEXT-001. No new proof
event, release decision or expert-comparison claim.

**VL-6F · Windows v1.15.0 distribution · 2026-12-31.** The owner requested
a GitHub release and will reinstall separately. The base is the tested
recovery build `6fc1e45`. Keep main, its required checks and the release
workflow unchanged. Use the existing tag build and draft review.

| Check | Acceptance and evidence |
| --- | --- |
| VL-6F.1 | Match the app, installer and tag versions. Run Python, Node, project state and Domain Laws checks on the release tree. Reject drift from the verified controls. |
| VL-6F.2 | Use the Windows Actions run for the exact tag. Verify installer, ZIP and dependency inventory against the manifest and checksums. Inspect packaged assets and run the saved replay check locally. Hold the draft on a discrepancy. |
| VL-6F.3 | Read back the published release, exact tag commit and all five downloads through GitHub CLI. Keep the earlier installer and data backup guidance for rollback. Clean Windows installation and unaided player acceptance remain under PROOF-NEXT-001. |

**VL-6F.1–3 evidence, 2026-12-31.** The clean release tree passed the
replay check with both artifact identities. The packaged UI played the
saved match through the result using the tagged backend in isolated Edge.
GitHub returned [v1.15.0 as Latest](project/PROOF.md#public-windows-release-v1150).
All five public file hashes matched run `52904639908`. The occupied desktop
port prevented a separate native launch. Keep clean Windows installation,
live interruption and the player walkthrough under PROOF-NEXT-001.

**Player guide for VL-4 · 2026-12-29.** Extend the existing shell with Help
for the current screen. Use one HTML source for the on-screen topics and
printable PDF. The walkthrough exposed confusion about the clip end time.
Check that the player can find the full report, compare views, interpret
match APM and follow a drill without mistaking a player report for replay data.
Keep the earlier Meshy illustration separate as an example.

Use the existing offline routes and local screenshots without names or
paths. Use isolated Edge to check focus, pause, return and narrow windows,
PDF extraction and page renders for the contents and images, and the Windows
shell for Save As. A lost video position or an unavailable offline topic
fails the guide check. Keep assisted use separate from the unaided walkthrough
in ACT-003. See [local evidence](project/PROOF.md#player-guide-and-clip-timing).

**VL-4 · Coach lenses and match APM · 2026-12-28.** The owner chose the full
one-screen composition and delegated the rendering choice to balance quality
and resource use. Keep the existing offline frame player. Layer accessible
HTML controls and event-driven SVG on the paired capture to avoid a second
decoder, continuous drawing, downloads or new services. Keep the gold MC
launcher and the existing navigation. Use the existing case and verified
practice target only. No inference of player attention from camera position.

Acceptance requires Economy, Attention and Positioning on one clock, a
toggle for annotations, paired player/observer thumbnails, timestamped
evidence, interpretation and next action, and a revalidated handoff to
Practice. Identify match-average APM by player from the replay itself or
show it as unavailable. Check missing frames, hidden cues, changed player
and narrow screens. Use parser and player tests for attribution, local
Edge screenshots for layout and keyboard checks, and an independent agent
review of playback and packaging. First observable check is the Sanctuary
supply moment and its two views, followed by Ujari fog-of-war. Acceptance
still needs a real player walkthrough under PROOF-NEXT-001.

Local checks are recorded under [VL-4](project/PROOF.md#vl-4-coach-lenses-and-match-apm).
The active practice target is the case’s supported correction. A lens is
a way to inspect evidence and cannot replace the target. An unavailable
APM value must never be displayed as zero.

The owner expanded the private integration to automatic lessons on import.
This extends TEAM-17 and the existing player review. It does not authorize
the gated Autopsy program, a public release or a change in evidence status.

- **VL-1** Import two consented replays using the same filename. After the
  player chooses a perspective, show the action above one player and the
  timeline below. The clip must change with case or player. Refuse mismatched,
  synthetic, unsupported or stale footage. Exercise with Python contract tests,
  JS model tests and isolated local browser imports.
- **VL-2** Use the existing local SC2 renderer for a short paired clip. Keep
  playback manual. Support keyboard seeking, half speed, a suggestion toggle
  and view switching at one instant. If SC2 is busy, play a clearly marked
  reconstruction and check again while the lesson is open. A broken clip
  must never open an example. A fresh paired render needs a compatible local
  installation, map, build and available game process.
- **VL-3** Opening a lesson must not replace a practice target. Only an
  explicit save from a supported report may do so. Verify selection,
  persistence and reload in an isolated profile. Keep the original MC
  example explicitly separate and outside Git.
- **Dependencies and proof** Reuse persisted player reports, tracker evidence,
  TEAM-17 capture, TEAM-18 paired views and the existing Windows runtime.
  Replay timing analysis binds loops to samples. Browser QA checks the
  approved dark, one-screen design at 1366×768 and 1050×700, using cyan
  for observations and amber for the focal moment. The installed Windows
  application rendered three player-specific clips across two imports on
  2026-12-28 UTC. A follow-up used the same Ujari window while another
  SC2 render was running. The lesson resumed automatically. Keep both
  perspectives, 8 fps sampling and the original event times when
  comparing cold render times. See the [live retry and timing
  evidence](project/PROOF.md#automatic-retry-and-first-render-on-windows).
  Record unaided comprehension under PROOF-NEXT-001 before acceptance.

### Parallel streams and ownership

While `PROOF-NEXT-001` is open, Proof may prepare the annotation rubric,
consented replay selection, and acceptance script on paper. Evidence and UI
may prepare labeled synthetic scenarios and review existing work without
starting the gated implementation. Integration prepares the baseline review.
After baseline proof and bounded packet approval, the integrator lands
`RA-00` (including SC2API-002). The contract covers case generation, player,
patch/BaseBuild, game loop, evidence provenance, missingness, and capture
result/recovery. It supplies explicitly synthetic examples for consumers.

All implementation packets below are queued. Name an owner before changing a
packet to active. Files listed are ownership boundaries and include both
existing and planned paths.

Preparatory scenarios for the shared contract use synthetic events and a
fictional case identity. Keep them distinct from the consented Windows replay.

| Scenario | Observable result |
| --- | --- |
| Observer movement precedes player visibility | Show the observer movement separately. Withhold a player exposure time until visibility evidence exists. |
| Threat is visible on the minimap but outside the recorded camera | Preserve the visibility and camera distinction. Withhold a claim about what the player noticed. |
| Threat enters the recorded camera viewport and a relevant command follows | Show both supported endpoints and their derived interval. Label relevance as a coaching interpretation when it is uncertain. |
| Visibility is sampled or the relevant command is ambiguous | Use the observed bounds or mark the evidence unknown. Withhold any unsupported exact delay. |
| Capture returns a wrong loop, stale case generation, or missing perspective | Withhold the actual frame pair. Keep the labeled fallback and preserve the active target. |

Baseline review on 2026-12-09 identified the existing Replay route, capture
client, shell navigation/style and reconstruction assets, Practice handoff,
and their focused tests as one candidate for review from the recovery
worktree. Keep the manual backup changes with their own proof records. If the
baseline omits those changes, reconcile the corresponding backup source and
test references in the ledger for that snapshot. Keep the earlier installer
and private replay evidence outside every branch.

On recovery base `f698d42` plus local changes, the existing Python 3.12 build
environment ran `python -m pytest -q tests --disable-warnings` with 255
passing tests and one skip. Node syntax checks passed for the four changed
Master Intel modules, and all three referenced reconstruction images exist.
These results qualify the inspected worktree for baseline review. Repeat the
checks against the exact clean candidate after selecting its contents.

| Packet | Owner and branch | Write boundary | Start dependency and review evidence |
| --- | --- | --- | --- |
| RA-00 Shared contract | Integrator, `feat/autopsy-contract` | Autopsy and SC2API-002 contract docs and shared example fixtures | Baseline proof and packet approval. Review versioned contract, fixtures, and file ownership before fan-out. |
| RA-01 Replay evidence | Replay semantics, `feat/autopsy-evidence` | `replay_intelligence.py`, `tests/test_replay_intelligence.py`, evidence fixtures | RA-00. Demonstrate deterministic anchor and evidence classification, fail-closed unknowns, and RA-AC-01/03 negative cases. |
| RA-02 Local capture | Capture owner, `feat/autopsy-capture` | SC2API-003/004/005/006/009 server, adapter, storage, and corresponding tests | RA-00 and the task-level SC2API dependencies. Demonstrate same-loop paired provenance, bounded jobs, and RA-AC-02/04/06 failure cases. |
| RA-03 Replay experience | Replay UI owner, `feat/autopsy-replay-ui` | `static/master-intel/routes/replay.js`, replay-specific styles, `static/master-intel/lib/api.js`, capture UI/recovery/accessibility tests | RA-00; develop against contract fixtures with RA-01/02 in flight. Integrate actual providers after their interfaces pass. Demonstrate RA-AC-03/04. Own the UI portions of SC2API-007/008/010. |
| RA-04 Practice handoff | Practice owner, `feat/autopsy-practice` | `static/master-intel/app.js` Practice persistence, Practice route, dedicated Practice tests | RA-00; use a fixture for the handoff while Replay UI is in flight. Demonstrate RA-AC-05. Any changes within the Replay route go through RA-03. |
| RA-05 Proof and packaging | Windows acceptance owner, `test/autopsy-acceptance` | Independent replay rubric, proof harness, diagnostics/Settings portion of SC2API-008, SC2API-011 packaging and SC2API-013 acceptance paths | Prepare now. Bind final evidence after RA-01 through RA-04 are integrated. Own RA-AC-06/07 evidence and exact-artifact reruns. |

The integrator owns shared shell changes outside the Practice persistence
scope, existing shared regression files, SC2API-012 reconciliation, and final
wiring between streams. Add this execution record beneath the table when a
packet is assigned: packet ID, named owner, worktree path, branch, base SHA,
head SHA, disposition (active, blocked, in review, integrated), checks and
outcomes, and review link or local review reference. A blocked owner records
the failed transition, evidence, and prerequisite there. Independent packets
continue.

### Branch workflow

1. **Select the base.** Review the current recovery checkout and its diff.
   Preserve pre-existing work and the frozen private candidate. Obtain a
   reviewed clean baseline commit that includes the Autopsy/Practice changes
   selected for delivery. Verify its SHA and use it for a short-lived
   `integration/replay-autopsy` branch. A dirty checkout is evidence for review
   and cannot by itself be the branch base.
2. **Isolate the work.** Land RA-00 on integration and record its commit.
   Start one short-lived branch and sibling worktree per packet from that
   contract commit. Example PowerShell commands for authorized execution:

   ```powershell
   git status --short --branch
   git worktree list
   git show --no-patch --oneline $AutopsyBaselineSha
   git worktree add -b integration/replay-autopsy ../sc2-autopsy-integration $AutopsyBaselineSha
   # After RA-00 is reviewed and integrated, set $AutopsyContractSha to the accepted commit.
   git worktree add -b feat/autopsy-evidence ../sc2-autopsy-evidence $AutopsyContractSha
   ```

3. **Review each packet.** Keep one writer per worktree and atomic commits.
   Worker handoff includes base/head SHA, diff scope, criterion IDs, exact
   commands and outcomes, fixture limits, and unresolved failures. The
   integrator reviews shared-file changes and queues only reviewed heads.
4. **Integrate serially.** Evidence and Capture can land in either order after
   the contract. Replay UI and Practice can land in either order after their
   provider interfaces pass. The integrator adds the end-to-end wiring, then
   integrates Proof and packaging. Use a private candidate worktree based on
   the exact current integration head to create and test the combined merge.
   Advance integration with `git merge --ff-only <tested-sha>` from its
   worktree after confirming its head still matches the candidate's recorded
   base. Re-run if integration moves. For shared branches merge updates into the
   feature branch with review and avoid force-push. Resolve conflicts with both
   owners.
5. **Gate and record.** At each merge candidate, run packet checks, relevant
   regressions, `python scripts/check_project_state.py`, and verify the diff.
   Before milestone acceptance run the full suite and the RA-AC target
   walkthrough. Record the tested combined SHA. Use the existing
   [project-state workflow](../.github/workflows/project-state.yml) when a
   PR is authorized. Its existing triggers and the
   [Master Intel workflow](../.github/workflows/master-intel-m0.yml) do not
   automatically qualify local integration branches. Run local checks there
   and require an exact-SHA private artifact for Windows acceptance.
6. **Close or recover.** A failed candidate stops advancement of the integration
   ref. Fix it from the last reviewed integration SHA and rerun affected gates.
   For an already merged regression use a reviewed revert on integration and
   keep the earlier evidence attached to its original SHA. Archive reviewed
   results before retiring clean topic worktrees. Push, PR creation, protected
   merges, and publication follow their existing authorization boundaries.

The integration milestone is `PROOF-AUTOPSY-001`. Keep it planned while
`PROOF-NEXT-001` is open. Once the baseline is reconciled, update the ledger
and proof register together when promoting the next event. Green unit checks,
synthetic browser runs, and a private build qualify only their own evidence
classes.

# Adopted program SC2API — Local replay-rendering integration

- **Adoption date:** 2026-09-14
- **Adoption authority:** Explicit project-owner instruction
- **Source proposal:** `artifacts/design/backlog-proposals/proposed-backlog.json`
- **Source proposal SHA-256:** `a03ab359f8feb4d114b7e647b3dc6f7e9b9ca832c1f901615bb6d100eb8a4d39`
- **Adoption status:** Accepted into this canonical backlog; implementation is not started
- **Execution authority:** None until a bounded implementation packet is approved
- **Execution gate:** Reconcile `PROOF-NEXT-001` before starting `SC2API-002`

## Accepted scope

“StarCraft API” means the existing local PySC2/`s2clientprotocol`
replay-rendering integration backed by the installed StarCraft II binary. The
program hardens and productizes that bounded replay-review path. It does not
authorize Battle.net web APIs, browser-direct credentials, live-process
telemetry, game-memory inspection, input automation, bot behavior, or any
unreported battlefield-truth claim.

The Strategic OS event log and player reports remain live authority. API-rendered
player POV and observer truth are postgame replay evidence and remain visibly
distinct. Tactical reconstruction remains the deterministic fallback. The
saved Proofloom proposal remains provenance for this adoption, not a second
canonical backlog.

## Portfolio sequence

| Task | Canonical status | Depends on | Bounded outcome |
| --- | --- | --- | --- |
| SC2API-001 | ACCEPTED | none | Scope and authority decision recorded as `DEC-014` |
| SC2API-002 | NOT_STARTED | SC2API-001, PROOF-NEXT-001 reconciliation | Versioned request, result, error, provenance, timeout, cancellation, cache, and fallback contract |
| SC2API-003 | NOT_STARTED | SC2API-001, SC2API-002 | Existing installed-game capture adapter hardened and tested |
| SC2API-004 | NOT_STARTED | SC2API-002, SC2API-003 | Bounded capture orchestration with idempotency, timeout, cancellation, and queue limits |
| SC2API-009 | NOT_STARTED | SC2API-001, SC2API-002, SC2API-003 | Loopback, path, process, payload, privacy, and abuse controls |
| SC2API-005 | NOT_STARTED | SC2API-004, SC2API-009 | Versioned loopback readiness, job, cancellation, result, and artifact API |
| SC2API-006 | NOT_STARTED | SC2API-004, SC2API-005 | Capture artifacts bound to trusted replay and case generations |
| SC2API-007 | NOT_STARTED | SC2API-005, SC2API-006 | API-rendered evidence integrated into Master Intel replay review |
| SC2API-008 | NOT_STARTED | SC2API-005, SC2API-006, SC2API-009 | Truthful diagnostics, negative states, retry, and recovery |
| SC2API-010 | NOT_STARTED | SC2API-007, SC2API-008 | Keyboard, screen-reader, zoom, responsive, and reduced-motion acceptance |
| SC2API-011 | NOT_STARTED | SC2API-003, SC2API-004, SC2API-005, SC2API-009 | Pinned packaging, protocol compatibility, exact-source artifacts, and CI |
| SC2API-012 | NOT_STARTED | SC2API-006, SC2API-007, SC2API-008, SC2API-010, SC2API-011 | Post-implementation Canonical Project State reconciliation |
| SC2API-013 | NOT_STARTED | SC2API-011, SC2API-012 | Clean-Windows genuine-replay reacceptance of the changed artifact |

## Adopted task packets

### SC2API-001 — Ratify the StarCraft API integration boundary

- **Outcome:** Accepted as the local PySC2/`s2clientprotocol` replay renderer;
  `DEC-014` records the authority boundary.
- **Excluded:** Battle.net web data, live client telemetry, live-process access,
  browser-direct credentials, and cloud execution.
- **Evidence:** Explicit owner adoption plus the source proposal checksum.
- **Lifecycle effect:** Decision accepted; no implementation or capability state
  was promoted.

### SC2API-002 — Define the versioned integration contract

- **Owns:** `docs/starcraft-api-integration-contract.md`
- **Acceptance:** Inventory existing replay/capture surfaces; define trusted case,
  replay, player, patch, BaseBuild, render, idempotency, result, evidence,
  timeout, cancellation, cache, and stable error contracts; preserve Strategic
  OS non-mutation and tactical-reconstruction fallback.
- **Validation:** `python3 scripts/check_project_state.py`
- **Terminal evidence:** Reviewed contract, endpoint/state map, error/recovery
  matrix, and evidence-class map.

### SC2API-003 — Harden the installed-game capture adapter

- **Owns:** `sc2_frame_capture.py`, `tests/test_sc2_frame_capture.py`,
  `tests/test_protocol_compat.py`
- **Acceptance:** Validate request bounds; resolve exact replay builds; preserve
  patched protobuf compatibility; separate player POV from observer truth; map
  failures to stable errors; cover success, unavailable, mismatch, missing
  render data, map fallback, naming, and concurrency.
- **Validation:** `python3 -m pytest -q tests/test_sc2_frame_capture.py tests/test_protocol_compat.py`
- **Terminal evidence:** Passing focused tests and contract-to-code traceability.

### SC2API-004 — Add bounded capture orchestration

- **Owns:** `sc2_capture_service.py`, `tests/test_sc2_capture_service.py`
- **Acceptance:** Enforce worker and queue bounds, idempotency, progress, timeout,
  cancellation, retry, clean shutdown, and fail-closed partial-result handling.
- **Validation:** `python3 -m pytest -q tests/test_sc2_capture_service.py`
- **Terminal evidence:** Passing queue, timeout, cancellation, retry, and failure
  tests plus measured bounded behavior.

### SC2API-009 — Enforce the integration security and privacy boundary

- **Owns:** `sc2_api_security.py`, `tests/test_sc2_api_security.py`,
  `docs/security/starcraft-api-threat-boundary.md`
- **Acceptance:** Reject non-loopback, cross-site, cross-origin, traversal,
  oversized, saturated, substituted-artifact, and diagnostic-leak paths; launch
  only the expected local executable; introduce no provider credential path.
- **Validation:** `python3 -m pytest -q tests/test_sc2_api_security.py`
- **Terminal evidence:** Passing adversarial tests, threat review, and sanitized
  diagnostic sample.

### SC2API-005 — Expose the versioned loopback API workflow

- **Owns:** `app.py`, `tests/test_sc2_capture_api.py`
- **Acceptance:** Provide bounded readiness, submission, status, cancellation,
  result, and trusted artifact endpoints with stable unavailable, stale,
  saturated, failed, cancelled, and timed-out responses; preserve existing
  application routes.
- **Validation:** `python3 -m pytest -q tests/test_sc2_capture_api.py`
- **Terminal evidence:** Passing Flask contract tests and endpoint/error inventory.

### SC2API-006 — Bind capture artifacts to trusted replay generations

- **Owns:** `case_workspace.py`, `tests/test_sc2_capture_integrity.py`
- **Acceptance:** Bind capture manifests and checksums to case generation, replay
  digest, request, renderer, patch, BaseBuild, player, and timestamp; reject
  drift and interrupted writes; require regeneration for unbound legacy data.
- **Validation:** `python3 -m pytest -q tests/test_sc2_capture_integrity.py`
- **Terminal evidence:** Passing tamper, interruption, stale-cache, legacy, and
  regeneration tests plus an example versioned manifest.

### SC2API-007 — Integrate API-rendered evidence into replay review

- **Owns:** `static/master-intel/routes/replay.js`,
  `static/master-intel/sc2-api.css`, `tests/test_sc2_capture_ui.py`
- **Acceptance:** Offer capture only for trusted cases with explicit player
  identity; expose progress and terminal states; label player POV and observer
  truth separately; show provenance; never mutate the active drill implicitly.
- **Validation:** `node --check static/master-intel/routes/replay.js` and
  `python3 -m pytest -q tests/test_sc2_capture_ui.py`
- **Terminal evidence:** Passing UI tests and rendered desktop/narrow state proof.

### SC2API-008 — Add diagnostics, negative states, and recovery

- **Owns:** `static/master-intel/routes/settings.js`,
  `static/master-intel/lib/api.js`, `tests/test_sc2_capture_recovery.py`
- **Acceptance:** Distinguish installation, BaseBuild, dependency, runtime,
  graphics, queue, integrity, and artifact failures; preserve stale values;
  provide bounded retry, cancellation, re-import, Scan and Repair, `SC2PATH`,
  and tactical-reconstruction recovery without unsafe DLL advice.
- **Validation:** JavaScript syntax checks plus
  `python3 -m pytest -q tests/test_sc2_capture_recovery.py`
- **Terminal evidence:** Passing recovery tests, rendered failure states, and a
  privacy-bounded support sample.

### SC2API-010 — Prove accessibility and responsive operation

- **Owns:** `tests/test_sc2_capture_accessibility.py`
- **Acceptance:** Verify keyboard reachability, focus restoration, non-noisy live
  announcements, non-color-only evidence distinctions, 200% zoom, 390-pixel
  width, and reduced-motion behavior across success and recovery states.
- **Validation:** `python3 -m pytest -q tests/test_sc2_capture_accessibility.py`
- **Terminal evidence:** Automated results plus keyboard, screen-reader, zoom,
  desktop, and mobile rendered evidence.

### SC2API-011 — Qualify dependencies, packaging, and CI

- **Owns:** `requirements-desktop.txt`, `requirements.txt`, Windows build scripts,
  `.github/workflows/windows-release.yml`, `.github/workflows/master-intel-m0.yml`,
  and `tests/test_sc2_api_packaging.py`
- **Acceptance:** Pin direct dependencies; retain patched protocol compatibility;
  package required modules; run integration/security/integrity tests before
  upload; bind private artifacts to commit, run, inventory, size, and checksum.
- **Validation:** Focused protocol, packaging, desktop, and project-state tests.
- **Terminal evidence:** Passing tests, dependency inventory, exact-source build
  manifest, checksums, and private workflow receipt.

### SC2API-012 — Reconcile Canonical Project State and this backlog

- **Owns:** `.project/state.json`, `PROJECT_STATE.md`, the project decision,
  capability, dependency, evidence, blocker, and proof registers, and this file.
- **Acceptance:** Record only evidence-supported capability states; keep exactly
  one NEXT proof event; reconcile adopted task dispositions without creating a
  second backlog or converting implementation into target proof.
- **Validation:** `python3 scripts/check_project_state.py` and
  `python3 -m pytest -q tests/test_project_state_control.py`
- **Terminal evidence:** Passing checker, reviewed canonical-state diff, evidence
  graph, dependency graph, and explicit UNVERIFIED list.

### SC2API-013 — Run clean-Windows genuine-replay reacceptance

- **Owns:** `scripts/sc2_api_acceptance.py`,
  `tests/test_sc2_api_acceptance.py`, `docs/proof/sc2-api-acceptance-plan.md`
- **Acceptance:** Exercise the changed exact-SHA artifact on clean Windows with a
  consented genuine replay, player identity, installed-game readiness, rendered
  player/observer frames, integrity checks, cancellation, interruption, retry,
  fallback, accessibility, and owner comprehension.
- **Validation:** `python3 -m pytest -q tests/test_sc2_api_acceptance.py` and the
  acceptance script self-check.
- **Terminal evidence:** Exact artifact provenance, clean-Windows run, sanitized
  manifests, rendered checksums, recovery observations, accessibility record,
  and named human acceptance.

## Adoption and completion boundary

Adoption proves only that the owner selected this bounded portfolio and placed it
in the canonical backlog. It does not prove implementation, tests, clean-Windows
operation, genuine-replay rendering, usage, or improvement. Source can support at
most `IMPLEMENTED`; current passing tests can support at most `TESTED`; target
observation is required for `VERIFIED`; owner usage is required for `USED`.

# Epic PSS-000 — Shared contracts and authority boundary

**Priority:** P0  
**Milestone:** M0/M1  
**Goal:** Create one versioned contract used by every Python capability.

## Stories

### PSS-001 — Advisory request envelope

Define immutable request fields:

- request ID;
- capability ID;
- patch;
- ruleset version;
- model version;
- session ID;
- event sequence;
- canonical strategic objects;
- parameters;
- seed.

**Acceptance**

- Missing patch fails validation.
- Missing event sequence fails validation.
- Unknown capability fails validation.
- Inputs are never mutated by handlers.

### PSS-002 — Advisory response envelope

Define:

- status;
- state authority;
- output mode;
- question;
- action;
- reason;
- maximum three windows;
- confidence;
- proof;
- uncertainty;
- expiration;
- silence recommendation.

**Acceptance**

- More than three windows is rejected.
- `state_authority != strategic_os` is rejected.
- Live recommendation without proof is rejected.

### PSS-003 — Evidence taxonomy

Implement:

- game rule;
- player report;
- replay fact;
- source claim;
- inference;
- simulation;
- hypothesis.

**Acceptance**

- Inference cannot be serialized as player report.
- Replay facts are postgame-scoped.
- Source claims require source provenance.

### PSS-004 — Capability registry

Register all fifteen capabilities with:

- dependencies;
- phase;
- patch sensitivity;
- live eligibility;
- human-review requirement;
- feature flag;
- output type.

**Acceptance**

- Exactly fifteen unique capability IDs.
- Dependency graph is acyclic.
- Every dependency references an existing capability or foundation service.

### PSS-005 — Model-run identity and reproducibility

Record model name/version, seed, input hash, output hash, and execution duration.

**Acceptance**

- Same deterministic input produces same output hash.
- Stochastic run without seed is rejected.
- Model version is included in every stored run.

# Epic PSS-010 — Local persistence and execution service

**Priority:** P0  
**Milestone:** M1

### PSS-011 — SQLite schema

Create tables documented in the architecture.

**Acceptance**

- Migration is idempotent.
- Foreign keys are enabled.
- Run, proof, source, and model version records can be joined.

### PSS-012 — Repository layer

Implement parameterized access for runs, proofs, candidates, scenarios, mastery, and sources.

**Acceptance**

- No string-interpolated SQL.
- Transaction rollback preserves prior state.
- Corrupt rows produce typed errors.

### PSS-013 — Bounded worker pool

Implement timeouts, cancellation, and concurrency limits.

**Acceptance**

- Live advisory timeout returns structured fallback.
- Cancelled discovery run stops within bounded time.
- One expensive job cannot starve live requests.

### PSS-014 — Flask API blueprint

Expose `/api/science/*` endpoints.

**Acceptance**

- Malformed request returns stable error code.
- Endpoint never returns raw traceback.
- API binds only inside the existing local service.

### PSS-015 — Feature flags and diagnostics

Expose capability status and dependencies.

**Acceptance**

- Disabled capabilities return `model_unavailable`.
- Diagnostics show model/version/patch without exposing sensitive data.
- Stable build defaults experimental capabilities off.

# Epic PSS-020 — Formal StarCraft rule catalog

**Priority:** P0  
**Milestone:** M2

### PSS-021 — Patch registry

Store patch versions and activation dates.

**Acceptance**

- Current rules resolve to 5.0.16b.
- Unknown patch fails closed.
- Rule diffs are queryable.

### PSS-022 — Entity and prerequisite rules

Model units, structures, upgrades, producers, prerequisites, costs, supply, and build times.

**Acceptance**

- A unit cannot be scheduled before prerequisites complete.
- Producer occupancy is represented.
- Rules are patch-versioned.

### PSS-023 — Economy model

Model worker production, worker allocation assumptions, mineral/gas ranges, and expansion payback approximation.

**Acceptance**

- Assumptions are explicit.
- Exact resources are never claimed from manual state alone.
- Range output includes uncertainty.

### PSS-024 — Production capacity model

Model parallel producers and production cycles.

**Acceptance**

- Capacity upper bound respects producer count and completion time.
- Unknown add-ons widen the envelope.
- Output is a range, not an invented exact army.

### PSS-025 — Formal invariants

Implement the first invariant suite.

**Acceptance**

- Every ABORT has fallback.
- Move-out blocks expansion OPEN.
- Stale evidence cannot remain fresh.
- Live advisory contract is enforced.

# Epic PSS-030 — Strategic Digital Twin

**Capability 1**  
**Priority:** P1  
**Milestone:** M2  
**Dependencies:** PSS-000, PSS-010, PSS-020

### PSS-031 — Twin state reducer

Apply canonical events to a Python twin snapshot.

### PSS-032 — Self-state feasibility

Track economy, supply, structures, technology, production, and policy windows.

### PSS-033 — Opponent uncertainty envelope

Track only reported facts plus plausible bounded hypotheses.

### PSS-034 — Incremental update

Update twin from event sequence without full rebuild.

### PSS-035 — PvT three-base vertical slice

Validate Information-First Triple Nexus safe/balanced/greedy routes.

**Epic acceptance**

- Twin result is reproducible.
- It separates rules, reports, inference, and simulation.
- Incremental update meets 100 ms target.
- PvT result returns proof and model limitations.
- No exact enemy unit count is claimed from incomplete evidence.

# Epic PSS-040 — Proof-Carrying Recommendations

**Capability 8**  
**Priority:** P0/P1  
**Milestone:** M1/M2  
**Dependencies:** PSS-000, PSS-020

### PSS-041 — Proof item graph

Reference evidence, rules, assumptions, and conflicts.

### PSS-042 — Expiration and invalidation

Proof indicates when advice becomes stale.

### PSS-043 — Strategic OS acceptance adapter

Reject stale, mismatched, incomplete, or overlong advisories.

### PSS-044 — Human-readable explanation

Render proof into War Room and Command Surface depth levels.

**Epic acceptance**

- Every live advisory has proof.
- Conflicting evidence is visible.
- Patch mismatch prevents promotion.
- Command Surface output remains within cognitive contract.

# Epic PSS-050 — Counterfactual Decision Lab

**Capability 3**  
**Priority:** P1  
**Milestone:** M3  
**Dependencies:** Digital Twin, Proof

### PSS-051 — Decision-point snapshot

Freeze canonical state and alternatives.

### PSS-052 — Alternative evaluator

Compare economy, safety, capabilities, obligations, and windows.

### PSS-053 — Counterfactual uncertainty

Expose assumptions and sensitivity.

### PSS-054 — War Room comparison view

Show trade-offs without claiming certainty.

**Epic acceptance**

- Alternatives share the same starting state.
- Results are labeled simplified-model output.
- New obligations are listed.
- Unsupported alternatives fail with reason.

# Epic PSS-060 — Strategy Fragility Analyzer

**Capability 4**  
**Priority:** P1  
**Milestone:** M3  
**Dependencies:** Digital Twin, Counterfactual

### PSS-061 — Timing perturbation

Shift timings within configured bounds.

### PSS-062 — Assumption perturbation

Remove or weaken assumptions.

### PSS-063 — Unit-loss and scouting perturbation

Model screen loss, delayed scout, and stale information.

### PSS-064 — Critical dependency report

Classify tolerant, sensitive, critical, and invalidating variables.

**Epic acceptance**

- Same seed produces same sensitivity result.
- Critical dependencies are distinguishable from cosmetic delays.
- Result includes tested range and sample count.
- Analysis finishes within interactive budget for MVP.

# Epic PSS-070 — Automated Strategy Discovery

**Capability 2**  
**Priority:** P1/P3  
**Milestone:** M3  
**Dependencies:** Digital Twin, Fragility, Proof

### PSS-071 — Candidate representation

Encode build, policy branches, assumptions, and fallbacks.

### PSS-072 — Mutation operators

Modify workers, gas, expansion, production, units, tech, upgrades, scouts, and branches.

### PSS-073 — Constraint-guided search

Reject illegal candidates early.

### PSS-074 — Multi-objective ranking

Rank robustness, novelty, execution load, information load, and mission fit.

### PSS-075 — Promotion workflow

Experimental → mechanically valid → scenario robust → human approved → recommended.

**Epic acceptance**

- Illegal candidates never reach ranking.
- Novelty is measured against known policies.
- Every candidate has fallback coverage.
- Discovery is cancellable and background-only.
- No candidate enters live library automatically.

# Epic PSS-080 — Synthetic Match Generator

**Capability 12**  
**Priority:** P1  
**Milestone:** M3  
**Dependencies:** Rule catalog, Digital Twin

### PSS-081 — Event-sequence grammar

Generate legal evidence and clock sequences.

### PSS-082 — Expected-state oracle

Store expected permissions and decisions.

### PSS-083 — Contradictory/stale evidence cases

Generate supersession and expiration tests.

### PSS-084 — Seeded fixtures

Persist reproducible sessions.

**Epic acceptance**

- Generated event logs replay deterministically.
- Synthetic sessions are visibly labeled.
- Expected state matches Strategic OS adapter.
- No synthetic row enters personal-performance statistics.

# Epic PSS-090 — Procedural Scenario Academy

**Capability 5**  
**Priority:** P2  
**Milestone:** M4  
**Dependencies:** Synthetic Matches, Policy Graph, Proof

### PSS-091 — Scenario schema and generator

### PSS-092 — Distractor generation

Create tempting but wrong actions.

### PSS-093 — Reasoning rubric

Score action and explanation separately.

### PSS-094 — Difficulty adaptation

Control information completeness, contradiction, and time pressure.

### PSS-095 — Scenario history

Prevent repetitive drills.

**Epic acceptance**

- Every scenario has concept tags.
- At least one answer has a supported rationale.
- Uncertainty is explicit.
- Wrong options have explanations.
- Same seed is reproducible.

# Epic PSS-100 — Misconception Detector

**Capability 6**  
**Priority:** P2  
**Milestone:** M4  
**Dependencies:** Scenario Academy, mastery observations

### PSS-101 — Decision-pattern features

### PSS-102 — Hypothesis library

Examples: economic evidence equals safety; pressure must deal damage; static defense covers map.

### PSS-103 — Competing explanations

### PSS-104 — Corroboration threshold

### PSS-105 — Corrective principle output

**Epic acceptance**

- Output is labeled hypothesis.
- At least one alternative explanation is retained.
- Single error cannot produce high-confidence misconception.
- Corrective principle maps to a concept ID.

# Epic PSS-110 — Adaptive Curriculum Planner

**Capability 7**  
**Priority:** P2  
**Milestone:** M4  
**Dependencies:** Scenario Academy, Misconception Detector

### PSS-111 — Concept prerequisite graph

### PSS-112 — Mastery observation reducer

### PSS-113 — Next-concept selector

### PSS-114 — Bounded practice prescription

### PSS-115 — Graduation and regression rules

**Epic acceptance**

- Planner does not teach a concept before required prerequisites.
- Prescription has finite pass condition.
- Emergency coaching is never replaced by a quiz.
- Curriculum can work without replay data.

# Epic PSS-120 — Patch Migration Compiler

**Capability 9**  
**Priority:** P2  
**Milestone:** M5  
**Dependencies:** Rule catalog, Digital Twin, Knowledge store

### PSS-121 — Patch diff parser

### PSS-122 — Dependency impact graph

### PSS-123 — Policy re-simulation

### PSS-124 — Current/review/stale/invalid classifier

### PSS-125 — Migration report

**Epic acceptance**

- Changed rule identifies dependent policies.
- Unaffected policies remain current.
- Automatic migration never overwrites human-authored rationale silently.
- Live use blocks stale or invalid policy.

# Epic PSS-130 — Knowledge Conflict Auditor

**Capability 10**  
**Priority:** P2  
**Milestone:** M5  
**Dependencies:** Knowledge store, provenance, rule catalog

### PSS-131 — Claim normalization

### PSS-132 — Context extraction

Patch, matchup, risk, player level, map, and assumptions.

### PSS-133 — Contradiction clustering

### PSS-134 — Contextual reconciliation

### PSS-135 — Human review report

**Epic acceptance**

- Contextual difference is not mislabeled contradiction.
- Source dates and patches are visible.
- Unsupported reconciliation remains unresolved.
- No source popularity metric is treated as effectiveness.

# Epic PSS-140 — Strategy Pack Validator

**Capability 11**  
**Priority:** P2  
**Milestone:** M5  
**Dependencies:** Schemas, Rule catalog, Digital Twin, Proof

### PSS-141 — Data-only pack format

### PSS-142 — Schema and security validation

### PSS-143 — Feasibility validation

### PSS-144 — Branch/fallback validation

### PSS-145 — Approval and quarantine workflow

**Epic acceptance**

- Arbitrary executable code is rejected.
- Pack without patch is rejected.
- Every ABORT branch has fallback.
- Invalid pack cannot appear in live library.
- Validation report is actionable.

# Epic PSS-150 — Tactical Narrative and SVG Generator

**Capability 14**  
**Priority:** P2/P3  
**Milestone:** M6  
**Dependencies:** Policy graph, Proof, Scenario schema

### PSS-151 — Narrative depth adapter

War Room, Command Surface, study mode.

### PSS-152 — Tactical storyboard model

### PSS-153 — SVG renderer

### PSS-154 — Timeline and decision-tree renderer

### PSS-155 — Accessibility and sanitation

**Epic acceptance**

- Same policy produces consistent story and diagram.
- SVG contains title and description.
- Output is sanitized.
- Official Blizzard assets are not embedded.
- Live text remains concise.

# Epic PSS-160 — Cognitive-Load Optimizer

**Capability 15**  
**Priority:** P3  
**Milestone:** M6  
**Dependencies:** Interaction metrics, mastery, proof

### PSS-161 — Metrics collection

### PSS-162 — Cue collision analysis

### PSS-163 — Phrase/timing experiment framework

### PSS-164 — Recommendation engine

### PSS-165 — Safety boundary

Emergency thresholds remain human-controlled.

**Epic acceptance**

- Optimizer may recommend silence.
- Personal data remains local.
- Changes require confidence and sample thresholds.
- Emergency cues are never silently suppressed.
- User can reset learned preferences.

# Epic PSS-170 — Formal Rule and Invariant Testing

**Capability 13**  
**Priority:** P0/P1  
**Milestone:** M1–M6  
**Dependencies:** All contracts

### PSS-171 — Property-test event generator

### PSS-172 — Cross-runtime parity suite

Compare JS Strategic OS and Python advisory interpretation.

### PSS-173 — Cognitive-contract invariant

### PSS-174 — Evidence-boundary invariant

### PSS-175 — Packaging and patch invariant

**Epic acceptance**

- Thousands of seeded event sequences run without contradiction.
- JS/Python disagreement creates a failing fixture.
- Inference cannot become reported fact.
- Patch mismatch fails closed.
- Live output never exceeds contract.

# Epic PSS-180 — Knowledge ingestion foundation

**Priority:** P2  
**Milestone:** M5

### PSS-181 — Source acquisition contract

### PSS-182 — Snapshot/checksum storage

### PSS-183 — Claim extraction staging

### PSS-184 — Human approval workflow

### PSS-185 — Source retirement

**Acceptance**

- Ingested material is never live by default.
- Every claim retains source and acquisition metadata.
- Removed source does not erase prior audit history.
- Copyright-sensitive content stores claims and short excerpts, not copied full publications.

# Epic PSS-190 — Production hardening

**Priority:** P0/P1  
**Milestone:** All

### PSS-191 — Windows packaging

### PSS-192 — Model file checksums

### PSS-193 — Startup migration and rollback

### PSS-194 — Performance budgets

### PSS-195 — Local diagnostics

### PSS-196 — Privacy controls

### PSS-197 — Backup/export

**Acceptance**

- Installer works offline after installation.
- Missing optional model does not prevent app startup.
- Migration failure rolls back safely.
- Live deterministic fallback remains available.
- Diagnostics identify capability/model/patch status.

## 5. First six-week implementation plan

### Week 1 — Contracts

- PSS-001 through PSS-005
- PSS-171 cognitive and evidence invariants
- schema validation CI

### Week 2 — Persistence and API

- PSS-011 through PSS-015
- run/proof repository
- `/api/science/health` and `/api/science/run`

### Week 3 — Rule catalog

- PSS-021 through PSS-024
- PvT subset
- production and prerequisite fixtures

### Week 4 — Digital Twin

- PSS-031 through PSS-033
- Information-First Triple Nexus state

### Week 5 — Proof and adapter

- PSS-041 through PSS-044
- Strategic OS acceptance/rejection path

### Week 6 — Vertical acceptance

- PSS-035
- performance test
- Windows packaging
- operator diagnostic
- demo fixture: Reaper → natural → extra production → move-out

## 6. Definition of ready

A story is ready when:

- capability and contract are identified;
- canonical input state is defined;
- evidence boundary is stated;
- patch sensitivity is known;
- acceptance fixtures exist;
- fallback behavior is specified;
- performance budget is assigned.

## 7. Definition of done

A story is done when:

- implementation and tests pass;
- schema is versioned;
- proof/uncertainty is present;
- no canonical-state mutation occurs;
- feature flag exists;
- timeout/cancellation is handled;
- operator diagnostics exist;
- Windows packaging passes;
- documentation is updated;
- cognitive-load contract remains intact.

## 8. Risk register

| Risk | Mitigation |
|---|---|
| Python and JavaScript disagree | Strategic OS authority + parity fixtures |
| Simplified twin creates false confidence | proof, uncertainty, limitations, ranges |
| Discovery generates nonsense | early constraint rejection + human approval |
| Patch makes library stale | patch migration compiler + fail closed |
| Web knowledge pollutes live policies | staging and approval boundary |
| Models slow the live app | strict budgets + deterministic fallback |
| SQLite growth | retention and compaction |
| Strategy packs execute code | data-only format + parser sandbox |
| Cognitive optimizer overfits | sample thresholds + reset + emergency boundary |
| Tests validate docs but not behavior | vertical end-to-end fixtures per milestone |

## 9. Program success metrics

- 100% live advisories include proof and patch.
- 0 canonical-state mutations from Python.
- 0 live outputs exceed one question/action/reason/three windows.
- 95th-percentile live advisory under 150 ms.
- 100% ABORT branches have fallback.
- 100% candidate policies remain experimental until approved.
- 100% synthetic sessions excluded from personal performance.
- Every capability has happy-path, uncertainty, and safety acceptance tests.
