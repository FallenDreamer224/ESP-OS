# ESP OS development rules

- Use English for code, identifiers, and technical documentation.
- Work in phases. Phase 0.3 implements FileVault and local wireless services; consult docs/ROADMAP.md before expanding scope. Preserve Phase 0.1 diagnostics as a separate target.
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

## Production Core rules

- Use scripts/build-core.ps1 and upload-core.ps1 for firmware/core; scripts/build.ps1 and upload.ps1 remain diagnostic-only.
- Preserve data/phase01, diagnostic sources/configuration and recovery/phase01 images. Never overwrite historical evidence when rerunning validation.
- Read docs/CORE_ARCHITECTURE.md, PROTOCOL.md, RESOURCE_BUDGET.md and PHASE_0.2_REPORT.md before core changes.
- Production omits Bluetooth; do not reserve or initialize it by default. All radios and apps start off.
- No partition migration without evaluated layouts, verified affected-data backups and a tested restore method. No OTA rollback or independent recovery claims without implementation and physical evidence.
- Protocol 1 uses 192-byte requests, 4096-byte responses, strict IDs/arity, finite deadlines, negotiation and structured errors. USB remains primary. Network commands require authentication and must not reveal bootstrap credentials.
- Desktop I/O stays in the worker thread; never block the Qt event loop. Offline cards must not show invented connected telemetry.
- Keep static apps trusted and bounded; admission estimates are not memory protection. Never free live task resources after a failed stop.
- Validate task cleanup, resource rejection, safe mode, settings/filesystem persistence, watchdog and GUI communication on actual hardware. WDT_TEST CONFIRM deliberately resets the board; do not run it during ordinary desktop use.
- Run host regressions and applicable physical acceptance tests, report passed/failed/skipped/blocked separately, and commit only after validation.

## FileVault and wireless rules

- Preserve all data/phase01 and data/phase02 evidence and reports. New acceptance outputs belong under data/phase03.
- Read docs/FILEVAULT.md, WIRELESS_SERVICES.md, STORAGE_DECISION_0.3.md and PHASE_0.3_REPORT.md before storage/wireless changes.
- Never expose physical filesystem paths through ordinary FileVault operations. Keep the virtual / namespace inside /vault and protect system/stage files.
- Preserve 192-byte input/4096-byte output bounds. Transfer chunks are at most 64 bytes, ordered/session-owned, CRC checked and individually acknowledged.
- Upload into the dedicated stage, verify full length and SHA-256 by readback, then rename atomically. Never truncate/delete a valid destination before verification. Downloads use verified local temporary files.
- Enforce quota, max-file/path/depth/entry limits and actual free-space reserve. Metadata costs are real; derive near-full test payloads from measured filesystem allocation.
- Do not free transfer resources unsafely or stop FileVault/Wi-Fi during a transfer. Cancel/timeout/disconnect/boot cleanup must preserve prior valid files.
- Backups require manifests, compatible schema, strict paths/duplicates/size limits and SHA-256 verification before any restore. Preview replacements and require explicit user confirmation.
- Keep progress/logs/telemetry in RAM. No per-chunk NVS writes. Document payload-write budget without inventing Flash erase-cycle counts.
- AP password and TCP token are independent and rotate as one NVS record over USB while Wi-Fi is stopped. Never log credentials; raw NVS backups stay private and ignored.
- Local TCP is not TLS. AP-only trusted local use is the tested baseline. Do not imply Internet/station/TLS support or firmware installation.
- Desktop transfers stay in the worker with bounded jobs, direct cancellation, connection-generation checks and verified local previews. Never show invented file timestamps.
- Keep FileVault available in the static registry and all seven other planned applications explicitly unavailable. Firmware Hub installation remains out of scope until its authorized phase.

- Restore previews must validate union entry limits, directory/file conflicts and conservative directory metadata space before mutation; firmware admission still rechecks actual free space. Budget warm radio-off memory from measured telemetry: network initialization can retain heap/tasks until restart.
