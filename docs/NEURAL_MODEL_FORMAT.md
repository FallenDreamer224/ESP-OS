# NN05 v1 model and arithmetic contract

NN05 contains data only. It cannot load native code or arbitrary graphs. The runtime executes sequential dense layers with explicitly enumerated activations. All multibyte fields are little-endian; no pointer or platform-dependent size is stored. The same independent codec/reference lives in desktop/neural_model.py; the embedded validator/runtime lives in firmware/core/neural.cpp.

## Header (68 bytes)

Python layout `<4sHHIIIIHHHHBbH32s`:

| Offset | Type | Field |
| --- | --- | --- |
| 0 | char[4] | NN05 magic |
| 4 / 6 | u16 / u16 | version=1 / header bytes=68 |
| 8 / 12 | u32 / u32 | exact file length / IEEE CRC-32 |
| 16 / 20 | u32 / u32 | exact runtime arena bytes / parameters including biases |
| 24 / 26 | u16 / u16 | input count / output count |
| 28 / 30 | u16 / u16 | dense layer count / maximum layer or input width |
| 32 / 33 / 34 | u8 / i8 / u16 | arithmetic mode / input exponent / zero reserved |
| 36 | char[32] | null-terminated 1–31 ASCII letters/digits/underscore/dash identifier, zero tail |

Mode 0 is FP32, 1 INT8, 2 INT16. CRC is zlib-compatible IEEE reflected CRC over the complete file with bytes 12–15 zero. File maximum is 65,536 bytes, layers 1–6, inputs/outputs 1–64, every dense output width 1–128 and total parameters ≤20,000. These are format bounds; a topology still needs actual heap/contiguous admission. See PHASE_0.5_REPORT.md for physically measured maximum configurations.

## Layer descriptors (32 bytes each)

Immediately after the header, each descriptor uses `<HHBBbbIIII8s`: input count, output count, activation ID, zero reserved byte, signed weight exponent, signed output exponent, absolute weight offset, weight byte count, absolute bias offset, bias byte count, eight zero reserved bytes. Activation IDs: 0 linear, 1 ReLU, 2 leaky ReLU (slope 1/8), 3 sigmoid, 4 tanh, 5 softmax. Quantized modes accept only IDs 0–2; unsupported combinations return E_OPERATOR. FP32 exponents must be zero.

After descriptors: `input_count` FP32 means followed by `input_count` FP32 inverse standard deviations. Mean is finite with |mean|≤1e6; inverse is finite, positive and ≤1e6. Then each layer's row-major `[output,input]` weights followed immediately by biases. Offsets must be canonical and contiguous: no gaps, overlaps, aliases or trailing bytes. All counts are recomputed with bounded dimensions before pointer access. Declared requirements must match recomputed file/arena/parameter counts exactly.

FP32 weights/biases are 4-byte IEEE values; |weight|≤1e4 and |bias|≤1e6, no NaN/infinity. INT8 weights use signed bytes in [-127,127]; INT16 weights signed 16-bit values in [-32767,32767]. The most-negative two's-complement value is deliberately excluded for symmetric ranges. Integer biases are signed 64-bit, |bias|≤2^50. Weights/biases are read with memcpy to avoid unaligned file-data access.

## Runtime arena

Arena bytes = `align4(file_bytes) + 8*max_width + 4*sum(layer_outputs) + 4*input_count`, at most 73,728 bytes. The model, including descriptors/norm/weights/biases, is kept once in RAM. Two reusable 32-bit activation buffers, one input buffer and complete per-layer raw output trace follow the aligned image. Integer activation values are restricted to their 8/16-bit ranges but use 32-bit buffer slots for simple aligned access and a uniform trace wire format. Trace inspection is included in admission, not allocated per inference. Manager task/TCB/semaphore and an optional immutable output view are separate costs.

NN_LOAD/NN_CHECK stage one bounded candidate in RAM and validate the entire file before activation; failure frees only the candidate. A valid old active model remains intact. NN_CHECK frees the valid candidate without activation. A successful replacement swaps only after validation. Runtime input/output work performs no per-inference allocation and no Flash writes. FileVault deployment retains ordinary path/quota/entry/free-space/staged SHA validation. Maximum model size is below its unchanged 98,304-byte file bound.

Flash stores the persistent model file; execution currently uses RAM weights. This avoids file I/O during dense arithmetic and keeps validation/execution ownership simple within the measured budgets. Direct Flash-resident execution, mapped arbitrary user files and a Flash-vs-RAM timing comparison are not implemented or claimed. No partition migration is justified by the validated models.

