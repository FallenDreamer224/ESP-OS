# Resource budget and partition decision

## Existing measured constraints

Phase 0.1: 248,820-byte runtime heap pool, about 201,112 free idle bytes, 146,880 after Wi-Fi initialization, about 53,668 with BTDM/Bluedroid, historical minimum 48,876 and smallest observed largest block 30,708. Its linked application was 1,708,964 bytes. These are actual measurements from that diagnostic build, not nominal SRAM capacities or production guarantees.

## Production optimization

Production omits Bluetooth/Classic/BLE host/controller usage and diagnostic CPU/scan/probe commands. It retains Wi-Fi only for explicit local authenticated activation, LittleFS, Preferences and Core services. Core 4.0.0 can reclaim unused Bluetooth mode reservations in this build. The diagnostic target and its source configuration remain unchanged. No installed package/core upgrade is required.

The first production acceptance build linked at 1,038,916 bytes with 53,440 bytes of static globals; its physical idle heap was 284,092 bytes with a 334,624-byte heap pool. Consult PHASE_0.2_REPORT.md and data/phase02 for final-build measurements, active states, largest blocks and cleanup results. Do not equate linker remaining data RAM with runtime heap, or sum Wi-Fi and Bluetooth measurements from different builds.

Default admission margins: 65,536 free bytes after requested allocation plus 6,144 bytes allowance, and at least 32,768 bytes for the largest block. Pulse requests a 4 KB arena, Counter 8 KB, with 3 KB task stacks; Wi-Fi declares a conservative 60 KB initialization budget. These are admission reservations/estimates validated against physical before/after readings, not hard allocator quotas. Task-backed apps are trusted static modules. Bluetooth is unavailable in production and can be tested using the diagnostic target.

## Evaluated partition alternatives — none migrated

All options retain bootloader/table/NVS/OTA metadata below 0x10000 and the 64 KB core-dump region at 0x3f0000. Sizes below are application/filesystem regions only.

| Layout | App regions | LittleFS offset / size | Consequence |
| --- | --- | --- | --- |
| Current, retained | 2 × 0x1d0000 (1,900,544 B) | 0x3b0000 / 0x40000 (256 KB) | No data migration; production fits with substantial app headroom |
| Balanced future two-slot | 2 × 0x180000 (1.5 MB) | 0x310000 / 0xe0000 (896 KB) | More file space, smaller future firmware ceiling, data must move |
| Single 2 MB app | 1 × 0x200000 | 0x210000 / 0x1e0000 (1,920 KB) | Large storage, no second app slot; filesystem migration required |
| Single 3 MB app | 1 × 0x300000 | 0x310000 / 0xe0000 (896 KB) | Large application budget, no second app slot; migration required |

The second slot is not being retained as a claim of implemented OTA. The immediate reason to retain this layout is that optimization removes Phase 0.1's space pressure, while avoiding any storage movement or unnecessary Flash writes. Reevaluate the balanced or single-slot alternatives when FileVault or model assets actually need more space.

Before a future migration: close serial clients; back up the physical Flash and independently export/verify NVS and LittleFS files; record old partition table and artifact hashes; confirm the bootloader restore path; generate the new filesystem image; verify data and recovery after migration. Copying a filesystem partition image to a differently sized region is not automatically a safe migration. No Phase 0.2 script performs this operation.

## Limits

No PSRAM is present. Allocation policies must consider the largest block, not just total free bytes. Current radio lifecycle tests cover production Wi-Fi only; Bluetooth lifecycle remains in Phase 0.1 diagnostics. No CPU utilization percentage, wireless throughput claim, OTA rollback, or application process isolation is inferred from this phase.
