# Replay-to-practice implementation packet

The player imports a replay, reviews evidence, selects one practice target, repeats it, and decides whether to keep or replace it. Master Intel owns this journey. Strategic OS owns live decisions. Python advice cannot mutate that authority. Verification applies to the exact tested environment and evidence source.

| Priority | Player outcome and implementation seam | Observable acceptance and lifecycle ceiling |
| --- | --- | --- |
| 1. Clean Windows | Install and use the existing desktop shell, `app.py` replay import, `case_workspace.py`, and Guided Execution. Exercise the existing `scripts/real_replay_smoke.py` and Windows operator runbook before changing product code. | `VERIFIED` requires an exact-artifact manifest and checksum, clean supported Windows profile, consented real replay, validated persisted case, replay evidence and one target, capture and voice results or visible fallbacks, and named human comprehension. A build receipt or local test cannot qualify. |
| 2. Replay-to-master | Extend `replay_intelligence.py`'s normalized facts and compatibility fingerprint, the `master_intel.py` reference boundary, and the existing Compare route. The reference needs evidence tying the actual replay and selected player to a verified source. Publisher declarations alone establish readiness. | `TESTED` needs one compatible evidence-linked delta and negative checks for unbound provenance, synthetic inputs, unknown or different patch, matchup, race, game mode, map or observation window, and unobservable metrics. Closing `BLK-002` also requires real fixture evidence. Withhold causal, superiority, expert endorsement, and strategic truth claims. |
| 3. Practice progress | Extend `getPracticeHistory`, `setActiveDrill`, and the active-drill envelope in `static/master-intel/app.js`. Use the current `routes/practice.js` controls and Guided Execution receipts. Save keep or replacement atomically with the target and retain the current target's follow-up evidence. | `TESTED` requires reload, target-scoped unique completion counts, rejection of malformed/incomplete records, stale-selection and quota failures, and keyboard access. Counts describe retained local session receipts. Follow-ups describe individual observations. Withhold mastery, durable improvement, and causal attribution. |
| 4. Backup, restore, deletion | Start with manual backup through the Settings local-storage surface. Integrate validated case generations in `case_workspace.py` and the existing loopback routes in `master_intel.py`. Include or clearly enumerate browser-owned data and treatment of active or interrupted sessions. Exact mutation symbols depend on the recovery design. | `TESTED` requires a staged and validated backup, privacy-safe handling, an interruption-safe restore into isolated storage, targeted deletion without touching the original replay, and re-import of the same digest. Include tampering, path escape, incomplete archives, and concurrent case operations. No automatic restore or external upload in this slice. |
| 5. PvT Digital Twin | Extend one coachable step of the existing `python_strategy_science/` PvT workflow after reviewing a named expert's explicit current-patch artifact. Preserve the existing advisory API and surface uncertainty in the workflow. | `TESTED` requires deterministic positive and withheld cases, authority non-mutation, and traceability from recommendation to reviewed rationale and patch. Expert-reviewed status requires the actual review artifact. Withhold other matchups, strategic correctness outside the review, and player-outcome claims. |

`PROOF-NEXT-001` remains the sole next proof event. The historical private installer from run `33228464055` matches its recorded SHA-256. Clean-environment and consented human replay evidence are pending. The comparison and Digital Twin acceptance cases still require externally sourced provenance and expert evidence. The offline snapshot, rehearsal, and deletion increments passed local tests. Live restore remains open.

On 2026-12-07 the Windows probe found one consented 1v1 that passed with the pinned parser and clean source. On 2026-12-08 a private local build at `38fa81b7e35556eb02830195b98742560aabfe21` passed `observed_replay_smoke` with `exact_build_artifact` and parser commit `e10fc9344417d0aa9649e4ed8d6423e38f6af4c9`. The installer then passed the automated clean Windows Sandbox install, launch, and replay persistence checks. In the guest, WebView2 was already present and capture and voice diagnostics reported fallbacks. Human comprehension, fallback interaction, and practice continuity after relaunch remain outstanding. Replay paths and player identities are omitted from this record.

## Manual recovery first increment

`scripts/manual_replay_backup.py` copies both app-closed data roots from Settings to a new private snapshot folder and uses a SHA-256 inventory to verify a restore into a separate location. Both operations publish the complete snapshot in one rename. Run it from the source checkout with Python 3.11 or later. Use a private local destination, since backups can contain original replays and personal data. The tool will never merge into or replace active storage.

```powershell
python scripts/manual_replay_backup.py create "C:\path\to\Replays" "C:\path\to\ApplicationData" "C:\private\new-snapshot"
python scripts/manual_replay_backup.py rehearse-restore "C:\private\new-snapshot" "C:\private\new-restore-rehearsal"
```

The snapshot covers the supplied roots. If the application data root is overridden, the packaged WebView profile can reside elsewhere. A restore rehearsal does not establish WebView profile portability, browser-origin migration, or live restore. Clean-Windows Practice acceptance also needs to close and relaunch the app to verify that its browser origin preserves the active target and receipts.

## Offline replay deletion increment

`delete_replay_case` in the same maintenance tool will require the app to be closed, an exact content-addressed case ID, and a validated matching backup of the case. It will rename the library copy out of the active case namespace before removal, and retry a pending removal without touching a newer active case. Tests must show the original replay survives, failed validation leaves the case intact, retry is confined to the pending copy, and re-import produces the same case identity. This operation does not scrub browser receipts or backup copies.

Close the app, make a fresh backup, then use the case ID from the replay report. The command removes the selected case directory and its contents from the configured replay workspace. It preserves the backup and any original replay outside that directory. Run the same command again to retry an interrupted removal.

```powershell
python scripts/manual_replay_backup.py delete-case "C:\path\to\Replays" "0123456789abcdef" "C:\private\new-snapshot"
```
