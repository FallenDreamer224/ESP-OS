# Studio 2.0 integration

Existing managed PixelForge worker remains authoritative for procedural pixels. `pixel_geometry` adds bounded fixed semantic recipes and per-sample projected/depth visibility; `pixel_surface` adds selected new-kind-only relief/layering. PF11 rendering remains separate. No new MCU task, partition, normal/depth framebuffer or arbitrary native execution.

`PIX_CVIEW` reuses session-owned immutable views, selects bounded RLE8-v1 only when smaller, and preserves raw compatibility. `desktop/advanced.py` validates before allocation, checks encoded/decoded CRCs and assembles global crops. New `pixel_document`, `pixel_editor_page`, `pixel_descriptors`, `pixel_design_page`, `pixel_quality` and `pixel_transfer` modules separate Windows editing/planning/diagnostics from generation. Existing ServicesWorker owns serial exclusively; Firmware Hub/Remote PC safeguards remain.

See [the report](PHASE_2.0_REPORT.md) and linked module guides. Earlier architecture notes below are historical where version/status wording differs.

# Phase 0.5 architecture additions

Neural Lab uses Neural=512, a managed 4,096-byte-stack worker, static mutex and one preallocated model/input/dual-activation/trace arena. studio.cpp dispatches its lifecycle and authenticated neural commands, and cancels session-owned work on HELLO/disconnect. The existing floor/block/task and extra radio reserves also apply to Neural admission. Models are validated before an atomic in-RAM candidate swap; no arbitrary executable graph is loaded. BIOSIM rule behavior remains unchanged; optional neural genes append 56 bytes per bounded organism slot, using fixed policy scratch in the Bio worker, not Neural Lab's live arena.

Desktop neural_model.py owns independent scalar FP32/exact integer reference and NN05 codec; neural_training.py owns bounded datasets/NumPy backprop; neural_client.py owns physical transfers/tensor checks; neural_page.py owns the six-tab interface and cancellable local QThread work. Device I/O remains in the existing worker with generation/job ownership. Local reference modes never replace disconnected hardware. See NEURAL_LAB.md, NEURAL_MODEL_FORMAT.md, NEURAL_BIOSIM.md and PHASE_0.5_REPORT.md.

---

# Phase 0.4 architecture additions

BioSim (Bio=128) and PixelForge (Pixel=256) are independent trusted static managed apps. applications.cpp owns each worker's task, completion semaphore, initial arena and lifecycle. Each creative worker uses a 4,096-byte stack, priority 1, measured observed CPU core and a one-tick yield; the manager handles watchdog registration/cleanup. BioSim defaults to core 0; PixelForge defaults to core 1. Placement is configurable only while stopped. The physical comparison co-locates these workers on core 0 versus splitting them across 0/1; it is not a unicore SDK build or a parallel BioSim algorithm.

biosim.cpp owns one packed world/fixed organism arena and a static mutex. pixelforge.cpp owns two indexed buffers and a static mutex. Workers never perform transport or Flash I/O. Core requests copy statistics/immutable snapshots while locked, then unlock before CRC calculation or serial/TCP output, so a slow reader does not hold the simulation lock. Save/load pauses the world and validates a candidate before swap. The host does not run either primary algorithm.

studio.cpp/.h supplies bounded CSV parsing, CRC, allocation, session-owned immutable RAM views and lifecycle dispatch. One view at a time is limited by the same free-heap/contiguous checks, ordered chunks, per-chunk/whole CRC, 15-second expiry and cancellation. HELLO, disconnect, safe shutdown and restart release the old view. Full/delta BioSim grids plus compact organism tuples and indexed PixelForge images use 1,536-byte base64 payloads inside the original 4,096-byte response limit; FileVault's 64-byte transfer protocol remains supported unchanged.

Creative resizing allocates a checked candidate before releasing the old arena; a request can be rejected even when the final target alone would fit. Default floor 65,536, contiguous margin 32,768 and task allowance 6,144 bytes remain. Additional measured Wi-Fi transient headroom is 57,344 bytes on Wi-Fi admission while engines are active and 49,152 bytes on creative admission/allocation while Wi-Fi is active. A failed admission preserves the old valid state. This remains cooperative resource policy, not memory isolation.

vaultWriteUser and vaultOpenUser reuse FileVault's protected virtual paths, busy guards, quota/size/entry/free-space rules and staging. Saves verify full SHA-256 by readback before atomic rename, with explicit replacement. Versioned BioSim files include PRNG/counters/traits; timing is excluded from deterministic state. PixelForge files preserve parameters, palette, index data and integrity. See BIOSIM.md, PIXELFORGE.md and PROTOCOL.md for wire/layout details.

