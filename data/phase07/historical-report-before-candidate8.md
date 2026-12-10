# ESP OS Phase 0.7 report — Remote PC

Validation date: December 8, 2026 (America/Mexico_City). Firmware 0.7.0, Protocol 1. Baseline commit `0e9bcc5adfe0ac929adbf99b4d0955008026e7d5`. The board is the actual ESP32 DevKit V1, ESP32-D0WD-V3 rev 3.1, two cores at 240 MHz, 4 MiB Flash, no PSRAM, CH340 automatically detected on COM5. The original Python/Arduino environment and dependencies remain unchanged.

## Repair in progress after actual iPhone observation

The user identified an iPhone 12 Pro, connected to the owner AP, and reported “Fetch is aborted” after initial successful Telemetry-only pairing. Phase closure is pending correction and a real phone retest. The earlier selected results below describe candidate 2, not the revised candidate currently being validated. No final Git commit/release has been made.

An actual idle-connection probe on candidate 2 observed 2,624.69 ms for a valid request behind three empty connections, exceeding the page's 2,000 ms request timeout. Candidate 3 reduced that case to 912.29 ms but a separate fresh connection still took 2,506.68 ms. Candidate 4 added explicit-length persistent HTTP; its physical test caught an 800 ms idle socket expiration after four valid replies, with no partial-request or send failure. Candidate 5 separates confirmed idle waiting from strict partial receive deadlines. Authorization/ACK/held-input deadlines remain unchanged. The Windows harness also needed a normal fresh Wi-Fi scan before connecting to an AP that had just appeared; existing network/security settings remain unchanged. Failed probe attempts are retained.

## Delivery state

The modular embedded Remote PC service is compiled, uploaded and executed. All four physical Flash components match their compiled digests. The native Windows agent provides fresh local approval, scoped mouse/Unicode keyboard input, media, presentation keys, approved application launching, numeric host telemetry, visible active indicators and independent STOP/release protection. A static mobile controller is served from program Flash. All earlier applications remain available and physically regressed.

**Actual mobile pairing passed; input validation is pending.** The user confirmed the phone connected. Native/physical evidence recorded 3 fresh approved Telemetry-only sessions with 35 samples where both controller and USB host were online. No OS input was accepted in those grants. Controller/grant expiration was observed afterward; the exact trigger is not assumed. The user is now performing the isolated Mouse/Keyboard test and has been asked for phone/browser details. These two mobile pairing observations remain separate from automated assertion totals. See data/phase07/mobile-progress.json.

## Selected executed results

| Suite | Passed | Failed | Skipped | Blocked |
| --- | ---: | ---: | ---: | ---: |
| embedded_protocol | 821 | 0 | 0 | 0 |
| HTTP_edges | 34 | 0 | 0 | 0 |
| Windows_input | 152 | 0 | 0 | 0 |
| abrupt_exit | 4 | 0 | 0 | 0 |
| physical_Flash | 5 | 0 | 0 | 0 |
| host | 162 | 0 | 0 | 0 |

These counts are assertions, including repeated checks, not unique requirements. `physical2` uses the actual board/AP/USB with deterministic host acknowledgment fixtures; it does not inject Windows input. `windows6` injects actual scoped Windows input through the actual board/AP/USB. `edges1` uses actual raw HTTP sockets. `guard1` deliberately exits its own visible fixture process while Shift is held, bypassing cleanup. Host tests use labelled adapters/fixtures. Preservation-audit checks are separate from acceptance totals.

The physical suite covers startup/default off, single-use/pending/local grant, invalid/auth/capability/replay/ownership requests, queue eight/full revocation, adjacent motion aggregation, cancellation, action ACK loss, host/controller timeouts, 30-second grant expiry, resource rejection with old CRC preserved, service cleanup and 100 controlled fixture action lifecycles. A subsequent fresh authorized session ran 45.11 seconds with 132 polls. The HTTP suite observed 24 accepted actions followed by E_RATE within 0.810 seconds, rejected malformed framing/Host/Origin/URL forms, and verified restart with radios/authorization off.

