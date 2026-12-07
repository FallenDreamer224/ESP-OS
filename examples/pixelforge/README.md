# Physical PixelForge gallery

All 33 algorithm examples come from data/phase04/production/artwork, one representative from each category. The primary acceptance generated 100 images across all sizes plus deterministic repeats. Each PNG preserves device indices and palette; its JSON records the device origin, firmware, exact parameters, palette, pixel SHA-256 and actual generation/transfer measurements.

device-gallery.png assembles these images with integer nearest-neighbor scaling, display-only transparency checkerboards and labels. gallery-sources.json maps each source and PNG/pixel hash. No artwork is generated on the host. The original 100 PNGs/metadata and representative sprite sheet are preserved with the acceptance evidence.
