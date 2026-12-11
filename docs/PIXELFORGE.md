# PixelForge Studio 2.0 — current development contract

The ESP32 now supports nine additional depth-correct fixed recipes (kinds7–9) and new-only structured surface/light improvements. Native crop≤128², assembled≤256², indexed128advanced palette; all33legacy and PF11 outputs stay compatible. New raw/RLE views are explicitly selected by capability. Windows editor/layers/palette, strict schema2 assets, reviewed offline prompts and selected-design evolution remain labelled host/hybrid operations.

Start with [Studio guide](PIXELFORGE_STUDIO_GUIDE.md), [geometry](PIXELFORGE_GEOMETRY.md), [materials](PIXELFORGE_MATERIALS.md), [rendering](PIXELFORGE_RENDERING.md), [exports](PIXELFORGE_EXPORT.md), [limits](PIXELFORGE_LIMITATIONS.md) and [actual validation](PHASE_2.0_REPORT.md). Older contracts below are preserved.

# PixelForge1.1 — advanced static studio

Use START_ESP_OS.bat on the feature/pixelforge-1.1 branch. Advanced Generator requires the pixelforge11 capability; Legacy33 remains compatible with the preserved1.0 image. All procedural pixels are computed by ESP32. Windows assembles verified global-coordinate crops, previews and exports.

The fused semantic/material/light/detail pipeline uses one indexed output crop ≤128×128 and no full-size scratch/normal/material buffer. Native128-entry material ramps,21distinct materials, four qualities, category-dependent11styles, bounded16..128native/64×32diamond/256global-crop assembly, static semantic recipes, separate applicable seeds, custom light/accent/background/outline, presets/history/favorites, verified FileVault PNG, PNG/atlas/palette/JSON exports are implemented. Only meaningful controls are shown for the selected category. Godot/IsoForge outputs are documented region/origin descriptors, not tested native importers. Existing PNG/PX04/custom16-color paths remain intact.

PIX_ADV takes31unsigned fields split into16/15values across the existing80/129-byte argument bounds, within192-byte frames. Exact field order is AdvancedConfig in desktop/advanced.py and Config in firmware/core/pixel_advanced.h. Width/height/global crop coordinates, recipe/style/quality, three seeds, detail/material/light flags/colors are CRC-correlated. PIX_ASTATUS reports revision/CRC/progress/timings/heap/block/stack; PIX_AVIEW returns the existing immutable session-owned bounded base64 view,128colors and rectangular dimensions. PIX_CANCEL revision preserves stale-request rejection. Legacy status/view/save reject advanced state; they never truncate its palette into PX04. No authentication or timeout limit was weakened.

New images use PF11-v1 metadata with raw pixel CRC/SHA, palette SHA and dimension/palette-aware image identity. Rendering is deterministic for the same engine/version/parameters. Do not assume earlier dev iterations reproduce after renderer changes. Static atlas durations/direction labels do not mean animation is implemented. See PHASE_1.1_REPORT.md for actual examples, tests, measurements, supported subset and deferred scope.

## Preserved legacy reference

# PixelForge 0.4

PixelForge is an ESP32 procedural indexed-color engine, not Stable Diffusion or a trained generative model. Its algorithms and pixel buffers execute on the physical ESP32. The desktop supplies parameters, decodes verified indices, displays/compares them, and encodes PNGs/sprite sheets. No host artwork generator supplies the connected device view.

## Algorithms

There are 33 category-specific algorithms:

| Group | Algorithms and rules |
| --- | --- |
| Characters | Humanoid silhouettes with head/torso/limbs; monsters with horns/mouth; segmented robots/antennae; wide-headed multi-limb aliens; decorative NPC shapes |
| Items | Bottle/flask potions with liquid; faceted polygon crystals; shaft/head tools; rectangular containers/latches; orb/pedestal relics |
| Terrain | Coherent periodic grass patches, stone veins, sand ripples, water bands, snow/rock, wrapped lunar craters and alien bands |
| Space | Spherical planets with bands/lighting; cratered moons; irregular asteroids; stars/rays; spaceship hulls/engines; coherent nebula clouds and sparse stars |
| Maps | Seeded rooms with L corridors; radial islands; cellular-automaton caves; integer noise heightmaps; height/moisture biomes |
| Abstract | Q12 Mandelbrot; geometric rings/checkers; symmetrical patterns; coherent/noisy fields; nearest-feature Voronoi-like regions |

