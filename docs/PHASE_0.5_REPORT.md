# ESP OS Phase 0.5 — Neural Lab and embedded neuroevolution

Validation session: 2026-12-07, America/Mexico_City. Baseline commit 0e4ee350e9c7f14e11813e1425662468a0c1d58a. Actual ESP32-D0WD-V3 rev 3.1, dual-core 240 MHz, 4 MiB Flash, no PSRAM, auto-detected CH340 COM5. Existing Python 3.13.7 virtual environment, NumPy/PySide6/PySerial/Pytest, Arduino CLI 1.5.1 and ESP32 Core 4.0.0 retained; no dependency upgrade. CLI upload uses bundled esptool 5.3.1; Python read/verification uses existing esptool 5.7.0.

## Outcome and exact provenance

Neural Lab is implemented as a native end-user application with network configuration/visualization, bounded datasets, local seeded NumPy training, calibration/FP32/INT8/INT16 conversion, local/device model library, protected deployment, actual embedded inference, batch/cancellation, full intermediate-tensor comparison, metrics and reference tools. No PC inference is substituted for device execution. BioSim additionally supports a seeded/inherited 8-4-4 integer policy with controlled weight mutation, exact genotype inspection and versioned persistence. Rule mode remains default and old BS04/BC04 saves remain loadable. FileVault, PixelForge, Core, original partition/recovery and all eight app identities remain preserved; four end-user apps work and four remain explicitly unavailable.

Final linked firmware 1,093,564 B, image 1,093,728 B, static 55,728 B. Final app SHA-256 `c974592ffa925a8091b04cd4d263daef660116f00b31cd8c9e51705b4d2ef689`. Physical app/bootloader/partition verification follows the executed suites. The successful 157-check standalone gate (14,636 physical inferences) ran before BioSim neural code was added, on the 1,090,408-byte standalone build. Final selected NN/Bio/creative/capacity/wireless evidence embeds the final hash; Core/FileVault also embed the final hash and were executed sequentially on that upload. Bio-release is the name of the successful final-hash Bio run. Later host-only fixes and native checks did not change this firmware.

## Final executed results

Evidence is relative to data/phase05. Expected negative rejections are passes; host tests and real-widget workflows are distinct from native Windows input. Earlier failed/superseded attempts are retained and excluded from these totals.

| Group | Passed | Failed | Skipped | Blocked | Evidence |
| --- | ---: | ---: | ---: | ---: | --- |
| Host pytest | 97 | 0 | 0 | 0 | host-final3.xml |
| Final neural numerical/runtime | 461 | 0 | 0 | 0 | nn-release/neural.json |
| Neural BioSim | 58 | 0 | 0 | 0 | bio-release/biosim.json |
| BioSim/PixelForge regression | 495 | 0 | 0 | 0 | creative-release/hardware.json |
| Core/watchdog regression | 486 | 0 | 0 | 0 | core-release/hardware.json |
| FileVault regression | 263 | 0 | 0 | 0 | vault-release/filevault.json |
| Model capacity/placement/session | 19 | 0 | 0 | 0 | capacity-release/neural.json |
| Authenticated TCP/coexistence | 33 | 0 | 0 | 0 | wireless-release/wireless.json |
| Actual PySide6 training/device workflow | 22 | 0 | 0 | 0 | desktop2.json |
| Physical filesystem preservation | 2 | 0 | 0 | 0 | filesystem.json |
| Physical Flash verification | 5 | 0 | 0 | 0 | flash-verification.json |
| Preservation audit | 4 | 0 | 0 | 0 | preservation.json |
| Final native readiness | 2 | 0 | 0 | 0 | final-readiness.json |

Selected automated total: **1947 passed, 0 failed, 0 skipped, 0 blocked**. Native evidence audit: {'passed': 10} separately, not counted again. Seven explicit coverage exclusions are below. No unresolved required block/failure remains in the selected suites.

