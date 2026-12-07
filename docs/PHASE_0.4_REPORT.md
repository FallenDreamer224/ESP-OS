# ESP OS Phase 0.4 — implementation and physical validation report

Session started 2026-12-06 (America/Mexico_City); raw host timestamps continue across midnight. Project C:\Users\yev\Documents\ESP-OS. Baseline commit 56b04fe99bc255d2c024393acf18bd5ec98899dc. Hardware: ESP32-D0WD-V3 rev 3.1, two cores at 240 MHz, 4 MiB Flash, no PSRAM, auto-detected CH340 COM5. Python 3.13.7, existing virtual environment, Arduino CLI 1.5.1/Core 4.0.0 retained. CLI upload used its bundled esptool 5.3.1; explicit read/verify used existing Python esptool 5.7.0.

## Outcome and provenance

BioSim and PixelForge are implemented in C++ and installed on the physical ESP32. The native Windows interface configures, visualizes, inspects, saves/loads, batches and exports actual device results; the PC supplies no primary simulation/art algorithm. FileVault, Core lifecycle, authenticated local wireless, diagnostics and USB ROM recovery remain available. At final capture BioSim, PixelForge and FileVault were active, BioSim was running, the actual desktop was connected over USB and Wi-Fi was off. No new dependency, cloud service, hardware module, Bluetooth initialization, partition migration, autoformat, whole-chip erase, eFuse/secure-boot/encryption change or remote-PC endpoint was introduced.

Final application SHA-256: `e4eac6411b923e3f5349100a2af45bc7c0bc0e636fa3fd514cea6626c0a4e37e`. Linked firmware **1,079,080 B**, image 1,079,232 B, static globals 55,192 B. The final app, bootloader and partition table were physically digest-verified. All selected hardware groups below ran after this production upload, without further firmware changes. Core/FileVault legacy runners do not embed a build field; the single sequential production pipeline and copied compile/upload logs associate them with this hash. The engine, edge, wireless and placement files also embed the matching build manifest. A host-only reconnect-label/progress correction followed; host tests and the complete live desktop suite were rerun afterward.

## Final executed test results

Paths below are relative to data/phase04. Negative tests pass when the actual expected rejection is received. Host pytest is distinct from physical and live-GUI tests. Earlier acceptance assertions and native evidence audits are not double-counted.

| Group | Passed | Failed | Skipped | Blocked | Evidence |
| --- | ---: | ---: | ---: | ---: | --- |
| Host pytest | 58 | 0 | 0 | 0 | host-tests-final.xml |
| Core regression | 486 | 0 | 0 | 0 | core-production/hardware.json |
| FileVault regression | 292 | 0 | 0 | 0 | vault-production/filevault.json |
| BioSim/PixelForge acceptance | 497 | 0 | 0 | 0 | production/hardware.json |
| Engine edge cases | 45 | 0 | 0 | 0 | edges/edges.json |
| CPU placement/USB refresh | 8 | 0 | 0 | 0 | benchmarks/benchmark.json |
| Authenticated TCP/coexistence | 24 | 0 | 0 | 0 | wireless/wireless.json |
| Real PySide6 desktop | 17 | 0 | 0 | 0 | desktop2.json |
| Physical filesystem preservation | 2 | 0 | 0 | 0 | filesystem.json |
| Physical Flash verification | 4 | 0 | 0 | 0 | flash-verification.json |
| Preservation audit | 4 | 0 | 0 | 0 | preservation.json |
| Final connected readiness | 2 | 0 | 0 | 0 | final-readiness.json |

Final selected automated total: **1439 passed, 0 failed, 0 skipped, 0 blocked**. Eight additional recorded native-result audits passed separately (native-observations.json). Seven explicit unexecuted/optional coverage items appear below; they are not successful tests. No required unresolved failure/block remains in these selected suites.

