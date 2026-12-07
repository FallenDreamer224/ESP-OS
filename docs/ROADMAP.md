# ESP OS roadmap

## Phase 0.1 — Physical baseline, preserved

Modular diagnostic firmware, real dual-core/radio/storage measurements, ROM recovery, environment evidence and commit `7480a09`. Sources, reports and raw evidence remain intact. Bluetooth lifecycle testing remains in this separate target.

## Phase 0.2 — Core and desktop foundation

Production core on FreeRTOS; static application registry and lifecycle; bounded resources/events/logs; resource admission and configurable margins; NVS/LittleFS services; watchdog/safe startup; versioned USB protocol; authenticated local Wi-Fi; native PySide6 dashboard, launcher, terminal, logs/settings/diagnostics. Read PHASE_0.2_REPORT.md for actual tests and limitations, including physical power-cycle status. The unchanged partition layout avoids a needless migration after the measured optimization.

## Phase 0.3 — Harden the foundation

1. Extend physical soak coverage, power-cycle cases, abrupt disconnects and TCP abuse/fragmentation tests. Validate adapter/driver combinations and more failure paths.
2. Add per-app typed service adapters and manifest schema/version checks as real applications are introduced. Enforce practical quotas and event-drop telemetry; current budgets are admission estimates, not allocator-enforced isolation.
3. Refine settings edit tracking, logs/filtering and diagnostics export in the desktop. Package a signed/reviewable Windows release only after stability and installer policy are defined.
4. Add network key rotation and explicit network connection UI; evaluate TLS/pairing before any broader network exposure.
5. Design backup exports, signed update manifests/checksums and verified migration policy. Implement and physically test OTA/rollback before claiming them. Reevaluate partition alternatives when model assets or FileVault require storage.
6. Reconsider boot-counter/config write endurance and define crash history/automatic safe-boot policy for production.

## Planned applications — not removed or implemented by this phase

- **Neural Lab:** small inference engine with measured tensor and contiguous-memory budgets.
- **BioSim:** artificial life/evolution simulation with bounded device workloads and host visualization.
- **PixelForge:** procedural pixel art generation and host previews.
- **Image AI:** optional local ComfyUI terminal on the computer; no paid-cloud dependency.
- **FileVault:** authenticated wireless file service with bounded internal Flash storage.
- **Remote PC:** explicit local consent, authentication, narrow permissions and auditing; disabled by default.
- **Firmware Hub:** backup, installation, update and ROM recovery platform with verified artifacts.
- **System Center:** fuller diagnostics/resource monitoring and management applications.

Each milestone needs its own acceptance criteria and physical memory budget. Keep the ESP32, USB data cable and computer as the only required hardware. Preserve planned features without presenting placeholders as working functionality.