Final neural suite completed **25,476 physical inferences**, with 461 recorded numerical/runtime assertions. Selected direct suites/capacity/TCP record at least **28,976 completed Neural Lab operations**, excluding earlier standalone runs, cancelled/unreported work and GUI jobs. Neural BioSim evaluations are a separate count. The neural suite's sustained run lasted 60.405 s. Core regression covers 30 lifecycle cycles and 180.724 s soak, actual watchdog reset/safe recovery, protocol bounds, admission, cleanup, filesystem/NVS, USB reconnect and controlled restart. FileVault rerun covers 50 mixed-size cycles, maximum 96 KiB transfer, CRC/SHA/order/path failures, cancellation/disconnect/expiry/restart cleanup, quota/near-full protection, backup/restore and 100 transfers over 122.110 s. Creative regression physically repeats mechanics/save/replay/streaming, 100 images plus repeats/all sizes/categories, cancellation and switching; it is not merely preserved historical evidence.

## Numerical semantics and physical validation

NN05 v1 supports 1–6 sequential dense layers, 1–64 input/output dimensions, widths≤128 and explicit FP32 or symmetric INT8/INT16. FP32 handles linear/ReLU/leaky ReLU/sigmoid/tanh/stable softmax. Integer modes support linear/ReLU/leaky ReLU and reject nonlinear combinations. Device input normalization is FP32 and part of the model. Integer scales are powers of two with zero point zero, bias uses the product scale, INT64 accumulation is bounded below 2^51, ties round away from zero, saturation is explicit and huge shifts are guarded. NaN/infinity, bad scales/offsets/shapes/operators/versions/lengths/CRC and unsafe allocation declarations are rejected before activation. Failed replacement preserves the valid active model; no native executable graph is loaded.

Physical fixtures check every layer for dense bias/normalization, zeros, signed/large inputs, all FP32 activations, exact integer half-step rounding, clipping, INT64 extreme bias saturation, multilayer behavior, full model switching/unloading/persistence, malformed metadata and numeric values, restart, finite repeated jobs and cancellation/session ownership. Integer raw traces compare exactly; FP32 full-layer comparisons use justified 2e-5 absolute/relative tolerance, with raw deviations retained. Desktop backprop independently passes finite-difference SGD tests and clipped-gradient cases. See NEURAL_MODEL_FORMAT.md for precise binary/arithmetic rules, not a class-only assertion.

## Training and accuracy

Five synthetic local datasets require no download/license/cloud/sensors. Dataset seed 71, initialization seed 11, shuffle/split seed 17, Adam 0.01, batch 32, normalization fitted on training rows, 450 XOR epochs / 350 other epochs, no L2. Full held-out metrics below are desktop reference evaluations of actual trained/quantized weights; they are not fabricated hardware accuracy. Classifiers use linear logits/cross-entropy; the bounded function uses MSE. Mode 0=FP32, 1=INT8, 2=INT16.

| Demo | Mode | Held-out rows | Full reference accuracy/error | File B | Arena B | Max output deviation vs FP32 |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| XOR | FP32 | 80 | 100.0% | 316 | 428 | 0 |
| XOR | INT8 | 80 | 100.0% | 260 | 372 | 0.09243345 |
| XOR | INT16 | 80 | 100.0% | 292 | 404 | 0.0003089905 |
| Geometry | FP32 | 180 | 97.778% | 988 | 1228 | 0 |
| Geometry | INT8 | 180 | 97.778% | 564 | 804 | 1.086962 |
| Geometry | INT16 | 180 | 97.778% | 740 | 980 | 0.005367279 |
| Function | FP32 | 140 | MSE 5.327361e-06 | 1456 | 1720 | 0 |
| Function | INT8 | 140 | MSE 7.767994e-05 | 724 | 988 | 0.01902151 |
| Function | INT16 | 140 | MSE 5.316295e-06 | 1012 | 1276 | 8.618832e-05 |
| Patterns | FP32 | 120 | 100.0% | 840 | 1032 | 0 |
| Patterns | INT8 | 120 | 100.0% | 468 | 660 | 0.2822485 |
| Patterns | INT16 | 120 | 100.0% | 612 | 804 | 0.001229763 |
| Anomaly | FP32 | 180 | 93.333% | 868 | 1064 | 0 |
| Anomaly | INT8 | 180 | 93.333% | 512 | 708 | 1.893276 |
| Anomaly | INT16 | 180 | 93.333% | 660 | 856 | 0.01021576 |

