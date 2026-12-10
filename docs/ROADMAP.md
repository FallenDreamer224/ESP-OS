# ESP OS roadmap

## Formal closure verification — December 9, 2026

**Phase0.7 and Phase0.7.1 are not formally closed in this checkout; Phase0.8 must not begin.** The owner confirms Final Acceptance has already been completed. This statement is recorded as owner confirmation, separately from the available instrumented records; it does not establish a missing measured action count or a release artifact.

Read-only review found summary.complete=false, mobile_status=full_grant_passed_remaining_coverage_pending and required gates still pending. The existing release policy rejects the summary as incomplete. Git HEAD is0e9bcc5 (Phase0.6); all local refs contain no Phase0.7 completion commit and the working tree has uncommitted/untracked implementation/evidence. No Phase0.7/0.7.1 release archive was found in the repository or attached workspace, including outputs. Therefore no successful release package can be validated.

The full five-minute grant/intentional expiry and73 successful actual actions remain supported by accept071b; guardB and closure2 component verification passed. The latest accept071c snapshot contains zero controlled actions/sessions and shows USB connected/controlOFF, no held inputs. Current records do not establish the remaining>=100/category coverage, separately observed Wi-Fi-loss/literal USB unplug-reconnect/local STOP/release/fresh-consent gates. Owner-confirmed completion is preserved without relabelling missing instrumentation as measured success. No successfully completed test was repeated, firmware rebuilt/uploaded, safety setting changed or working function modified in this review.

Reconcile the existing final acceptance records/commit/package from their actual location before changing formal status. Do not repeat passed tests merely because these local records are stale. Machine-readable verification: data/phase07/repair071/formal-status-verification.json. This verification supersedes earlier statements that a new owner retest is necessarily required: locating and reconciling already completed evidence comes first.

## Phase 0.1 — Physical baseline, preserved

Modular diagnostics, dual-core/radio/storage measurements, environment evidence and ROM recovery. Original commit 7480a09. Sources, data/phase01, report and component images remain intact; Bluetooth lifecycle/RF measurements stay in this separate target.

## Phase 0.2 — Core and native desktop, preserved

FreeRTOS application lifecycle, static registry, admission, NVS/LittleFS, bounded events/logs, watchdog/safe startup, versioned USB/authenticated local TCP and native PySide6 management. Read PHASE_0.2_REPORT.md for its build provenance and actual coverage.

## Phase 0.3 — FileVault and wireless, preserved

Protected internal-Flash files, bounded CRC/SHA transfers, staged replacement, backups/restore previews, native browser and independent USB-provisioned AP/TCP credentials. Existing evidence includes the user-assisted staged-write cold-power test. Read PHASE_0.3_REPORT.md for limitations and earlier/final build distinctions.

## Phase 0.4 — BioSim and PixelForge

Two actual embedded applications: bounded artificial life with deterministic persistence and 33 indexed procedural-art algorithms. Native world/image UI, inspection, stats/graphs, palette/parameter controls, local favorites, history, batch and exports. Compact session-owned RAM views extend Protocol 1 without changing its frame/auth boundaries. Physically validated USB/TCP streaming, resource admission, concurrency, memory/stack behavior and prior Core/FileVault regression. Read PHASE_0.4_REPORT.md, BIOSIM.md and PIXELFORGE.md for exact measured limits and provenance.

## Phase 0.5 — Neural Lab and experimental neuroevolution

Bounded NN05 dense runtime with FP32 and explicitly defined INT8/INT16 arithmetic, complete validation/candidate preservation, native designer/datasets/local NumPy training/quantization/model library and actual USB/TCP inference. Optional seeded/inherited 8-4-4 BioSim policy retains rule mode and old saves. Read PHASE_0.5_REPORT.md for actual numerical comparisons, measured model/population ceilings and coverage; NEURAL_LAB_PREPARATION.md remains the historical Phase 0.4 proposal.

## Phase 0.6 — Image AI Studio

