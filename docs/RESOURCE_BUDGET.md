# Studio 2.0 selected budget

Image1,185,616B/linked1,185,464B in the unchanged1,900,544B slot. Static57,080B, no increase from1.1. New geometry has no persistent heap/state or per-pixel allocation: crop≤16384B, immutable encoded/raw view≤16384B, existing4096B worker stack, measured spare1596B. Original65536B free/32768B contiguous and radio/task allowances remain. Selected global minimum220688B; largest110580B; six cleanup samples279520B exactly. See [PHASE_2.0_REPORT](PHASE_2.0_REPORT.md) for sample context and finite bounds. Windows editor has separate1024²/12layer/64MiBcombined-history/32MiBproject limits; it is not ESP32 memory.

Earlier measured budgets follow unchanged.

# PixelForge1.1 development budget

Advanced output≤16384B + separate immutable transfer≤16384B; scratch0B; palette384B/31×32-bit config124B in shared static state. Existing4096B task stack/admission and65536B/32768B reserves unchanged. Linked1169168B, static57080B(+464); original4MiB partitions retained. Physically tested16..128native,64×32diamond,256²via4crops;512/1024disabled. Actual timings, stack3116B low-water in native samples, sampled memory and cleanup are in PHASE_1.1_REPORT.md/performance.json. Legacy2-buffer allocations remain.

# Resource budget — Desktop 0.9 / retained MCU 0.7.1

## Phase 0.9 measured host integration

No MCU firmware/arena/reserve change. Actual integration cleanup free260648B, minimum210692B, largest110580B; current final idle state is in data/phase09/final-readiness.json. Matched12s idle profiling: process CPU7.68→5.47%, USB4.00→1.83requests/s. Sampled desktop RSS max193679360→201510912B (+7.47MiB). Qt idle callbacks max≈21.6ms; navigation peak255.1ms. Finite instrumented measurements, not peak/endurance/isolated-agent claims. No measured startup improvement; see PHASE_0.9_REPORT.md and data/phase09/performance.json. CPU utilization on the ESP32 remains unavailable and is labelled.


## Retained Phase0.7.1 repair071b baseline

Installed **repair071b**, firmware0.7.1/Protocol1, SHA-256:

`1cee54a5e754522232bc8c94ab619b7262125a138041fc9858a3eb35fcfa2705`

Linked firmware1,155,752B; actual image1,155,904B; static globals56,616B. The unchanged1,900,544B app slot leaves744,792B linked or744,640B actual-image capacity. Program-Flash HTML/CSS/JS payload28,102B. Build/upload evidence: `repair071b-compile.txt`, `repair071b-upload.txt`, `repair071b-binaries.json`. `repair071b-verified.json` records all four matching physical component digests and a healthy0.7.1 boot (boot116, safe modeOFF, heap integrity/watchdog/filesystem true, radiosOFF). No embedded source change followed this build.

## Measured memory and performance baseline

Cold free heap280,308B; boot historical minimum250,620B; heap pool331,180B; largest block110,580B. Same-boot `r071usbC` stages:

| Stage | Free B | Historical minimum B | Largest B | Tasks |
| --- | ---: | ---: | ---: | ---: |
| initial | 280,308 | 250,620 | 110,580 | 7 |
| radio_off | 280,308 | 250,620 | 110,580 | 7 |
| AP_only | 222,980 | 222,548 | 110,580 | 11 |
| AP_remote_idle | 211,408 | 210,848 | 110,580 | 12 |
| modest_coexistence | 179,492 | 174,404 | 110,580 | 16 |
| post_regression_idle | 211,408 | 94,412 | 110,580 | 12 |
| final_cleanup | 260,400 | 94,412 | 110,580 | 10 |

Modest coexistence:179,492B free,16tasks. Final cleanup:260,400B free,10tasks, minimum94,412B, largest110,580B. All20 lifecycle cleanup samples returned222,980B (range0B). The99-sample USB soak free-heap range was211,408–211,408B. Mixed-regression main-loop stack low-water2,784B. SDK radio retention persists after stop; the initial cold stage is not a warm radio-off comparison. Historical minimum spans transient/larger creative fixtures, not a per-subsystem peak.

100 unpaired empty USB ticks: median23.36965ms, max24.30050ms. They are **not remote action latency**. Current phone-to-host med/p95/max, movement throughput and active whole-desktop CPU/RSS remain pending actual input evidence. No previous candidate's phone/Windows timing is substituted.

LittleFS262,144B total/155,648B sampled used. Partitions remain NVS0x9000/20,480B, metadata0xe000/8,192B, app0x10000 and app1x1e0000 each1,900,544B, LittleFS0x3b0000/262,144B and coredump0x3f0000/65,536B. Partition component SHA-256 `f26d55c34a06f24ed917555cc4608a87f7c2300a6a71e20153d6dd43816e2f18`. A second app slot is not an OTA/rollback implementation. All65,536B free/32,768B contiguous reserves and existing task/radio admission limits remain unchanged.

Remote keeps the fixed6,144B arena and4,096B worker stack. Session/queue/catalog state including392B numeric diagnostics is2,144B; parser1,536B and TX2,048B leave416B headroom. Eight action slots, four sockets, RX169B, no per-action allocation and no web files in LittleFS. Bounded PC diagnostic rings and observer logs are separate from MCU memory. Active phone peak and whole-desktop CPU/RSS need current physical acceptance.

See [PHASE_0.7.1_REPORT.md](PHASE_0.7.1_REPORT.md) and `data/phase07/baseline.json`; prior candidate11 baseline is retained in `repair071/before071-baseline.json`.