Separately, the final board executed the first 16 deterministically held-out rows for each demo/mode, checking every intermediate tensor. These small subset scores are not estimates of generalization and may differ from the full held-out scores above:

| Demo | Mode | Physical rows | Physical subset accuracy/error | Raw tensor max difference |
| --- | ---: | ---: | --- | ---: |
| xor | FP32 | 16 | 100.0% | 0 |
| xor | INT8 | 16 | 100.0% | 0 |
| xor | INT16 | 16 | 100.0% | 0 |
| geometry | FP32 | 16 | 100.0% | 0 |
| geometry | INT8 | 16 | 100.0% | 0 |
| geometry | INT16 | 16 | 100.0% | 0 |
| function | FP32 | 16 | MSE 4.022233e-06 | 0 |
| function | INT8 | 16 | MSE 9.028826e-05 | 0 |
| function | INT16 | 16 | MSE 3.995441e-06 | 0 |
| patterns | FP32 | 16 | 100.0% | 0 |
| patterns | INT8 | 16 | 100.0% | 0 |
| patterns | INT16 | 16 | 100.0% | 0 |
| anomaly | FP32 | 16 | 100.0% | 0 |
| anomaly | INT8 | 16 | 100.0% | 0 |
| anomaly | INT16 | 16 | 100.0% | 0 |

Patterns are three synthetic 3×3 classes with bounded noise; anomaly is synthetic normal/outer-sphere classification. Its raw logit difference is an uncalibrated anomaly score, not reconstruction error/confidence. Reference boundaries are labelled host computations; requested interactive points run on ESP32. Real data provenance and reproducible weights/settings are in examples/neural, training.json and tools/train_neural_examples.py.

## Actual model capacity and performance

All listed layouts physically admitted and produced full-layer agreement. This validates these specific configurations, not every format-limit/concurrency combination. FP32 uses row-major 32-bit weights/biases; integer weights are 8/16-bit, biases INT64. Trace/activation/input costs are included in arena, while task/manager and output view are separate. Algorithm timings cover the inference body on device, including possible interrupts/preemption, excluding transport/GUI and the worker's between-inference yield. Median is the newest up to 64 samples; worst/total are since activation.

| Topology | Mode | Parameters | Weight bytes | Model file B | Arena B | Median µs | Worst µs | Free heap B | Largest B | Worker stack B | Raw tensor max error |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 64→128→61 | FP32 | 16,189 | 64,000 | 65,400 | 67,436 | 9153 | 9295 | 206,484 | 65,524 | 3356 | 0 |
| 64→84→116→40 | INT8 | 20,000 | 19,760 | 22,356 | 24,500 | 11902 | 12137 | 251,540 | 110,580 | 3356 | 0 |
| 64→84→116→40 | INT16 | 20,000 | 39,520 | 42,116 | 44,260 | 12224 | 12303 | 231,060 | 65,524 | 3356 | 0 |

For these 200-inference capacity trials, algorithm throughput is completed count / summed device-body elapsed time. MAC count is the sum of dense weight products; derived MMAC/s includes the rest of the inference body's overhead and is not a hardware peak rating. Upload time is actual staged FileVault upload with verification.

| Mode | Completed | Algorithm total ms | Algorithm inferences/s | Derived MMAC/s | Upload seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| FP32 | 200 | 1833.751 | 109.07 | 1.745 | 26.976 |
| INT8 | 200 | 2379.687 | 84.04 | 1.661 | 10.287 |
| INT16 | 200 | 2443.813 | 81.84 | 1.617 | 18.309 |