BioSim acceptance checks exact one-tick energy/age accounting, valid movement/occupancy/terrain, food/statistics sums, reproduction/inherited traits with mutation disabled, seeded full-state replay, mutation frequency at 1,000/1,000 births, multi-generation survival, population/trait distributions, death/hazards/extinction, no spontaneous resurrection, resource regeneration, pause/resume/step/cancel, all world sizes, maximum pool, save/config round trips, deterministic subsequent continuation, corrupted/version-invalid load rejection and current-state preservation. Edge coverage repeats all seven environment seeds, distinguishes their grid hashes, verifies quotas/protected paths/busy saves and persistence after device restart.

PixelForge acceptance generates **100 primary device images** across 33 algorithms/all eight resolutions, with 33 initial deterministic repeats plus focused later generations. All source PNGs and JSON metadata remain in production/artwork. The suite checks indices/buffer lengths/palettes, indexed PNG round trip, transparent/opaque handling, 2–16 palette sizes, custom colors, all symmetry modes, seven terrain tile boundaries (also opaque), maximum lunar/cave/Mandelbrot/Voronoi complexity, invalid parameters, generation cancellation/revision ownership, image transfer CRC, FileVault saves/explicit replacement, sprite-sheet export and repeated switching/cleanup. Host exports use the verified device data. See examples/pixelforge/device-gallery.png and gallery-sources.json for representative sources and hashes.

Streaming checks ordered session-owned IDs, lengths/order/CRC, cancel, 15-second expiry, stop-busy guards, USB reconnect/HELLO cleanup, TCP disconnect cleanup and USB denial of another TCP-owned view. Core regression includes 30 lifecycle cycles, a 180.081 s soak, protocol/arity/limits, resource rejection, settings/filesystem persistence, safe mode and an intentional physical watchdog reset with safe recovery. FileVault regression includes 50 mixed-size cycles, 96 KiB maximum files, wrong IDs/CRC/SHA/order/length, protected paths, cancel/disconnect/expiry/restart stage cleanup, backup/restore, near-full/quota rejection and 158 sustained transfers over 120.665 s. Explicitly tracked uploaded payload was 169,920 B, excluding other suites/metadata/staging; this is not a Flash wear measurement.

The final unmocked PySide6 workflow ran 17.170 s, with 858 GUI heartbeats and maximum post-startup 100 ms probe interval 120.36 ms. It validates actual world/inspection, full save/load, pixel-for-pixel preview palette accuracy, four-image batch/history, saving an older selected history entry rather than the latest device buffer, downloaded PX04 SHA, cancellation of a 100-image batch, cleared offline cards, USB reconnect, corrected reconnect label, device restart and restored application state. Native Windows input separately ran/paused/stepped BioSim, selected an organism and viewed real traits; final desktop input generated/reproduced a planet, exported PNG/metadata through the actual save dialog and saved a local favorite. Exported pixels/favorite match the device SHA `37675c31777db60d166e4c9c66cad4adc23678e7604d27291423d9514ef9d906`. BioSim Run/Pause/Step/inspection native evidence before the final host correction remains in native-session-before-online-fix.json; that correction only changes disconnected/reconnected PixelForge text/progress.

## BioSim measurements

The following radio-off USB cases run 200 queued manual steps. Step throughput includes cooperative yields and status polling; it is not the autonomous requested rate or a device render FPS. Median is the latest up to 64 device tick durations; worst is since new/load. Heap is sampled before the immutable view allocation; bytes/time are actual complete grid+organism transfers. Population is the actual population after 200 ticks, not merely configured capacity.

| World | Pool cap | Final pop | Measured step ticks/s | Median µs | Worst µs | Arena B | View B | USB view s | Heap B | Largest B | Stack B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 16² | 64 | 64 | 658.9 | 216 | 230 | 2,080 | 1,024 | 0.145 | 274,368 | 110,580 | 3460 |
| 32² | 128 | 128 | 649.7 | 429 | 453 | 5,248 | 2,560 | 0.336 | 271,168 | 110,580 | 3460 |
| 64² | 256 | 256 | 407.9 | 840 | 872 | 14,848 | 7,168 | 0.915 | 261,184 | 110,580 | 3460 |
| 96² | 384 | 384 | 396.7 | 1287 | 1324 | 28,800 | 13,824 | 1.745 | 246,848 | 110,580 | 3460 |
| 128² | 512 | 512 | 381.0 | 1721 | 1772 | 47,104 | 22,528 | 2.842 | 227,392 | 69,620 | 3460 |

