# Image AI Studio

Image AI is a managed embedded coordination service plus a native Windows text-to-image terminal. ESP32 owns four compact job records. ComfyUI and the Windows GPU run diffusion, CLIP and VAE; complete workflows, prompts, weights and PNGs stay on Windows.

## Use

Run START_ESP_OS.bat, connect the ESP32, open Image AI → Backend / workflow and Probe the manually started local ComfyUI. The application never installs or starts a backend automatically. Select an enumerated safetensors checkpoint, euler/normal, 256×256, batch 1, eight steps and CFG 5 as the validated initial preset. Set prompts/seed and Generate through ESP32. Other pages and telemetry remain available during generation.

Generation performs checked device creation before a single backend POST. Actual prompt IDs, sampler events, history, output dimensions and SHA-256 determine completion. Sampler steps are not overall progress. The Jobs page separates host elapsed time from backend event timestamps; these include backend work and are not pure GPU-kernel timings. There is no invented percentage when events are missing.

Add ESP32 job without submitting fills the bounded device queue. Run one selected queued job at a time, or Cancel selected queued job without submitting it. Terminal records occupy slots until explicitly released. The host history holds at most 128 entries. Jobs expire after a bounded TTL (desktop 600 seconds); there are no per-progress Flash writes.

## Recovery and ownership

Private host capability owner.txt binds one session/transport to the service. HELLO/disconnect interrupts live jobs; another session cannot mutate them without the matching capability. Reconcile uses the acknowledged backend UUID and actual history/queue without another POST. The host records an uncertain state before submission; an ambiguous POST is never automatically repeated. Explicit new retry creates a new identity and requires the user to review the old backend job first.

Restart clears the volatile ESP queue and changes its epoch. Host history remains. Stale job references are rejected before backend submission, even if an integer ID is reused. Stop/start also starts a new service epoch. No durable embedded job summary is implemented.

Queued cancellation is immediate on ESP32. Submitted/running cancellation first records a request, then requires actual backend confirmation. Pending queue deletion targets a single owned UUID. Running interruption is enabled only for the inspected local API/source combination; global interruption is disabled. Unrelated ComfyUI jobs and backend originals are preserved.

## Gallery and privacy

Gallery provides actual thumbnails, preview, Fit and 1:1 inspection, favorites, metadata, settings reproduction, PNG/JSON export, folder opening and confirmed local deletion. Reproduce restores settings without submitting. Full images remain on the host. Private userdata/image-ai contains owner capability, bounded atomic jobs.json and gallery copies. Prompt retention is visible and can be disabled; reproduction then requires settings to be supplied again. Exporting retained metadata includes its prompts. Gallery deletion verifies the owned copy hash and preserves ComfyUI's original output.

Only a reviewed typed text-to-image preset executes. Workflow import is inert review and rejects unknown/custom nodes; arbitrary imported graphs cannot run. Batch >1 and optional img2img/inpainting/LoRA/VAE overrides/upscaling/PixelForge transfer are unavailable. Host dimensions are 64–512 in multiples of eight; this bound is an estimate, not a VRAM guarantee. Only 256×256 was generation-tested.

## Modules and validation

firmware/core/image_ai.* holds the fixed queue and transition checks. desktop/comfy_bridge.py implements bounded loopback HTTP and built-in workflow construction; image_jobs.py handles ownership, uncertain journaling and reconciliation; image_ai_page.py provides the native page and a QThread backend worker. All USB/TCP calls relay through the existing serial worker with finite deadlines.

Close other serial clients for physical suites. Use fresh labels:

```powershell
.\.venv\Scripts\python.exe tools/validate_image_ai.py --label fresh06
.\.venv\Scripts\python.exe tools/validate_image_ai_edges.py --label edges06
.\.venv\Scripts\python.exe tools/validate_image_generation.py --label real06 --checkpoint illustriousXL11_v11.safetensors
```

The first suite uses 100 deterministic backend fixtures on the actual board. The second temporarily joins the owner AP and performs real owned GPU cancellation/reconciliation. The third performs one actual generation. `tools/validate_image_recovery.py --label recover06` intentionally exits its bridge subprocess after backend acknowledgment, then starts another interpreter to reconnect and reconcile the same actual job. Do not confuse fixture events with diffusion. See PHASE_0.6_REPORT.md for selected evidence and unexecuted limits.