Implemented local ComfyUI text-to-image, authoritative four-record ESP32 coordination, native generation/jobs/gallery/backend, explicit reconciliation, private bounded history, actual PNG/metadata exports and conservative source-verified owned cancellation. Physical 100 fixture cycles and actual local GPU/native generation are distinct evidence. Read PHASE_0.6_REPORT.md and IMAGE_AI.md. Optional image modes remain unavailable.

## Phase 0.7 — Remote PC

Implemented separately paired AP browser -> ESP32 -> trusted USB -> visible native Windows host, independently checked capability/action allowlists, scoped mouse/Unicode keyboard/media/presentation/approved launch, numeric host monitoring, bounded queue/rate/leases, explicit local approval and visible emergency/crash release controls. Authorization always starts off. Optional macros, QR and wider/TLS networking remain deferred. Read REMOTE_PC.md, REMOTE_PC_SECURITY.md and PHASE_0.7_REPORT.md for actual coverage and limits.

## Phase 0.8 — Firmware Hub deferred until Phase 0.7 acceptance

Design a verified component backup/install/ROM recovery platform with explicit device identity, compatible partition metadata, checksummed previews, private data handling and tested interruption/restore. Existing manual component upload is not an OTA/rollback implementation. Preserve current user data and working partition map; no whole-chip erase or migration without separately justified authorization and physically verified backups/restores. Continue crash/interruption/endurance hardening and profile whole-desktop CPU before raising concurrency limits.

## Later applications and hardening

- Image AI: optional image modes only after compatible backend, consent and measured resource validation.
- Remote PC: expand browser/device coverage and endurance only with fresh consent, scoped tests and physical evidence; authorization remains off by default.
- Firmware Hub: verified backup, installation and ROM recovery; firmware installation remains authorized for Phase 0.8.
- System Center: fuller diagnostics and resource/system management as a standalone app.
- FileVault, BioSim and PixelForge: continue endurance, interruption, export and long-running resource validation; expand limits only with physical evidence.

All eight app identities remain in the registry. Each future phase needs its own acceptance criteria and measured memory budget. Evaluate station provisioning/TLS before wider network use. Reconsider partition alternatives only after real assets exceed capacity and affected-data backup plus restore have been physically verified. Preserve the ESP32, USB data cable and computer as the only hardware requirements.

### Phase0.7 validation status — December 8, 2026

Candidate11ap20 is installed and all four Flash components are physically digest-verified. HTTP pairing plus a bounded authenticated WebSocket, independent presence, compact USB ticks and explicit AP20MHz are implemented. Current USB regressions passed527 checks with one optional Comfy discovery skipped; host/JS checks and earlier actual Windows/AP fixtures have separate provenance. Earlier long-run and iPhone failures remain failed. Laptop/AP switching is prohibited; the laptop stays on Internet/USB, only the iPhone joins the AP.

Phase0.7 stays open pending current iPhone five-minute input stability and manual disconnect/recovery evidence. No release commit/package is claimed. Finish and report these before beginning Phase0.8. Keep the existing two-second browser limits and independent safety leases; the rejected deadline expansion was not applied.

### Phase0.7.1 repair — December9,2026

Current repair071b/firmware0.7.1 replaces candidate11. Separate state/input locks and independent watchdog, bounded pipeline diagnostics, release priority, HTTP backpressure correction and actual iPhone Window timer receiver repair are installed. Physical USB/component regressions pass; current iPhone/physical interruption acceptance remains OPEN. See PHASE_0.7.1_REPORT.md. No Phase0.8 work, completion commit or release package may begin until all mandatory gates pass. Retain the two-second browser limits and existing laptop Internet/USB topology.

## Phase 0.8 owner authorization

The owner explicitly authorizes Firmware Hub development despite remaining Phase0.7 acceptance coverage. The older prohibition on beginning0.8 is superseded by this instruction. Keep Phase0.7/0.7.1 formally OPEN and their release gate unchanged. Carry outstanding100-action/category, physical Wi-Fi/USB/STOP/release/fresh-consent coverage to Phase1.0. No fabricated completion commit or successful Phase0.7 package. Preserve repair071b and the existing partition map; Firmware Hub is a host USB application, with no network flashing endpoints.