Placement benchmark uses the same 64→128→80→16 INT8 model, 1,000 inferences, with Bio64/256 requested 100 ticks/s on core 0. It changes only Neural worker placement; it is not a parallel dense algorithm or unicore SDK build:

| Neural core | Bio core | Median infer µs | Worst infer µs | End-to-end infer/s | Observed Bio ticks/s |
| --- | --- | ---: | ---: | ---: | ---: |
| 0 | 0 | 16119 | 16330 | 58.73 | 98.88 |
| 1 | 0 | 12001 | 12969 | 72.71 | 98.32 |

No universal dual-core speedup is inferred. USB/TCP comparison uses the same trained quantized XOR and four vectors, 100 repetitions each. End-to-end includes input commands, scheduling/polling, full layer-view transfer and client work; the TCP/USB trials occurred separately under different background workloads.

| Transport | Trials | Median complete request ms | Median output-view ms | Median device-body µs |
| --- | ---: | ---: | ---: | ---: |
| USB | 4 | 253.03 | 31.48 | 37.0 |
| TCP | 4 | 308.27 | 75.72 | 38.0 |

## Actual neural BioSim

Policy is 8→4 ReLU→4 linear Q5 INT8, 56 bytes/organism for weights and bias genes, cap 256. It ranks four directions from bounded energy/health/age/neighbor-food/occupancy/hazard observations. Existing movement validity, occupancy, costs, feeding, hazards, reproduction, aging and population rules remain authoritative. Seeded genes inherit per birth with one controlled bounded weight mutation at the configured probability. No heavyweight model per organism or borrowed active arena exists; scratch is fixed on the Bio worker stack. BIO_GENOME outputs match the independent general INT8 model reference.

| World | Population/capacity | Gene B/organism | Arena B | Manual step ticks/s | Median tick µs | Worst µs | Free heap B | Largest B | Stack B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 32² | 256/256 | 56 | 22,656 | 382.89 | 1493 | 1640 | 252,308 | 110,580 | 3408 |
| 64² | 256/256 | 56 | 29,184 | 379.14 | 1587 | 1745 | 246,164 | 110,580 | 3408 |
| 96² | 256/256 | 56 | 40,064 | 373.78 | 1689 | 1887 | 234,900 | 69,620 | 3408 |
| 128² | 256/256 | 56 | 55,296 | 285.04 | 1781 | 2039 | 218,516 | 110,580 | 3408 |

The 30.322 s autonomous 64²/256-pool run requested 50 ticks/s, seed 99, initial 128, mutation 250/1,000, regeneration 32, no hazards. It reached tick 1,516, population 256, generation 8, **608 births, 480 deaths, 158 neural weight mutations and 253,890 policy evaluations**. Average device tick elapsed 1715.30 µs; median 1772 / worst 3333 µs. Approximate policy evaluations/s 8373.14; requested tick rate is distinct from rendering/transfer FPS. No unexpected reset or heap-integrity failure occurred.

Comparable 64²/256/initial64 forest, seed42, mutation150, regeneration32 cases each executed 2,000 manual ticks. Rule mode: 467.88 ticks/s, median 938 µs, arena 14,848 B. Neural mode: 436.86 ticks/s, median 1710 µs, arena 29,184 B. Genomes consume seeded PRNG values during initialization, so initial positions/traits can differ; this is a workload/performance comparison, not a causal fitness test. No fitness/intelligence/biological-realism improvement is claimed.

Full BS05 and config BC05 add a validated 16-byte policy record and genes while retaining old BS04/BC04 support. Physical tests check deterministic initialization, inherited genes with mutation disabled, exact policy outputs, mutation, energy/accounting/occupancy/caps, invalid-genome rejection preserving state, full save/load and equal subsequent CRC, configuration/reset and controlled-restart persistence. examples/neural-biosim contains actual saved files. See NEURAL_BIOSIM.md for exact layout.

## Memory, coexistence, storage and recovery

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

