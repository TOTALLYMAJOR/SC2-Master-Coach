# SC2 Master Coach — Local Replay-to-Execution Improvement Loop
<img width="320" height="480" alt="image" src="https://github.com/user-attachments/assets/49cb24af-f08e-4b3b-a831-8d723696be69" />

**Created by MBMapps**

SC2 Master Coach is a local-first StarCraft II improvement system designed around one loop:

> **Review bounded local evidence, choose one explicit practice drill, carry it into Guided Execution, and let player-reported battlefield evidence control every live adjustment.**

Master Intel at `/` is the primary product shell. Guided Execution remains available at `/hud` as the live practice mode inside that improvement loop. Replay-derived facts, provisional practice choices, compatible reference context, and live player reports remain visibly distinct.

> **Canonical state:** Start with [`PROJECT_STATE.md`](PROJECT_STATE.md) for the reconciled product journey, capability lifecycle, proof boundaries, blockers, and next proof event. Release notes below are historical claims and do not by themselves prove current deployment or use.

## v1.14.0 — Coach Lens and guided practice

**Windows desktop requires display 2.** Extend the desktop to display 2
and keep it secondary. Coach and the replay renderer use only that display.
For the previous desktop version, see [v1.13.0](https://github.com/TOTALLYMAJOR/SC2-Master-Coach/releases/tag/v1.13.0).

1. Import a local replay, select your player and open **Video**. Review the
   short lesson, compare player and observer views at the same moment and
   check the selected player's match-average APM when available.
2. Choose Economy, Attention or Positioning. Review **Survive** and **At main**,
   then save the focus to carry a supported reminder into a 1v1 guided build.
3. Open **Help** to read the illustrated guide or download the PDF offline.

**In the local development build**, use **Home → My replays** to find
saved videos and recordings in progress. Choose your player to prepare a
short lesson. **Rebuild report** backs up a compatible older report.
**Compare** finds local players with matching game conditions. The recent
action rate covers the last 15 seconds and is separate from match APM.

Choose **Full match** in Video to record both views at 8 fps on demand.
This needs a compatible local SC2 build, map, recorded camera, display 2
and the original writable D: drive. Recordings support up to one hour.
The video runs through the SC2 result, which can precede the archive end.
For an unavailable map, use **Full timeline** to inspect recorded numbers.

Detected play pauses recording. Close the game and its client when finished.
Coach resumes after ten clear seconds and recovers requested matches on
reopen. **Stop recording** cancels the request. Detection can miss unfamiliar
windowed games. The published v1.14.0 build still uses **Resume match**.

Use the Windows installer or the portable ZIP from [Releases](https://github.com/TOTALLYMAJOR/SC2-Master-Coach/releases).
Compare its SHA-256 with `SC2-Master-Coach-SHA256SUMS.txt` before opening.
Back up both local data folders from Settings with Coach closed before
upgrading. Keep the matching backup if you need to return to an older version.

**Local replay migration:** replay cases created before the integrity-bound case format remain visible as **Replay needs re-import**, but cannot supply facts or coaching until the original authorized replay is imported again. The app does not silently trust or re-sign legacy metadata.

The live strategy baseline targets **StarCraft II 5.0.16b**, including the eight-worker economy introduced in 5.0.16 and the later 5.0.16b balance hotfix. Timing windows are coaching benchmarks; reported battlefield evidence outranks a memorized script.

Official patch reference: <https://news.blizzard.com/en-us/article/24291949/starcraft-ii-5-0-16b-hotfix-patch-notes>

## 3v3 replay review and adaptive training

Select yourself in a 3v3 replay to see **one objective for your next game**. Replay Autopsy and Performance weigh economy, army composition, engagements and teamwork together. Each recommendation explains what prompted it and how to check your next attempt.

### Review the turning points

- **Opening and recovery.** Compare worker production, losses, supply, spending and build timing across compatible games. The opening timeline separates sampled readings from events and labels hypothetical recovery scenarios.
- **Fights and coordination.** Review costly exchanges alongside army losses, economic context and opportunities to rebuild. Nearby allied activity and simultaneous fighting elsewhere help flag possible isolation or mistimed attacks. These signals alone cannot establish why a team lost.
- **Synchronized replay clips.** Opening an eligible report automatically renders flagged moments locally, one at a time. Expand a moment to play or scrub through up to 15 seconds before the event, the event itself and up to 15 seconds afterward. Two independent SC2 replay passes pair the same camera center and simulation frame at 8 fps. Your view uses player vision. The observer view reveals the same area without fog.
- **Color and coaching markers.** Corrected color decoding applies to stills and clips. Older cached images are regenerated on demand. Toggle the overlays to compare approximate enemy positions and movement with the underlying footage. Hidden enemies appear only on the observer side.
- **Pre-loss warnings.** Keyboard-accessible controls jump to possible scouting, repositioning and retreat decisions about six, three and one second before a loss, respectively. These retrospective prompts use evidence visible to your side at the time. They cannot predict the last safe moment to act.
- **Escape routes and reinforcement timing.** Jump to a warning to compare a possible ground pullback with the fastest modeled support from your own units and allies. A solid green route fits the time before the recorded loss. A dashed amber route exceeds it. The endpoint seeks additional separation from visible enemies. Times use terrain, recorded positions and base movement speeds. An arrival time measures travel to the starting position, not when a unit could first fire. Orders, traffic, upgrades and enemy movement can change the result. Estimates are withheld when required observations are missing.

### Compare possible losses avoided

At a **Reposition** or **Retreat** warning, compare recorded losses with three alternatives. **Pull back** checks each eligible ground unit’s route and excludes destinations inside known, visible enemy ground attack range. **Your support** and **Allied support** check whether reinforcements could arrive in time to intervene against the same opponent near the first loss.

The comparison covers your losses within 12 map units and 10 seconds of the first enemy-attributed loss in the clip. It allows half a second to react and one additional second for support to intervene within six map units. Only units matched to the warning frame qualify for possible savings.

Read each estimate as an upper bound on units and mineral and gas replacement value. **Do not add the alternatives.** Two responses may protect the same unit. These estimates cannot predict enemy reactions, damage already in flight or survival. Missing prices are flagged. Recorded scores and practice history stay unchanged.

### Simulate a local battle

At a supported warning, **Battle simulation** compares six seconds of holding position and pulling back. A second pair of scenarios tests what happens if visible enemies focus on the selected unit. Where a reinforcement can arrive in time and has a supported direct attack, the comparison also models its arrival.

Each scenario starts from the same player-visible snapshot. The simulator tracks health, shields, armor, attack range, damage, cooldowns, target changes and pursuit. Compare the selected unit’s survival time and your simulated losses with the recorded loss shown above them. The battle covers nearby units and a shorter period than the replacement-value estimates.

The model uses base attacks, simultaneous hits and straight pursuit constrained by ground pathing. It omits spells, projectile travel, traffic, new units and most transformations. Flying Locusts attempt to land after an assumed 0.75 seconds. A different targeting choice can reverse the result. Simulations never change the recorded replay, scorecard or training objective.

### 3v3 crash recovery and expanded validation

The offline audit can bypass player-view crashes with a separate observer capture. Both affected replays completed this way. Observer vision can reveal hidden opponents, so these diagnostics stay separate from player predictions.

8 independent player-view matches yielded 159 eligible six-second forecasts. The frozen model got 126 correct (79.2%), with 8 missed losses and 25 false alarms. This checkpoint leaves recommendations unchanged. [Methods and remaining limitations](docs/project/PROOF.md#team-26-crash-recovery)

### Replay synchronization and independent 3v3 validation

The offline battle audit now checks each replay timestamp against SC2's clock and retries an interrupted capture once from the beginning. It keeps partial runs separate. The previously interrupted replay completed all 626 scheduled samples.

Across two other matches, the frozen model correctly predicted **28 of 30** six-second unit or structure outcomes. It missed one loss and raised one false alarm. The simpler hold model matched that accuracy with lower probability error. Two more matches were excluded after SC2 crashes. Coaching recommendations remain unchanged pending broader validation.

[Review the test results, exclusions and reproduction steps](docs/project/PROOF.md#team-25-independent-validation).

### Turn review into practice

Choose **Track this objective** to save a check locally. On the next comparable replay, the scorecard separates your report from measured replay cues. Performance shows completion rates, repeated setbacks, sustained progress and replay links. Unconfirmed attempts stay out of the completion rate.

Weekly training combines a replay rehearsal with two practice games. Misses narrow the next exercise. Two consecutive completed checks on the same focus can prompt a new priority. Saved Practice choices stay under your control.

**Capture requirements.** Rendering requires a compatible local SC2 build, map and recorded camera data. Clips reproduce the recorded camera center, which may differ from the original HUD, zoom and display. If capture is unavailable, the tactical reconstruction remains labeled as illustrative.

See the [3v3 evidence and limitations](docs/project/PROOF.md#team-23-battle-simulation) for local checks. Packaged acceptance and coaching effectiveness remain unverified.

## v1.13.0 — Adaptive Live Coach Windows release (historical release narrative)

The Combat HUD now derives timed practice checkpoints from the concrete matchup plan selected for the operation. A checkpoint can combine a worker range with planned infrastructure, for example `3 Gateways · 29–35 Probes`, and asks the player to report `On track`, `Behind`, or `Plan changed`.

- The concrete nine-matchup strategy library is the primary 1v1 deployment source; generic compiler candidates remain an explicit fallback.
- Bronze through Grandmaster profiles change timing tolerance, target density, and cue lead time without changing battlefield truth.
- Player-confirmed worker and production counts produce a bounded recovery instruction.
- Reported scouting evidence can pause or replace a macro reminder. Reaper, Factory, Starport, move-out, no-natural, production, hidden-tech, fast-third, and turtle reports all have explicit coaching actions.
- Checkpoint confirmations remain local. The system does not inspect the SC2 process or claim that a scheduled benchmark proves the live game state.
- The v1.12 once-per-game-second clock synchronization guard is retained so reminder updates do not reintroduce a browser-main-thread loop.

### Adaptive practice and evidence quality

- Coaching intensity can be set to quiet, standard, or intensive, while Bronze through Grandmaster programs change plan pool, reminder cadence, target density, teaching language, and recovery focus.
- Optional scout detail records count, location, observation time, and confidence. Low-confidence evidence asks for verification instead of freezing the build, and newer expansion evidence resolves contradictory natural/third reports.
- Versioned local progression events preserve exact target context for new reports, migrate older reports as low-confidence history, detect recurring worker/production/execution weaknesses, and recommend the next no-replay drill.
- Every generated benchmark is explicitly marked as derived practice guidance with expert review still required. The app does not claim professional validation that has not occurred.
- The live HUD adds focus preservation, dialog focus trapping/restoration, keyboard semantics, live-region announcements, reduced-motion behavior, and narrow/zoom reflow safeguards. These improve the implementation but do not replace human keyboard, screen-reader, zoom, and motion acceptance testing.

## v1.12.1 - Countdown and Click Reliability

v1.12.1 fixes two browser-main-thread loops that could stall the 3-2-1 transition or leave the rendered page unable to accept clicks.

### Changes

- Throttled Strategic OS clock synchronization to once per elapsed game second instead of every animation frame.
- Made Native Voice button rendering idempotent so its page-wide DOM observer reaches quiescence.
- Added observer regression coverage and a real-browser flow through onboarding, Deploy, 3-2-1, Pause/Resume, and the Command palette.

## v1.12.0 - Interaction Reliability

v1.12 restores reliable input across the Combat HUD by eliminating a Python Shadow status-observer feedback loop that could keep the browser main thread busy after startup.

### Major changes

- Fixed the startup condition that made the app render while buttons remained unresponsive.
- Made Python Shadow status-chip rendering idempotent so its DOM observer reaches quiescence.
- Added executable observer regression coverage and real-browser pointer verification for onboarding and operation deployment.
- Advanced the Windows release workflow and validation marker to the v1.12 line.

## v1.11.1 - Startup interaction hotfix

- Fixed a self-triggering Python Shadow DOM observer that could prevent `DOMContentLoaded` and make every control unresponsive.
- Fixed the equivalent native-voice observer loop when the live HUD mounted.
- Scoped both observers to the Combat HUD and made their text updates idempotent.
- Added regression coverage and browser-tested the full onboarding, deploy, countdown, native-mic, and Pause interaction path.

## v1.11.0 - Strategy Science Shadow Mode

v1.11 adds a bounded Python advisory runtime behind the Combat HUD while preserving the Strategic OS as canonical state authority.

### Major changes

- Added Python Shadow Mode with a local SQLite runtime and immutable run/proof records.
- Added the first bounded PvT three-base Digital Twin advisory.
- Added proof and uncertainty output, opportunity-cost reasoning, and a qualitative 30/60/90-second attack-hazard horizon.
- Added native Windows microphone diagnostics.
- Added constrained offline Vosk tactical recognition with voice provenance and confidence.
- Packaged the offline speech model, Strategy Science schema, Vosk, and sounddevice into the Windows build.
- Added regression coverage for runtime authority, microphone boundaries, offline voice, opportunity cost, hazard output, and release packaging.

Shadow output remains advisory. It cannot mutate the deterministic Strategic OS plan, and microphone diagnostics do not claim access to unreported battlefield truth.

## v1.10.0 — Combat HUD

v1.10 replaces the page-oriented default workflow with a game-instrument workflow inspired by a first-person-shooter HUD:

```text
DEPLOY
Who is on the battlefield?
        ↓
RANDOM OPERATION
One curated current-patch plan
        ↓
MISSION BRIEF
Story + first-unit purpose + expected response + pivot + failure + unspoken rule
        ↓
3–2–1 SYNC
Align the coaching timer with the StarCraft countdown
        ↓
LIVE HUD
One question + one action + one reason + one permission + three future windows
        ↓
REPORT WHAT YOU SEE
Scenario hotkeys 1–6
        ↓
MASTER COACH CHOOSES THE BRANCH
        ↓
SPELLBOOK / REVIEW
Deep context and optional replay analysis outside the live fight
```

### Major changes

- Added **Deploy → Live HUD → Spellbook → Review** as the default navigation.
- The player no longer browses ten builds before a match.
- The app remembers the player's race.
- 1v1 setup asks only for the opponent race.
- 2v2 setup asks for ally and enemy composition.
- Added **curated random operation assignment**:
  - 1v1 draws from the existing current-patch nine-matchup Strategy Compiler;
  - 2v2 draws from the ranked role-based Team Composer strategies;
  - recently assigned plans are de-prioritized so the experience rotates.
- Added **Reroll Operation** without opening a strategy catalog.
- Added a mission briefing that explains:
  - the strategic mission;
  - what the first units are really buying;
  - the response the plan is trying to induce;
  - the pivot condition;
  - the failure condition;
  - the unspoken strategic principle;
  - build windows with the reason behind each step.
- Added an FPS-style full-width live HUD with:
  - **ONE QUESTION**;
  - **DO NOW**;
  - **WHY**;
  - **PRIMARY PERMISSION**;
  - no more than three future windows.
- Scenario buttons now report observations instead of choosing strategy branches.
- Added 1–6 scenario hotkeys for common matchup evidence.
- Added **Ctrl/Cmd + K** command palette.
- Added commands for random deployment, reroll, timer sync, plan status, reporting intel, Spellbook, Live HUD, Strategy Compiler, Team Composer, and Advanced Command Center.
- Added explicit **3–2–1 match timer synchronization**.
- Added ±1 / ±5 / ±10 second correction controls; corrected clocks are visibly marked **APPROXIMATE** until resynchronized.
- Added keyboard shortcuts:
  - `Ctrl/Cmd + K` command palette;
  - `S` 3–2–1 sync;
  - `R` reroll operation;
  - `V` read mission briefing;
  - `P` plan status;
  - `B` Spellbook;
  - `H` Live HUD;
  - `1–6` scenario reports;
  - `Space` pause/resume while the Live HUD is focused.
- Increased live typography for second-monitor readability.
- Added larger scenario buttons and more balanced spacing.
- Coach speech now prefers installed Microsoft natural/neural English voices where available and uses short live phrases plus five-second preparation cues.
- Replay analysis remains secondary and is reachable from **Review → Open Replay / Advanced**.
- Strategy Compiler, Strategic OS, Team Composer, PRO MIND, Spellbook Lab, replay rendering, and telemetry remain preserved as secondary/advanced surfaces.

## Why random does not mean arbitrary

For 1v1, Master Coach selects a goal and risk route from the current Strategy Compiler and avoids recently assigned plans. The selection is biased toward robust macro, economic, pressure, army-shape, and map-control plans; fragile surprise routes have lower selection weight.

For 2v2, Master Coach selects from the highest-fit Team Composer operations for the current allied/enemy races and avoids repeating the most recent operations.

Random assignment is therefore a **curated mission rotation**, not an unvalidated random build generator.

## Live evidence boundary

SC2 Master Coach does not read the live StarCraft process.

It knows live:

- selected races;
- the assigned operation;
- the manually synchronized timer;
- strategy rules and current-patch knowledge;
- facts the player reports through the HUD.

It does not know live:

- exact resources;
- exact army positions;
- exact production counts unless reported;
- camera position;
- fog-of-war truth;
- whether a prompted action was completed.

The player reports reality; the strategy engine chooses `CONTINUE`, `MODIFY`, `HOLD`, or `ABORT`.

## Install on Windows

Download the latest release assets:

- **`SC2-Master-Coach-Setup.exe`** — recommended
- **`SC2-Master-Coach-Portable.zip`** — no-install alternative

The installer uses the dedicated per-user application directory, creates Start Menu and desktop shortcuts, installs WebView2 when required, and guards uninstall against an unexpected path. It adds **Open with SC2 Master Coach** for `.SC2Replay` files without replacing the player's existing default association.

The Windows desktop application opens into Master Intel. Guided Execution remains available from the active Practice drill, while associated `.SC2Replay` files enter the replay-review side of the same local improvement loop.

The application remains unsigned under the zero-cost release constraint, so Windows SmartScreen may initially display **Unknown Publisher**.

## Secondary systems retained

### Strategy Compiler

Goal-first 1v1 strategy compilation across all nine matchups.

### Strategic OS

Mission, Policy, Intel, Permission, Obligation, Decision, and `NOW / SOON / NOT YET` reasoning.

### 2v2 Team Composer

Ten role-based team operations, ally responsibilities, battle stories, and synchronized timing windows.

### Advanced Command Center

PRO MIND, Spellbook / Coach Lab, Expansion Permission, tactical doctrines, replay analysis, Player POV / Observer Truth, observation reconstruction, critical moments, and telemetry.

### Replay review

Replay is an optional after-action audit rather than the live product center.

## Python Strategy Science

The repository also contains the Python Strategy Science architecture foundation:

- contracts;
- capability registry;
- JSON schemas;
- SQLite schema design;
- acceptance manifest;
- architecture and backlog documents;
- architecture tests.

v1.11 operationalizes the bounded PvT Digital Twin and offline tactical voice path. Other registered Strategy Science capabilities remain foundation or design work. Python remains advisory; the Strategic OS remains canonical state authority.

## Developer run

### Desktop

```text
run_desktop_windows.bat
```

This launches the desktop shell from source. To create a portable Windows application that does not require Python on the destination PC, run:

```text
build_windows_portable.bat
```

The output executable is `dist\SC2 Master Coach\SC2 Master Coach.exe`. The optional `build_windows_onefile.bat` creates a slower-starting single-file executable.

### Browser/service mode

```text
run_windows.bat
```

### WSL / Linux

```bash
chmod +x run_wsl.sh
./run_wsl.sh
```

## Test and release pipeline

The Windows workflow:

1. installs dependencies;
2. verifies SC2 protocol/Protobuf compatibility;
3. syntax-checks every JavaScript file under `static/`;
4. runs the full pytest suite;
5. builds the desktop app with PyInstaller;
6. builds the NSIS installer;
7. creates the portable ZIP;
8. uploads the validated Windows artifacts;
9. publishes or refreshes the semantic-version release.

## Product thesis

> **Plan the operation. Report the battlefield. Execute the decision that matters.**
