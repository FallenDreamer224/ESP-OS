# Resource budget — Phase 0.4

Actual ESP32-D0WD-V3 rev 3.1, 240 MHz, 4 MiB Flash, no PSRAM. Exact source/binary hashes: data/phase04/artifacts.json. Prior reports remain historical.

| Measurement | Actual value |
| --- | ---: |
| Linked firmware | 1,079,080 B (+24,792 vs Phase 0.3) |
| Application image including headers | 1,079,232 B |
| Remaining linked application slot | 821,464 B |
| Static globals | 55,192 B (+912) |
| Runtime heap pool / idle free | 332,736 / 282,012 B |
| Warm FileVault-only free heap | 281,688 B |
| Max BioSim arena / PixelForge arena | 59,392 / 32,768 B |
| Historical minimum in selected final samples | 83,756 B |
| Idle largest block / max Wi-Fi-world pre-view block | 110,580 / 53,236 B |
| Lowest selected Core loop stack watermark | 2,156 B |
| Final connected warm free / largest | 263,948 / 110,580 B |

Nominal 520 KiB SRAM, linker RAM, runtime heap pool, current free heap, historical minimum and largest block are distinct values. The historical minimum includes candidate resize/view/TCP transients and cannot be attributed to one arena alone. Measurements are bounded samples, not a proof of absence of leaks over arbitrary runtimes. Eight post-benchmark samples and ten post-FileVault samples returned identical 281,688 B with valid allocator state. Wi-Fi stopped warm heap was 262,324 B with 10 tasks; a subsequent reset returned to 282,012 B and seven tasks. Retained SDK allocations must be budgeted until restart.

## Explicit allocations and scheduling

BioSim arena = `2*N + ceil(N/8) + 24*capacity`, N=width²: world/previous-grid bytes, occupancy bits, packed organism pool. At 128/1024 this is 59,392 B; default 32/128 is 5,248 B. PixelForge output/scratch = `2*width²`, max 32,768 B, with no RGBA device buffer. Both use a 4,096 B worker stack plus semaphore, static mutex/state and allocator/SDK overhead. Registry heap_request is initial admission, while arena_bytes reports current owned allocation. Task/OS allocations are additional to arena_bytes.

One immutable RAM view is separate: max BioSim full view 16,384+12*1,024=28,672 B; max image view 16,384 B. It expires/cancels and is session-owned. Views do not share mutable worker memory. Saving streams rather than making an extra file-sized image; loading allocates a candidate while preserving the current arena. Scratch is reused; no per-organism allocations and no per-tick Flash writes. BioSim engine metadata includes a fixed 64-tick duration window, not an unbounded statistics history. Desktop histories are bounded to 240 Bio samples/32 images/64 favorites; batches max 100.

Defaults remain free floor 65,536 B, contiguous margin 32,768 B and task/allocator allowance 6,144 B. Creative allocation is capped at 98,304 B and checks both pre/post free heap and the post-allocation largest block. While Wi-Fi is active it reserves another 49,152 B; Wi-Fi startup with creative apps adds 57,344 B. Replacing an arena validates the candidate before freeing the old one, so a valid final target can require stopping first. These are cooperative estimates for trusted modules, not hard memory quotas or process isolation.

Measured concurrent combinations: Bio64/256 + Pixel64 + FileVault over USB; Bio32/128 + Pixel128 + FileVault + AP/TCP; modest Bio/Pixel + FileVault + Pulse. Bio128/1024 replacement while Pixel128/AP were active returned E_RESOURCE and preserved the old world. With PixelForge stopped, Bio128/1024-capacity and 512 initial organisms plus AP/TCP admitted and transferred a 22,528 B snapshot in 0.247 s. That maximum Wi-Fi capacity was a paused initialization/view test; the 1,024-population multi-generation soak was USB/radio off. Do not generalize this to simultaneous maximum workloads.

## Retained partition map

| Region | Offset | Bytes |
| --- | --- | ---: |
| NVS | 0x9000 | 20,480 |
| OTA metadata | 0xe000 | 8,192 |
| app0 | 0x10000 | 1,900,544 |
| app1 | 0x1e0000 | 1,900,544 |
| LittleFS (legacy spiffs label) | 0x3b0000 | 262,144 |
| Core dump | 0x3f0000 | 65,536 |

No partition migration, autoformat, whole-chip erase or security-setting change. Two app slots do not imply implemented OTA/rollback. FileVault stays 98,304 B/file, logical quota ≤196,608 B, 64 entries and a 24,576 B actual-free staging reserve; metadata and simultaneous old/staged copies reduce guaranteed payload capacity. See STORAGE_DECISION_0.3.md for evaluated alternatives and migration prerequisites. Bluetooth remains omitted from production. Before future inference, read NEURAL_LAB_PREPARATION.md and validate both free and contiguous headroom under the actual workload.
