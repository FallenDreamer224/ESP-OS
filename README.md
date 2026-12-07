# ESP OS — BioSim & PixelForge 0.4

ESP OS is a modular ESP32 environment on FreeRTOS with a native Windows PySide6 application. BioSim runs artificial life, inheritance, mutation and resource competition on the ESP32. PixelForge runs 33 deterministic indexed pixel-art algorithms on the ESP32. Windows visualizes and exports their results. FileVault stores small files in internal Flash and supports verified USB/authenticated local TCP transfers. Only the ESP32, a USB data cable and a computer are required.

## Run

Use the existing Python 3.13.7 virtual environment, Arduino CLI 1.5.1 and Arduino ESP32 Core 4.0.0. No dependency upgrade is needed.

```powershell
.\scripts\build-core.ps1
.\scripts\upload-core.ps1
.\scripts\launch-desktop.ps1
# Equivalent desktop launch:
.\.venv\Scripts\python.exe -m desktop.main
```

Choose Auto-detect and Connect device. Discovery refuses ambiguous CH340 adapters; select an explicit port when needed. COM5 was used for this physical validation, but is not hardcoded. All applications/radios start off after reboot; saved data persists.

Open **BioSim**, choose world, population, seed, environment, mutation and resource settings, then New world. Run, Pause, Step and speed controls operate the actual device. Drag to pan, zoom the view, change visualization layers and select an organism to inspect its actual traits. Set visualization refresh independently of simulation speed. Device ticks/s and desktop redraws/s are separate measurements. Save state/configuration through FileVault; load a saved path or export statistics to the PC. Existing-save replacement requires confirmation. See [BIOSIM.md](docs/BIOSIM.md).

Open **PixelForge**, choose algorithm, resolution, seed, palette and controls, then Generate. Preview indexed pixels with nearest-neighbor zoom, optional grid and a transparency checker. Select history entries for side-by-side comparison, reproduction, favorites, FileVault saving or PNG/indexed/JSON/tile/sprite-sheet export. Saving an older entry regenerates its captured parameters/palette on the device and checks its hash before saving. Batch generation is bounded to 100 images and cancellable. See [PIXELFORGE.md](docs/PIXELFORGE.md). This is procedural art, not a trained generative AI model.

Measured ceilings include a 128×128 BioSim world with a 1,024-organism pool and 128×128 indexed images. These ceilings depend on other active services, temporary save/load/view buffers and current contiguous heap. Unsafe combinations return E_RESOURCE without discarding the previous valid state. See [RESOURCE_BUDGET.md](docs/RESOURCE_BUDGET.md) and the actual benchmark tables in [PHASE_0.4_REPORT.md](docs/PHASE_0.4_REPORT.md).

## FileVault and wireless

FileVault supports folders, multi-file/drag-and-drop upload, verified download, rename/delete, filtering, text/image preview, backup manifests and confirmed restore previews. Limits: 96 KiB/file, logical quota up to 192 KiB, 64 entries, four path components, bounded ASCII names and a 24 KiB actual-free staging reserve. Replacement needs space for old and staged new copies. See [FILEVAULT.md](docs/FILEVAULT.md).

Provision independent AP password/TCP token over trusted USB through Wireless services. Start Wi-Fi, join its AP through Windows and select TCP 192.168.4.1:7341 in the desktop. Both engine pages use the same authenticated worker over USB or TCP. Reboot leaves Wi-Fi off; activate it over USB again. Secrets are masked in volatile controls; explicit clipboard copy expires after 60 seconds. Rotate credentials only over USB with Wi-Fi stopped.

The tested network is an owner-controlled local AP. TCP has no TLS, station mode, Internet routing or remote computer control. NVS credentials are unencrypted. See [WIRELESS_SERVICES.md](docs/WIRELESS_SERVICES.md).

```powershell
.\.venv\Scripts\python.exe tools/filevault_cli.py backup my-backup.zip
.\.venv\Scripts\python.exe tools/filevault_cli.py preview-restore my-backup.zip
# Review preview before explicit replacement:
.\.venv\Scripts\python.exe tools/filevault_cli.py restore my-backup.zip --confirm-replace
```

Backups contain user files and validated SHA-256 metadata, never physical system files/credentials. A multi-file restore is not a whole-batch transaction. Raw NVS backups contain secrets and stay local/ignored.

## Validation and evidence

Close all serial clients before exclusive hardware tests. Use a fresh evidence label/namespace or archive only verified fixtures from your own earlier run. Core regression deliberately triggers a physical watchdog reset and changes test settings. Wireless validation temporarily joins the device AP and restores the computer's saved network.

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe tools/validate_creative.py --label myrun --images 100 --soak 60
.\.venv\Scripts\python.exe tools/benchmark_creative.py --label mybench
# Fresh-checkout acceptance stages; review fixture destinations first:
.\scripts\validate-phase04.ps1 -Stage edges
.\scripts\validate-phase04.ps1 -Stage wireless
.\scripts\validate-phase04.ps1 -Stage desktop
```

The new physical evidence is in data/phase04. It includes device-generated PNGs and indexed files/metadata, versioned example worlds, actual timings/heap/stack measurements, protocol evidence and complete final-binary Core/FileVault regressions. [PHASE_0.4_REPORT.md](docs/PHASE_0.4_REPORT.md) separates earlier failed attempts from final passes and names unexecuted coverage. data/phase01–03 and their phase reports remain historical and unchanged. Host unit tests do not substitute for hardware validation.

## Recovery and project boundaries

The original partition CSV and Flash data offsets are unchanged. No migration, autoformat, whole-chip erase, eFuse, secure-boot or Flash-encryption change is performed. Close serial clients, then upload Core to recover. If automatic reset fails, hold BOOT during Connecting, release when writing begins and press EN afterward if needed.

```powershell
# Separate preserved hardware diagnostic target:
.\scripts\build.ps1
.\scripts\upload.ps1
.\.venv\Scripts\python.exe tools/hardware_diagnostic.py --cycles 6 --soak-seconds 180
# Return to current production:
.\scripts\upload-core.ps1
```

Preserved component images/checksums are in recovery/phase01–03. Never rerun filesystem initialization on this data-bearing device. USB ROM upload is the recovery route; no OTA updater, independent recovery app or rollback guarantee is implemented. Firmware Hub installation remains Phase 0.8.

The desktop retains dashboard, lifecycle controls, resource graphs, logs, terminal, NVS settings and diagnostics. Pulse/Counter/Contained Failure/Admission Rejection remain framework demonstrations. All eight planned app identities remain registered: FileVault, BioSim and PixelForge work; Neural Lab (Phase 0.5), Image AI, Remote PC, Firmware Hub and System Center remain explicitly unavailable as standalone apps. Bluetooth stays in the separate diagnostic target. No PSRAM or native-code isolation is assumed.

Read AGENTS.md, [CORE_ARCHITECTURE.md](docs/CORE_ARCHITECTURE.md), [PROTOCOL.md](docs/PROTOCOL.md), [RESOURCE_BUDGET.md](docs/RESOURCE_BUDGET.md) and [ROADMAP.md](docs/ROADMAP.md) before changes.
