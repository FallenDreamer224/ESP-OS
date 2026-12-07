# Local ComfyUI integration

The installed Comfy Desktop installation was located through its existing metadata, then verified from comfyui_version.py and server.py: ComfyUI 0.36.0, PyTorch 2.12.1+cu130, CUDA enabled, NVIDIA RTX 3050 Laptop 4096 MiB, driver 621.47. Existing .venv Python works; the standalone bootstrap runtime lacked torch. No dependency/model downloads, upgrades, custom-node installation or existing model/workflow/settings edits occurred.

The code lives in the existing Comfy-Desktop installation under the user's Local AppData. Checkpoints are read from the existing Documents/AI/checkpoints directory through a separate ESP OS model-paths YAML. Discovered: illustriousXL11_v11.safetensors and noobaiXLNAIXL_epsilonPred11Version.safetensors. No SD1.5 checkpoint was found; noobai is discovery-only. File presence does not certify compatibility. Existing workflow files were not executed or modified.

The validation server binds 127.0.0.1:8188 with --lowvram --disable-all-custom-nodes --disable-auto-launch, using its existing .venv. Isolated input/output/user directories are in this chat's writable work/backend06 folder; the first isolated ESP-OS output location caused a real SaveImage FileNotFoundError. That failed run is retained. Switching only the validation server's separate directories fixed SaveImage and SQLite initialization. No user's output was deleted. Production desktop launch does not start or configure ComfyUI.

## API and safety

Installed source was inspected alongside the [official local routes documentation](https://docs.comfy.org/development/comfyui-server/comms_routes). GET /system_stats and six /object_info routes supply model/sampler/scheduler and checkpoint CLIP/VAE connectivity. POST /prompt submits once, WebSocket /ws emits actual matching sampler events, GET /history/<UUID> and /queue determine state, and GET /view retrieves checked PNGs. CheckpointLoaderSimple, CLIPTextEncode, EmptyLatentImage, KSampler, VAEDecode and SaveImage are the only executable preset node types.

Only explicit loopback HTTP origins are accepted; localhost is canonicalized. Remote DNS/IP, credentials, extra paths/query/fragment, redirects and environment proxies are rejected. JSON is bounded to 8 MiB, PNG to 16 MiB and 4096² decoded pixels, imported review documents to 64 KiB. Finite connect/read timeouts and a bounded generation deadline surface errors without automatic mutation resend. Network device transport retains its independent authentication; local TCP has no TLS. No host remote control or public listener is introduced.

Cancellation uses /queue delete:[owned UUID]. Running /interrupt contains prompt_id only after validating the inspected version and local server.py source SHA-256 recorded in data/phase06/environment.json. Unverified backends disable running interruption. Never fall back to a bodyless/global interrupt. This is a conservative local compatibility gate, not remote attestation.

## Tested configuration and limits

illustriousXL11_v11, 256×256, batch 1, eight steps, CFG 5, euler/normal, seeds 42/43/45 completed actual generation. The low-resolution/eight-step images are integration samples with limited visual quality, not a quality benchmark. Seed 44 with 100 requested steps was intentionally cancelled after actual sampler progress. SDXL at its normal resolution may exceed this GPU's memory; the UI cap of 512 is conservative and unbenchmarked. Additional models, large resolutions/batches, custom nodes, LoRA/VAE overrides and optional image modes were not validated.

Backend execution errors, failed JSON/HTTP/WS communication and missing outputs leave explicit failed/interrupted/uncertain state. CUDA OOM was not deliberately forced. GPU samples are total-device memory/utilization at approximately one-second intervals, including unrelated desktop consumers; they are not isolated process allocation or a certified peak. Source-pinned cancellation needs re-verification after a ComfyUI upgrade.
