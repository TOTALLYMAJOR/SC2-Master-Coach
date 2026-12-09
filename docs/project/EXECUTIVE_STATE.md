# Executive State

## What This Is

SC2 Master Coach is a local-first Windows improvement application for StarCraft II. Its checked-in product combines offline replay intelligence, one persistent active drill, player-report-driven Guided Execution, deterministic strategic policy, and a bounded Python advisory runtime.

## North Star

A player installs the app, supplies a real replay or explicit battlefield report, understands the evidence and uncertainty behind one useful next decision, and improves without surrendering private game data or relying on a developer.

The current product priority is one real-replay Autopsy window that leads to
one saved practice target. [DEC-015](DECISIONS.md#dec-015--prioritize-a-real-replay-autopsy-to-practice-milestone)
and the [canonical backlog](../python-strategy-science-backlog.md#replay-autopsy-delivery-program)
set the acceptance criteria, owners, and integration order.

## Current Reality

Twenty material repository capabilities are `TESTED` locally. Master Intel owns the primary replay-to-practice loop; Guided Execution is the supporting live mode at `/hud`. Replay-observed facts, player-only reports, and bounded later-replay follow-up are explicit. Replay-derived drill persistence requires observed-replay authority, explicit player identity, provisional status, and a calculated correction-specific anchor; follow-up requires a chronologically later opening-compatible replay plus signal-specific observability, uses consistent patch fallbacks, treats missing supply timing as not observed, then persists only a bounded local receipt. Total match duration is descriptive rather than an opening-cohort gate, and recurrence ranking uses a disclosed conservative sample-size-aware lower bound. Guided Execution keeps the selected target primary over its assigned scenario, reports consistency rather than mastery, fails closed on malformed status, requires distinct-session evidence for higher confidence, exposes progression horizons, and advances repeated met reports only to readiness for replay review. Replay metadata is committed as one cross-file integrity generation; corrupt or legacy cases cannot supply coaching and remain visible only as privacy-safe re-import placeholders. Synthetic cases remain tutorial-only. These statements do not promote target-environment or user-outcome proof.

Candidate preparation is locally `TESTED`, and a private Windows build is now provider-observed: replay storage verifies authorized-source digests; the opt-in genuine-replay smoke probe uses production enrichment, requires dense supported 1v1 evidence, validates the persisted case generation, and can claim its bounded proof class only when tied to the exact build artifact or the same clean Git source. Direct desktop dependencies are pinned; the formerly vulnerable protobuf compatibility pin is replaced by patched `5.29.6` running the legacy SC2 descriptors through its explicit pure-Python compatibility mode. The personal installer uses a fixed per-user application directory, guards uninstall, stops on WebView2 bootstrap failure, and adds a non-default replay Open With command rather than replacing the existing association. Private workflow run `33228464055` bound the installer, portable package, and dependency inventory to commit `38fa81b7e35556eb02830195b98742560aabfe21`; the downloaded files match the recorded SHA-256 values. This is a personal artifact, not a commercial launch: no tag or public release is required. No genuine replay, clean-Windows install, microphone, or capture acceptance ran in this reconciliation.

## Capability State

- TESTED: 20
- VERIFIED in a target Windows environment: 0
- INSTALLED on the owner's Windows machine: 0
- USED with owner acceptance evidence: 0
- COMMERCIAL PROOF: outside the current personal-app scope

Highest-value tested capabilities are replay ingestion and persistence, the persistent replay-to-execution loop, durable interrupted-session recovery, truthful degraded-data handling, the evidence-bounded Guided Execution HUD, Strategic OS, and the comparison guard.

## What Is Not Proven

- Clean-Windows install and real-replay completion from a current artifact.
- Real frame capture and microphone behavior on the target machine.
- Expert validity or player-outcome value of strategy benchmarks.
- Owner-machine installation, repeated personal use, and measured improvement.

## Primary Journey

The executable primary journey is local launch → replay import → persisted case → explicit replay-player selection → player-scoped evidence review → one active drill → focus-constrained Guided Execution handoff → interruption-safe session receipt → later review. It is locally `TESTED`; target-environment, real-replay comprehension, and human acceptance are `UNVERIFIED`.

## Critical Decisions

- Strategic OS remains the only live state authority; Python is advisory.
- Runtime remains local, offline-first, and loopback-only.
- Master Intel owns the improvement loop; Guided Execution is the supporting live mode.
- `.project/state.json` is the machine ledger; human registers are evidence views.
- The evidence graph and dependency register govern proof sequencing and graph references inside the project-state control plane.
- Legacy or corrupt replay metadata is recovery-only until the original replay is re-imported into a verified generation.
- Personal Windows installation is fixed-path, uninstall-guarded, and non-default for replay shell integration.
- Patched protobuf compatibility is preferred over retaining a vulnerable native-descriptor pin; real Windows capture performance remains unverified.

## Critical Blockers

- P1: no current clean-Windows real-replay acceptance receipt.
- P1: normalized replay fingerprints and replay-to-master calculations are absent.
- P2: strategy benchmarks and coaching outcomes lack expert/player validation.
- P2: owner-machine operation, repeated-use, and improvement-outcome evidence are absent.

## Next Proof Event

`PROOF-NEXT-001`: install a current exact-commit Windows artifact on a clean machine, import a real supported replay, persist and review the case, exercise frame/voice behavior or their explicit fallbacks, and obtain a human comprehension record.

## Next Actions

1. Retain the private `1.14.0` exact-SHA artifact, checksums, dependency inventory, and provider receipt.
2. Execute the clean-Windows real-replay journey through active-drill handoff.
3. Record human acceptance and reconcile the evidence.
4. Prepare the Autopsy acceptance rubric, synthetic fixture cases, and reviewed branch baseline alongside the current walkthrough.
5. After the current proof and packet approval, land the shared contract, run the parallel streams, and qualify the integrated Autopsy candidate under `PROOF-AUTOPSY-001`.

## Personal Operational Evidence

The [proof register](PROOF.md#replay-autopsy-proof-sequence) records a private
exact-SHA build and a later clean Windows guest installation and genuine replay
import on a separately built artifact. Fallback interaction, Practice
persistence after relaunch, and named human acceptance remain open. Repeated
use and improvement remain `UNVERIFIED`.

## Confidence

**MEDIUM.** The clean guest evidence covers installation and replay import on
the recorded artifact. Full coaching-loop acceptance and actual Autopsy
rendering remain `UNVERIFIED`.
