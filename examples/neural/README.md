# Local neural demonstrations

Five deterministic synthetic NumPy datasets: XOR, circular geometry, bounded quadratic function, three 3×3 patterns and spherical anomaly classification. No external dataset/provenance/license dependency is used. Each JSON contains actual inputs/targets and generation provenance; each .nn05 holds desktop-trained/quantized weights with explicit mode suffix 0 FP32 / 1 INT8 / 2 INT16.

Training was seeded and split; actual training duration, full held-out reference metrics, quantization accuracy/deviation and file/arena sizes are in data/phase05/training.json. Physical acceptance results and complete per-layer host/device differences are separate under data/phase05. A host-trained model is not itself proof of device inference. See PHASE_0.5_REPORT.md for executed hardware coverage and limits.
