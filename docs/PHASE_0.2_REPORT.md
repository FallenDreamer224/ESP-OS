# ESP OS — Phase 0.2 report

Report generated from local evidence at 2026-12-07T00:34:24.130810+00:00 (UTC).

## Implemented outcome

A separate ESP OS Core production target runs on the physical ESP32 and FreeRTOS. The native PySide6 desktop communicates through the versioned USB protocol. Static application manifests/lifecycle, resource admission, owned task/arena cleanup, bounded events/logs, NVS settings, LittleFS checks, safe startup and watchdog integration are implemented. Wi-Fi starts only on demand and exposes an authenticated local TCP version of the same protocol. Planned end-user applications remain unavailable.

| Evidence group | Passed | Failed | Skipped | Blocked |
| --- | ---: | ---: | ---: | ---: |
| Core hardware | 490 | 0 | 0 | 0 |
| Authenticated Wi-Fi | 14 | 0 | 0 | 0 |
| Live desktop | 7 | 0 | 0 | 0 |
| Flash filesystem | 2 | 0 | 0 | 0 |
| Power cycle | 1 | 0 | 0 | 0 |
| Final desktop readiness | 1 | 0 | 0 | 0 |

Host regressions: see `data/phase02/host-tests.xml` (existing diagnostic protocol tests plus production client and desktop widget tests). Unit tests use labelled test transports/workers; the hardware, TCP and live desktop evidence are physical. Counts include repeated assertions and must not be read as distinct certified capabilities.

## Actual build and memory comparison

Final linked production firmware: **1,039,364 bytes**, versus 1,708,964 in Phase 0.1: reduction **669,600 bytes (39.18%)**. Slot ceiling remains 1,900,544 bytes; remaining linked-image budget is 861,180 bytes. Flash image (with metadata) is 1,039,520 bytes. Static globals: 53,440 bytes versus 64,048 in the diagnostic build.

Final binary SHA-256: `88a1e5be1cc9321733d226ae46f6dc8c6bcaa4dcba682c6fed7179c81ac7a1af`.

Physical production idle free heap: **284,092 bytes**, largest block **110,580**, runtime heap pool **334,624**. Phase 0.1 radio-off free heap was about 201,112 bytes, a production gain of 82,980 free bytes. Omitted Bluetooth runtime reservations/host and diagnostic probes account for the major reduction; the firmware still links Wi-Fi for explicit activation.

| Mode/stage | Samples | Min free bytes | Max free bytes | Min largest block | Historical minimum |
| --- | ---: | ---: | ---: | ---: | ---: |
| idle_initial | 1 | 284,092 | 284,092 | 110,580 | 254,288 |
| active_pulse | 15 | 275,424 | 275,424 | 110,580 | 254,288 |
| stopped | 30 | 283,768 | 283,768 | 110,580 | 254,288 |
| active_counter | 15 | 271,200 | 271,200 | 110,580 | 254,288 |
| wifi_active | 5 | 226,724 | 226,788 | 110,580 | 226,012 |
| wifi_stopped | 5 | 264,192 | 264,192 | 110,580 | 226,012 |
| soak | 88 | 256,120 | 256,124 | 110,580 | 226,012 |
| before_restart | 1 | 264,192 | 264,192 | 110,580 | 226,012 |
| after_restart | 1 | 284,092 | 284,092 | 110,580 | 254,288 |
| after_watchdog | 1 | 284,092 | 284,092 | 110,580 | 254,288 |
| final_idle | 1 | 284,092 | 284,092 | 110,580 | 254,288 |

Historical minima are cumulative until reboot; a fresh post-restart idle minimum cannot erase the low watermark seen in an earlier active stage. Largest-block measurements constrain contiguous allocations. Admission budgets are conservative estimates, not allocator-enforced per-app quotas. Default margins are 65,536 free bytes plus task allowance and a 32,768-byte contiguous block.

## Executed physical coverage

The final hardware run requested 30 Pulse/Counter lifecycle cycles, five Wi-Fi lifecycle cycles and a soak; recorded soak duration: 181.46749180000188 seconds. It tests negotiation/version rejection, unknown/invalid/oversized frames, incomplete-frame timeout recovery, unavailable apps, invalid transitions, resource conflicts and oversize rejection, configurable margin rejection, task execution/watermarks, cleanup, contained application failure, safe-mode rejection, serial reconnection, NVS settings, filesystem checks, controlled restart and intentional watchdog reset/safe boot.

