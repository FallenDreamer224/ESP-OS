# Phase 0.6 report — Image AI Studio

Validation date: 2026-12-07 (America/Mexico_City). Baseline commit: 462b3562744fefb001c4b537646fca968559f4e3. Production firmware 0.6.0 was compiled, uploaded and executed on the physical ESP32-D0WD-V3 rev 3.1 (240 MHz, 4 MiB, no PSRAM, CH340 auto-detected COM5). Full component digests and read-only physical verification are in data/phase06/flash-verification.json. App SHA-256: e5330e74eae7f341a80f44d917d37b06af6a079b47a885454771d1c9529c2143.

## Delivered behavior

Managed Image AI has four authoritative embedded records, checked transitions, unique references/epoch, ownership, cancellation acknowledgment, expiration, backend liveness and resource cleanup. Windows adds a modular local ComfyUI bridge, uncertain-submission journal, native generation/jobs/gallery/backend sections, typed text-to-image preset, model discovery, actual progress/history, previews, favorites, reproduction and exports. START_ESP_OS.bat was executed from another working directory; the launched native desktop connected to Core 0.6.0. Diffusion executes on Windows/GPU, never on ESP32.

## Selected checks

1478 selected successful assertions/observations; 0 failed and 0 blocked in the selected final checks. These are assertion counts, not distinct scenarios or generation counts. Native observations are included and identified separately. Suite breakdown is in summary.json. Earlier failures remain preserved and excluded only where explicitly superseded.

| Suite | Passed |
| --- | ---: |
| embedded_fixture | 1271 |
| physical_edges_and_real_cancel_reconcile | 50 |
| filesystem | 2 |
| physical_flash_verify | 5 |
| native_observation | 5 |
| final_storage_export_launcher | 6 |
| backend_unavailable | 1 |
| host | 128 |
| physical identity guard | 3 |
| actual interpreter restart and USB recovery | 3 |
| historical preservation and recovery | 2 |
| native queued creation/cancellation | 2 |

The physical fixture suite executes 100 complete deterministic backend-event cycles. It covers state/arity/value errors, capacity four, duplicates, owner/session bounds, cancellation acknowledgments, expiry, HELLO interruption/reconcile, memory cleanup and coexistence. The edge suite adds actual admission rejection preserving BioSim CRC, authenticated TCP ownership/full queue/disconnect/reconcile, saved PC network restoration, software restart/epoch reset, actual owned ComfyUI cancellation and persisted-journal bridge-instance reconstruction with the same UUID and no second POST.

Focused existing-application regressions on this binary exercised Core telemetry/restart/admission/watchdog health, FileVault actual 1024-byte upload/download SHA and cleanup, BioSim neural 32²/64, physical PixelForge 32² and Neural Lab 100 exact XOR inferences loaded from FileVault. Historical Core fault/safe-mode tests remain historical; no new deliberate watchdog crash was run in this phase.

## Physical resource baseline

| Measurement | Actual |
| --- | ---: |
| Linked firmware / increase over 0.5 | 1,097,636 / 4,072 B |
| Application image / slot | 1,097,792 / 1,900,544 B |
| Linked headroom | 802,908 B |
| Static globals / increase | 55,832 / 104 B |
| Runtime heap pool | 332,096 B |
| Fresh idle free heap / largest block | 281,224 / 110,580 B |
| Active Image AI heap | 274,032 B |
| Initial-to-active service delta | 7,192 B |
| Fixed queue structure / managed arena | 756 / 2,048 B |
| Worker stack high-water free | 3,452 B |
| Post-stop stable sampled heap | 280,900 B |
| Fixture-suite historical minimum | 236,396 B |
| Lowest recorded phase historical minimum | 143,068 B |
| USB IA_NEW RTT median / worst | 16.909 / 18.147 ms |
| TCP create runner median | 17.376 ms |

USB RTT comes from protocol timing before evidence serialization. TCP runner timing includes checks/evidence writes and is not a pure wire benchmark. The eight cleanup samples were stable but 324 B below fresh idle due to another retained service; this is not zero-cost startup or proof of lifetime leak freedom. Existing 65,536 B floor, 32,768 B contiguous reserve, 6,144 B allowance and radio reserves are unchanged. Queue updates do not allocate per job or write Flash. Concurrent maxima were not certified.