No PSRAM is assumed. Keep free floor 65,536, contiguous reserve 32,768 and task allowance 6,144 B plus existing 49,152/57,344 B radio headroom. NN_LOAD temporarily needs both old and new arenas; actual admitted shape is constrained by other apps/current fragmentation, not only parameter count. Forced model admission rejection preserves the prior CRC. Neural Lab + neural BioSim + PixelForge + FileVault ran over USB; modest neural BioSim + Neural Lab + PixelForge + FileVault/AP/TCP was tested, as were radio activation during repeated inference, stale/foreign cancellation rejection and USB/TCP reconnect cleanup. These tests do not promise simultaneous maximum models/worlds/images/radio.

No ordinary inference allocates heap or writes model parameters/telemetry to Flash. Explicit deployment/saves, test settings and existing per-boot NVS markers still write as documented. The original 256 KiB LittleFS, quotas/staging/backup rules and partition CSV remain. Pre-admission storage reserve is not an exact post-commit free-block guarantee: directory/COW metadata costs are real; the near-full tests use measured allocation, reject further writes and verify prior hashes. No migration, autoformat, whole-chip erase, encryption/eFuse/secure-boot change or Bluetooth initialization occurred.

Physical read-only filesystem extraction confirms the legacy Phase 0.1 diagnostic token and Phase02Persist file. Current app/bootloader/partition bytes are digest-verified. recovery/phase04 preserves four previous production components matching original recorded hashes; earlier recovery targets/reports/data/configuration are audited against 0e4ee35. No downgrade/OTA/whole-layout restore is claimed. Raw preinstall NVS/LittleFS backups contain private data and remain ignored/local. USB ROM recovery remains available; no firmware-installation/remote-control service was added.

## Native desktop evidence

The unmocked native workflow ran 16.529 s, 758 heartbeats, maximum post-startup 100 ms probe interval 238.30 ms. It covers actual designer creation, parsed dataset preview, cancellable NumPy training, measured test accuracy, calibration, device upload/activation, full tensor comparison, varied-row batch, FP32 model switching, physical cancellation, errors, model export/import, offline/cache labels and reconnect without host fallback, plus neural-world creation/genotype inspection. These are real QWidget/worker flows with physical hardware, separate from native Windows input.

Native Windows observations and exported-artifact/model audits are in native-audit.json/native-session.json. Native OS input additionally created/imported/trained/calibrated/exported a 42-parameter XOR model, then imported its INT8 file into the connected app and deployed it to /native-05-xor.nn05. Its 100 physical operations matched every tensor exactly, output [-9.25, 0.375] for [0,1], class 1. Export integrity/CRC/SHA and the explicit FP32 training guard are audited. The original window was subsequently closed; the same validated source reopened, activated that existing model and performed a fresh exact 100-operation inference before final readiness capture. The final native window remains connected; the ready capture records actual firmware/watchdog/heap/apps and last neural output. Scores/probabilities and desktop/device roles are explicit. Not every destructive modal, file type or display scale was manually exercised.

## Corrected issues and earlier evidence

The first standalone run passed 58 assertions and 1,834 actual inferences before E_SPACE while repeatedly staging large malformed copies. FileVault correctly refused the staging allocation. That failed attempt is retained; only hash-verified test files were archived/cleaned. The completed standalone rerun used a small active model for malformed-file tests and passed before BioSim integration. Initial FileVault final-binary regression passed maximum-file integrity but assumed positive room for another filler; current saved data already made it near full. Its failed evidence remains in vault-final. The corrected complete reruns vault-final2 and vault-release accept measured zero extra filler capacity and physically verifies overflow rejection plus the unchanged maximum-file SHA.

An initial wireless run passed authenticated neural/creative/file checks before a largest-world status timeout; its error and PC-network restoration are preserved separately. The host TCP response window was increased to a finite 8 seconds (USB remains 3) for observed response jitter, with delayed-response/explicit-timeout/no-resend host tests; device framing/auth/send deadlines remain unchanged. Final TCP evidence is a fresh executed rerun. Neural world creation was changed to a single candidate allocation so even a failed allocation preserves the original world; physical capacity/allocation rejection fixtures verify it.

