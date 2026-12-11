# PixelForge geometry

Studio 2.0 adds nine bounded built-in recipes in `firmware/core/pixel_geometry.cpp`:

| Category | Recipes |
|---|---|
| 2.5D Architecture, kind 7 | Timber cottage, Research habitat, Open greenhouse |
| 2.5D Props, kind 8 | Reinforced crate, Barrel, Writing table, Control console |
| Modular 3D figures, kind 9 | Knight, Robot |

These are fixed C++ construction rules with connected component anchors, not an imported general grammar or executable script format. They combine triangles/quads, cuboids, pitched roofs, eight-sided cylinders and faceted ellipsoids. Conservative primitive bounds skip irrelevant faces. Back-face culling and widened barycentric depth interpolation select the visible surface at each sample; there is no image-sized depth buffer or ray marching.

Architecture and props use a dimetric camera; style 4 selects top-down. Figures use a shallower three-quarter camera that separates their legs and preserves face readability. The semantic control selects actual quarter-turn model rotations: 0–24/25–49/50–74/75–100 correspond to 0/90/180/270 degrees. Asymmetric equipment rotates with the model instead of being blindly mirrored.

Structure seeds vary supported proportions. Quality gates attached architectural trim, instruments and figure details. The figures are **static** assemblies; they do not implement a bone animation system, poses, keyframes or eight directional views.

Global coordinates preserve identity across crops. Configured output remains at most 128×128 per crop and 256×256 assembled; larger dimensions are unavailable. See [the development report](PHASE_2.0_REPORT.md) for physical measurements and final visual acceptance, and [rendering](PIXELFORGE_RENDERING.md) for the shared shading path.
