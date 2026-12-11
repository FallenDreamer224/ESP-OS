# PixelForge Studio guide

Launch the development desktop with `START_ESP_OS.bat`, connect by USB, then open PixelForge. The launcher does not flash firmware. The preserved installed 1.0 release candidate remains a separate application. Keep only one desktop connected to the device.

## Generate and refine

**Advanced Generator** renders actual indexed pixels on the ESP32. Choose a supported category, subtype, style, quality, dimensions and seeds, then press **Generate on ESP32**. Native output crops are at most 128×128; Windows assembles coherent global-coordinate crops for images through 256×256. The dedicated isometric tile format is 64×32. Preview scaling adds no generated detail. Use history rows to compare results and cancel to stop a pending job.

**Legacy · 33 algorithms** retains the previous controls, compatible formats and original generators.

To edit an advanced result, select its history row and press **Edit selected ESP32 image in Pixel Editor**. **Pixel Editor / Palette** preserves the indexed source and descriptor as a locked original. Draw on Manual edits or a duplicate. Pencil, eraser, picker, fill, lines, rectangles, ellipses and rectangular selections operate on Windows. Layers provide visibility, locking, opacity, ordering and blending. Undo is bounded; save a project to retain editable layers. The host canvas limit of 1024×1024 is independent of embedded rendering limits.

Palette Studio edits working colors and explicitly remaps an unlocked layer. Import/export, local reference extraction and palette statistics are host operations. Exported compositions identify hybrid or host provenance. Replacing unsaved edits and closing the desktop require confirmation.

**Design Lab** interprets supported English instructions into reviewed settings and breeds compact, reproducible descriptors with locked traits. Unknown instructions remain visible. Applying settings does not render automatically; render selected designs explicitly on the ESP32. Evolution does not certify artistic quality.

See [export rules](PIXELFORGE_EXPORT.md), [limitations](PIXELFORGE_LIMITATIONS.md) and the [development report](PHASE_2.0_REPORT.md) for measured acceptance and deferred systems.