The first connected GUI harness stalled after 20 successful checks because sentinel 195 escaped its collection gate. It was corrected to 19.5, premature exits now fail, and the entire workflow was repeated with a fresh label. Native inspection also led to readable layer controls, numeric class labels, concise final training metrics and a loss graph scaled to measured small values; complete histories remain in evidence.

Host integration initially encountered a Windows default-encoding error; subsequent reads/writes use explicit UTF-8 and the affected text was corrected. Review also tied probability labels to the captured model rather than a later UI selection, bounded model/dataset reads/decompression, checked the captured model SHA before activation, corrected gradients outside activation clipping and made native genotype inspection pause for a stable selected organism. Host tests include independent finite differences, deterministic training, malformed NN05, dataset text labels, nonfinite inputs, integer rounding/saturation and existing Core/FileVault/creative regressions. Exact integer arithmetic and full tensor comparison are retained; no failed result is recast as a hardware success.

## Explicit coverage limits and Phase 0.6

- **Skipped — Convolution/pooling/unrestricted graph:** Optional operators not implemented; dense-only format is explicitly validated.
- **Skipped — Integer sigmoid/tanh/softmax:** Unsupported arithmetic/operator combinations are rejected, not approximated.
- **Skipped — Flash-resident weight execution and Flash-vs-RAM timing:** Persistent files are in Flash; validated active weights are RAM-resident. No mapped/streaming Flash execution claim.
- **Skipped — TLS/station/public networking and Bluetooth retest:** No new service/radio stack; owner AP/TCP and preserved separate diagnostic target only.
- **Skipped — New power-cut/endurance/exhaustive interleavings:** Controlled restarts, finite soaks, malformed inputs and prior historical power-loss evidence do not prove lifetime/rename-instant reliability.
- **Skipped — Fitness improvement/general intelligence:** No causal fitness experiment or realism/intelligence claim; initial rule/neural PRNG consumption differs.
- **Skipped — Every native modal/display-scale/driver combination:** Actual native input and unmocked automated widget flows are distinguished from universal UI/driver coverage.

Additional limits: finite 60-second inference/creative, 30-second neural-world, 180-second Core and 120-second FileVault soaks are not multi-hour endurance; counter-wrap extremes and arbitrary allocator/network timings are unmeasured. Quantization calibration can clip unseen distributions. NN05 is dense-only with fixed symmetric zero points; nonlinear activations require FP32. Model storage and replacement space are small; PC datasets are not needlessly copied to Flash. Trusted static C++ apps have cooperative admission, not process/memory isolation. TCP remains one-client authenticated owner AP without TLS; no Internet exposure or host-control endpoint exists.

Deliverables include neural.cpp/.h plus lifecycle/protocol/session integration; neural_model.py, neural_training.py, neural_client.py and the six-tab neural_page.py; bounded BioSim genomes/save/inspection/UI; physical/host acceptance utilities, capacity/coexistence/TCP/native tests, example datasets/models/worlds and exact artifact/partition/preservation manifests. Current README/AGENTS/ROADMAP/PROTOCOL/RESOURCE_BUDGET, NEURAL_LAB.md, NEURAL_MODEL_FORMAT.md and NEURAL_BIOSIM.md describe the final implementation. Build/upload retain the installed environment and original partition configuration. The validated local Git commit and package manifest identify the final release; private backups/venv/cache/local library are excluded.

For Phase 0.6, prioritize longer numerical/endurance and connection/cancellation tests, calibration-range monitoring and versioned operator/save semantics. Evaluate requested future applications against actual model/creative/radio headroom. Consider packed activation buffers, measured weight layouts or Flash execution only after independent numerical and physical validation; do not assume both cores or additional dependencies improve performance. Keep any BioSim learned policy optional, deterministic and bounded. Image AI may use a separately authorized local ComfyUI PC workflow with transparent processing roles; Remote PC and Firmware Hub installation remain in their authorized later phases. Preserve all eight app identities, security boundaries and USB ROM recovery.
