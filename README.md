# ESP OS — Core and Windows desktop

ESP OS is a lightweight modular environment on FreeRTOS for an ESP32 DevKit V1, managed by a native PySide6 Windows application. Phase 0.2 adds a production core, static application framework, resource admission, USB protocol, safe startup, watchdog integration and optional authenticated local Wi-Fi. Future applications remain explicitly unavailable. No extra hardware or paid services are required.

## Run the production system

Use the existing Python 3.13.7 `.venv`, Arduino CLI 1.5.1 and Arduino ESP32 Core 4.0.0. From this directory:

```powershell
.\scripts\build-core.ps1
.\scripts\upload-core.ps1
.\scripts\launch-desktop.ps1
# Equivalent desktop launch:
.\.venv\Scripts\python.exe -m desktop.main
```

Select Auto-detect and Connect device. Only one CH340 adapter may be selected automatically; an explicit port can be chosen when multiple adapters are connected. The current validated port is COM5. All connected dashboard values come from the ESP32. Disconnection clears the live cards; the worker retries when a connection is requested. Use Auto-detect to follow a changed port number.

The dark desktop includes overview, live heap plot, hardware information, application controls, system logs, USB terminal, settings and diagnostics. Available demonstrations: Pulse, Counter, Contained Failure, Admission Rejection and authenticated Wi-Fi. The last two are validation tools: failure/rejection is expected behavior, not an implemented end-user application. Neural Lab, BioSim, PixelForge, Image AI, FileVault, Remote PC, Firmware Hub and System Center application pages are marked planned/not implemented.

## Hardware validation and host tests

Close the desktop and other serial clients before exclusive hardware tests:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q --junitxml=data/phase02/host-tests.xml
.\.venv\Scripts\python.exe tools/validate_core.py --cycles 30 --soak 180
.\.venv\Scripts\python.exe tools/validate_core_wifi.py
.\.venv\Scripts\python.exe tools/validate_desktop_live.py
```

`validate_core.py` deliberately triggers a real watchdog reset, verifies safe startup, then clears safe mode. It also changes the test label/margins in NVS. Do not use this test as an unattended production monitoring command. `validate_core_wifi.py` briefly switches the computer to the device AP, tests authentication and TCP commands, then restores its original saved network. No user Wi-Fi password is read. Secrets are redacted from evidence. The native live test opens a real window and talks to physical hardware; separate widget tests use a labelled test worker.

See `docs/PHASE_0.2_REPORT.md` for actual results, memory/performance data and any pending physical power-cycle check. Raw results and serial evidence are under `data/phase02/`; all Phase 0.1 evidence remains under `data/phase01/`.

## Recovery and diagnostic target

Production keeps the exact Phase 0.1 partition layout and never autoformats LittleFS. No migration or whole-chip erase is performed. To reinstall Core, close serial clients and run `upload-core.ps1`. If automatic reset fails, hold BOOT during Connecting and release when writing begins; press EN afterward if needed.

The original diagnostic target remains reproducible:

```powershell
.\scripts\build.ps1
.\scripts\upload.ps1
.\.venv\Scripts\python.exe tools/hardware_diagnostic.py --cycles 6 --soak-seconds 180
# Return to production afterward:
.\scripts\upload-core.ps1
```

Validated Phase 0.1 images/checksums are preserved in `recovery/phase01/`. The filesystem initialization script is **first-install only** and replaces LittleFS data; do not rerun it on this installed board. `tools/check_recovery.py` is a Phase 0.1 diagnostic recovery test and intentionally reinstalls the diagnostic target. There is no OTA updater, independent second-slot recovery application or guaranteed OTA rollback. ROM USB recovery remains the fallback.

## Architecture and limitations

Read `docs/CORE_ARCHITECTURE.md`, `docs/PROTOCOL.md`, `docs/RESOURCE_BUDGET.md`, `docs/ROADMAP.md` and `AGENTS.md`. `docs/ARCHITECTURE.md` preserves the diagnostic architecture and points to the production design.

The core uses bounded static registries/queues/logs and managed application allocations/tasks. It rejects unavailable/incompatible/resource-heavy applications before activation. Radios are off by default; Bluetooth is omitted from production and remains available in diagnostics. The local Wi-Fi service uses WPA2 plus a random bearer token provisioned over USB. It exposes no arbitrary files, firmware installer or computer-control endpoint. TCP is local and not TLS.

The system does not replace FreeRTOS and does not isolate arbitrary native code in separate memory protection domains. Cooperative failures can be cleaned up; a native crash/hang may require watchdog reset and safe startup. CPU utilization is unavailable and never fabricated. No installed dependency upgrades or eFuse/security setting changes are part of this phase.
