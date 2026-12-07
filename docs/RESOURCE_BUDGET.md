# Current resource budget - Phase 0.3

Measured on the physical ESP32-D0WD-V3 rev 3.1 at 240 MHz, 4 MiB Flash, no PSRAM. Existing Core 4.0.0 and dependencies are unchanged. Source/binary hashes: data/phase03/artifacts.json. Earlier measurements remain in PHASE_0.1_REPORT.md and PHASE_0.2_REPORT.md.

| Measurement | Phase 0.2 baseline | Final Phase 0.3 |
| --- | ---: | ---: |
| Linked firmware | 1,039,364 B | 1,054,288 B (+14,924) |
| Static globals | 53,440 B | 54,280 B (+840) |
| Remaining linked app budget | 861,180 B | 846,256 B |
| Runtime heap pool | 334,624 B | 333,648 B |
| Idle free heap | 284,092 B | 282,924 B |
| FileVault active, warm | unavailable | 282,600 B |
| Wi-Fi AP + FileVault, no TCP client | approximately 226,724 B (Wi-Fi only) | 225,752 B |
| USB transfer sampled free-heap minimum | unavailable | 276,964 B |
| Wi-Fi transfer sampled free-heap minimum | unavailable | 213,500 B |
| Historical minimum after TCP slow-reader/stress | unavailable | 164,600 B |
| Smallest sampled largest free block | 110,580 B | 110,580 B |
| Smallest loop stack watermark in final USB/TCP tests | unavailable | 3,568 B |

The runtime pool is not the nominal 520 KiB SRAM. Linker RAM, available heap, historical minimum and largest block are different measurements. The lower TCP historical minimum includes network/slow-reader allocation peaks, not only file buffers. After Wi-Fi shutdown this run retained approximately 19 KiB and three additional network-related tasks while the radio was off; this persisted beyond the immediate stop interval. A cold restart returned to the fresh idle baseline. Budget future modules against actual warm telemetry, not an assumption of full radio-off reclamation. Repeated transfer checks show stable heap and valid allocator state, not a lifetime leak guarantee.

FileVault declares 2,048 B admission budget and owns Vault=64. No extra FileVault task is created. Embedded file/hash scratch is 256 B; TCP TX batching is separately 256 B; payload chunks are 64 B, encoded at 128 hex characters. Files/crypto/Core objects allocate additional bounded memory; the buffers are not the whole subsystem cost. Ten warm post-transfer samples were identical at 282,600 B. Final connected Core has 10 tasks.

Admission margins remain: 65,536 B free floor, 32,768 B largest-block minimum, plus 6,144 B allocator/task allowance. Pulse reserves 4 KiB, Counter 8 KiB with 3 KiB stacks; Wi-Fi declares 60 KiB, FileVault 2 KiB. These are conservative admission estimates for trusted static modules, not MPU isolation or hard allocator quotas. Bluetooth remains omitted. Future model arenas must fit both the measured remaining heap and contiguous-block budget with radio activity; do not spend all current headroom.

## Partition layout - retained

| Region | Offset | Bytes |
| --- | --- | ---: |
| NVS | 0x9000 | 20,480 |
| OTA metadata | 0xe000 | 8,192 |
| app0 | 0x10000 | 1,900,544 |
| app1 | 0x1e0000 | 1,900,544 |
| LittleFS (legacy spiffs label) | 0x3b0000 | 262,144 |
| Core dump | 0x3f0000 | 65,536 |

No migration, autoformat or whole-chip erase. A second slot does not imply implemented OTA/rollback/recovery firmware. See STORAGE_DECISION_0.3.md for balanced 2x1.5 MiB/896 KiB FS, single 2 MiB/1,920 KiB FS, and single 3 MiB/896 KiB FS alternatives and migration prerequisites. Current limits are 96 KiB/file, up to 192 KiB logical quota, 64 entries and 24 KiB actual-free staging reserve. Physical near-full usage reached 233,472/262,144 B and rejected further writes safely.
