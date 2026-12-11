# PixelForge Studio 2.0 — validated development checkpoint

Closure date: 2026-12-11. Version2.0.0-dev, branch `feature/pixelforge-studio-2.0`, baseline `a03443a` (PixelForge1.1). This delivers a working, physically validated subset of the authorized roadmap. It does **not** declare all internal1.2–2.0 milestones complete. The owner prioritized artistic quality and explicitly allowed practical deferral. The1.0.0-rc.1 distribution/tag,1.1 checkpoint/recovery, other applications, partitions, settings and data remain preserved. No external push or final-release promotion.

## Implemented scope

Nine new built-in semantic recipes: Timber cottage, Research habitat, Open greenhouse, Reinforced crate, Barrel, Writing table, Control console, Knight and Robot. They use shared bounded projected cuboids, roofs, cylinders, ellipsoids, triangles/quads, component anchors, back-face culling and barycentric visibility. Quarter-turns rotate actual geometry and asymmetric equipment; architecture/props also support top view. Figures use a readable three-quarter camera and remain **static**. These are fixed bounded construction grammars, not arbitrary imported rules or a general3D engine.

The21 native material families remain21, with new coherent relief/value/cellular fields for selected surfaces and corrosion/moss layering. New-only restrained tone ramps, normals, selective highlights, contact occlusion and one shadow probe improve readability. Background transparency is supported; indexed glass does not implement partial alpha or refraction. The original33 algorithms and PF11 kinds0–6 remain compatible. All11 PF11 styles remain available; three aliases without a distinct variant in the new fixed geometry are disabled there, with explanations.

Native workspaces: Legacy33, Advanced Generator, Pixel Editor/Palette, Design Lab. Windows provides safe layers, drawing/selection operations, bounded undo/redo, palette formats/extraction/remap, inert projects retaining the immutable indexed ESP32 original, prompt review and deterministic parameter evolution. Explicit selected-design collections render on ESP32 through the existing worker. No host procedural pixel substitute, arbitrary execution, LLM or diffusion dependency. Schema2 descriptors include renderer identity and normalize crop coordinates out of whole-asset identity. Historical PF11 favorite hashes remain accepted only when the exact old content digest matches.

PNG, atlas, palette and JSON exports retain provenance. Geometry exports use the projected world ground origin and quarter-view labels; legacy exports retain their bottom-center convention.100ms is a static export convention, not animation. Godot/IsoForge adapters remain descriptors, not certified native importers.

## Selected evidence and acceptance

| Group | Actual selected result | Evidence under data/phase20 |
|---|---|---|
| Final focused host suite |184passed,0failed |host-accepted.xml |
| Physical current-image acceptance |58new checks passed;33actual same-binary legacy checks reused explicitly |technical-acceptance.json; technical-final.json |
| PF11 compatibility |13exact pixel+palette comparisons; all33legacy golden outputs exact |same physical records |
| Exposed top/Retro modes |16passed |exposed-modes.json |
| Other-app compact physical smoke |11passed |others.json; others.jsonl |
| Native Qt/USB integration |23passed; actual generation, source-preserving edit/project/export, prompt render,8routes, offline/reconnect and Hub exclusive detection |desktop-final.json |
| Final physical components |4digests match selected image/manifest |verify-candidate3.json |
| Preserved data |27NVS entries; only boots changed;16existing files and directories/hashes preserved |verify-candidate3.json |
| Visual collection |63current-image primary frames,9recipes×3seeds plus36quality comparisons;12controlled32px groups all distinguish Standard/Detailed/Ultra |gallery-final.json; quality-acceptance.json |

Groups overlap in rendered fixtures/assertions and must not be summed as independent capabilities. The33 reused results ran against the exact same component hashes; they were not simulated or relabelled from another firmware. Other-app ImageAI coverage is actual embedded **synthetic coordination**, not new ComfyUI diffusion. System Center/Firmware Hub are host tools; their routes and exclusive detection were tested. Phone acceptance and unrelated release gates were not reopened.