Maximum-pool autonomous forest run: 128×128, capacity 1,024, initial 768, seed 99, mutation 150/1,000, regeneration effort 64, requested 100 ticks/s. Over 61.083 s the world reached tick 5,976, population 1,024, **7,600 births, 7,344 deaths, 1,123 mutation events and generation 25**. Approximate observed progression was 97.69 ticks/s from the first sample to final pause divided by the recorded interval; use raw history for recent device tps. Median/worst final tick 3,441/19,370 µs, cumulative algorithm time 22.077 s, arena 59,392 B, free 215,104 B, largest 110,580 B, worker stack watermark 3460 B. Accounting exactly satisfies initial + births − deaths = population. No watchdog restart or heap-integrity failure occurred during this run. This is a bounded multi-generation stability test, not a lifetime guarantee or biological realism claim.

Mechanics are simplified inherited energy ecology: adjacent movement/resource sensing/competition, consumption/regrowth, aging, energy cost, reproduction/inheritance/mutation, hazard health damage and death. No predator/prey model is implemented. An extinct, zero-population world stays extinct until new/reset/load; living survivors may recover naturally. Full BS04 v1 saves preserve PRNG/counters/traits; BC04 v1 stores configuration. Loaded timings restart; deterministic CRC excludes performance history. Examples: forest32.bsv/.bsc and evolved64.bsv under examples/biosim.

## PixelForge measurements

Medians below are across the 100 primary images at each size, using different category/seed/palette combinations. Generation elapsed includes FreeRTOS row yields; work is measured algorithm time. Heap minimum is sampled at allocation/row work, not an instrumented instantaneous high-frequency peak. Buffer is indexed output; arena includes separate scratch. Two-color transparency reserves index zero, while opaque two-color silhouettes retain both background and foreground.

| Size | Images | Median generation ms | Median work ms | Median USB transfer ms | Indexed B | Arena B | Sampled min heap B | Worker stack min B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8² | 13 | 19.08 | 0.44 | 33.10 | 64 | 128 | 241,836 | 3356 |
| 16² | 13 | 37.07 | 1.48 | 55.02 | 256 | 512 | 275,580 | 3356 |
| 24² | 13 | 63.08 | 2.60 | 91.94 | 576 | 1,152 | 274,876 | 3356 |
| 32² | 13 | 84.09 | 3.59 | 143.79 | 1,024 | 2,048 | 273,212 | 3356 |
| 48² | 12 | 141.10 | 11.38 | 306.79 | 2,304 | 4,608 | 269,628 | 3356 |
| 64² | 12 | 185.57 | 11.68 | 532.06 | 4,096 | 8,192 | 263,228 | 3356 |
| 96² | 12 | 303.09 | 19.24 | 1169.27 | 9,216 | 18,432 | 248,636 | 3356 |
| 128² | 12 | 498.05 | 58.57 | 2076.42 | 16,384 | 32,768 | 222,524 | 3356 |

Final authenticated TCP cases use Mandelbrot, complexity 8, with Bio32/128 and FileVault active. These are different workloads from the USB mixed-category medians, so generation-time columns are not a controlled transport comparison; the raw index count per size is comparable. Timings include bounded protocol/host overhead.

| Size | Generation ms | TCP transfer ms | Index B | Sampled min heap B | Largest B |
| --- | ---: | ---: | ---: | ---: | ---: |
| 32² | 121.62 | 28.65 | 1,024 | 194,688 | 110,580 |
| 64² | 254.63 | 64.10 | 4,096 | 188,088 | 110,580 |
| 96² | 397.67 | 112.02 | 9,216 | 176,136 | 90,100 |
| 128² | 551.59 | 190.75 | 16,384 | 150,240 | 57,332 |

