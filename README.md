# ESP OS — PixelForge Studio 2.0 development

Validated development subset on `feature/pixelforge-studio-2.0`: actual ESP32 2.5D recipes, improved structured materials, negotiated compressed transfers and native editor/palette/design workspaces. Use `START_ESP_OS.bat`; installed1.0RC packages remain preserved. Read [the report](docs/PHASE_2.0_REPORT.md), [Studio guide](docs/PIXELFORGE_STUDIO_GUIDE.md), [limits](docs/PIXELFORGE_LIMITATIONS.md) and [real comparisons](data/phase20/gallery/before-after.png). Recovery components are in recovery/phase20. The complete internal2.0 roadmap and unrelated Phase0.7 acceptance remain open.

The sections below retain earlier checkpoint/release information.

# ESP OS — PixelForge1.1 development

The separate feature/pixelforge-1.1 branch adds the advanced static studio. Run START_ESP_OS.bat for the new tab; existing1.0.0-rc.1 installed/portable packages remain unchanged recovery/distribution baselines. Read [PHASE_1.1_REPORT](docs/PHASE_1.1_REPORT.md) and [PixelForge](docs/PIXELFORGE.md) for real ESP32 galleries, supported subset, measured limits and deferred editing/animation/extreme sizes. No0.7acceptance closure or final1.0release is implied.

# ESP OS — Desktop 1.0.0 release candidate

ESP OS combines an ESP32 FreeRTOS environment with a native Windows desktop. Only an ESP32 DevKit V1, USB data cable and Windows computer are required. The approved embedded image remains repair071b0.7.1; no firmware rebuild is needed for the desktop version.

Install with the per-user Windows Setup wizard or extract the complete portable ZIP and run ESP OS.exe. Read [QUICK_START.md](QUICK_START.md). Source users can still run START_ESP_OS.bat with the existing virtual environment; this launcher never flashes firmware.

| Application | Processing and purpose |
|---|---|
| System Center | Windows UI for actual ESP32 telemetry, lifecycle, tasks, settings, logs and controlled recovery |
| FileVault | Verified small-file storage in internal ESP32 LittleFS; USB and authenticated trusted-local transfer |
| BioSim | ESP32 artificial life, deterministic rule/neural worlds; Windows visualization/export |
| PixelForge | ESP32 procedural indexed art; Windows rendering and PNG export |
| Neural Lab | Windows training/reference/quantization; validated ESP32 inference |
| Image AI | Existing loopback ComfyUI on Windows; bounded ESP32 coordination, no diffusion on ESP32 |
| Remote PC | Explicit local approval and scoped input through phone AP → ESP32 → trusted USB → visible Windows agent |
| Firmware Hub | Windows USB-only component library, private verified backups, explicit installation and ROM restore |

Runtime dependencies and fixed esptool/release-guard helpers are bundled; Python/Arduino IDE are unnecessary for ordinary use. ComfyUI and all model checkpoints are excluded. Writable data/backups live under `%LOCALAPPDATA%\ESP OS`, separate from installation. No automatic flashing, network changes, consent restoration, whole-chip erase, filesystem formatting or security/eFuse changes.

The 4 MiB/no-PSRAM board has bounded heap and a 256 KiB LittleFS partition. Nominal 520 KiB SRAM is not the free application heap. Resource admission and original reserves remain enforced. CPU/per-task utilization and total Flash usage are unavailable unless explicitly measured. Local wireless HTTP/TCP is not TLS or Internet access. Firmware recovery is ROM USB recovery, not an unimplemented OTA rollback.

Read [docs/PHASE_1.0_REPORT.md](docs/PHASE_1.0_REPORT.md) for actual packaged validation, outstanding acceptance and artifact hashes. Phase0.7/0.7.1 remain open until their required evidence passes; a development checkpoint or candidate package does not certify those phases. Existing valid five-minute and recovery evidence is reused without fabricating missing tests.

Development rules are in AGENTS.md. Relevant design documents: [PROTOCOL](docs/PROTOCOL.md), [RESOURCE_BUDGET](docs/RESOURCE_BUDGET.md), [FIRMWARE_HUB](docs/FIRMWARE_HUB.md), [REMOTE_PC_SECURITY](docs/REMOTE_PC_SECURITY.md), [ROADMAP](docs/ROADMAP.md). Build the desktop with the existing venv: `python release/build_release.py`; this command does not open serial or build/upload MCU firmware. Dependency notices and applicable license texts accompany the executable.
