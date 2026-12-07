# ESP OS — Image AI Studio 0.6

ESP OS is a modular ESP32 environment on FreeRTOS with a native Windows PySide6 application. BioSim runs artificial life, inheritance, mutation and resource competition on the ESP32. PixelForge runs 33 deterministic indexed pixel-art algorithms on the ESP32. Windows visualizes and exports their results. FileVault stores small files in internal Flash and supports verified USB/authenticated local TCP transfers. Only the ESP32, a USB data cable and a computer are required.

## Image AI Studio

Run **START_ESP_OS.bat** using the existing virtual environment. Connect the physical ESP32, open Image AI → Backend / workflow and probe your manually started local ComfyUI. The ESP32 owns a four-record coordination queue; Windows/GPU generates text-to-image outputs. Generation, actual job progress, checked output retrieval, gallery/preview/favorites, reproduction and PNG/metadata export are implemented. Start at the validated 256×256, batch 1, eight-step euler/normal SDXL preset. Optional image modes are unavailable. See [IMAGE_AI.md](docs/IMAGE_AI.md), [COMFYUI_INTEGRATION.md](docs/COMFYUI_INTEGRATION.md) and [PHASE_0.6_REPORT.md](docs/PHASE_0.6_REPORT.md).

## Neural Lab

Neural Lab adds local NumPy network design, datasets, cancellable SGD/Adam training, explicit FP32/INT8/INT16 calibration, NN05 model storage/deployment, actual ESP32 inference and complete tensor comparison. Open its native page and follow Network designer → Datasets → Training → Quantize/deploy → Inference/compare. The ESP32 performs device inference; reference modes are explicitly labelled. See [NEURAL_LAB.md](docs/NEURAL_LAB.md), [NEURAL_MODEL_FORMAT.md](docs/NEURAL_MODEL_FORMAT.md) and actual measurements in [PHASE_0.5_REPORT.md](docs/PHASE_0.5_REPORT.md).

BioSim additionally offers an experimental inherited 8-4-4 integer policy, at most 256 organisms and 56 gene bytes each. Rule mode remains default and older saves stay compatible. See [NEURAL_BIOSIM.md](docs/NEURAL_BIOSIM.md). No neural behavior or fitness claim is based on PC simulation.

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

Phase 0.4 physical evidence is preserved in data/phase04. New neural evidence belongs in data/phase05. It includes device-generated PNGs and indexed files/metadata, versioned example worlds, actual timings/heap/stack measurements, protocol evidence and complete final-binary Core/FileVault regressions. [PHASE_0.4_REPORT.md](docs/PHASE_0.4_REPORT.md) separates earlier failed attempts from final passes and names unexecuted coverage. data/phase01–04 and their phase reports remain historical and unchanged. Host unit tests do not substitute for hardware validation.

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

Preserved component images/checksums are in recovery/phase01–05. Never rerun filesystem initialization on this data-bearing device. USB ROM upload is the recovery route; no OTA updater, independent recovery app or rollback guarantee is implemented. Firmware Hub installation remains Phase 0.8.

The desktop retains dashboard, lifecycle controls, resource graphs, logs, terminal, NVS settings and diagnostics. Pulse/Counter/Contained Failure/Admission Rejection remain framework demonstrations. All eight planned app identities remain registered: FileVault, BioSim, PixelForge, Neural Lab and Image AI work; Remote PC, Firmware Hub and System Center remain explicitly unavailable as standalone apps. Bluetooth stays in the separate diagnostic target. No PSRAM or native-code isolation is assumed.

Read AGENTS.md, [CORE_ARCHITECTURE.md](docs/CORE_ARCHITECTURE.md), [PROTOCOL.md](docs/PROTOCOL.md), [RESOURCE_BUDGET.md](docs/RESOURCE_BUDGET.md) and [ROADMAP.md](docs/ROADMAP.md) before changes.


Phase 0.5 validation (exclusive hardware access; close the desktop first):

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe tools/validate_neural.py --label fresh-run --soak 60
.\.venv\Scripts\python.exe tools/validate_neuro_biosim.py --label fresh-bio --soak 30
```

Use fresh labels/namespaces and preserve failed evidence. Further fixed-destination regression tools must be reviewed before rerunning. The report separates earlier standalone builds, final-binary tests, host tests, automated real-widget flows and native Windows input. Never interpret a format limit or model-size estimate as physical admission.

Reproduce Phase 0.5 physical acceptance with `scripts/validate-phase05.ps1 -Stage Neural -Label freshNN` (stages: Neural, Bio, Creative, Core, Vault, Capacity, Wireless, Desktop). Each run requires a fresh evidence label; close other serial clients first. Wireless joins the owner AP temporarily and restores the prior PC network. Use `tools/train_neural_examples.py --output-dir <empty-directory>` for the deterministic demo training recipe. `tools/inspect_flash05.py` and `verify_flash05.py` perform read-only final component/storage checks; archive their prior evidence before repeating.
