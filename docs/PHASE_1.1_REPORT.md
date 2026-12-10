# ESP OS1.1 — prioritized PixelForge static rendering milestone

Status: validated development checkpoint on feature/pixelforge-1.1. This is the quality-first static subset authorized by the owner, not a claim that every aspirational generator/editor/animation/resolution was completed. The1.0.0-rc.1 tag/distribution and repair071b recovery remain untouched. Phase0.7 acceptance is neither reopened nor certified. Desktop/source and MCU now identify1.1.0-dev.

## Delivered architecture and rendering

ESP32 evaluates semantic regions, anchored silhouettes, regional materials/relief, five-tone base ramps, approximate normals, directional key/ambient light, neighbor-height contact occlusion, material texture, secondary geometry, inner outlines, palette quantization and final indexed composition. Stages are fused per pixel/row; no RGBA image, per-pixel heap allocation or full-resolution material/normal buffers. The advanced task uses one output crop ≤16384B and scratch0B; its existing4096B worker stack and1ms cooperative scheduling remain. A separate immutable view costs up to another16384B during transfer. Config124B and enlarged shared384B palette contribute to static growth. The old two-buffer generator/PX04 path is intact.

21 distinct materials cover stone/brick/wood/metal/rust/gold/leather/fabric/glass/crystal/skin/fur/scales/grass/leaves/soil/sand/snow/ice/water/lava. Wood has grain/knots/plank boundaries; stone fractures; metal highlights/rivets/scratches; fabric folds/weave; foliage repeated leaf clusters. Quality controls quantized tones, structural secondary features and finer selective marks, rather than global white noise. All21 actual seamless surfaces produced distinct normalized tone-pattern hashes and exact opposite border samples.

Seven categories: eight front-view character presets (warrior/mage/elf/orc/robot/astronaut/slime/fox), five equipment recipes (sword/axe/staff/shield/helmet), three building recipes (medieval/sci-fi/isometric), tree/broad-canopy tree/rock,21material surfaces,64×32diamond tiles, potion/gem/coin. Anatomy/components are anchored, not independent randomly placed primitives. Characters share a frontal body grammar; species/armor are stylized, not anatomical rigs. Structure-seed/body controls are shown only where geometry uses them. Skeleton/tower variants failed the desired visual bar and were removed from the supported catalog; development images remain as evidence.

Four quality levels and11style presets change applicable contour, tone, texture-scale, material and projection rules. Top-down/isometric cameras apply to buildings; characters/equipment remain front-view. Style effects are category-dependent, not complete alternate art pipelines. Native indexed128-entry palettes use background0/outline1 and105material-ramp colors; unused entries remain reserved. Existing2–16-color/customRGB legacy palettes stay compatible. Advanced custom colors control background/outline/fabric/light ramps; arbitrary128-color manual palette editing and8/32/64/256-entry advanced modes are deferred. Host RGBA atlases combining palettes are explicitly host composition.

Windows exposes Advanced Generator beside Legacy33, relevant controls, separate structure/material/decoration seeds, reproducible local presets, related decorative batches, nearest-neighbor zoom/grid/checkerboard, cached comparison/history, favorites and cancellation/offline cleanup. Native PNG/JSON/palette and atlas exports preserve original indices/colors/transparency. Godot and IsoForge presets add region/origin descriptors; no engine-native import claim or dependency. Direction is front/none;100ms duration is an editable export convention, not generated animation. Advanced FileVault saves regenerate/verify the selected content, then use existing staged verified PNG upload; PX04 is never reinterpreted. Palette/dimension-aware identities prevent favorite collisions.

## Actual physical validation

| Group | Result | Evidence |
|---|---|---|
| Final host regressions |65passed,0failed |host-final.xml |
| Broad physical renderer suite |83passed |validation-technical.json |
| Final binary after format/catalog guard |54passed;33legacy hashes and15reviewed vectors exact |final-binary.json |
| Other-application compact smoke |11passed |others.json |
| Final recovery/component verification |4physical digests matched, compatible manifest, healthy boot |recovery-verification-final.json |
| NVS/FileVault |27→27typed NVS entries equal except boot metadata;16existing file paths/hashes preserved |recovery-verification-final.json; validation-technical.json |
| Native GUI |Actual USB generation/eight routes/controlOFF; final run recorded separately |desktop-final.json |

The broad suite exercised7native square sizes16..128,64×32rectangular diamonds,128-color indices/transparency, all21materials/border continuity, all11styles, deterministic repetition, detail/light/color changes, invalid candidate preservation, actual cancellation, PNG/FileVault roundtrip, BioSim coexistence, resource rejection and8cleanup cycles.64² full generation equals four32² global-coordinate crops bit-for-bit.256² uses four128² ESP32 crops, not independently seeded tiles or interpolated upscaling. No512/1024 option is enabled. All supported UI dimensions lie within the physically exercised max-area/crop bounds; not every rectangular combination/parameter extreme is separately certified.

The broad suite/gallery preceded a final response-format guard/catalog trim. The retained rendering paths are unchanged; final physical checks repeated all33legacy golden hashes and15reviewed output vectors. The final guard explicitly refuses PIX_STATUS/PIX_VIEW/PIX_SAVE on an advanced frame, avoiding the legacy16-color encoder's smaller palette buffer. New PIX_ASTATUS/PIX_AVIEW remain bounded. Earlier failures and intermediate images are retained, not relabelled final passes.