## Actual backend and native results

Existing ComfyUI 0.36.0, PyTorch 2.12.1+cu130/CUDA, RTX 3050 Laptop 4096 MiB, driver 621.47. Existing illustriousXL11_v11 checkpoint, 256², batch 1, eight steps, CFG 5, euler/normal were tested. Seed42: backend event span 12.506 s, host execution 12.914 s, PNG retrieval 0.058 s. Actual discovered capability request time 0.0098 s. Total GPU memory sampled up to 3015 MiB; samples include other processes and can miss peaks. Backend spans include model/offload/decoding and cache effects, not pure sampling.

Native Windows input probed the backend, set seed43, clicked Generate, opened Gallery/Fit and saved PNG through the native file dialog. ESP32 job1 matched backend 18687d94-d75a-4f1d-b734-609701bb700a. Backend event span 6.245 s, host execution 7.500 s, PNG retrieval 0.250 s; output 256²/67,057 B, SHA ea9669a20ba530a8cdc918d8b48b2e2feab2c4ac4556703c5d8f67bf2c4198fb. Export bytes matched exactly. A later native check created an ESP32-only queued record and cancelled it from the selected Jobs row without a backend POST. A 100 ms passive UI timer had maximum observed gap 358.6 ms while telemetry continued; this is observed responsiveness, not a real-time guarantee. Native screenshot/output are included. Image quality at this small SDXL size/step count is limited.

## Failures corrected and remaining coverage

Initial standalone Python lacked torch; the existing working ComfyUI .venv resolved it. The first real generation reached SaveImage but failed writing an isolated output path; using the chat's separate writable backend directories fixed output and SQLite without changing installed settings/models. First new host suite found a 1024-vs-512 width mismatch; both bounds now agree. A final storage harness initially called a nonexistent health method: its invalid assertion is explicitly marked failed and superseded by the actual finite HTTP connection-failure check. The initial extra recovery harness found COM5 busy after a UI-tool reset and then rejected a normal already-stopped lifecycle response; preserved attempts were superseded by successful fresh runs. Final host tests also cover stale device references before backend submission, preventing integer-ID reuse after restart from submitting another job.

Passed final required implementation checks; skipped/unexecuted coverage is explicit: no literal USB cable removal in this phase (HELLO/session reset and TCP disconnect tested), actual process exit/new-interpreter recovery passed (same UUID/output hash, USB transport close/reconnect; no second POST), no deliberate CUDA OOM, no long endurance/maximum concurrent workload certification, no second checkpoint/SD1.5 generation, no optional img2img/PixelForge transfer/inpainting/LoRA/VAE override/upscale or embedded durable summaries. Imported workflows remain inert review. This phase has no blocked real-generation prerequisite. No skipped optional check is counted as a pass.

## Preservation and security

The existing partition CSV and six offsets remain unchanged; LittleFS remains 262,144 B. Phase01 diagnostic and Phase02 saved label/token readbacks passed. Existing settings/configs/dependencies and data01–05/reports are preserved. Four prior production components were copied and hash-verified into recovery/phase05 before upload; private NVS/LittleFS preinstall backups remain ignored. No whole-chip erase, autoformat, partition migration, eFuse/encryption/secureboot change, paid API, public listener or remote control was introduced. ROM USB recovery remains available; no OTA/rollback guarantee is claimed.

Only explicit loopback backends, bounded HTTP/image data and reviewed built-in nodes execute. Capabilities and AUTH are redacted from serial evidence. Owner capability/raw storage backups/private history are excluded from Git/release. Cancellation targets owned UUIDs; global interruption is disabled. See IMAGE_AI.md and COMFYUI_INTEGRATION.md for operation and limitations.

## Phase 0.7 recommendations

Keep Remote PC unavailable until an explicitly consented authenticated design defines narrow capabilities, local approval, revocation, audit and safe disconnect behavior. Do not reuse the image backend as a computer-control endpoint. Add long-duration queue/network recovery, literal cable interruption and controlled OOM tests before increasing workload limits. Retain current memory margins and separate USB recovery. Firmware Hub installation remains Phase 0.8.
