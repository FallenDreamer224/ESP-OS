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

Bit assignments: Compute=1, WiFi=2, Bluetooth=4, Filesystem=8, USB=16, Network=32, Vault=64. The core owns Filesystem and USB. Applications cannot claim these exclusively or close the primary recovery channel. Compute demos share an exclusive Compute claim; Wi-Fi owns Wifi/Network. Bluetooth requests are rejected in production because the stack is omitted. The separate diagnostic target retains physical Bluetooth diagnostics.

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

Read RESOURCE_BUDGET.md before considering a migration. Phase 0.3 keeps the exact original CSV and data offsets because optimization provides sufficient measured headroom. No format or migration is performed. Diagnostic sources and artifacts remain a separate recovery/testing target. There is no OTA updater, rollback guarantee, or independently bootable recovery slot. ROM serial upload is the recovery mechanism.

Reference: [ESP-IDF task watchdog](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/system/wdts.html). Physical watchdog evidence, rather than the reference documentation alone, determines the report's result.