- **passed** — repeated_cleanup_stable: [283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768, 283768]
- **passed** — failed_application_contained:
- **passed** — restart_settings_filesystem:
- **passed** — physical_watchdog_and_safe_boot:
- **passed** — final_ready:

### Authenticated Wi-Fi

- **passed** — wifi_start:
- **passed** — temporary_profile_added:
- **passed** — unauthenticated_rejected:
- **passed** — wrong_token_rejected:
- **passed** — authenticated:
- **passed** — negotiated:
- **passed** — usb_only_secret:
- **passed** — transport_teardown_protected:
- **passed** — real_tcp_telemetry:
- **passed** — tcp_apps:
- **passed** — tcp_start:
- **passed** — tcp_stop:
- **passed** — original_network_restored:
- **passed** — wifi_stop:

### Live desktop

- **passed** — native_gui_hardware_connected:
- **passed** — application_started:
- **passed** — explicit_disconnect:
- **passed** — reconnection:
- **passed** — restart_reconnection:
- **passed** — live_measurements:
- **passed** — qt_event_loop_responsive:

### Flash filesystem

- **passed** — phase01_file_preserved:
- **passed** — core_persisted_file:

### Power cycle

- **passed** — physical_power_cycle_persistence_and_desktop_reconnect:

### Final desktop readiness

- **passed** — final_native_desktop_connected_core_ready:

Live native desktop event-loop timer: median 109.01 ms, max 121.15 ms; 891 20-ms heartbeat ticks over 17.82476400000087 seconds. Serial startup/commands/disconnect/reconnect/restart ran on the actual worker. This is a finite responsiveness check, not a hard real-time Windows guarantee.

## Architecture, partitions and recovery

- Production modules: boot/configuration/telemetry, static application manager, resource ownership, bounded dispatcher/logs, protocol and network adapter. See CORE_ARCHITECTURE.md and PROTOCOL.md.
- Bluetooth is omitted and unavailable in production; diagnostics retain BLE and Classic support. Wi-Fi and applications default off. No fabricated CPU utilization metric is present.
- The exact original partition CSV is retained: two 1,900,544-byte apps and 256 KB LittleFS. Production fits comfortably, so data migration would add risk without a present need. RESOURCE_BUDGET.md compares balanced two-slot and larger single-slot/storage alternatives.
- No migration, filesystem format, whole-chip erase or eFuse/security changes occurred. Bootloader/table/application sectors were written normally. Diagnostic images/sources, the Phase 0.1 report, and all Phase 0.1 evidence remain preserved.
- The readonly Flash filesystem inspection unpacks actual partition bytes, compares the old diagnostic file against Phase 0.1 recovery evidence, and verifies the core persisted file. A verified LittleFS image is retained in ignored backups/phase02.
- USB ROM bootloader recovery remains available. Diagnostic and core builds have separate upload commands. No OTA updater, OTA rollback or independent second-slot recovery app is claimed.

## Remaining limitations

- Eight future applications are placeholders, not working functionality. No unrestricted dynamic native loading, inference/simulation/image generation, file server, firmware installer or remote computer-control service is enabled.
- Application failure containment covers cooperative errors and cleanup. Native memory corruption can still crash the whole device; watchdog/safe mode are recovery tools, not process isolation.
- Only production Wi-Fi lifecycle is tested in this phase. Phase 0.1 Bluetooth evidence is preserved; no production Bluetooth support or new peer-radio throughput certification is claimed.
- Local TCP uses WPA2 and a random USB-provisioned token, not TLS. Key rotation, multi-client support and desktop network controls remain future work.
- Current fixed resources: 13 registry entries, 16 queued heartbeat events, 24 log entries with 12 returned, one TCP client, 192-byte input frames, and 4096-byte response cap. Excess heartbeat events may be dropped; no unbounded queue growth occurs.
- Watchdog, safe-start and desktop checks are finite tests, not proof of unattended long-term stability. Any blocked/pending power-cycle item above remains unfinished until actual user-assisted evidence is recorded.

## Files and Phase 0.3 recommendations

New firmware/core, desktop modules, build/upload/launch scripts, acceptance tools and tests accompany updated README, AGENTS, architecture/roadmap, PROTOCOL and RESOURCE_BUDGET documentation. Raw evidence and final baseline are in data/phase02. The original firmware/diagnostic and data/phase01 are unchanged.

Phase 0.3 should harden app/service interfaces and quotas, expand disconnect/TCP abuse/soak coverage, refine desktop settings/log/export behavior, add network-key rotation, define NVS write-endurance policy, and design verified backups/update/migration before choosing a new layout. Preserve all eight planned apps and the no-extra-hardware/local-service baseline.
