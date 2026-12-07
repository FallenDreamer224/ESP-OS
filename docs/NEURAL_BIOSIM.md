# Experimental BioSim neural behavior — Phase 0.5

Rule-based BioSim remains the default. Existing BS04/BC04 v1 saves/configurations remain loadable without neural behavior. Select Experimental neural 8-4-4 in BioSim before creating a world, with population capacity at most 256. Changing policy creates a new seeded world; save the current world first. This is a bounded inherited integer policy, not an intelligence or biological-realism claim.

## Policy and ownership

Each organism owns exactly 56 signed-byte genes: 32 first-layer weights, four first-layer biases, 16 second-layer weights and four output biases. One 8→4 ReLU→4 linear network uses fixed Q5 weights, integer input/output exponent zero, biases multiplied by 127 in accumulator units and nearest/ties-away division by 32. Hidden range 0–127; outputs −127–127. Weights initialize deterministically in [-32,31], with allowed mutated bounds [-64,63]. The general standalone NN05 INT8 reference represents the same policy and physically validates complete output vectors.

Eight integer observations are energy*127/1023, health*127/100, bounded age*127/800, four neighbor food/hazard/occupancy signals and the current hazard signal. An invalid/occupied/non-walkable neighbor is −127; a valid neighbor is food*8 minus 32 for hazard. Current hazard is −127 or zero. Four outputs rank east/south/west/north movement. The original movement chance, boundaries, occupancy, terrain, successful-move energy cost, feeding, aging, reproduction limits and hazards remain authoritative. Neural output cannot create a move into an invalid cell or bypass energy/reproduction constraints.

Genes are appended to the fixed BioSim arena, indexed by organism slot; there is no model object/allocation per organism. Policy inference uses a bounded four-neuron stack scratch (16 B plus input/output temporaries) inside the existing BioSim worker/mutex. This is separate from Neural Lab's arena and never borrows a live model/image/world buffer. Arena bytes = `2*N + ceil(N/8) + (24+56)*capacity`; e.g. 29,184 B at 64²/256 and 55,296 B at 128²/256. The 256 cap is explicit and smaller than the rule-based 1,024 cap. Both pre/post allocation and radio safety checks apply.

## Inheritance and mutation

An offspring copies all 56 genes from its parent. At the existing per-birth mutation probability, it mutates a selected gene by a seeded signed magnitude 1–4, clamps safely and reverses an ineffective boundary mutation so an accepted mutation changes the value. Existing trait/genome mutation also remains. The root lineage identifier follows inheritance. Neural evaluations and gene-mutation events are counted in RAM. BIO_GENOME exposes selected living-organism genes, observations and current deterministic outputs without advancing the world or counting an extra simulation inference.

Initial neural genes consume the seeded world PRNG, so initial placements/traits can differ from rule mode under the same seed. Physical rule/neural comparisons use matching environment/configuration/seed and report workloads/performance; they are not an identical-initial-state fitness experiment. No improved fitness is claimed. The rule path retains its old PRNG/behavior and old save CRC compatibility.

## Persistence

Neural full saves use BS05, configuration-only saves BC05, both version 1. The original packed 70-byte SaveHeader remains; Config reserved bytes become mode=1, policy-version=1, zero. A packed 16-byte policy record follows: u64 evaluations, u32 gene mutations, u32 policy version=1. Full data follows as world bytes, original 24-byte organism pool, then 56*capacity gene bytes. Configuration-only saves contain the headers/policy record with zero policy counters and regenerate from the seed. Header total-length/CRC covers all parts; source/readback SHA and ordinary FileVault staging apply.

Load validates configuration/mode/version/capacity, exact lengths, whole CRC, policy counters, every gene bound, occupancy/IDs/organism/accounting rules and PRNG before candidate swap. Bad genes, wrong versions or incompatible layouts preserve the current valid world. Full saves preserve genes, PRNG and both counter sets for deterministic subsequent continuation; timing is excluded. A loaded world is paused. No automatic per-tick saving occurs.

BIO_NEURAL ON/OFF resets the current configuration into that mode after checked candidate admission. An oversized neural pool is rejected without changing the current state. BIO_STATUS adds neural, policy_evaluations, gene_mutations, genome_bytes and policy_architecture; BIO_GENOME <id> inspects a living genotype. The desktop exposes policy choice, statistics and selected-genotype inspection. Exact physical sizes, generations, births/deaths/mutations/evaluation counts, timing and rule-mode comparison are in PHASE_0.5_REPORT.md.

Neural world creation uses `BIO_NEW <10-field-config> NEURAL` as one checked candidate allocation and atomic state swap. A rejected capacity or allocation leaves the original world intact. `BIO_NEW <config>` remains rule-based; `BIO_NEURAL ON/OFF` resets the current configuration with the same candidate protection.