## Preserved Phase 0.6 measurements

Current measured production: linked 1,097,636 B (+4,072), static 55,832 B (+104), heap pool 332,096 B, initial free 281,224 B, largest 110,580 B. Image AI owns a fixed 756 B queue inside a 2,048 B arena plus 4,096 B worker stack/manager costs; measured active heap 274,032 B, delta 7,192 B, stack watermark 3,452 B. Queue-full has no per-job allocation. Four slots; terminal records require explicit release. Cleanup sampled 280,900 B with retained FileVault bookkeeping, stable across eight samples. Floors/radio reserves remain unchanged. See data/phase06/baseline.json and PHASE_0.6_REPORT.md. Diffusion/GPU memory is a separate Windows budget; only 256² SDXL batch1 was tested.

## Preserved Phase 0.5 measurements

Physical ESP32-D0WD-V3 rev 3.1, 240 MHz, 4 MiB Flash, no PSRAM. Baseline/provenance: data/phase05/baseline.json and artifacts.json. Previous reports remain historical.

| Measurement | Actual value |
| --- | ---: |
| Linked firmware / increase over 0.4 | 1,093,564 / 14,484 B |
| Image including overhead / app slot | 1,093,728 / 1,900,544 B |
| Remaining linked capacity | 806,980 B |
| Static globals / increase | 55,728 / 536 B |
| Runtime heap pool | 332,200 B |
| Initial final-suite free heap | 281,328 B |
| Lowest historical heap in selected samples | 83,432 B |
| Smallest selected main-loop stack watermark | 2,140 B |
| Final connected free / largest block | 275,732 / 110,580 B |

Neural Lab owns Neural=512 and a 4,096-byte managed worker stack. NN05 arena = align4(file) + 8*max_width + 4*sum(layer_outputs) + 4*input_count, maximum format arena 73,728 B. It includes the sole model image (weights, biases, normalization, descriptors), two reusable 32-bit activation buffers, input and all layer outputs. State/mutex/manager/TCB/semaphore costs are separate. No per-inference allocation or Flash write occurs. Loading temporarily retains the old arena plus a complete checked candidate; NN_CHECK frees its candidate before NN_LOAD. One global immutable view adds at most 3,072 B for neural outputs (Bio/Pixel retain their larger existing bounds).

Physically measured capacity cases, excluding task/manager/view overhead:

| Topology | Mode | Parameters | Weight bytes | Model file B | Arena B | Median µs | Worst µs | Free heap B | Largest B | Worker stack B | Raw tensor max error |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 64→128→61 | FP32 | 16,189 | 64,000 | 65,400 | 67,436 | 9153 | 9295 | 206,484 | 65,524 | 3356 | 0 |
| 64→84→116→40 | INT8 | 20,000 | 19,760 | 22,356 | 24,500 | 11902 | 12137 | 251,540 | 110,580 | 3356 | 0 |
| 64→84→116→40 | INT16 | 20,000 | 39,520 | 42,116 | 44,260 | 12224 | 12303 | 231,060 | 65,524 | 3356 | 0 |

These are actual admitted layouts, not a promise that all format-limit shapes or concurrent maxima fit. Active weights are RAM-resident; Flash stores protected model files. Integer biases use INT64, and 32-bit activation/trace slots trade a small bounded scratch cost for aligned uniform access. Quantization lookup tables are not allocated; unsupported nonlinear integer activations are rejected.

Rule BioSim arenas stay 2*N + ceil(N/8) + 24*capacity; neural mode adds 56 bytes/slot and caps capacity at 256: 29,184 B at 64²/256, 55,296 B at 128²/256. Its worker stack is 4,096 B with small fixed policy temporaries; it never borrows an active Neural Lab arena. PixelForge remains two indexed buffers, max 32,768 B. Immutable RAM views and checked resize/save-load candidates are separate costs.

Defaults remain floor 65,536 B, largest-block reserve 32,768 B and task/allocator allowance 6,144 B. Existing extra radio reserves also cover Neural: 57,344 B on AP startup with engines and 49,152 B on engine allocation with AP active. Unsafe model replacement is rejected while preserving the old CRC. Global historical minimum includes candidate, filesystem and SDK/network transients; it is not one arena's peak. Heap/stack samples and finite soaks do not prove lifetime leak freedom. Warm radio-off SDK retention remains until restart.

FileVault keeps its 262,144 B partition, 98,304 B/file and ≤196,608 B logical quota, entry/path/staging limits and pre-admission free-space reserve. Metadata/COW allocation can reduce actual post-commit free space below that pre-admission reserve; the near-full regression observes actual used blocks and verifies further rejection plus the existing file hash. A quota is not guaranteed payload capacity. No partition migration, autoformat or whole-chip erase occurred. The original 2×1,900,544 B app slots, NVS 0x9000/20,480, metadata 0xe000/8,192, app0 0x10000, app1 0x1e0000, LittleFS 0x3b0000/262,144 and core dump 0x3f0000/65,536 are unchanged. USB ROM recovery remains; a second slot does not imply OTA/rollback support.

## Phase 0.8 Firmware Hub

Native Firmware Hub is implemented in desktop/firmware_hub.py and firmware_hub_page.py with serialized ServicesWorker ownership. No network firmware command or embedded resource allocation was added; repair071b/Protocol1 and partition map remain unchanged. Read docs/FIRMWARE_HUB.md (or FIRMWARE_HUB.md from docs) and PHASE_0.8_REPORT.md for the current IN PROGRESS physical acceptance status. Owner authorizes this phase despite outstanding Remote PC coverage tracked for Phase1.0; existing Phase0.7 release gates remain enforced.