Actual source images, metadata and nearest-neighbor contact sheets are in [the gallery](../data/phase20/gallery/README.md). [Before/after](../data/phase20/gallery/before-after.png), [quality32](../data/phase20/gallery/quality32-final.png), [final seeds](../data/phase20/gallery/contact-final.png), [quarter turns](../data/phase20/gallery/quarter-views.png) and [top/Retro](../data/phase20/gallery/exposed-modes.png) were visually reviewed. The curated Medieval/Fantasy, Sci-Fi/Space and Natural collections are in `data/phase20/showcases`; preserved PF11 images retain their actual older provenance. They are example asset collections, not generated worlds. Comparisons label approximate/unavailable predecessors, differing cameras, native dimensions and palette limits. Developer review is finite; no owner/professional approval or universal game-readiness claim is invented.

## Measured generation and transport

One selected Ultra cottage workload per native size; timings include cooperative yields. These are finite samples, not universal throughput guarantees.

| Native | ESP32 generation ms | Transfer ms | Output bytes |
|---|---:|---:|---:|
|16²|81.938|46.291|256|
|24²|171.617|67.094|576|
|32²|296.978|95.868|1,024|
|48²|620.423|155.033|2,304|
|64²|1090.121|250.691|4,096|
|96²|2364.055|452.173|9,216|
|128²|4128.094|674.768|16,384|

New geometry256² uses four128² global crops: summed generation16466.144ms, transfer2.149s, total client wall19.297s. Full64² and four32² global crops match exactly. No512+ resolution is enabled. Detailed scene geometry costs more than PF11 recipes; this is offline asset generation, not real-time animation.

Negotiated `PIX_CVIEW`/`pixel_rle8` retains the old raw view and original baud/framing/auth/deadlines. RLE8-v1 counts runs before allocating and falls back to raw if not smaller. Encoded view≤raw crop≤16384B. Encoded and decoded CRCs are both checked; actual raw fallback was observed. Identical images, firmware and USB conditions were compared:

| Workload | Transfer seconds raw → optimized | Payload bytes raw → optimized | Total client wall seconds raw → optimized |
|---|---:|---:|---:|
|warrior64|0.535 → 0.190|4,096 → 1,410|0.890 → 0.552|
|house64|0.535 → 0.157|4,096 → 1,110|0.888 → 0.517|
|building256|8.344 → 1.418|65,536 → 10,452|10.858 → 3.950|

For256²: encoding8.106ms, Windows decode5.066ms, assembly0.243ms. Whole-operation received wire bytes110,144→33,179, requests101→67; these include JSON/status/metadata overhead. Compression ratio0.1595; useful raw-equivalent transfer throughput7854→46207B/s, encoded-payload throughput7369B/s. This does not imply a faster serial baud rate. Retained PF11 generation samples remain comparable to the measured pre-update baseline; no blanket algorithm speedup is claimed.

## Resources and desktop profile

Image1,185,616B, linked1,185,464B, static57,080B. Image growth versus1.1: 16,288B; static growth0B. App slot1,900,544B; original4MiB map unchanged. Output crop≤16384B plus a separate immutable view≤16384B; no full normal/material/depth buffers or per-pixel heap allocation. Geometry uses the existing4096B task stack; minimum recorded worker spare1596B. Main-loop spare2556B in the selected broad run. Historical minimum heap220688B, largest sampled block110580B, cleanup six samples exactly279520B. Coexistence heap264040B. Integrity/watchdog remained healthy;65536/32768B floors and radio allowances are unchanged. Sampling is not instantaneous peak-allocation instrumentation or lifetime leak certification.