The actual Windows run executed 127 actions, including 100 alternating scoped movement operations, accented/supplementary Unicode, key/navigation/shortcut events, left/right/middle/double clicks, vertical/horizontal scrolling, presentation key mapping, actual endpoint mute/unmute with original state restored, emergency modifier release, held mouse release after a real software serial close, no authorization after reconnect, refused unapproved foreground input, independently refused unapproved launcher ID and harmless approved `winver.exe` launch. Real slide-deck transitions and external playback results were not exercised. The crash guard observed actual Shift held, abrupt exit code 73, release and guard exit within a combined observation of 110.81 ms after host exit; this is not a precise release-latency measurement because the final observation includes guard-exit waiting.

## Performance boundaries

| Measurement | Median / actual |
| --- | ---: |
| Synthetic immediate pairing/grant round trip | 202.09 ms |
| HTTP request round trip across suite operations | 41.79 ms |
| Action request through USB delivery fixture | 83.56 ms |
| Action request through fixture ACK | 99.27 ms |
| Actual Windows action request through observed embedded ACK | 214.97 ms |
| Windows selected-run action count | 127 |
| Browser motion generation ceiling | 10 requests/s, before network/queue delay |

Pairing excludes human think time and uses immediate scripted local grant. HTTP combines different endpoints and includes Wi-Fi/TCP/host scheduling. Delivery and E2E include polling/transport and evidence-writing overhead; they are not isolated MCU processing time. No instrumented internal MCU processing-time benchmark exists, so that value is **unavailable**. Actual mouse throughput is a conservative sequential fixture rate, not an FPS claim; retained individual timings are in windows6/results.json. Queue memory is fixed; live accepted/aggregated/dropped counters are exposed. The 100 sequential Windows moves had no aggregation/drops in their final counters. Separate queue/aggregation/rate fixtures cover bursts without OS input.

The instrumented native desktop measured a whole-process median CPU of 60.0% and RSS 170 MiB over 636 retained samples at report generation. The GUI timer advanced at 49.44 Hz against its 50 Hz target. This includes every desktop page, device polling, host monitoring and evidence collection, not an isolated-agent cost or CPU/RSS peak. It is a measurable optimization target; do not advertise it as negligible. The separate actual-input fixture sampled 16.9% CPU and 135 MiB RSS. Background workload and native accessibility inspection affect these values.

A separate read-only host-agent process, without Qt UI/USB/input/guard, ran 10.07 seconds with median CPU 1.6% and RSS 37.37 MiB. Control remained disabled in all samples, and Windows reported a non-elevated process. This isolates idle agent cost; active-input CPU peaks remain unmeasured. See host-idle.json.

## Embedded resources

| Measurement | Bytes |
| --- | ---: |
| Linked firmware / increase over 0.6 | 1,121,964 / 24,328 |
| Actual image including overhead | 1,122,128 |
| Static allocation / increase | 56,048 / 216 |
| Application slot / linked remaining | 1,900,544 / 778,580 |
| Static web payloads: HTML / CSS / JS | 4,753 / 1,635 / 5,831 |
| Total served web payload | 12,219 |
| Runtime heap pool | 331,748 |
| Fresh post-verification free / largest / minimum | 280,876 / 110,580 / 251,188 |
| Warm suite baseline / Remote PC idle without AP | 260,976 / 249,704 |
| Warm AP only / AP plus idle Remote PC | 223,520 / 211,928 |
| Active fixture session / largest | 203,004 / 110,580 |
| Modest app coexistence free / largest | 170,812 / 106,484 |
| Lowest historical heap after full selected suite | 88,404 |
| Warm final cleanup free / largest | 257,044 / 110,580 |
| Queue/session state / arena / worker stack | 1,752 / 6,144 / 4,096 |

Measured Remote PC idle delta was 11,272 B from the warm pre-radio baseline; AP-active idle delta was 11,592 B. Active-session network/client costs are state dependent. Worker stack watermark was 3,452 B in the selected active snapshot; main loop minimum selected watermark 2,672 B. Heap integrity/watchdog remained true; heap/contiguous floors stay 65,536/32,768 B. Warm SDK radio retention remains until restart. These stage samples are not allocator peak attribution or a lifetime leak proof.

## Existing applications and data

