# Device-created BioSim examples

These files were saved by the physical ESP32 and downloaded through verified FileVault transfers on the final Phase 0.4 firmware.

- forest32.bsv: full 32×32 forest world, seed 17, capacity 128, initial population 32; before the restart/load integrity check.
- forest32.bsc: configuration-only BC04 v1 for that world; loading regenerates the seed.
- evolved64.bsv: full 64×64 forest world, seed 42, capacity 256, 2,000 device ticks, mutation probability 1,000 per thousand births; acceptance replay fixture.

Upload a file with FileVault into a new virtual path, then load that path in BioSim. Loading replaces the in-memory world after validation and leaves it paused. Respect resource admission and file quotas. Back up user data before replacing existing paths. BS04/BC04 version 1 is documented in docs/BIOSIM.md; the desktop never simulates these examples itself.
