# Resource budget — Phase 0.7

## Current Phase 0.7 candidate11ap20

Measured physical ESP32-D0WD-V3 rev3.1, dual-core240MHz,4MiB Flash,no PSRAM. Image SHA-256 `c6189d2f415d8e461a2d7b9686868869ab795c08757a418bbe76365feb29442c`; all four component digests verified physically in `data/phase07/candidate11-final.json`. Candidate8/2 measurements in historical reports are not the current baseline.

| Measurement | Bytes |
| --- | ---: |
| Linked / increase over Phase0.6 | 1,148,804 / 51,168 |
| Actual image / unchanged application slot | 1,148,960 / 1,900,544 |
| Remaining linked / actual image capacity | 751,740 / 751,584 |
| Static globals / increase over Phase0.6 | 56,616 / 784 |
| Runtime heap pool | 331,180 |
| Cold free / historical minimum after boot | 280,308 / 250,620 |
| Largest cold contiguous block | 110,580 |
| Program-Flash HTML/CSS/JS source payload | 22,777 |
| LittleFS total / sampled used | 262,144 / 155,648 |

Remote=2048 owner, fixed6,144-byte arena,4,096-byte core-0 worker stack,1,752-byte session/queue/catalog state and eight action slots. Shared fixed HTTP/parser/stream buffers reuse the arena; stream RX169 and bounded TX2048, four total socket slots. No web assets consume LittleFS and no per-action allocation is introduced. The2,048-byte stream reply temporary uses the existing Core stack; candidate9 active-stream main-loop highwater3,872B is earlier-candidate evidence. The current USB regression recorded main-loop low-water2,732B after mixed tests. These are sampled stack highwater values, not maximum workload proofs.

`usb11b/results.json` measures current warm same-boot stages, no phone/Windows input:

| Stage | Free heap B | Largest B | Tasks |
| --- | ---: | ---: | ---: |
| Warm radio off | 260,408 | 110,580 | 10 |
| AP only | 222,956 | 110,580 | 11 |
| AP + Remote idle | 211,376 | 110,580 | 12 |
| Modest all-app coexistence | 179,452 | 110,580 | 16 |
| Post regression AP + Remote idle | 211,376 | 110,580 | 12 |
| Final radio/app cleanup | 260,408 | 110,580 | 10 |

AP-only minus idle Remote delta11,580B; warm radio-off to AP-only delta37,452B. All20 Remote start/stop cycles returned222,956B after stop(range0B). The60.094s status soak passed98 samples with a flat211,376B free heap; historical minimum ended94,372B after the larger BioSim resource fixture, above the unchanged65,536B floor. This minimum is historical across previous/transient allocations, not a subsystem peak. Largest-block reserve32,768B and task/allocator allowance6,144B remain. The temporary test admission floor200,000B was restored to65,536B; unsafe Remote startup returned E_RESOURCE and preserved the world's CRC.

No current five-minute mobile peak or isolated active-agent CPU budget is established. Earlier `host-idle.json` measured a separate control-OFF HostAgent process for10.07s: CPU median1.6%,RSS median39,184,384B, without Qt/USB/guard. Current native UI exposes whole-desktop CPU/RSS; do not attribute it solely to the agent. Candidate7 Windows move API mean0.613ms and request-to-observed-ACK median143.80ms are different boundaries, not current phone latency. Current100 empty USB ticks median21.666ms/max23.548ms are unpaired polls, not action execution. SDK radio allocations may remain after stop until restart. Finite cleanup observations do not prove lifetime leak freedom.

Partitions and recovery remain unchanged: two1,900,544B slots, LittleFS262,144B, existing NVS/OTA metadata/core dump. Application-only upload preserved data sectors; no format/erase-chip/migration occurred. A second slot does not implement rollback. Full provenance and failed/blocked tests are in [PHASE_0.7_REPORT.md](PHASE_0.7_REPORT.md), `data/phase07/baseline.json` and `partitions.json`.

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