Focused physical regressions passed FileVault 512-byte SHA-verified upload/download/fixture cleanup, BioSim 32/64 neural worlds, 32-pixel PixelForge, 100 exact XOR device inferences through the existing saved NN05 model, and Image AI device coordination plus existing local ComfyUI capability discovery. The Image AI queue fixture is not new diffusion generation. Large BioSim admission rejection preserved its prior CRC. Modest compute/readonly coexistence passed; simultaneous maximum allocations are not promised.

An initial sustained attempt lost its short control lease during a Flash commit. The desktop now explicitly releases/revokes before FileVault upload/commit and creative save/load. A fresh local session follows storage work. The passing suite validates this policy; no timeout was weakened to conceal a stall.

The existing partition component hash remains `f26d55c34a06f24ed917555cc4608a87f7c2300a6a71e20153d6dd43816e2f18`. Partitions remain NVS 0x9000/20,480 B, OTA metadata 0xe000/8,192 B, app0 0x10000/1,900,544 B, app1 0x1e0000/1,900,544 B, LittleFS 0x3b0000/262,144 B and core dump 0x3f0000/65,536 B. LittleFS used 147,456 B. No format, migration, whole-chip erase, eFuse, encryption or secure-boot changes occurred. The second slot does not implement rollback/OTA.

Previous production 0.6 components are retained and hash checked in recovery/phase06; preinstall NVS/LittleFS backups stay private under ignored backups/phase07. Public backup manifests contain only offsets/lengths/hashes. Prior data/phase01–06, reports, diagnostics/configs/requirements and launcher are checked against baseline (text LF/CRLF equivalence only). Manual ROM recovery remains available; previous-firmware restore was not executed in this phase.

## Earlier failed and interrupted attempts

All prior attempts remain in data/phase07 and are excluded from selected pass totals. `physical1` failed the post-storage sustained lease before the explicit revoke policy. `windows1` found Unicode burst ordering; per-code-point packets corrected it and actual Unicode passed later. `windows3` completed input but its early Notepad window-discovery assertion failed; the final fixture uses readonly Windows Version instead. `windows2`/`windows4` ended with native Qt/accessibility exceptions before full input, with incomplete records retained. GUI relay callbacks and event-counter rendering were moved out of synchronous event handling. `windows5` passed Unicode then lost its next embedded acceptance; its exact trigger was not captured and is not claimed proven fixed. Fresh windows6 passed completely and the production native session continues with separate evidence. Finite passing runs do not exclude rare native UI failures; the visible release-only guard protects held controls across abrupt host exit.

## Limits and Phase 0.8

Trusted-local HTTP lacks TLS. Optional macros/QR, station/public networking, arbitrary app control, elevated windows, UAC, secure-desktop input and firmware installation are out of scope. No real PowerPoint/LibreOffice slide deck or external media playback outcome, multiple mobile browser families, overnight endurance or literal USB cable unplug has been claimed; actual serial closure and abrupt host process exit were executed separately. Further fault injection and whole-desktop CPU profiling remain useful.

Phase 0.8 should prioritize verified component backup/install previews, board/partition identity checks and physically tested interruption/ROM restore while preserving private data, USB recovery and current resource margins. Treat OTA/rollback and partition migration as new designs requiring independent evidence.

## Files and reproduction

Implementation: firmware/core/remote_pc.*, remote_http.cpp, remote_web/, remote_assets.h; desktop/remote_actions.py, remote_windows.py, remote_agent.py, remote_page.py, remote_guard_link.py and remote_guardian.py; existing worker/protocol/main integration. Tests/tools: validate_remote.py, validate_remote_edges.py, validate_remote_windows.py, validate_remote_guard.py, generate_remote_assets.py, verify_flash07.py, audit_phase07.py and tests/test_remote*.py. Reports/configuration: README, AGENTS, ROADMAP, PROTOCOL, RESOURCE_BUDGET, CORE_ARCHITECTURE, WIRELESS_SERVICES, REMOTE_PC and REMOTE_PC_SECURITY. Build/upload remain scripts/build-core.ps1 and upload-core.ps1; launcher never flashes.

See data/phase07/summary.json, baseline.json, partitions.json, preservation.json, artifacts.json and each raw selected suite. Release packaging must require a clean committed checkout, matching compiled-source/binary hashes and zero unresolved selected failures. Phone status and final native/control-off state must be updated before declaring completion.
