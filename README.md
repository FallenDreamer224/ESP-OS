# ESP OS — FileVault and wireless services 0.3

ESP OS is a modular ESP32 environment on FreeRTOS with a native Windows PySide6 management application. FileVault is its first functional end-user application: protected internal-Flash file storage, USB/authenticated local TCP transfers, a native browser, verified backups/restores and local previews. Only the ESP32, a USB data cable and a computer are required.

## Run

Use the existing Python 3.13.7 virtual environment, Arduino CLI 1.5.1 and Arduino ESP32 Core 4.0.0. No package upgrades are required.

```powershell
.\scripts\build-core.ps1
.\scripts\upload-core.ps1
.\scripts\launch-desktop.ps1
# Equivalent desktop launch:
.\.venv\Scripts\python.exe -m desktop.main
```

Select Auto-detect and Connect device. CH340 port detection refuses ambiguous adapters; select an explicit port when needed. COM5 was physically validated. Open FileVault, Start FileVault, then Refresh. The dashboard, file metadata, transfer progress and service state come from the device. Unavailable timestamps and CPU utilization are labelled unavailable.

FileVault supports folders, multiple-file selection, drag-and-drop uploads, create/rename/delete, filtering, verified downloads, cancellation, transfer queue, text/image previews, backup manifests and confirmed restore previews. Limits: 96 KiB/file, configurable quota up to 192 KiB, 64 entries, four path components, 63 decoded/80 encoded path characters, 32 characters/component, ASCII names and a 24 KiB actual-free staging reserve. Atomic replacement requires space for both the old and staged new file. See docs/FILEVAULT.md.

The desktop also includes live heap/hardware information, application lifecycle controls, logs/export, command terminal, NVS settings and diagnostics. Pulse, Counter, Contained Failure and Admission Rejection remain explicit framework demonstrations. Neural Lab, BioSim, PixelForge, Image AI, Remote PC, Firmware Hub and System Center remain planned applications.

## Wireless

Provision independent AP password/TCP token over trusted USB using Wireless services. Start Wi-Fi, join the ESP32 AP through Windows, then connect to 192.168.4.1:7341 through the desktop. Secrets stay in masked volatile controls; explicit password copy clears an unchanged clipboard after 60 seconds. Rotate credentials over USB with Wi-Fi off. Both transports reconnect automatically when available; a reboot deliberately leaves Wi-Fi off, requiring USB activation again.

Use only trusted local AP networks. TCP is not TLS; NVS credentials are not encrypted. No station mode, Internet routing, public exposure or remote computer control is implemented. See docs/WIRELESS_SERVICES.md for the threat model and deferred station/TLS evaluation.

## Backup and restore

Use FileVault Back up / Restore for verified archives and replacement confirmation, or the CLI:

```powershell
.\.venv\Scripts\python.exe tools/filevault_cli.py list /
.\.venv\Scripts\python.exe tools/filevault_cli.py backup my-backup.zip
.\.venv\Scripts\python.exe tools/filevault_cli.py preview-restore my-backup.zip
# Review the preview before explicit replacement:
.\.venv\Scripts\python.exe tools/filevault_cli.py restore my-backup.zip --confirm-replace
```

Archives contain user files, SHA-256 sizes/digests and compatibility metadata, never device credentials or physical system files. Restore prevalidates the archive; each file commits atomically, but a multi-file restore is not a whole-batch transaction. Raw NVS backups contain secrets and remain ignored/local.

## Validation

Close the desktop and other serial clients before exclusive tests. Tests use deterministic named fixtures; preserve/review preexisting acceptance namespaces before rerunning.

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q --junitxml=data/phase03/host-tests.xml
.\.venv\Scripts\python.exe tools/regress_core03.py --cycles 30 --soak 180
.\.venv\Scripts\python.exe tools/validate_filevault.py
.\.venv\Scripts\python.exe tools/validate_vault_wifi.py
.\.venv\Scripts\python.exe tools/validate_vault_desktop.py
.\.venv\Scripts\python.exe tools/validate_desktop_wireless.py
# Stage-selecting wrapper (host by default):
.\scripts\validate-phase03.ps1 -Stage host
```

The Core regression deliberately triggers a physical watchdog reset and changes test settings. The Wi-Fi test temporarily joins the device AP and restores the computer's original saved network; credentials are redacted from evidence. New evidence belongs in data/phase03; data/phase01 and data/phase02 remain historical. See docs/PHASE_0.3_REPORT.md for passed/failed/skipped/blocked coverage, exact build provenance, measurements and limitations.

## Recovery

The original partition layout is unchanged. No migration, autoformat, whole-chip erase, eFuse, secure-boot or Flash-encryption change is performed. Close serial clients and upload Core to recover. If automatic reset fails, hold BOOT during Connecting and release when writing starts; press EN afterward if needed.

```powershell
# Separate preserved diagnostic target:
.\scripts\build.ps1
.\scripts\upload.ps1
.\.venv\Scripts\python.exe tools/hardware_diagnostic.py --cycles 6 --soak-seconds 180
# Return to production:
.\scripts\upload-core.ps1
```

Preserved images/checksums are in recovery/phase01 and recovery/phase02. The filesystem initialization script is first-install only and overwrites storage; never run it on this data-bearing board. USB ROM recovery remains available. No OTA updater, independently bootable recovery app, rollback guarantee or unrestricted firmware installer is claimed; installation belongs to Firmware Hub in Phase 0.8.

Read AGENTS.md, docs/CORE_ARCHITECTURE.md, PROTOCOL.md, RESOURCE_BUDGET.md, STORAGE_DECISION_0.3.md and ROADMAP.md before changes. Bluetooth remains omitted from production and available in diagnostics. No PSRAM or arbitrary native-code isolation exists; admission estimates are not hard allocation quotas. Preserve measured memory margins for future applications.