## FP32 execution

Raw input must be finite with |x|≤1e6. Device normalization is FP32 `(x - mean) * inverse`, with finite normalized |value|≤1e6. Dense accumulation is sequential row-major FP32 bias plus FP32 products; the embedded product is volatile to prevent a fused multiply-add changing its reference contract. Any non-finite preactivation produces E_NUMERIC, not a fabricated output.

ReLU=max(0,x), leaky ReLU uses slope 0.125 below zero, linear preserves x. Sigmoid clamps x to [-16,16] before `1/(1+exp(-x))`; tanh clamps to [-8,8]. Softmax subtracts the row maximum, clamps shifted values to [-80,0], exponentiates and divides by the sum. Softmax outputs may be labelled normalized probabilities; arbitrary logits/scores are not confidence percentages. Argmax uses the first maximum. Reference comparison checks every layer using absolute/relative tolerance 2e-5; raw maximum deviations are retained. Host/device math-library differences are not hidden by class-only comparison.

## Integer execution

Every quantization scale is exactly `2^exponent`; all exponents are integers in [-24,24]. Zero points are fixed at zero. A stored integer q represents `q * 2^exponent`. Input normalization is still explicit FP32, then input is rounded to the nearest integer with ties away from zero and saturated to the symmetric mode range. Clipped input count is reported. It is not stochastic rounding or wraparound arithmetic.

For each neuron, accumulate in INT64: `bias_integer + sum(weight_integer * activation_integer)`. Bias units are `2^(previous_activation_exponent + weight_exponent)`. With width≤128, |activation|/|weight|≤32767 and |bias|≤2^50, accumulation remains below 2^51 in magnitude; it cannot overflow INT64. ReLU clamps negative accumulation to zero. Leaky ReLU divides a negative accumulation by eight with nearest/ties-away rounding. Requantize by `2^(previous_exp + weight_exp - output_exp)`, again nearest/ties-away for right shifts, with guarded left shifts and symmetric saturation. Huge shifts saturate or round to zero without undefined shifts/overflow. Output dequantization multiplies by its layer's scale. Complete integer layer traces compare exactly, including saturation and half-step fixtures.

Host calibration uses representative training rows, choosing per-tensor power-of-two scales from the maximum absolute FP32 input/layer/weight values. Biases are rounded in accumulator units and rejected if the safe bias range is exceeded. INT8 and INT16 accuracy/output deviation are evaluated against FP32 on held-out rows. Calibration does not guarantee absence of clipping on arbitrary new data. Sigmoid/tanh/softmax models must remain FP32 or be redesigned with supported integer activations; the UI rejects unsupported quantization.

## Protocol

All commands require existing HELLO negotiation, and TCP AUTH first. Original 192-byte request / 4,096-byte response limits remain. NN_CAPS reports format bounds/operators, not a promise that all maxima coexist. NN_LOAD/NN_CHECK take an encoded FileVault path; NN_STATUS returns actual model CRC, identity, arithmetic, sizes, job counts, argmax, algorithm timings, memory, stack and observed core. NN_UNLOAD releases the active image while the managed worker remains running. NN_CORE selects 0/1 only while the app is stopped. FV_LIST/FV_STAT enumerate stored models and expose their SHA; no new filesystem bypass is added.

NN_INPUT takes `offset` and a comma-separated group of at most eight finite floats (the client uses six with nine significant digits for exact FP32 round trips). Offset zero starts/replaces staged input for that negotiated session. Later offsets must match the exact next position. NN_RUN takes 1–10,000 repetitions of the submitted vector, returning a job ID; one inference runs per yielding worker iteration. No batch is preallocated. The desktop implements varied-row batches as bounded repeated submissions. NN_CANCEL takes the exact session-owned job ID; stale/foreign cancellation fails. New HELLO/disconnect cancels owned work/input without unloading the model.

NN_VIEW returns a session-owned immutable ASSET view of concatenated per-layer results, FP32 or raw signed INT32 slots. Metadata includes job, mode, count and model CRC. Existing ordered 1,536-byte base64 ASSET_READ/chunk+whole CRC/cancel/expiry rules apply. Client validates model/job/count/trace lengths, then compares all layers with the selected local model. Cancellation, disconnect or errors never substitute desktop inference. Status median uses the newest up to 64 algorithm durations; worst/total are since activation, separate from transport/worker-scheduling time. Model activation is global to the trusted owner role, while submitted jobs/views are session-owned.