Desktop studio.py configures/transfers/validates and exports results without simulation/art generation. studio_widgets.py renders device data; biosim_page.py and pixelforge_page.py provide native controls. services_worker.py serializes all I/O off the GUI thread with finite deadlines, generation-tagged jobs, direct cancellation and stale-work rejection. BioSim history is bounded to 240 samples; image history is 32 entries, favorites 64 and batch size 100. Offline/stopped views explicitly label cached state. Preview conversion, PNG encoding and sprite-sheet assembly are PC work; the underlying pixels/world are device results.

Neural Lab and the other five unavailable standalone apps remain registered. Phase 0.5 preparation adds documentation only. Read PHASE_0.4_REPORT.md for physical acceptance and limitations.

---

# Phase 0.3 architecture additions

FileVault adds vault.cpp/vault.h as a managed service adapter with Vault=64 ownership, a bounded global transfer, protected virtual paths, streaming SHA-256/CRC checks, staged commits and boot/disconnect cleanup. The physical filesystem remains Core-owned; FileVault borrows access only inside /vault. No task is allocated for this service; it runs bounded operations in the Core loop and feeds/yields during streaming hash reads. Its manifest declares a 2 KB service budget; actual allocations are measured separately.

wireless.cpp/wireless.h add AP configuration/info and USB-only independent credential rotation. network.cpp binds one authenticated client to the shared dispatcher and cleans its transfer before replacing a session. Bluetooth remains omitted.

The desktop adds filevault.py (streaming transfers and verified archive workflow), services_worker.py (USB/TCP management, bounded jobs, connection generations and direct cancellation), vault_page.py (native file browser/queue/previews) and wireless_page.py (provisioning/configuration/rotation). The original worker API remains compatible. Completed UI job history is bounded; queued work is rejected if full, and stale connection-generation work cannot affect a new connection.

See FILEVAULT.md, WIRELESS_SERVICES.md, STORAGE_DECISION_0.3.md and the current PROTOCOL.md for exact policies. The Core foundation below remains part of the current implementation.

---

## Core foundation

ESP OS runs on the Arduino ESP32 Core's FreeRTOS kernel. It does not replace the scheduler or provide process isolation.

## Embedded modules

| File | Responsibility |
| --- | --- |
| core.ino | Arduino setup/loop entry points |
| os.h | Bounded types, manifests, resource contract and module interfaces |
| system.cpp | Boot/configuration/NVS, non-formatting filesystem, telemetry, bounded logs/events, watchdog and main dispatch loop |
| applications.cpp | Static registry, admission, application state machine, owned arena/task/semaphore cleanup |
| protocol.cpp | Input validation, negotiation, structured errors, transport-independent command dispatch |
| network.cpp | Explicitly activated WPA2 AP, bounded authenticated TCP session |

Registry entries declare a unique ID, display name, availability, arena/budget requirement, and resource/capability bitmask. Pulse and Counter are lightweight task/arena demonstrations. Fault Demo reports a deliberate cooperative failure and releases its owned resources; Oversize Demo demonstrates pre-allocation rejection. Wi-Fi uses a service adapter instead of a demo worker. Future modules extend the registry and module adapters; no native binary loading occurs.

States are stopped → starting → running → stopping → stopped, with failed for initialization/cooperative runtime errors. Duplicate start, invalid stop, absent ID, unavailable feature and incompatible ownership return distinct errors. Each admitted task-backed app owns a heap arena, a FreeRTOS task, and a completion semaphore. The owner is retained on a stop timeout; the system enters safe mode rather than freeing potentially live memory. Graceful restart remains the recovery route.

## Resource policy

Bit assignments: Compute=1, WiFi=2, Bluetooth=4, Filesystem=8, USB=16, Network=32, Vault=64, Bio=128, Pixel=256. The core owns Filesystem and USB. Applications cannot claim these exclusively or close the primary recovery channel. Compute demos share an exclusive Compute claim; Wi-Fi owns Wifi/Network. Bluetooth requests are rejected in production because the stack is omitted. The separate diagnostic target retains physical Bluetooth diagnostics.

Before initialization, admission checks ownership, current free heap minus requested budget and 6144 bytes of task/allocator allowance, configured free-heap floor, and largest contiguous block. Defaults are 64 KB free and 32 KB contiguous. Resource masks provide declared capability ownership, not a security sandbox. Trusted static modules must use the manager and honor their budgets.

The event queue is statically allocated for 16 uint32 events, with zero-wait producer sends and up to four dispatches per loop. Excess heartbeats may be dropped rather than growing memory. Logs retain 24 fixed-size 72-character entries; retrieval returns the newest 12. Registry storage is fixed; no unbounded embedded containers or external JSON library are used. Settings/FS APIs internally allocate bounded, short-lived Core library objects.

## Boot, watchdog and safe mode

