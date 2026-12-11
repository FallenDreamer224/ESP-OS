# PixelForge rendering

ESP32 computes the procedural pixels. Windows verifies transfers, copies global-coordinate crops, previews, edits and exports; these host operations retain explicit provenance. No host-generated artwork or Image AI result substitutes for embedded rendering.

Studio geometry uses a fused sample pipeline: expand a bounded semantic recipe, resolve projected face visibility, identify its material/region, evaluate normals and structured relief, apply directional/ambient illumination, neighbor-depth occlusion and one bounded shadow probe, then quantize into indexed color ramps. There are no full-resolution normal, material or RGBA intermediate images. Local geometry structs use task stack space; no per-pixel heap allocation occurs.

New geometry receives restrained five-tone ramps, light-facing specular marks and selective edge highlights. The original Retro/Standard/Detailed/Ultra values remain compatible. Ultra adds attached structures at effective detail ≥60: examples include an entrance canopy, scientific dish, helmet crest and writing quill. Fine marks may still quantize away at small dimensions; an image hash alone is not artistic acceptance.

Each output crop is limited to 128×128 indexed pixels, with a separate bounded immutable transfer view. Windows assembles larger configured images up to 256×256. Crop coordinates, seeds and palette stay shared. Existing worker scheduling, cancellation, resource admission and 65,536/32,768-byte reserves remain mandatory.

The 33 legacy algorithms and PF11 kinds 0–6 retain their rendering paths. New geometry/shading applies only to kinds 7–9. There is no general ray tracer, UV mapping, skeletal animation or enabled 512+ resolution. See [the report](PHASE_2.0_REPORT.md) for actual timing, stack, memory, compression and validation evidence.
