# ESP OS Phase 0.3 validation report

Validation date: 2026-12-06 (America/Mexico_City). Project: C:\Users\yev\Documents\ESP-OS. Baseline commit: 039cf8e. Hardware: physical ESP32-D0WD-V3 rev 3.1, dual-core 240 MHz, 4 MiB Flash, no PSRAM, CH340 automatically detected as COM5.

## Outcome

FileVault is implemented and installed as the first working end-user application. The native Windows desktop performs real USB/authenticated TCP transfers, file/folder operations, streaming verification, cancellation, backup/restore previews and local text/image previews. Independent network credentials rotate over trusted USB. The original partition layout, Phase 0.1/0.2 evidence/configuration and diagnostic recovery target remain preserved. Core and FileVault are running with the native desktop connected over USB at final readiness capture.

No package upgrade, external hardware, paid cloud, filesystem format, whole-chip erase, eFuse/security setting change, Bluetooth initialization or firmware-installation service was introduced.

## Executed tests

All references below are relative to data/phase03. Negative-command tests pass only when the expected rejection occurred on actual hardware. Host pytest is distinguished from hardware/GUI tests.

| Group | Passed | Failed | Skipped | Blocked | Evidence |
| --- | ---: | ---: | ---: | ---: | --- |
| Host pytest | 31 | 0 | 0 | 0 | `host-tests.xml` |
| Core regression | 488 | 0 | 0 | 0 | `core-regression/hardware.json` |
| FileVault acceptance | 302 | 0 | 0 | 0 | `filevault.json` |
| Final Wi-Fi/TCP | 76 | 0 | 0 | 0 | `wireless.json` |
| Final USB | 8 | 0 | 0 | 0 | `final-usb.json` |
| Live desktop worker | 11 | 0 | 0 | 0 | `desktop.json` |
| Desktop TCP and reconnect | 13 | 0 | 0 | 0 | `desktop-wireless.json` |
| Final backup/restore preflight | 6 | 0 | 0 | 0 | `final-backup.json` |
| Physical filesystem inspection | 2 | 0 | 0 | 0 | `filesystem.json` |
| Physical application verification | 1 | 0 | 0 | 0 | `flash-verification.json` |
| Cold power loss | 2 | 0 | 0 | 0 | `power-cycle.json` |
| Preservation audit | 3 | 0 | 0 | 0 | `preservation.json` |
| Final connected readiness | 3 | 0 | 0 | 0 | `final-readiness.json` |

Automated total: **946 passed, 0 failed, 0 skipped, 0 blocked** within these executed suites. Native session records independently validate 5 upload/preview/navigation SHA/path outcomes; Computer Use observations confirm the actual native dialog, text preview, gradient image preview and folder breadcrumb. These are not counted again in the automated total. Three explicitly skipped optional/diagnostic coverage items are listed below.

The 488-assertion Core regression and 302-assertion FileVault suite ran on the earlier Phase 0.3 acceptance build before final network auth/output hardening. FileVault logic was unchanged afterward. Final-binary USB (8 assertions), Wi-Fi (76), GUI (11), raw filesystem, Flash digest, cold-power and readiness checks followed. filevault-tested-build.json and artifacts.json document provenance; do not describe every earlier assertion as executed against the final hash.

Core regression covers protocol bounds/version/arity, resource rejection, application start/stop cleanup, safe startup, NVS persistence, watchdog reset/recovery, 30 lifecycle cycles and a 180.415-second soak. The separate Phase 0.1 Bluetooth/RF firmware was not reinstalled; preserved evidence and its host tests remain valid historical coverage, not new RF execution.

FileVault acceptance covers 50 mixed lifecycle cycles (0, 1, 63, 64, 65, 127 and 1024 B), binary hashes, nested directories, duplicates, nonempty directories, invalid/protected/traversal/percent paths, malformed transfer headers, wrong IDs/length/order/CRC/hash, active-transfer conflicts, cancellation, USB close/reopen, 15-second inactivity expiry, restart staging cleanup, quota/max-size limits, 96 KiB upload/download, nearly full storage and insufficient-space rejection, backup verification/restoration and corrupted-archive rejection. Additional final USB checks cover paginated enumeration of 10 directories and a rejected moved subtree exceeding depth limits.

USB sustained validation lasted 120.389 seconds with 178 transfers; final Wi-Fi stability lasted 60.287 seconds with 54 verified upload/download cycles. The FileVault suite recorded 213,440 explicitly tracked committed upload payload bytes; this counter excludes backup restore, other suites, staging and metadata. It is not a Flash wear or erase-cycle measurement.

Desktop live acceptance used a real PySide6 window/worker and physical device: upload, cancellation preserving the old file, download SHA, verified backup, progress queue, transport-switch cancellation, cleared offline telemetry and reconnect. It ran 10.821 seconds with 542 GUI heartbeat ticks; maximum 100 ms probe interval after startup was 120.7 ms. No mocked data was used for this acceptance test. Native Windows input separately uploaded two deterministic fixtures through the actual multi-file dialog and opened downloaded text/PNG previews. OS drag/drop and every destructive modal were not individually exercised through Computer Use; implementation and automated file-operation coverage are separate claims.

