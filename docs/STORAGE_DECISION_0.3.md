# Phase 0.3 storage decision

**Retain the existing partition table. No migration or automatic format is performed.** FileVault provides a tested small-file service on the existing 256 KiB filesystem with a 192 KiB user quota, 96 KiB maximum file, directory/entry bounds and measured metadata/staging reserve. This meets the phase's ESP32-only baseline; it is not desktop-scale storage.

| Layout | Application capacity | LittleFS | Tradeoff |
| --- | --- | --- | --- |
| Retained | 2 × 1,900,544 bytes | 262,144 bytes at 0x3b0000 | No movement of existing data; current production build fits comfortably |
| Balanced two-slot | 2 × 1,572,864 bytes | 917,504 bytes at 0x310000 | More filesystem space, lower future firmware ceiling, data migration required |
| Single 2 MiB app | 2,097,152 bytes at 0x10000 | 1,966,080 bytes at 0x210000 | Largest storage option here; USB recovery only, no second app slot |
| Single 3 MiB app | 3,145,728 bytes at 0x10000 | 917,504 bytes at 0x310000 | Larger firmware ceiling, no second app slot; data movement required |

All options retain NVS at 0x9000 (20,480 bytes), metadata below 0x10000 and core-dump space at 0x3f0000 (65,536 bytes). A second slot is not an independently bootable recovery application or implemented OTA rollback. It is retained now because measurements show no current firmware pressure and changing the layout would move data without a required capacity target. Reevaluate the balanced/single-slot options when real model assets or user data exceed this phase's stated limits.

Before installation, physical NVS and LittleFS were read into ignored `backups/phase03/` files with sizes/offsets/SHA-256 recorded in `data/phase03/preinstall-backup.json`. The NVS image contains secrets and must remain private. User-accessible FileVault backups/restores are separately implemented and physically verified with manifests and per-file hashes. These do not constitute an independently tested full-layout migration procedure. No layout change is allowed merely because raw image backups exist.

A future migration requires a complete verified Flash/component backup, independent NVS/user-file exports, compatibility and capacity checks, exact new offsets, an offline restore plan, and actual restore/recovery validation. Generate a new filesystem image and restore verified files rather than assuming an old image can be resized or moved safely. Preserve the ROM USB bootloader and diagnostic artifacts. No unrestricted firmware installer is added in FileVault; Firmware Hub remains a future phase.

LittleFS metadata consumes real Flash space. The near-full test therefore derives its fill payload from actual free bytes and keeps a staging reserve rather than assuming `partition size - file sizes` is all available. The report records both logical quota usage and actual partition allocation. The write-endurance policy is in FILEVAULT.md; actual chip erase-cycle consumption is not fabricated from payload bytes.
