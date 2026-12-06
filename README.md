# ESP OS

Modular embedded operating environment for a 4 MB ESP32 DevKit V1 with a future native Windows management application. **Phase 0.1 provides physical hardware diagnostics only.** No additional hardware modules or paid/cloud services are required.

## Requirements and current hardware

ESP32-D0WD-V3 rev 3.1, CH340 USB data connection, Windows computer. The configured target is `esp32:esp32:esp32`; serial ports are discovered automatically. Existing Python 3.13.7 virtual environment, Arduino CLI 1.5.1, Arduino ESP32 Core 4.0.0, esptool 5.7.0. Existing lock/configuration files remain authoritative. See `data/phase01/environment.json` for fresh installed-version evidence.

## Build, install, validate

Run from this directory in PowerShell:

```powershell
.\.venv\Scripts\python.exe tools/validate_environment.py
.\scripts\build.ps1
.\scripts\upload.ps1
# First install ONLY: creates an empty 256 KB LittleFS image and writes its partition.
# This removes existing LittleFS data; omit for every normal rebuild/recovery upload.
.\scripts\initialize-filesystem.ps1
.\.venv\Scripts\python.exe tools/hardware_diagnostic.py --cycles 6 --soak-seconds 180
.\.venv\Scripts\python.exe -m pytest tests -q --junitxml=data/phase01/host-tests.xml
```

`--port COM5` overrides automatic detection. Detection refuses multiple CH340 adapters rather than guessing. Close other serial monitors before upload or testing. A nonzero diagnostic exit code indicates failure or a blocked run. Hardware results are JSON plus complete timestamped USB evidence in `data/phase01/`. Host unit tests are reported separately.

Optional existing-computer RF checks: run `.\.venv\Scripts\python.exe tools/validate_host_radios.py` while no other serial client is open. This tries the Windows BLE receiver and briefly switches Wi-Fi to the diagnostic AP, tests association/IP reachability, then restores the original saved Wi-Fi profile and removes the temporary profile. It needs an available Windows adapter; BLE observation also uses the installed .NET Framework 4.8 reference assemblies. Missing/unready host support is reported as blocked. Exit code 1 means failed assertions; 2 means blocked checks. No new host dependency is installed.

Run `.\.venv\Scripts\python.exe tools/check_recovery.py` to exercise same-layout ROM reinstall and physical Flash verification while checking NVS/LittleFS persistence. After collecting all evidence, `.\.venv\Scripts\python.exe tools/summarize_phase01.py` regenerates the report and baseline exports.

No whole-chip erase is performed. The installer uses 115200 baud uploads, DIO, 40 MHz Flash, 240 MHz CPU, and the versioned custom partition CSV. The Arduino compiler works in a temporary directory to avoid observed Windows file-creation restrictions, then copies artifacts and SHA-256 hashes into `builds/diagnostic/`. No global Arduino settings are changed.

## Firmware architecture

| File | Responsibility |
| --- | --- |
| `diagnostic.ino` | Bounded USB frame parser, request completion, 2 second incomplete-frame timeout |
| `system.cpp` | Hardware information, heap monitoring, pinned FreeRTOS CPU tasks, command dispatch |
| `storage.cpp` | Partition enumeration, explicit non-formatting LittleFS mount, NVS and file persistence |
| `radio.cpp` | Wi-Fi AP/scan, Bluedroid dual mode, BLE advertising callbacks, Classic GAP, teardown |
| `tools/hardware_diagnostic.py` | Discovery, USB transport, finite deadlines, test assertions, raw evidence |
| `tools/project.py` | Local build/upload and explicit first-install filesystem image |

Firmware uses only Arduino Core libraries and ESP-IDF APIs. The Python hardware runner requires PySerial and the standard library. Existing desktop/scientific packages are validated, but no GUI or future feature is implemented in this phase.

## Serial protocol

115200 baud, 8N1, newline-delimited ASCII requests: `<numeric-id> <COMMAND> [alphanumeric-token]`. Responses are newline-delimited JSON, each including `id` and `event`. `done` ends a request, except `RESTART`, which acknowledges before reboot. Maximum frame buffer is 127 bytes; malformed and oversized frames are rejected. Boot/SDK logs are permitted outside JSON and retained by the host.

Commands: `PING`, `INFO`, `MEM`, `CPU`, `WIFI`, `BLE`, `CLASSIC`, `STORE <token>`, `READ`, `STOP`, `RESTART`. Storage tokens are 1–48 alphanumeric characters. `STOP` releases radio runtime allocations without irreversibly releasing Bluetooth mode memory. Default host request deadline is 25 seconds; Wi-Fi scan and BLE event waits are bounded. Unsupported commands fail explicitly.

The temporary WPA2 AP is `ESP-OS-Diagnostic` with local diagnostic password `esp-os-01-local`; there is no HTTP server, file server, or remote computer-control channel. BLE uses non-connectable advertisements named `ESP-OS-Diag`. Classic GAP is non-discoverable and non-connectable. These diagnostics validate controller/stack behavior; external RF reception and peer data transfer require separate evidence.

## Recovery

`scripts/upload.ps1` can reinstall the diagnostic application, bootloader, and partition table through the ESP32 ROM bootloader without a whole-chip erase. It preserves NVS/LittleFS sectors with this unchanged layout. If automatic reset fails, hold **BOOT**, start upload, release BOOT once writing begins; press **EN** after completion if needed. Do not run filesystem initialization during routine recovery. A mounted-filesystem failure is reported, never autoformatted. See `recovery/README.md` and the phase report for the actually exercised recovery path.

## Evidence and next phase

Read `docs/PHASE_0.1_REPORT.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`. Measured values describe this build and these finite physical runs; they are not guarantees for future workloads or proof of all radio interoperability.
