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


## Phase 0.2 components retained during Phase 0.3

phase02/ preserves the previous production app, bootloader, partition table and boot_app0 with hashes verified against data/phase02/artifacts.json. The installed Phase 0.3 firmware is separately verified and packaged with its component hashes. No rollback to 0.2 was executed during Phase 0.3; these are preserved recovery inputs, not a newly tested rollback claim.

Use trusted USB ROM recovery with serial clients closed. Verify all component hashes and the unchanged partition CSV before writing only the intended component offsets. Do not write merged full-chip images over user storage or restore a raw NVS image casually; it contains credentials. Never erase the whole chip or autoformat LittleFS for an ordinary mount failure. The Phase 0.2 legacy network key remains for downgrade compatibility, but credentials may differ after downgrade: reconnect over USB and provision before enabling Wi-Fi. FileVault data stays under /vault, outside the old Core filesystem probe.

## Phase 0.3 components retained during Phase 0.4

phase03/ contains the previous production application, bootloader, partition table and boot_app0. sha256.json matches data/phase03/artifacts.json. No downgrade was executed in Phase 0.4; preserved inputs are not a new physical rollback claim. The current Phase 0.4 application is separately installed/readback-verified. Close serial clients and use the unchanged partition CSV and individual component offsets; never write a merged whole-chip image over user data. New BS04/BC04/PX04 files stay inside FileVault /vault; older firmware will not interpret these engine formats. USB ROM upload remains the recovery route.


## Phase 0.4 components retained during Phase 0.5

phase04/ contains the previous production application, bootloader, partition table and boot_app0, verified against data/phase04/artifacts.json. These are preserved inputs; no new downgrade/whole-layout restore is claimed. Current Phase 0.5 component verification is recorded separately. Use individual trusted component offsets with serial clients closed; never write merged full-chip images over storage. NN05 and BS05/BC05 are ordinary FileVault data; older firmware will not execute these newer formats. Raw NVS/LittleFS preinstall backups remain ignored/private. No whole-chip erase, automatic format or eFuse/security change is a recovery step.
