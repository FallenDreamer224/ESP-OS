# Physical neural BioSim examples

world32.bsv is a full BS05 v1 save from the physical final firmware: 32² forest, capacity 64, initial 16, seed 99, mutation 1,000 per thousand births, regeneration effort 32, no hazards, after 1,200 ticks. world32.bsc is its configuration-only BC05 v1 companion; loading regenerates seed/genes and resets counters.

Upload through FileVault to a new path, then Load in BioSim. Existing saves require explicit replacement confirmation. The loaded world is paused and the device validates the complete genome/counters/CRC before swapping. Actual deterministic continuation and restart checks are in data/phase05/bio-release; see NEURAL_BIOSIM.md for layout and limitations.
