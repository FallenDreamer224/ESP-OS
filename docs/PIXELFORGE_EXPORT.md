# PixelForge export and provenance

Advanced Generator exports native indexed PNG images with a 128-entry embedded palette, transparency at index zero when enabled, generation parameters and reproduction metadata. Palette capacity is independent of host display color depth. Legacy exports retain their existing palette and file semantics.

An atlas is a **Windows RGBA composition** of verified source images. Its JSON records source generation metadata, frame rectangles, palette identities and pixel-space origins. Assets with different source palettes retain separate SHA-256 palette identities and `palette_file` mappings. Use each entry's mapping; the compatibility `.pal` file alone represents the first palette. Combining these assets does not imply a larger embedded palette.

## Coordinates and adapters

Atlas coordinates start at the top-left. New 2.5D geometry uses the projected world ground origin: normalized `(512/1024, 824/1024)` for ordinary projections. Top-down architecture/props use `(512/1024, 512/1024)`; articulated figures retain the ground origin. Older assets keep the bottom-center export convention. New geometry directions are quarter-turn labels such as `view0`, `view90`, `view180` and `view270`; these are camera identifiers, not an animation rig or a claim of every sprite direction.

The `100 ms` frame duration is an export convention. Static images and related batches are not generated animations. Generic, Godot and IsoForge presets provide region/origin descriptors. They are not certified engine-native import packages; validate the adapter in the target project. The 64×32 isometric diamond remains an explicit tile format.

## Editable projects and compositions

Pixel Editor saves inert JSON projects containing embedded, hashed PNG layers, the unchanged indexed source, palette and source descriptor. Limits are 1024×1024 host pixels, twelve layers and a 32 MiB project file. Composed PNG exports include a JSON sidecar identifying Windows layers and host/hybrid processing. Preserve the project to keep editable layers; a flattened PNG cannot reconstruct them. Save into a separate destination to preserve earlier exports.

Current physical acceptance and export coverage are recorded in [PHASE_2.0_REPORT.md](PHASE_2.0_REPORT.md).
