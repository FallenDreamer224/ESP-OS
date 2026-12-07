# Neural Lab preparation — Phase 0.5, not implemented

Phase 0.4 adds no neural network engine, model, tensor runtime or ML dependency. BioSim/PixelForge remain deterministic integer algorithms on the ESP32. This document is a proposal requiring future validation.

## Measured starting point

The integrated final firmware has 332,736 B runtime pool; idle 282,012 B free, largest block 110,580 B. Bio128/1024 uses 59,392 B; Pixel128 uses 32,768 B before tasks/views. The largest admitted Wi-Fi Bio world recorded 153,348 B free and 53,236 B largest before its snapshot. Selected wireless historical minimum fell to 83,756 B during the mixed test. Post-radio-stop SDK memory is retained until reset. See RESOURCE_BUDGET.md for context; current free heap is not an inference arena guarantee.

Conservatively subtract the 32,768 B contiguous reserve from a 110,580 B idle largest block: at most 77,812 B before allocator overhead, task/heap floor, I/O/views and radio transients. The measured 53,236 B Wi-Fi max-world block leaves only 20,468 B by that conservative subtraction. These are planning bounds, not allocations/inference benchmarks. Begin with ≤32 KiB off-radio and ≤16 KiB on-radio fixtures only after runtime admission; a useful model may need creative apps stopped. No promise that these proposed sizes will pass.

## Arena and numerical contract

Propose one aligned arena lease for transient tensors, layer outputs and scratch, obtained through the manager with a finite lifetime and cancellation. Each module retains its own persistent state. Do not lend an active BioSim/PixelForge mutable arena to inference or silently free it; an exclusive workspace lease must either coexist within measured margins or require an explicit app stop. Retain checked candidate/swap behavior and protect USB/watchdog. Validate actual peak scratch/stack and post-allocation largest block, including RAM views and network startup.

Keep immutable model weights in Flash where practical. A future compact little-endian tensor header should specify magic/version/type/rank, bounded dimensions and byte length, quantization scale/zero point and integrity. Use explicit overflow-checked products, alignment, validated operator set and max tensor/arena sizes. Candidate first types: signed int8 weights/activations, int16 fixed-point states, int32 accumulators with defined saturation/rounding. Q-format integer operations can suit tiny controllers; compare against an independent host reference with stated numerical tolerance and test saturation/zero/extreme cases before optimizing.

Start with tiny dense/activation fixtures, model loading/validation, memory cleanup and finite deterministic inference. Benchmark scalar arithmetic before considering both cores; Phase 0.4 split-worker timing showed no universal speedup. Avoid large ML frameworks until actual requirements justify their Flash/SRAM cost.

## Optional BioSim integration later

An opt-in small policy could map a bounded neighborhood/energy/hazard observation into movement preference. Share immutable weights across organisms and reuse one inference scratch region sequentially, with per-organism inference frequency bounded independently of world size. Store model/version/quantization and needed deterministic state in a new versioned save format. Keep the current behavior model available and compare seeded runs. Such behavior has not been implemented or tested here; no learned behavior or intelligence claim is made.
