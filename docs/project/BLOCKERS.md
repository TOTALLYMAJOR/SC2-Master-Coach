# Blocker Register

Authority: [`.project/state.json`](../../.project/state.json). Priority means impact on the next meaningful outcome, not estimated effort.

## BLK-001 — Clean-Windows real-replay acceptance missing

- Priority: P1
- Evidence: The private installer from `38fa81b7` passed manifest-bound smoke and clean Windows Sandbox install and import. On 2026-12-09 a manual report changed the HUD and produced a receipt, but the active drill was missing on confirmed relaunch. Candidate `46b71c6` then launched from a guest-local portable copy in a separate profile, imported the genuine replay offline with matching stored bytes, and reported capture and voice fallback readiness. The packaged accessibility driver did not reach the player picker. Remediation installation, packaged WebView2 relaunch, fallback interaction, and human acceptance remain unverified.
- Affected goals: GOAL-001, GOAL-003
- Affected journey: JRN-001
- Dependencies: none
- Resolution condition: a clean Windows install imports a real supported replay, persists its case, renders the bounded debrief, exercises capture/voice or explicit fallbacks, and produces reproducible artifacts plus human acceptance.

## BLK-002 — Provenance-backed replay comparison absent

- Priority: P1
- Evidence: the tested local engine now produces a versioned fact envelope, compatibility fingerprint, worker continuity, mineral exposure, and supply-block windows. Replay-to-master calculation remains deliberately withheld because compatible reference provenance and real-replay fixture proof do not exist.
- Affected goal: GOAL-001
- Affected journey: JRN-001
- Dependencies: none
- Resolution condition: a compatibility-gated calculation uses provenance-backed reference fingerprints to return evidence-linked deltas from real replay fixtures without inventing identity or causality.

## BLK-003 — Coaching validation absent

- Priority: P2
- Evidence: generated checkpoint guidance explicitly says expert review is required; replay decision context withholds strategic safety without matchup policy; the one-correction mapping is provisional; no external expert review or player outcome record is stored.
- Affected goals: GOAL-001, GOAL-002
- Affected journey: JRN-002
- Dependencies: none
- Resolution condition: named expert review and bounded player trials validate or revise the current-patch guidance and applicable decision policies with methodology and results.

## BLK-004 — Owner-machine operation and repeated-use evidence absent

- Priority: P2
- Evidence: the private hosted artifact receipt proves build output only; it is not a clean-Windows install, owner acceptance, repeated-use record, or improvement outcome.
- Affected goals: GOAL-001, GOAL-002, GOAL-003
- Affected journeys: JRN-001, JRN-002
- Dependency: BLK-001
- Resolution condition: the owner completes clean-Windows acceptance and records enough repeated personal use to judge whether the workflow is useful.

## Resolved on 2026-08-27 — Former BLK-005

The user-directed implementation accepted `DEC-003`: Master Intel owns the replay-to-execution improvement loop and Guided Execution is the supporting live mode. README positioning, route labels, Practice handoff, the NEXT proof event, and canonical state now agree. This removes the authority blocker; it does not provide clean-Windows, real-replay, coaching-effectiveness, usage, or commercial proof.

There are no repository-evidenced P0 blockers at this reconciliation. Missing evidence is `UNVERIFIED`, not failure.
