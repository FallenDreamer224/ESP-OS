# Preserved Phase 0.5 production components

The four component images and sha256.json were copied before the Phase 0.6 upload and checked against data/phase05/artifacts.json. No downgrade was performed. They preserve the same partition layout and do not include NVS/LittleFS credentials or user files.

Use trusted USB ROM recovery with other serial clients closed. Check hashes, then write only bootloader 0x1000, partition table 0x8000, boot_app0 0xe000 and application 0x10000 with the existing esptool/board configuration. Do not erase the whole chip, use a merged full-chip image or initialize the filesystem. Existing data remains at unchanged offsets. A preserved image is not an OTA rollback guarantee; reconnect over USB after any downgrade. See the root recovery README for BOOT/EN recovery.