## Visual acceptance and real examples

51physical examples compare17cases at Standard/Detailed/Ultra64px;12additional32px comparisons and24development subtype examples were captured. Actual sheets were inspected visually: comparison-second.png led to brighter foliage, less coarse wear, roof details and appropriate sci-fi surfaces in comparison-final.png. Same-size32px comparisons are in comparison32.png. Subtypes.png includes the subsequently rejected skeleton/tower, not supported final presets. Nearest-neighbor enlargement is presentation only. Legacy comparison rows explicitly use the closest old category (e.g. container for buildings); no old building/material generator is invented, and palette/capacity differences are not a controlled quality benchmark.

Reviewed improvements: cohesive armor/face/boots, blade/guard/grip, roof/walls/framed windows/door, distinct wood grain vs stone fractures vs metal reflections, readable potion containment, leaf clusters and restrained wave/caustic marks. Ultra sometimes converges with Detailed at small sizes; not every control changes every pixel under low-detail/saturated/quantized settings. No external AI artwork or host-generated procedural pixels supply these examples. Quality is a finite developer visual review, not owner approval or a professional asset-library certification.

## Measured resources and performance

Single physical warrior sample per native size, default Detailed controls, not a universal benchmark. Generation includes task yields; transfer is separately measured. The old33-image32px baseline remains for comparison; artwork/algorithms differ, so no blanket speedup is claimed.

| Native dimensions | Generation ms | Transfer ms | Algorithm work ms | Arena B | Sampled free minimum B | Stack low-water B |
|---|---:|---:|---:|---:|---:|---:|
|16×16|29.595|58.791|5.830|256|274312|3116|
|24×24|47.645|93.649|11.629|576|273960|3116|
|32×32|65.710|144.920|21.074|1024|273448|3116|
|48×48|112.442|309.322|45.850|2304|272040|3116|
|64×64|167.930|532.171|81.136|4096|270248|3116|
|96×96|315.163|1168.577|184.605|9216|264872|3116|
|128×128|499.194|2082.417|329.466|16384|257192|3116|

256² building: summed crop generation1815.849ms, USB transfer8.385s, Windows copy assembly0.249ms; four crops, max device output16384B. Cancellation request through observed stopped status45.154ms in the selected run, not an instantaneous interrupt bound. Cleanup samples[279520, 279520, 279520, 279520, 279520, 279520, 279520, 279520]B, observed range0B.

Linked1169168B; image1169328B versus1155904B baseline, delta13424B. Static57080B versus56616B, +464B. Flash slot remains1900544B. Sampled peak free274668B/minimum250564B; smallest sampled largest block110580B. Sampling is not a high-frequency peak-allocation instrument. See performance.json for coexistence and full measurements. Floors65536B/contiguous32768B and task/radio reserves remain unchanged. Main-loop stack and worker watermarks are recorded; no watchdog/heap-integrity failure in selected runs.

## Recovery, safety and limits

Final public components/manifest: recovery/phase11. App0-only writes followed fresh verified private backups and protected boot/partition verification; no erase-chip, formatting, partition migration, eFuse/encryption/security change. Private NVS/affected-region backups remain outside Git/gallery. The original release files/tag and recovery/phase08 remain preserved. ROM recovery infrastructure is retained; no new destructive interruption/physical ROM re-entry was repeated and no OTA/rollback is claimed. Source renderer digeste64bb12ce47e70b0089be03d2503e310eccfa8c8777c45f453d1a0cb50beb115.

BLOCKED: laptop-to-AP TCP transfer tests under the owner's unchanged network topology; no phone assistance was required/requested. USB and radio startup/resource smoke passed; prior wireless transport code is unchanged. SKIPPED/DEFERRED:512/1024, animation/directions, manual editor, complete asset wish list (architecture/nature/weapons/effects), auto-tiles/transitions beyond seamless same-material borders, skeleton/tower quality, arbitrary advanced palette editor and engine-native import. The256building is global geometry, not a claim of unlimited complex scenes.

The separate development branch is the deliverable. Run START_ESP_OS.bat for the1.1source UI; the installed1.0RC executable/distribution is deliberately unchanged and lacks this new tab. Only one desktop owns USB. Do not promote this checkpoint as a1.0final release or close unrelated0.7acceptance. Leave healthy1.1.0-dev, desktop USB-connected, Remote PCOFF. No push or unrelated phase.

Final closure: native GUI14checks passed, maximum20ms-probe gap45.560ms during real render/navigation. Baseline/source/component/credential audit2483checks passed across151JSONfiles with0known credential findings. The normal source desktop replaces the test harness at handoff; no unbounded diagnostic timer is left running. The checkpoint is local and does not certify deferred features.

Handoff: normal desktop.main is USB-connected on the Advanced Generator page, Remote PC shows DISABLED/no pending request/APoff. Existing1.0RC installed binaries remain unchanged; use START_ESP_OS.bat for this development UI. Standard tone quantization can flatten some surface panels; Detailed/Ultra are the recommended material-quality paths, and further artistic iteration remains appropriate. No universal game-readiness claim is made for every preset/parameter combination.
