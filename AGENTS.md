# ESP OS development rules

- Use English for code, identifiers, and technical documentation.
- Work in phases. Phase 0.1 is hardware/environment validation only; consult docs/ROADMAP.md before expanding scope.
- Hardware baseline: ESP32 DevKit V1, ESP32-D0WD-V3 rev 3.1, 240 MHz, 4 MB Flash, CH340 USB serial. Do not assume a fixed serial port; auto-detect and refuse ambiguous matches.
- Require no external modules, sensors, screens, SD cards, paid services, or cloud services.
- Use the existing `.venv/Scripts/python.exe`. Preserve requirements-lock.txt, configs/hardware.conf, and existing working settings. Add only necessary dependencies with an explicit rationale.
- Never modify eFuses, secure boot, or Flash encryption. Never issue a whole-chip Flash erase without explicit user authorization.
- Firmware uploads may rewrite application/bootloader/partition sectors. Never silently format storage. `initialize-filesystem.ps1` is an explicit first-install operation that overwrites ONLY the dedicated filesystem partition.
- Keep the diagnostic firmware USB-controlled and recoverable through the ROM serial bootloader. Do not expose host control through Wi-Fi, BLE, or Classic Bluetooth.
- Use bounded serial frames, request IDs, finite communication timeouts, and explicit error results. Keep hardware operations separate from the host protocol.
- Keep C++ modules small and avoid unnecessary allocations, long critical sections, and busy loops. FreeRTOS tasks must yield and have bounded completion waits.
- Record before/after heap, historical minimum, largest free block, and heap integrity for subsystem tests. Nominal 520 KB SRAM is not the application heap budget.
- Radio coexistence and persistence changes must be retested on physical hardware. Simulations and unit tests cannot establish hardware success.
- Distinguish passed, failed, skipped, and blocked tests. Retain raw serial evidence and actual tool output; never invent measurements.
- Preserve recovery artifacts, checksums, partition layout, and upload instructions. Never switch a partition layout on an existing data-bearing device without a migration/backup plan.
- Inspect logs/environment.txt, configs/hardware.conf, requirements-lock.txt, and docs/PHASE_0.1_REPORT.md before hardware work. Close serial clients before flashing.
- Run applicable host tests and physical diagnostics, update reports, and create the initial commit only after successful validation of the executed core checks. Clearly document coverage limits.

## Commands

```powershell
.\.venv\Scripts\python.exe tools/validate_environment.py
.\scripts\build.ps1
.\scripts\upload.ps1
# First install only; overwrites the dedicated LittleFS partition:
.\scripts\initialize-filesystem.ps1
.\.venv\Scripts\python.exe tools/hardware_diagnostic.py --cycles 6 --soak-seconds 180
.\.venv\Scripts\python.exe -m pytest tests -q
```