A separate real desktop TCP test authenticated after USB provisioning, transferred and verified a deterministic file, observed actual queue progress, checked event-loop responsiveness, stopped/restarted the AP over USB and verified automatic TCP reconnection without a new connect command. USB-only provisioning was rejected over TCP, the original Windows Wi-Fi connection was restored and Wi-Fi was stopped afterward. Desktop-wireless evidence is separate from direct protocol-client Wi-Fi measurements.

## Physical power-loss and recovery

The user unplugged USB for at least 10 seconds and reconnected during a staged replacement. Port absence was observed; boot count changed 30 to 31, reset reason was 1 (cold power), safe mode was false, and the original 1,024-byte file retained SHA-256 `56449943d67692d1f639471a79675e5e501690a7f311c1848d407c44543b3082`. 320 bytes had been acknowledged into the replacement stage. The stage was cleared, settings/independent credentials persisted and the desktop reconnected. The 68.021-second recorded reconnect/verification interval includes host detection/retry and is not a precise electrical outage measurement. This validates interruption during staging, not every possible power-loss instant inside the rename/Flash hardware operation.

Read-only extraction of the physical LittleFS image confirmed diagnostic.txt still matches the Phase 0.1 token and core-state.txt remains Phase02Persist. Esptool verified the final app image digest at 0x10000. USB ROM recovery and the previous component binaries/checksums remain available; no whole-layout migration/rollback is claimed.

## Actual memory and Flash baseline

| Measurement | Bytes |
| --- | ---: |
| Linked firmware | 1,054,288 |
| Increase over Phase 0.2 | 14,924 |
| App binary including image overhead | 1,054,448 |
| Remaining linked app capacity | 846,256 |
| Static globals / increase | 54,280 / 840 |
| Runtime heap pool | 333,648 |
| Idle free heap | 282,924 |
| FileVault active/warm | 282,600 |
| FileVault + AP, no TCP client | 225,752 |
| FileVault + AP + Pulse | 217,680 |
| Sampled USB transfer free-heap minimum | 276,964 |
| Sampled Wi-Fi transfer free-heap minimum | 213,500 |
| Historical heap minimum after TCP stress | 164,600 |
| Final warm radio-off connected heap | 263,156 |
| Smallest sampled contiguous free block | 110,580 |
| Smallest final USB/TCP loop stack watermark | 3,568 |

The two fixed scratch buffers are 256 B for file/hash I/O and 256 B for batched socket output; each protocol chunk carries at most 64 B. No uploaded/downloaded file is allocated whole in RAM. SHA-256 uses the already installed Core Hash library; no embedded dependency was added. Heap integrity remained true. Ten warm USB samples were all 282,600 B. The active FileVault service adds no task; Wi-Fi creates SDK tasks. After Wi-Fi shutdown, observed heap remained about 19 KiB below the fresh FileVault baseline and task count remained 10 instead of 7; the final radio-off connected snapshot records this warm state. A cold restart returned to the fresh idle baseline. This is a measured retention cost, not proof of a progressive leak or complete radio-off memory reclamation. No indefinite leak-free/lifetime claim is inferred from this bounded soak.

Resource floor 65,536 B, contiguous margin 32,768 B and allowance 6,144 B are preserved. RESOURCE_BUDGET.md and baseline.json distinguish static/linker memory, runtime free heap, historical minimum and contiguous limits.

## Measured throughput

Each benchmark transferred deterministic 65,536-byte content with SHA-256 verification. Timings include protocol acknowledgment, CRC/SHA, storage, host serial/network and sampled USB telemetry overhead; they are not raw link-rate estimates.

| Transport | Direction | Payload B | Seconds | B/s |
| --- | --- | ---: | ---: | ---: |
| USB | upload | 65,536 | 26.826 | 2443.0 |
| USB | download | 65,536 | 30.269 | 2165.1 |
| TCP | upload | 65,536 | 17.334 | 3780.8 |
| TCP | download | 65,536 | 12.510 | 5238.8 |

The earlier 96 KiB maximum-file USB acceptance measured 2,410.7 B/s upload and 2,118.4 B/s download. Results vary with host scheduling, AP conditions and metadata; the bounded hex/stop-and-wait protocol favors simplicity and low memory over bulk throughput.

## Storage decision and endurance

Retain dual 1,900,544-byte app slots, NVS 0x9000/20,480 B, OTA metadata 0xe000/8,192 B, app0 0x10000, app1 0x1e0000, LittleFS 0x3b0000/262,144 B and core dump 0x3f0000/65,536 B. The partition CSV is unchanged. Storage alternatives and exact offsets/capacities are compared in STORAGE_DECISION_0.3.md; none was migrated.

