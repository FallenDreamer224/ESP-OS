# BioSim 0.4

BioSim's simulation runs on the physical ESP32. The Windows application configures it, renders verified snapshots, selects organisms, collects history and exports statistics. No desktop simulation is connected to the live interface. This is a simplified energy ecology, not a claim of biological realism.

## World and organism model

Supported square worlds are 16 (fallback), 32, 64, 96 and 128 cells per side. Population capacity is 16–1,024 and cannot exceed the number of cells. The initial population can be zero. Actual admitted combinations depend on measured heap/contiguous memory, other apps and radio state; supported parameter bounds do not promise every maximum workload can coexist.

Each cell is one byte: lower four bits are food (0–15); upper bits encode land, wall, water or hazard. A bitset tracks occupancy. A second byte-per-cell grid holds the previous visualization baseline. The organism pool is fixed capacity with 24-byte records: ID, lineage, cell, age, energy, generation, health, movement, metabolism, resource sense, reproduction threshold gene, genome, behavior and active flag. There is no allocation per organism or cell.

Arena bytes are `2*N + ceil(N/8) + 24*capacity`, where `N=width*width`: 5,248 B at 32/128, 14,848 B at 64/256 and 59,392 B at 128/1,024. The managed task has a 4,096-byte stack; mutex, manager/allocator objects and optional immutable view memory are separate costs. Resizing allocates/validates a candidate before replacing the old arena, so a resize may be rejected even when stopping/restarting at the new size would fit.

Numerical seeds initialize a private xorshift32 PRNG. Terrain/resources use deterministic integer coordinate hashes. Environments are uniform, clusters, islands with impassable water, low-resource desert, high-resource forest, hazard bands and randomized terrain. Obstacles and world boundaries prevent movement; occupancy prevents two organisms entering one cell.

Each tick:

1. Existing organisms age and spend `1 + metabolism`, plus an old-age cost. Movement spends one more energy unit when a move succeeds.
2. Traits determine movement chance and whether behavior samples a random neighbor or favors resource-rich cells. Hazard avoidance is an inherited behavior; hazards damage health.
3. Organisms consume at most `1 + metabolism/3` food units at their location, gaining 18 energy per unit, capped at 1,023. Food can heal one health point per tick.
4. At age eight or later, energy above `80 + breed_gene` permits reproduction into a free adjacent cell, subject to the capacity. Parent/child divide energy after a 20-unit reproduction cost. Children inherit lineage and traits.
5. A configured per-birth probability (0–1,000 per thousand) mutates an inherited trait/behavior and flips a genome bit. Births and mutation events are counted separately. Selection follows energy, movement, resource competition, hazards and survival; no scripted population trajectory or visual evolution effect is used.
6. Starvation, hazards and bounded lifespan cause death; a corpse returns up to two food units. Regeneration samples a bounded number of seeded cells. Dead slots are reused without allocation.

Newborns do not act in their birth tick. A generation counter follows inheritance. A true zero-population world remains extinct until an explicit new/reset/load action; surviving lineages can recover through reproduction. Predator/prey behavior is not implemented.

## Timing, snapshots and controls

The managed task runs on selectable core 0 or 1 (default 0); core selection requires the app to be stopped. Requested automatic rate is 1–200 ticks/s, limited by actual work/scheduling. Pause, resume, bounded manual steps and cancellation are supported. Single-step uses the same device tick algorithm.

Device statistics include population, births/deaths/mutations/extinctions, maximum generation, energy/age sums, total food, trait distributions, ticks, requested rate, measured recent ticks/s, last/median/worst tick duration, cumulative execution microseconds, arena/free/largest memory and stack watermark. The median is over the newest up to 64 measured ticks; the worst is since new/load. Timing measurements are not deterministic state. Desktop redraw count, requested snapshot refresh and device tick rate are labelled separately.

Views are immutable, CRC-checked, session-owned RAM snapshots. A full grid is raw one-byte cells; a delta uses `(uint16 cell, uint8 value)` records when smaller. Each view also carries compact 12-byte active-organism records. Epoch/tick/session checks prevent applying a delta to the wrong world; reset/load/new connection falls back to full. An unchanged world avoids a new buffer transfer. The desktop may reduce refresh independently of simulation speed, and all I/O stays in its worker.

## Saving and loading

FileVault must be active for persistence; a user save/load activates that service if necessary. Paths remain inside its virtual namespace and obey ordinary path, quota, max-file, staging reserve and transfer-conflict checks. Explicit save pauses the world. No state/statistics are saved automatically each tick.

Complete saves use `BS04`, version 1: a packed 70-byte header, the current cell grid and the complete fixed organism pool. The header includes 22-byte configuration, PRNG/counters, lengths and CRC-32. Occupancy and visualization baseline are reconstructed. Configuration-only `BC04` files contain the header and regenerate the seed on load. Timings/history are deliberately excluded from deterministic replay.

Loading checks magic/version/length, configuration bounds, full CRC, terrain, occupancy, IDs, active trait ranges and population accounting before installing the candidate state. Incompatible, corrupt and oversized files fail without replacing the current world. The loaded simulation is paused. Complete save/load replay is physically tested by comparing subsequent device state CRCs after equal steps.

Saves stream directly through FileVault's dedicated stage; the source SHA-256 and independent file readback must agree before rename. Existing saves return `E_EXISTS` unless the explicit replacement form is used after desktop confirmation. Multi-application persistence does not bypass FileVault guards. See PROTOCOL.md and PHASE_0.4_REPORT.md for exact commands, actual tested workloads and coverage.
