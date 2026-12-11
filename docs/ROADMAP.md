# Current development status — 2026-12-11

PixelForge Studio2.0-dev delivers a validated development subset, preserving a03443a/1.1 and1.0.0-rc.1. Read PHASE_2.0_REPORT.md and PIXELFORGE_STUDIO_JOURNAL.md. This explicitly authorized operation supersedes older notes requiring a new feature prompt; it does not close Phase0.7/0.7.1 or bypass their release gates.

| Internal milestone | Current scope |
|---|---|
|1.2 geometry/art | Bounded shared2.5D engine, nine fixed recipes, actual visual iteration; broader asset catalog deferred |
|1.3 materials/grammars |21families retained, selected structured relief/layering/light improved; fixed built-in grammars; general imports deferred |
|1.4 characters/animation | Static modular Knight/Robot with actual quarter turns; rigs/poses/animation deferred |
|1.5 worlds/tiles/scenes | Existing legacy systems preserved; new world/scene/autotile systems deferred |
|1.6 transport/resolution | Negotiated measured RLE; native128crop/256assembly retained; higher/resume/cache deferred |
|1.7 editing/layers | Useful native host editor/palette/project subset implemented; complete workstation breadth deferred |
|1.8 evolution/text | Reviewed offline rules and host-planned deterministic evolution with ESP32 rendering; learned/LLM operations deferred |
|1.9 nodes/VM | Deferred; no placeholder tabs or executable imports |
|2.0 integration | Selected subset physically validated, documented, recovery prepared and locally checkpointed; full roadmap/final release/frozen distribution remain open |

Older phase records below remain preserved.

# ESP OS roadmap

## Current status — December10,2026

Phase0.9 desktop integration/polish and Phase0.8 Firmware Hub compact hardware acceptance are complete. Owner explicitly authorized proceeding despite incomplete instrumented Phase0.7 coverage. Earlier prohibitions on starting0.8 are superseded by that instruction; Phase0.7/0.7.1 remain formally OPEN and their release safeguards remain enforced. No Phase0.7 success package or closing commit is fabricated.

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

## Phase 0.8 — Firmware Hub, validated compact scope

Native USB library/metadata/preview/local consent, verified private backup, app0-only install, same-device ROM restore, exclusive worker ownership, progress/history/diagnostics. Physical native install, manual BOOT/EN ROM entry, actual interrupted app0 write and restore, semantic NVS/16-file preservation, all4 component hashes and compact existing-app smoke are recorded. Public approved recovery components/manifest are in recovery/phase08. MCU remains repair071b0.7.1; no rebuild, partition migration, format, whole-chip erase, network flashing, eFuse/encryption change, OTA or rollback claim. Read PHASE_0.8_REPORT.md and FIRMWARE_HUB.md for failed attempts and coverage limits.

## Phase 0.9 — Integration and UI, compact validation complete

Shared dark shell and eight-app navigation; complete host System Center, managed task/resource details, offline/error states, Quick start/examples, scrolling and Qt150% widget checks. Measured idle process CPU7.68→5.47% and USB requests4.00→1.83/s in matched12s runs; sampled RAM increased7.47MiB. Actual FileVault/creative/neural integration preserved16 files; software USB recovery and Remote PCOFF passed. Firmware/reserves/security and0.8 recovery protections retained; no destructive Flash tests repeated. Read PHASE_0.9_REPORT.md. Phase1.0 packaging was subsequently authorized; see the candidate section below.

## Phase 1.0 — Windows release candidate, acceptance debt remains

- Reconcile existing owner-confirmed Remote PC acceptance records before retesting passed work. Instrumented evidence currently supports the five-minute grant/intentional expiry and73 successful actions; >=100/category coverage and separate phone-close/WiFi-loss/literal USB unplug-reconnect/local STOP/release/fresh-consent gates remain incompletely recorded. Carry these explicitly to1.0; preserve fail-closed Phase0.7 release requirements.
- Expand Firmware Hub external-image/device and power-loss-stage coverage only with reviewed layouts, verified private backups and explicit controlled scenarios. Current original4MB layout and ROM recovery remain the baseline; the second slot is not OTA/rollback.
- Broaden finite endurance/resource/browser coverage and final packaging only with actual evidence. Keep laptop ordinary Internet/USB; only owner phone joins the ESP32 AP. Preserve all prior apps/data, no paid services/additional modules.

Each future phase needs explicit owner scope. No new feature phase is authorized by this candidate delivery.

## Phase 1.0 candidate delivery — 2026-12-10

Desktop1.0.0-rc.1 preserves embedded repair071b0.7.1. Standalone one-folder executables, fixed bundled esptool/independent guardian, per-user installer/uninstaller, portable ZIP, public approved recovery package, dependency notices/source and manifests are prepared. Actual packaged component/GUI/installer/guardian checks and fresh private backup/component/NVS verification passed; see PHASE_1.0_REPORT.md for counts, measurements and retained failed setup attempts. No firmware rebuild/upload or destructive recovery repetition.

Phase0.7/0.7.1 remain OPEN. Existing actual five-minute grant/73-action evidence and earlier crash/recovery results remain valid. The current packaged observer recorded no new phone grant/actions despite owner confirmations; the owner then became unavailable. >=100/category, separately instrumented browser/Wi-Fi/literal USB/STOP/release/fresh-consent acceptance remains blocked, not passed. The unchanged release gate rejects final promotion. Ship only an explicit release candidate; no final v1.0.0 tag or Phase0.7 closure. Current ComfyUI discovery works but exposes no models; diffusion and current-backend per-prompt interruption are not certified. Preserve all outstanding gates for final acceptance.

## ESP OS1.1 — prioritized static rendering milestone

Advanced materials/lighting/semantic static studio on a separate branch, preserving1.0RC. Physical83-check renderer suite, final54-check compatibility/format guard run, host65tests, actual gallery/visual revisions,4component verification and16-file/NVS preservation. Native≤128/64×32diamond and256global crops verified; bounded reserves retained. Read PHASE_1.1_REPORT.md for exact final readiness and scope. Skeleton/tower, full requested asset library, transitions, manual editing, animation/directions,512/1024and broader palette/import modes remain deferred. Phase0.7/0.7.1 acceptance stays open without new work. No unrelated phase/push.