FileVault virtual / is isolated inside physical /vault. Max file 98,304 B, configurable logical quota 4,096-196,608 B, 64 entries, depth four, bounded ASCII paths, 24,576 B actual-free staging reserve. Near-full allocated usage reached 233,472/262,144 B; overflow was rejected without damaging valid files. Directory metadata and simultaneous old/staged copies make quota different from guaranteed usable payload capacity.

Uploads stage, verify byte count and SHA by independent readback, then rename. Disconnect/cancel/timeout/boot removes only the stage. Mount failure never autoformats. Backups verify schema/protocol, paths, parents, sizes, hashes, duplicates, unexpected/missing entries and capacity before restore preview/confirmation. Per-file replacement is atomic; multi-file restore is not a whole-batch transaction. Raw NVS/LittleFS preinstall backups remain local/ignored; NVS contains secrets. FileVault archives omit NVS/system data.

Progress, logs and telemetry stay in RAM; no per-chunk NVS writes. Settings persist only on explicit changes; boot counter/markers retain their known per-boot cost. Payload totals do not establish erase counts or Flash lifetime. Full migration/restore procedures require separate future physical validation before changing layout.

## Security decisions and skipped coverage

USB remains trusted provisioning/recovery. AP password and TCP bearer token are independently generated 32-hex-character values and rotate together in one NVS record with Wi-Fi stopped. Secrets are masked in volatile desktop controls, redacted from ordinary logs/evidence and not saved by the desktop. NVS is unencrypted; no eFuse/Flash-security change was made. WPA2 protects the link, but there is **no TLS/application encryption**. Use only owner-controlled trusted local AP networks; do not expose this port to the Internet. Auth is one owner role, not multi-user authorization.

TCP has one client, a 5-second authentication deadline, three failed complete-auth-request limit, 15-second idle timeout, bounded framing and one dispatch per loop. The final output path uses 256 B batching and a 200 ms nonblocking write deadline/4096 B response guard. Fragmented AUTH and a stalled reader were physically exercised without watchdog reset. Source restrictions and trust boundaries are detailed in WIRELESS_SERVICES.md.

Skipped: optional station mode (LAN provisioning/exposure/coexistence not implemented), TLS (certificate/pinning/handshake/stack/recovery budget untested), and reinstalling the Phase 0.1 Bluetooth/RF matrix. These are not successful tests. No unresolved required failure/block remains in the executed final suites. Cross-machine driver coverage, long-term endurance, rename-instant power injection and whole-layout migration are outside the measured coverage.

## Issues found and corrected

The first near-full test assumed payload capacity without metadata; it was corrected to derive the fill from actual allocated free space. A TCP quota test expected USB-only rejection while a transfer was busy; the existing busy guard correctly took precedence, so the role test moved to idle state. Initial evidence is retained in initial-* files.

Review found fragmented authentication was being counted by receive event; it now counts complete failed authentication requests. A non-reading TCP peer could block output too long. Nonblocking output/total deadline was added; the first byte-at-a-time variant caused a sustained TCP disconnect and was replaced with bounded 256 B batching. The complete final 76-assertion Wi-Fi rerun passed. A subsequent test restart encountered its own leftover fixture; the runner now verifies its known SHA before cleaning that fixture. before-buffer-*, before-resume-* and wireless-before-deadline.* preserve intermediate results; they are not silently counted as final successes.

Final backup preflight review added union entry-count admission, early directory/file conflict checks and a conservative directory-metadata allowance. Three focused host regressions cover these cases, and final-backup.json records physical backup/preview/restore/hash validation with the updated host client. The desktop private-address guard was also made explicitly IPv4, matching its documented transport policy.

## Implementation/files and next phase

Firmware: vault.cpp/.h, wireless.cpp/.h, managed registry/resource adapters, session-aware bounded protocol, stage cleanup and safe socket writes. Desktop: filevault.py streaming/archive client, services_worker.py USB/TCP/generation/cancel management, vault_page.py browser/queue/previews, wireless_page.py provisioning/configuration/rotation, dashboard/log export integration. Tools: filevault_cli.py, physical FileVault/TCP/GUI/power/final USB checks, Phase 0.3 Core regression clone, read-only Flash inspection and this evidence summarizer. Build scripts remain reproducible against the preserved environment; compiler-cache reuse is restricted to the task-owned temporary build directory.

Documentation: README.md, AGENTS.md, FILEVAULT.md, WIRELESS_SERVICES.md, STORAGE_DECISION_0.3.md, PROTOCOL.md, CORE_ARCHITECTURE.md, RESOURCE_BUDGET.md, ROADMAP.md and this report. Recovery component hashes and raw/structured evidence are included. Earlier phase evidence/reports remain byte-preserved.

For Phase 0.4, define Neural Lab's tensor/arena/stack budget using the measured contiguous headroom, first with tiny deterministic inference fixtures. Continue FileVault connection/endurance hardening and evaluate TLS/station mode before wider LAN use. Reconsider partitions only when real assets exceed current limits and verified migration/restoration is physically tested. Keep all eight planned applications; Firmware Hub installation remains Phase 0.8. No other future application is presented as implemented.
