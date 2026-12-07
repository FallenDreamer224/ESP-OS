# Diagnostic firmware recovery

The supported recovery route is the built-in ESP32 ROM serial bootloader over CH340 USB. No eFuses, encryption, secure boot, or whole-chip erase are involved.

1. Close serial monitors and the hardware runner.
2. Rebuild with `scripts/build.ps1` if `builds/diagnostic/` is absent; verify hashes in its `sha256.json` or the archived release manifest.
3. Run `scripts/upload.ps1`; discovery should find the adapter, or pass `-Port COM5` explicitly.
4. If connection fails, hold BOOT while the uploader connects, release when writing begins, then press EN if needed.
5. Run the hardware diagnostic utility or `PING`/`INFO` over 115200 baud USB serial.

Keep the partition layout unchanged. Do not rerun `initialize-filesystem.ps1` during recovery: it replaces LittleFS data. There is no automatic filesystem format and no OTA recovery implementation. The actual exercised recovery and persistence results are recorded in the phase report; these instructions alone are not test evidence.

## Phase 0.2 production and preserved diagnostics

Use scripts/build-core.ps1 and scripts/upload-core.ps1 for production, scripts/build.ps1 and scripts/upload.ps1 for diagnostics. Both retain the identical partition layout. Validated diagnostic application, bootloader, partition table and boot_app0 images with matching checksums are in recovery/phase01. Rebuild diagnostics normally, or copy these component images into builds/diagnostic before the diagnostic uploader; the installed Core 4.0.0 supplies upload tooling. Do not use a merged whole-Flash image or rerun filesystem initialization for routine recovery. After diagnostic tests, upload Core again. No OTA rollback or independently bootable recovery image is implemented.
