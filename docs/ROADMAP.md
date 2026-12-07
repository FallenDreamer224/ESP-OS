# ESP OS roadmap

## Phase 0.1 — Physical baseline, preserved

Modular diagnostic firmware, real dual-core/radio/storage measurements, ROM recovery, environment evidence and commit `7480a09`. Sources, reports and raw evidence remain intact. Bluetooth lifecycle testing remains in this separate target.

## Phase 0.2 — Core and desktop foundation

Production core on FreeRTOS; static application registry and lifecycle; bounded resources/events/logs; resource admission and configurable margins; NVS/LittleFS services; watchdog/safe startup; versioned USB protocol; authenticated local Wi-Fi; native PySide6 dashboard, launcher, terminal, logs/settings/diagnostics. Read PHASE_0.2_REPORT.md for actual tests and limitations, including physical power-cycle status. The unchanged partition layout avoids a needless migration after the measured optimization.

## Planned applications — not removed or implemented by this phase

- **Neural Lab:** small inference engine with measured tensor and contiguous-memory budgets.
- **BioSim:** artificial life/evolution simulation with bounded device workloads and host visualization.
- **PixelForge:** procedural pixel art generation and host previews.
- **Image AI:** optional local ComfyUI terminal on the computer; no paid-cloud dependency.
- **FileVault:** implemented in Phase 0.3 within its documented small-file/Flash limits; continue hardening.
- **Remote PC:** explicit local consent, authentication, narrow permissions and auditing; disabled by default.
- **Firmware Hub:** backup, installation, update and ROM recovery platform with verified artifacts.
- **System Center:** fuller diagnostics/resource monitoring and management applications.

Each milestone needs its own acceptance criteria and physical memory budget. Keep the ESP32, USB data cable and computer as the only required hardware. Preserve planned features without presenting placeholders as working functionality.

## Phase 0.3 — FileVault and wireless services

FileVault becomes the first functional end-user application: protected internal-Flash user namespace, directory/file lifecycle, bounded verified transfers, native file UI, portable verified backup/restore and authenticated USB/TCP access. Protocol 1 frame limits, resource margins and the partition map remain preserved. Read PHASE_0.3_REPORT.md for actual throughput, tests and limitations.

## Phase 0.4 recommendations

Develop Neural Lab only after defining its tensor/arena budget against measured FileVault/Wi-Fi headroom. Continue storage endurance and connection failure testing; evaluate station provisioning/TLS with separate physical evidence before LAN exposure. Consider the balanced or single-slot filesystem alternatives only when real assets exceed the measured current quota. Keep BioSim, PixelForge, Image AI, Remote PC, Firmware Hub (installation in its authorized Phase 0.8) and System Center on the roadmap; none is silently removed or presented as implemented.
