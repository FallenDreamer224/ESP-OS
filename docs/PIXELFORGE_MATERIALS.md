# PixelForge materials

The native library retains 21 families: stone, brick, wood, metal, rusted metal, gold, leather, fabric, glass, crystal, skin, fur, scales, grass, leaves, soil, sand, snow, ice, water and lava. Family patterns remain distinct; additional variations are not advertised as separately implemented physical materials.

The 128-entry indexed palette reserves background 0 and outline 1. Each family owns five ramp entries at `2 + material*5`; entries 107–127 remain reserved. Legacy palettes and PF11 output remain compatible. Studio geometry uses a separate restrained tone distribution without increasing embedded palette capacity.

`pixel_surface.cpp` provides bounded bilinear integer value fields and an L1 cellular distance-gap function sampling nine neighboring cells. The integrated Studio path uses structured relief for stone, brick, wood, metal and fabric. Other families retain their established texture functions. Coherent masks layer corrosion over metal and moss over eligible surfaces under the applicable weather/style controls. These are deterministic artistic approximations rather than physical aging or moisture simulation.

Textures use global image coordinates, not per-face UV coordinates. Crop consistency does not establish arbitrary cross-asset seamlessness; the preserved seamless-material generator has its own boundary contract. Geometry lighting approximates surface normals, occlusion and highlights. Glass is an opaque indexed material appearance; background transparency does not imply partial glass alpha, refraction or optical transmission. Lava retains its emissive tone behavior.

Use [the rendering guide](PIXELFORGE_RENDERING.md) for processing boundaries and [the development report](PHASE_2.0_REPORT.md) for actual galleries, measurements, visual decisions and remaining limitations.
