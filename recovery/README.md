# Diagnostic firmware recovery

The supported recovery route is the built-in ESP32 ROM serial bootloader over CH340 USB. No eFuses, encryption, secure boot, or whole-chip erase are involved.

1. Close serial monitors and the hardware runner.
2. Rebuild with `scripts/build.ps1` if `builds/diagnostic/` is absent; verify hashes in its `sha256.json` or the archived release manifest.
3. Run `scripts/upload.ps1`; discovery should find the adapter, or pass `-Port COM5` explicitly.
4. If connection fails, hold BOOT while the uploader connects, release when writing begins, then press EN if needed.
5. Run the hardware diagnostic utility or `PING`/`INFO` over 115200 baud USB serial.

Keep the partition layout unchanged. Do not rerun `initialize-filesystem.ps1` during recovery: it replaces LittleFS data. There is no automatic filesystem format and no OTA recovery implementation. The actual exercised recovery and persistence results are recorded in the phase report; these instructions alone are not test evidence.