The 1,536-byte base64 RAM-view path materially reduces stop-and-wait exchanges versus preserved 64-byte hex FileVault transfers. At 128², USB median image-view transfer is 2.076 s for 16,384 B. Previous Phase 0.3 final FileVault USB download was 2,165 B/s on 65,536 B; those separate payloads/runs are context, not a controlled same-file A/B test. No large JSON array is sent per cell and no per-pixel requests are made.

## Core placement and visualization

Same Bio64/256 requested 100 ticks/s and six 128² Mandelbrot complexity-16 generations, with measured task core IDs. Both workers on core 0 versus Bio0/Pixel1:

| Bio / Pixel core | Observed Bio ticks/s | Median Pixel generation ms | Trial seconds |
| --- | ---: | ---: | ---: |
| 0 / 0 | 98.45 | 384.07 | 15.724 |
| 0 / 1 | 99.00 | 550.04 | 16.858 |

The split configuration was slower for PixelForge in this bounded run; scheduling/contention/cache/host interactions were not individually isolated. Do not claim universal dual-core speedup. Both cases made simulation progress and maintained integrity. Defaults remain Bio0/Pixel1 to keep explicit independent placement; users may compare placement through stopped-only commands. There is no parallelized BioSim-world algorithm or unicore SDK benchmark.

USB refresh cases use Bio64/256 at requested 100 ticks/s; TCP uses Bio32/128 at requested 40 ticks/s. These worlds/rates differ. Each trial lasts approximately six seconds. Requested refresh is distinct from achieved completed snapshots; a high requested value cannot overcome serial bandwidth.

| Transport | Requested view Hz | Frames | Achieved view Hz | Observed Bio ticks/s | Median view s |
| --- | ---: | ---: | ---: | ---: | ---: |
| USB | 0 | 0 | 0 | 99.92 | — |
| USB | 0.5 | 3 | 0.49 | 99.35 | 0.919 |
| USB | 2 | 6 | 0.98 | 98.76 | 0.919 |
| TCP | 0 | 0 | 0 | 38.65 | — |
| TCP | 0.5 | 3 | 0.50 | 38.31 | 0.039 |
| TCP | 2 | 12 | 1.99 | 38.47 | 0.044 |

The simulation continues independently while USB visualization falls behind requested refresh. Desktop redraws count actual paint events, not device rendering or simulation ticks. Network snapshots and PNG exports contain actual CRC-checked device data.

## Memory, concurrency and Flash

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

Maximum tested standalone BioSim pool is 1,024 on 128²; maximum indexed image dimension is 128². BioSim uses one world byte and previous-grid byte per cell, occupancy bitset and 24-byte fixed organism slots. PixelForge uses output+scratch indexed bytes, no device RGBA. Each worker stack is 4,096 B. Immutable transfer copies add up to 28,672 B Bio/16,384 B Pixel. Resizing/load can temporarily retain old and new arenas. All allocations/admission preserve free 65,536, contiguous 32,768 and allowance 6,144 B, plus extra measured radio reserves. Allocation budgets/ownership are cooperative policy, not protection from arbitrary C++ corruption.

USB Bio64/256 + Pixel64 + FileVault, modest engines+Pulse, and TCP Bio32/128 + Pixel128 + FileVault/AP ran successfully. Replacing with Bio128/1024 while Pixel128/AP were active correctly returned E_RESOURCE and kept the old world CRC. With PixelForge stopped, Bio128/1024-capacity plus AP accepted 512 initial organisms: heap 153,348, largest 53,236 B and 22,528 B view in 0.247 s. This Wi-Fi maximum is an admission/snapshot result, not a max-population Wi-Fi soak. The lowest selected historical free heap was 83,756 B, only 18,220 B above the free floor; future concurrent features need careful measured budgets. Eight benchmark cleanup samples and ten FileVault samples were identical at 281,688 B. Warm radio-off retained SDK tasks/heap until restart. RESOURCE_BUDGET.md contains the allocation contract.