The categories are distinct rule sets, not renamed random pixel arrays. All shape/noise inputs derive from numerical seed and parameters. Cave passes are bounded to eight; Mandelbrot iterations and Voronoi feature points are bounded. Work is split by row and yields between rows.

## Parameters and memory

Supported square sizes are 8, 16, 24, 32, 48, 64, 96 and 128. Indexed colors are 2–16. Six predefined palettes (Forest, Cosmic, Retro, Monochrome, Candy, Earth) and explicit custom RRGGBB palettes are supported. Controls include seed/random seed, symmetry, noise, shape variation, outline, shading, density, complexity, details and transparency. Effects are category-specific: e.g. crater details affect lunar/space surfaces, density affects textures/caves, and noise blending applies to the noise field. Not every slider changes every category.

The device owns two one-byte-per-pixel buffers, one output and one scratch: `2*width*width` bytes, at most 32,768 B. It never allocates a device RGBA image. Palette/parameters/task stack and optional immutable transfer view are separate costs. The managed task uses a 4,096-byte stack and defaults to core 1; core selection is permitted only while stopped. Resizing allocates a checked candidate and preserves the previous buffer on admission/parameter failure.

Symmetry is applied through mirrored source coordinates. Outline/shading postprocessing uses the scratch buffer. Terrain sampling and shading wrap opposite edges for tileability. Index zero is transparent when requested and an ordinary opaque background color otherwise. Two-color opaque silhouettes preserve foreground/background contrast. With transparency, one palette entry is reserved for transparency. Palettes and actual transferred indices are used for previews and exports, without inventing colors on the host.

Generation exposes actual row-based progress, elapsed generation time, measured algorithm work, worst row time, buffer/arena bytes, sampled heap minimum, contiguous block and task watermark. Elapsed generation includes cooperative scheduling; it is not pure arithmetic time. Generation ACK includes a revision; cancellation with a stale revision is rejected and cannot cancel newer work. Cancellation leaves no partially ready image. A disconnect does not invent completion: a later connection can inspect the device's actual generation status.

## Desktop workflow

The native page provides algorithm/size/seed controls, a custom palette editor, nearest-neighbor zoom/panning, transparency checkerboard, optional grid, live progress/timing, side-by-side selected history comparisons, up to 32 cached frames, seeded reproduction, and cancellable batches of up to 100 images. Displayed history is labelled cached device artwork. Local favorites are capped at 64 under ignored `userdata/pixelforge/favorites`; they contain PNGs and reproduction metadata, not network secrets.

PNG export preserves indexed pixels/palette/transparency. Raw indexed bytes have a metadata sidecar. Sprite sheets are assembled on the computer from selected device frames; each RGBA cell preserves its original pixel values, including transparent RGB. Terrain tiles and metadata JSON can be exported. Saved metadata records parameters, source device/firmware, pixel SHA-256/CRC, measured generation statistics and transfer time.

Saving a selected history image regenerates its recorded parameters on the ESP32 and verifies the original pixel SHA-256 before saving, so it cannot silently save a different current device buffer. Device saves use the versioned `PX04` format: an 82-byte header (parameters, palette, length and CRC), followed by raw indexed pixels. FileVault path/quota/staging guards and source/readback SHA-256 verification apply. Existing destinations require explicit replacement confirmation. This is image storage, not firmware installation.

There is no desktop manual pixel editor in this phase. PNG encoding/sheet assembly are host operations explicitly distinct from device generation. Same parameters are reproducible on the same engine version; future algorithm changes require version-aware comparisons. See PHASE_0.4_REPORT.md for physically tested categories/resolutions, representative artwork and actual performance.