Core settings use a separate `esp-os-core` NVS namespace. Boot count, label, margins, network key and explicit safe-mode setting persist. A boot-in-progress marker detects an incomplete startup. A previous watchdog/panic reset, failed filesystem mount, failed watchdog setup or requested safe mode prevents application activation. Apps never auto-start at boot. USB telemetry/configuration/log commands remain available in safe mode; clearing safe mode requires USB and a mounted filesystem.

The task watchdog is configured for four seconds with panic reset; the main loop and demo workers subscribe and feed it. Workers unsubscribe before exit. `WDT_TEST CONFIRM` deliberately stops feeding the loop while yielding, so the watchdog's actual reset path can be tested. NVS boot markers are useful during development but require a production endurance policy.

Cooperative application failures are contained. Native memory corruption or a non-cooperative kernel-level failure can still reset the entire ESP32: there is no MPU-backed application isolation. Safe startup and ROM USB recovery address this limitation; they do not make arbitrary native code safe.

## Desktop

`desktop/protocol.py` owns versioned requests and Serial/TCP transport adapters. `desktop/worker.py` owns all device I/O in a QThread with a 32-entry command queue, one-second live polls, finite deadlines, and two-second reconnect attempts. Signals deliver telemetry, app lists, logs and errors to the GUI thread. `desktop/main.py` provides the native dark interface, dashboard, live heap plot, application controls, logs, terminal, NVS settings and diagnostics. Planned application pages explicitly say not implemented. No mock data source is connected to the dashboard.

The UI clears live cards when disconnected. Widget unit tests use a labelled test worker and are reported separately from the real-device desktop/event-loop test. The connection chooser handles CH340 port discovery and refuses ambiguous automatic selection. A manually selected port remains fixed; choose Auto-detect to follow a changed port automatically.

## Partition and recovery policy

Read RESOURCE_BUDGET.md before considering a migration. Phase 0.4 keeps the exact original CSV and data offsets because optimization provides sufficient measured headroom. No format or migration is performed. Diagnostic sources and artifacts remain a separate recovery/testing target. There is no OTA updater, rollback guarantee, or independently bootable recovery slot. ROM serial upload is the recovery mechanism.

Reference: [ESP-IDF task watchdog](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/system/wdts.html). Physical watchdog evidence, rather than the reference documentation alone, determines the report's result.

## Phase 0.6 Image AI

ImageAI=1024 is a managed creative worker resource using a fixed placement-new arena and mutex-protected four-record queue. No full image/workflow or progress persistence enters device storage. Disconnect/HELLO interrupts live jobs and releases session binding; capability/epoch/reference checks govern explicit reconciliation. See IMAGE_AI.md for transitions and failure semantics.

The desktop separates bounded Comfy HTTP/workflow building, persistent coordination and native view modules. Backend QThread requests device operations through an event relay to the existing serial worker; the Qt event loop never waits for network/device responses. Host output storage is independent of FileVault. Other app identities/lifecycle, authentication, framing and margins remain intact.


## Phase 0.7 extension

Remote PC is a managed app owning Remote=2048, a 6,144-byte arena and 4,096-byte core-0 worker stack. Its compact 1,752-byte state/queue fits the arena alongside bounded HTTP buffers. Static HTML/CSS/JS are in program Flash, generated from remote_web before Core builds. A bounded AP-only HTTP parser and one authenticated WebSocket share four total sockets on port 7342 and dispatch checked actions into eight fixed slots. Stream TX reuses the fixed HTTP arena; USB RP commands and negotiated ACK-before-next RP_TICK provide the independent trusted host channel. The laptop remains on ordinary Internet/USB while only the phone joins the AP. No Bluetooth or partition change.

Windows adds independent grammar/target/permission enforcement, volatile local consent, a serialized input thread and independent contact watchdog. A visible release-only child guard handles held-control cleanup after abrupt parent exit; private pipe only, no listener/persistence. ServicesWorker remains the sole device-I/O worker and services short leases between requests. Storage mutations explicitly revoke before commit latency. The controller token never reaches generic TCP authorization, and starting services never enables control. See REMOTE_PC.md and REMOTE_PC_SECURITY.md for the trust model and finite bounds.

## Phase 0.8 Firmware Hub

Native Firmware Hub is implemented in desktop/firmware_hub.py and firmware_hub_page.py with serialized ServicesWorker ownership. No network firmware command or embedded resource allocation was added; repair071b/Protocol1 and partition map remain unchanged. Read docs/FIRMWARE_HUB.md (or FIRMWARE_HUB.md from docs) and PHASE_0.8_REPORT.md for the current IN PROGRESS physical acceptance status. Owner authorizes this phase despite outstanding Remote PC coverage tracked for Phase1.0; existing Phase0.7 release gates remain enforced.