| Region | Offset | Bytes |
| --- | --- | ---: |
| NVS | 0x9000 | 20,480 |
| OTA metadata | 0xe000 | 8,192 |
| app0 | 0x10000 | 1,900,544 |
| app1 | 0x1e0000 | 1,900,544 |
| LittleFS (legacy spiffs label) | 0x3b0000 | 262,144 |
| Core dump | 0x3f0000 | 65,536 |

The original partition CSV is unchanged. Physical LittleFS extraction preserved diagnostic.txt's Phase 0.1 token and core-state.txt Phase02Persist. Raw preinstall NVS/LittleFS backups and manifests stay local/ignored; NVS contains secrets. recovery/phase03 retains the four previous production components matching their original hashes; recovery/phase01–02 remain unchanged. No downgrade/whole-layout restore/OTA rollback was executed. esptool verified current app at 0x10000, bootloader 0x1000 and partition table 0x8000. The preexisting upload script writes only intended component sectors and never whole-chip-erases. Firmware remains recoverable with trusted USB ROM upload/BOOT as documented.

Engine saves stay inside FileVault's virtual namespace, with version, length/CRC, protected paths, quota/entry/max-size/actual-free checks, source/readback SHA and staged atomic rename. Existing files require explicit replacement; malformed loads preserve the active world. No per-tick statistics/progress Flash writes. Flash endurance/instant-of-rename power loss are not inferred from finite software tests. Prior Phase 0.3 unplug evidence remains historical; Phase 0.4 restart persistence was executed on the new engine formats.

## Earlier failures and corrected issues

These attempts are retained and excluded from final totals. A runner exception can occur after many passed assertions; it is not silently converted to success.

| Earlier run | Passed assertions | Failed assertions | Primary images | Recorded outcome |
| --- | ---: | ---: | ---: | --- |
| candidate-1 | 31 | 1 | 0 | AssertionError('hazards_death_extinction') |
| candidate-2 | 31 | 1 | 0 | AssertionError('hazards_death_extinction') |
| candidate-3 | 326 | 0 | 100 | PortNotOpenError('Attempting to use a port that is not open') |
| final | 497 | 0 | 100 | Completed, earlier build |
| release | 497 | 0 | 100 | Completed, earlier build |
| core-regression | 486 | 0 | 0 | Completed, earlier build |
| filevault-regression | 193 | 1 | 0 | AssertionError('FV_QUOTA') |

candidate-1/2 incorrectly assumed 16 total deaths despite a real birth before extinction; expected accounting now includes births. candidate-3 completed 100 images but then used its stale FileVault client after USB reopen; runner rebinding fixed it. The first FileVault regression tried lowering quota to 4 KiB while existing application saves already used more; E_VALUE was correct, and the test now derives quota from measured current usage. Failed fixtures were exported and only the verified test namespaces were cleaned; unrelated files were retained. archived-fixtures documents this work.

Review found a real opaque two-color defect: forcing zero indices to one collapsed foreground/background. It was demonstrated on the earlier physical binary (archived-fixtures/opaque-before.json) and corrected before final production. Final acceptance and edges assert exact two-color contrast/alpha and opaque tile edges. Generation ACK now includes revision, stale cancellation is rejected, and the client checks requested parameters/revision/palette against the received view. Saving history regenerates captured colors/params and checks its original pixel hash. Copying status/views under mutex then releasing it before transport output improved concurrency; the final firmware includes that change. One host export test exposed transparent RGB loss with alpha compositing in sprite sheets; direct RGBA paste preserves original cell values and final host tests pass. Actual native review found the stale reconnect status/progress; it was fixed and the entire GUI workflow rerun.

## Security and unexecuted coverage

