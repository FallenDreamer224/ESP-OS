# ESP OS roadmap

## Phase 0.1 — Physical baseline, preserved

Modular diagnostics, dual-core/radio/storage measurements, environment evidence and ROM recovery. Original commit 7480a09. Sources, data/phase01, report and component images remain intact; Bluetooth lifecycle/RF measurements stay in this separate target.

## Phase 0.2 — Core and native desktop, preserved

FreeRTOS application lifecycle, static registry, admission, NVS/LittleFS, bounded events/logs, watchdog/safe startup, versioned USB/authenticated local TCP and native PySide6 management. Read PHASE_0.2_REPORT.md for its build provenance and actual coverage.

## Phase 0.3 — FileVault and wireless, preserved

Protected internal-Flash files, bounded CRC/SHA transfers, staged replacement, backups/restore previews, native browser and independent USB-provisioned AP/TCP credentials. Existing evidence includes the user-assisted staged-write cold-power test. Read PHASE_0.3_REPORT.md for limitations and earlier/final build distinctions.

## Phase 0.4 — BioSim and PixelForge

Two actual embedded applications: bounded artificial life with deterministic persistence and 33 indexed procedural-art algorithms. Native world/image UI, inspection, stats/graphs, palette/parameter controls, local favorites, history, batch and exports. Compact session-owned RAM views extend Protocol 1 without changing its frame/auth boundaries. Physically validated USB/TCP streaming, resource admission, concurrency, memory/stack behavior and prior Core/FileVault regression. Read PHASE_0.4_REPORT.md, BIOSIM.md and PIXELFORGE.md for exact measured limits and provenance.

## Phase 0.5 — Neural Lab preparation

Implement tiny deterministic integer/quantized inference fixtures only after defining tensor, arena, scratch, stack and radio headroom. NEURAL_LAB_PREPARATION.md records measured contiguous-memory constraints and a proposed shared-arena contract. No neural network engine or ML dependency is implemented in Phase 0.4. Compare device outputs against a host reference; define numerical/saturation error tolerances before optimization. Keep BioSim neural behavior optional and seeded, and never spend the resource safety reserve.

## Later applications and hardening

- Image AI: optional local ComfyUI terminal on the PC, independent of paid cloud services.
- Remote PC: explicit local consent, authentication, narrow permissions and audit; unavailable by default.
- Firmware Hub: verified backup, installation and ROM recovery; firmware installation remains authorized for Phase 0.8.
- System Center: fuller diagnostics and resource/system management as a standalone app.
- FileVault, BioSim and PixelForge: continue endurance, interruption, export and long-running resource validation; expand limits only with physical evidence.

All eight app identities remain in the registry. Each future phase needs its own acceptance criteria and measured memory budget. Evaluate station provisioning/TLS before wider network use. Reconsider partition alternatives only after real assets exceed capacity and affected-data backup plus restore have been physically verified. Preserve the ESP32, USB data cable and computer as the only hardware requirements.