Finite whole-desktop profiles include observer overhead. IdleCPU3.85%over10.15s in the integration flow and7.89%over8.12s in the larger-render profile; active18.87%/51.99% for different mixed workloads. Percentages use **one logical CPU** as100%; these are not matched before/after CPU optimization results. Maximum sampled GUI RSS214.38MiB. Corrected post-startup20ms Qt probe max56.487ms, p9542.264ms; construction1.143s measured separately. Earlier915.874ms maximum included construction and is retained, not presented as post-startup responsiveness. See profile-poststartup.json. A separate host-only1024²/12-layer boundary probe passed: setup/edit0.104s, composition0.035s, history48MiB within64MiB; it is not an ESP32 workload or whole-desktop RSS measurement.

## Defects retained and corrected

Initial NVS raw comparison failed after an intervening boot. Typed comparison confirmed only boots changed; no restore was used to hide it. Later installs take a fresh verified private snapshot within the transaction and passed raw NVS/LittleFS verification before boot. Candidate1 figures had crowded silhouettes; actual multi-seed images led to separated legs, better helmets/airlock and mechanical robot identity. Candidate2 Detailed/Ultra were identical in four32px recipes; explicit Ultra attachments and structured material details now distinguish all12seed groups. Intermediate galleries remain retained.

The first current-image compatibility runner incorrectly compared an old `SHA(pixels+palette)` against the later dimension-prefixed hash. Both original pixel and palette hashes were already exact. The corrected check verifies those independent original hashes, and favorite loading supports the recognized historical digest without accepting altered content. `technical-final.json` retains the failed setup assertion. Review also corrected reject-before-host-allocation and a combined undo/redo budget overflow; regression tests pass. Existing Pillow getdata deprecation warnings were observed; no dependency upgrade was performed.

## Recovery, remaining milestones and handoff

Private verified affected-region/NVS/LittleFS snapshots remain ignored outside public outputs. Three grouped app0-only candidates were used to fix actual visual defects; no whole-chip erase, format, partition migration, security/eFuse/encryption change or deliberate interrupted write. Public final components: [recovery/phase20](../recovery/phase20/manifest.json), appSHA256 `a7168e269ab7da211b23c05b1649f004336a039af5a78a76eceb1246b9a573c0`. Existing USB ROM recovery is preserved; destructive/manual recovery acceptance was not repeated and no OTA/rollback is claimed.

Milestones1.2/1.3 deliver a bounded foundation and selected quality improvements;1.4 is static modular geometry only;1.6 delivers compression with retained resolution bounds;1.7 delivers a useful editor/layers/palette subset;1.8 delivers offline prompt review and host-planned evolution.1.5 worlds/advanced tiles/scenes, animation/rigs, full catalogs, general imported grammars, nodes/VM, high-resolution expansion, large asset-library/batch scheduling and optional Neural/LLM/Comfy integrations remain deferred. See [limitations](PIXELFORGE_LIMITATIONS.md). No full2.0 roadmap completion, new Windows executable distribution or final release is certified.

Run `START_ESP_OS.bat` for this source development UI; the installed1.0RC remains unchanged. Build with existing `scripts/build-core.ps1`; developer install/verification scripts refuse reused evidence labels, preserve private snapshots and use the same-layout app0 workflow. Do not rerun baseline/destructive suites casually. Final handoff uses the normal desktop, USB and RemotePC authorizationOFF; native observations are recorded separately in data/phase20/handoff.json. Source/preservation/credential audit: data/phase20/audit-closure.json. The local checkpoint contains this report, sources and evidence; obtain its exact hash with `git log -1` on the dedicated branch. No external push.

Native handoff was observed on2026-12-11: normal desktop2.0.0-dev connected on auto-detectedCOM5, RemotePCDISABLED/no pending pairing/APoff, and native controls generated a Timber cottage Ultra64² frame. Displayed generation1083.61ms/transfer0.249s/assembly0.03ms. These are rounded UI values, not a replacement for the instrumented tables. The application remains open without a diagnostic timer.

Final closure audit: 3045 passed, zero failures; 2847 protected files compared, 30 compiled C++ files matched, 156 public JSON files plus 1 JSONL file / 139 records scanned with zero known credential findings. This is the documented known-field/name audit, not universal secret detection.