USB remains trusted provisioning/recovery. Independent AP password/token were preserved, authenticated TCP rejected unauthenticated/wrong-token engine commands and NETKEY over TCP, views are session-owned, the PC's original network was restored and temporary AP profile removed. Ordinary evidence redacts credentials; private raw backups/favorites/venv/build cache are ignored. TCP remains owner AP only, one client, finite authentication/idle/partial-frame/output deadlines, no TLS or public host-control service. No security/eFuse setting changed. Native app replacement confirmations and FileVault protection remain.

- **Skipped — Predator/prey model:** Optional; current ecology uses energy/resource competition and inherited behavior.
- **Skipped — Station mode and TLS:** Not implemented; owner AP/authenticated local TCP remains the validated boundary.
- **Skipped — Reinstall Phase 0.1 Bluetooth matrix:** Separate unchanged diagnostic target; production omits Bluetooth.
- **Skipped — New physical cold-power injection during engine save:** Engine persistence was tested with software restart and corrupt-load rejection; prior Phase 0.3 staged-write unplug evidence is preserved, not counted again.
- **Skipped — Unicore SDK and parallel BioSim implementation:** Placement benchmark compares two workers on one core against split cores; no separate SDK build/parallel world algorithm.
- **Skipped — Long endurance and all allocator/network timing combinations:** Bounded 60-second max-world, 180-second Core and 120-second FileVault soaks do not establish lifetime reliability.
- **Skipped — Every native modal/export/scaling path and Phase 0.4 GUI TCP clicking:** Actual native USB workflows and direct physical authenticated TCP engine views were exercised; not every GUI control/Windows configuration was clicked.

These exclusions are not blocked required work or claimed passes. Also unmeasured: cross-machine CH340 drivers, every host display scale, sustained multi-hour worlds, counter-wrap extremes, Flash lifetime and arbitrary allocator/network interleavings. The current simulation is simplified and deterministic, with no neural model/predators. Palette control effects depend on category; manual pixel editing is not implemented. FileVault's 256 KiB physical filesystem, quota, metadata and replacement space limit the number of saved worlds/images.

## Deliverables and Phase 0.5

Embedded modules: biosim.cpp, pixelforge.cpp, studio.cpp/.h plus managed registry/resource, protocol, network cleanup and FileVault save adapters. Native modules: studio.py, studio_widgets.py, biosim_page.py, pixelforge_page.py plus worker/navigation/cancellation integration. Physical utilities: validate_creative.py, validate_creative_edges.py, benchmark_creative.py, validate_creative_wifi.py/wlan_phase04.py, validate_creative_desktop.py, regress_core04.py, regress_filevault04.py, inspect_flash04.py and verify_release_flash.py. Build/upload entry points retain the existing configuration; scripts/validate-phase04.ps1 selects validation stages. summarize_phase04.py derives this report from evidence; package_phase04.py packages only a clean committed checkout and verified component images.

Current README, AGENTS, ROADMAP, architecture/protocol/resource docs, BIOSIM.md, PIXELFORGE.md and NEURAL_LAB_PREPARATION.md describe the implementation. data/phase04 includes raw/structured evidence, baseline, partition/artifact/preservation manifests and test summary. examples/biosim holds real versioned saves/configurations; examples/pixelforge holds 33 category PNGs/metadata and a labelled nearest-neighbor gallery. All eight planned app identities remain: three functional end-user apps and five explicitly unavailable future standalone apps. Prior reports/evidence/configuration were audited against 56b04fe.

For Phase 0.5, start Neural Lab with tiny validated int8/int16 fixtures, explicit tensor/version/integrity and saturation/rounding contracts, Flash-resident weights where practical and an admission-controlled shared scratch lease. Do not reuse a live creative arena or spend radio/USB safety reserves. Measure stack/heap/contiguous demand and numerical output against a host reference before expanding models or adding dependencies. A future optional BioSim neural policy must be bounded, versioned and deterministic. Continue endurance/interruption tests; consider TLS/station provisioning or partition migration only in their own validated scope. No Neural Lab engine was implemented in this phase.
