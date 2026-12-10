# ESP OS — Phase 0.7 validation report

## Owner-authorized Phase 0.8 continuation — December10,2026

The owner explicitly authorized Firmware Hub despite remaining Phase0.7 coverage. Earlier text prohibiting0.8 is historical and superseded for development scope only. Phase0.7/0.7.1 release gates remain unchanged and formally incomplete. The five-minute grant/73 measured actions and passed guard remain actual evidence; missing100-action/category and separate physical disconnect/release/fresh-consent records are tracked for Phase1.0. No success evidence/package is invented. Firmware Hub has separate compact physical acceptance in PHASE_0.8_REPORT.md. Development checkpoints do not certify Phase0.7 closure.

## Formal closure verification — December 9, 2026

**Phase0.7 and Phase0.7.1 are not formally closed in this checkout; Phase0.8 must not begin.** The owner confirms Final Acceptance has already been completed. This statement is recorded as owner confirmation, separately from the available instrumented records; it does not establish a missing measured action count or a release artifact.

Read-only review found summary.complete=false, mobile_status=full_grant_passed_remaining_coverage_pending and required gates still pending. The existing release policy rejects the summary as incomplete. Git HEAD is0e9bcc5 (Phase0.6); all local refs contain no Phase0.7 completion commit and the working tree has uncommitted/untracked implementation/evidence. No Phase0.7/0.7.1 release archive was found in the repository or attached workspace, including outputs. Therefore no successful release package can be validated.

The full five-minute grant/intentional expiry and73 successful actual actions remain supported by accept071b; guardB and closure2 component verification passed. The latest accept071c snapshot contains zero controlled actions/sessions and shows USB connected/controlOFF, no held inputs. Current records do not establish the remaining>=100/category coverage, separately observed Wi-Fi-loss/literal USB unplug-reconnect/local STOP/release/fresh-consent gates. Owner-confirmed completion is preserved without relabelling missing instrumentation as measured success. No successfully completed test was repeated, firmware rebuilt/uploaded, safety setting changed or working function modified in this review.

Reconcile the existing final acceptance records/commit/package from their actual location before changing formal status. Do not repeat passed tests merely because these local records are stale. Machine-readable verification: data/phase07/repair071/formal-status-verification.json. This verification supersedes earlier statements that a new owner retest is necessarily required: locating and reconciling already completed evidence comes first.

December9,2026, America/Mexico_City. **OPEN: Phase0.7.1 repair installed; mandatory current iPhone and physical disconnect acceptance is unfinished. No completion commit/release package exists. Phase0.8 has not begun.**

Current firmware0.7.1 candidate repair071b replaces candidate11ap20. Image SHA-256 `1cee54a5e754522232bc8c94ab619b7262125a138041fc9858a3eb35fcfa2705`. All four components are physically verified. Current selected suites:200 Python host,23 JavaScript,61 host-only C++ fault-injection,533 physical USB and5 Flash/boot assertions passed;1 optional ComfyUI discovery skipped. These822 assertions do not establish phone stability.

The actual iPhone12Pro browser is Chrome. The owner confirmed the page at `http://192.168.4.1:7342`, then reported a native Window timer receiver failure. That defect was reproduced, corrected without changing deadlines, compiled/uploaded and separately verified. Current acceptance is recorded under `repair071/accept071b`.

The complete current root-cause investigation, bounded pipeline instrumentation, memory measurements, failures and mandatory release gates are in [PHASE_0.7.1_REPORT.md](PHASE_0.7.1_REPORT.md). Current cold free280,308B; AP+Remote idle211,408B; mixed-test historical minimum94,412B; largest110,580B; linked1,155,752B/static56,616B. The laptop remains on ordinary Internet/USB; only the iPhone joins the AP.

The following retained candidate11 report is historical. Its “current” labels, binary, counts, unknown browser and readiness snapshot refer to that earlier candidate, not the installed0.7.1 system. Original evidence also remains in `data/phase07/repair071/before071-PHASE_0.7_REPORT.md`.

---

# Historical candidate11ap20 snapshot (superseded below)

December 8, 2026, America/Mexico_City. **Status: OPEN — current iPhone stability and manual disconnect acceptance remain required.** Candidate11ap20 is compiled, installed and physically verified. This report documents completed work and outstanding gates; it is not a successful phase closure or release. No Phase0.7 Git commit/package has been made.

## Installed system and preservation

ESP32 DevKit V1, ESP32-D0WD-V3 rev3.1, dual-core240MHz,4MiB Flash,no PSRAM,CH340 automatically detected COM5. Existing Python3.13.7, venv, Arduino CLI1.5.1, ESP32 Core4.0.0, locked dependencies and configuration remain. No dependency installation/upgrade was needed. Existing Node24.21.0 runs developer JS tests only.

Installed firmware0.7.0 image SHA-256:

`c6189d2f415d8e461a2d7b9686868869ab795c08757a418bbe76365feb29442c`

`candidate11ap20-compile.txt`, `-upload.txt`, `-binaries.json` record the build/application-sector upload. `candidate11-final.json` verifies all four components in one esptool session and records healthy boot, heap integrity/watchdog/filesystem true and safe mode OFF. Bootloader/partition/boot_app0 remain identical to Phase0.6. No firmware change followed that verification; subsequent changes affect host tools, UI notices and documentation.

No whole-chip erase, filesystem format, partition migration, eFuse, encryption or secure-boot modification occurred. Phase0.6 component recovery images/checksums and prior-phase evidence/configuration/diagnostic target are preserved. Private NVS/LittleFS backups and local approvals stay ignored. Preservation audit compares protected Git baseline content; it does not prove byte identity of every live NVS/user file. Legitimate NVS fixture changes were restored and the unique FileVault fixture was removed.

## Implemented behavior and architecture

Phone browser → owner ESP32 AP → bounded C++ Remote PC coordinator → trusted USB → visible Windows host agent → independently approved actions. The laptop remains on its ordinary Internet connection. **Only the iPhone joins ESP OS Wi-Fi.** `AGENTS.md`, `network_policy.py`, shared WLAN helper and legacy entry points forbid laptop WLAN/profile mutations before subprocess/profile operations. There is no override. No laptop network change was performed in the current USB validation.

The managed service supports lifecycle, ephemeral single-use pairing, matching local approval, separate capability mask/token/IP ownership, exact next sequences, action IDs, bounded queue/rate/age, cancellation of pending work, ACK and explicit error/revoke reasons. Generic network authentication never grants host control. Authorization starts OFF and is never persisted/restored after restart or USB loss.

Implemented mouse movement/clicks/short drag/scroll, bounded Unicode text and key/shortcut allowlists, media and actual volume, scoped presentation mapping/timer, at most eight locally approved EXEs by immutable ID, and measured numeric host telemetry. Input requires the exact approved foreground HWND/PID/executable. Dialogs, unrelated apps, interpreters/security surfaces, unrestricted paths/arguments and elevated/UAC input are refused. No remote shell, screenshot collection, clipboard reading, keylogging, covert agent, startup service or paid/cloud dependency was added. Macros and QR are optional/deferred; Firmware Hub remains Phase0.8.

Windows modules separate action grammar, OS enforcement, consent/execution, compact decoding, visible UP-only guard and native page. The guard is armed before explicit Down and can only release registered controls. It watches parent death/pipe heartbeat/hold deadlines. Local STOP sets cancellation before acquiring the executor lock; text checks cancellation between characters. Storage mutation revokes before Flash commits. Existing applications remain in the registry and resource admission rejects unsafe concurrency.

### Transport repair

Pair/claim remain exact-origin HTTP; active control uses an authenticated `/stream` WebSocket with a volatile header-only credential, never a URL/echoed secret. One stream shares four total sockets; masked complete text frames<=160B, fixed RX169B, shared TX2048B, nonblocking bounded drains, partial RX800ms and TX500ms. Invalid/fragmented/binary/reserved/oversized data closes/revokes. Browser has at most two pending replies, one main request plus independent presence, four unsent discrete actions and one coalesced motion. Stale unsent motion250ms/actions500ms are discarded, release prioritized, no uncertain replay/fallback/reconnect.

Negotiated `RP_TICK` combines ACK-before-next delivery in one USB call. Completion-based worker polling avoids catch-up batches; full details/log work is less frequent/on demand. Checked `SetCursorPos` removes the artificial mouse pause while preserving foreground/window/corner checks. Static assets stream from program Flash with explicit lengths and bounded per-tick work. AP now explicitly uses20MHz on unchanged channel1, credentials and one-client limit. Read-only radio fields expose configuration/RSSI without MACs/secrets. This is an attempted improvement, not demonstrated elimination of every timeout.

Safety limits remain host1.5s/controller2.5s/action-or-ACK1s/independent Windows1.2s/guard600ms/modifier750ms/button2s. Browser stream open/reply/receive remain2000ms. An automatic approval review **rejected** the proposed2→3-second browser deadline change as a safety-relevant relaxation without explicit authorization. It was never executed; no bypass or deadline expansion was applied. Five-minute local grants intentionally expire and require fresh approval.

## Current-image executed checks

| Selected current suite | Passed | Failed | Skipped | Blocked | Evidence |
| --- | ---: | ---: | ---: | ---: | --- |
| host_including_network_policy | 185 | 0 | 0 | 0 | host-candidate11c.xml; includes6 laptop-network guards and6 fail-closed release checks |
| controller_JS | 14 | 0 | 0 | 0 | controller-candidate11c-tests.txt |
| physical_Flash | 5 | 0 | 0 | 0 | candidate11-final.json |
| USB_health | 1 | 0 | 0 | 0 | candidate11-usb-health.json |
| USB_current_regressions | 527 | 0 | 1 | 0 | usb11b/results.json and serial.jsonl; no laptop WLAN changes or OS input |
| **Current-positive totals** | 732 | 0 | 1 | 0 | Required manual gates remain open |


The separate preservation/provenance audit passed1775 checks across1743 protected files. The known-field credential scan checked146 JSON/JSONL files with no findings or parse errors. These audits are not counted as hardware actions.

Counts are assertions/observations, including repeated checks; they are not independent scenarios or phase-completion evidence. The required phone/disconnect gates are listed separately and are not hidden by a positive automated total. Raw evidence and all incomplete/failed runs remain under `data/phase07`.

`usb11b/results.json` passed527 checks, skipped only optional discovery of the manually started ComfyUI backend because127.0.0.1:8188 was unavailable. No backend was started/downloaded. It exercised20 actual service start/stop cycles, defaultOFF,20MHz/four-socket state, host lease expiry, fresh HELLO invalidation, invalid owner/ACK/telemetry/catalog bounds and100 empty compact USB ticks. Those empty ticks are **not remote action lifecycles or Windows input**.

Current prior-app regressions executed on the physical ESP32: BioSim32²/cap64 neural world, PixelForge32² device output,100 exact saved XOR inferences,512B FileVault upload/download SHA agreement plus fixture deletion, and embedded Image AI submitted/completed queue coordination. The latter is a synthetic backend-result fixture, not diffusion generation. Modest coexistence was healthy. A larger128²/cap1024 BioSim world plus temporarily raised admission floor200,000B rejected Remote startup with E_RESOURCE while preserving world CRC; original floor65,536B was restored and service recovery returned defaultOFF. No user creative runtime was replaced: the utility refused pre-existing running creative apps.

The60.094s current USB soak had98 healthy samples, flat211,376B heap, integrity/watchdog true and safe mode OFF. It tests USB/status/resource stability without a phone, Wi-Fi control traffic or Windows input. `usb11a` remains an incomplete406-pass run stopped by unavailable optional Comfy discovery; its corrected retry is not used to erase that failure.

## Memory, storage and performance baseline

| Measurement | Actual value |
| --- | ---: |
| Linked firmware / increase over Phase0.6 | 1,148,804 / 51,168B |
| Actual image / app slot | 1,148,960 / 1,900,544B |
| Remaining linked / image capacity | 751,740 / 751,584B |
| Static globals / increase | 56,616 / 784B |
| Heap pool | 331,180B |
| Cold free / historical boot minimum / largest | 280,308 / 250,620 / 110,580B |
| Warm radio-off / AP-only / AP+Remote idle | 260,408 / 222,956 / 211,376B |
| Modest coexistence free / largest | 179,452 / 110,580B |
| Final cleanup free / largest | 260,408 / 110,580B |
|20 service cleanup heap samples | All222,956B; range0B |
| Lowest historical heap after mixed current regression | 94,372B |
| Current mixed-test main-loop stack low-water | 2,732B |
| Remote arena / worker stack / compact state | 6,144 / 4,096 / 1,752B |
| Program-Flash HTML+CSS+JS source payload | 22,777B |
| Current empty USB tick median / maximum | 21.666 / 23.548ms |
| LittleFS total / sampled used | 262,144 / 155,648B |

Heap stage deltas include SDK/task/client bookkeeping, not isolated subsystem allocation peaks. Historical minimum includes prior/transient allocations; it is not a per-stage minimum. Radio SDK allocations can remain after stop until reboot. No safety floor/reserve was reduced. The finite flat samples do not prove lifetime leak freedom or simultaneous maximum coexistence.

No current phone end-to-end latency, five-minute throughput or active-agent peak is established. Earlier candidate7 `windows10` measured request-start to observed embedded ACK median143.80ms over127 actual actions; final57 move host API durations averaged0.613ms(range0.421–1.137). These differ from complete transport/UI latency. Earlier `host-idle.json` measured a separate disabled HostAgent process for10.07s: median CPU1.6%,RSS39,184,384B, without Qt/USB/guard. Native telemetry reports the whole ESP OS desktop process, not an isolated agent or GPU allocation peak.

Pairing includes human approval and has no isolated current benchmark. Embedded handler microseconds in RP_HTTP cover handler work, not network transit or OS execution. Protocol RTTs/ACK counters are labelled at their own boundaries in raw evidence. Do not infer phone FPS or standalone MCU processing from them. Adjacent aggregation and browser coalescing mean accepted motions and delivered IDs can differ.

| Partition | Offset | Bytes |
| --- | --- | ---: |
| NVS |0x9000 |20,480 |
| OTA metadata |0xe000 |8,192 |
| app0 |0x10000 |1,900,544 |
| app1 |0x1e0000 |1,900,544 |
| LittleFS (legacy label spiffs) |0x3b0000 |262,144 |
| Core dump |0x3f0000 |65,536 |

Partition component SHA-256 `f26d55c34a06f24ed917555cc4608a87f7c2300a6a71e20153d6dd43816e2f18`. The second app slot does not implement OTA/rollback. ROM serial recovery and preserved component images remain; a literal previous-image restore was not executed in Phase0.7.

## Earlier hardware/Windows results and unresolved failures

These have different binaries and are **not current candidate11 mobile passes**:

| Evidence | Executed result / boundary |
| --- | --- |
| candidate2 physical2 |821 physical protocol fixture checks; simulated host ACKs, not OS input |
| candidate6 physical9 |626 passed,100 compact action lifecycles,45.15s finite session, prior-app/coexistence fixtures |
| candidate7 windows10 |152 passed,127 actual scoped Windows actions including100 movements, Unicode accented/supplementary text, keys/click/scroll/presentation mapping, mute/unmute restored, emergency release, actual serial close/reconnect, target/catalog rejection and harmless winver launch |
| guard1 |4 passed; actual Shift held, fixture parent exit73, release and visible guard exit observed together after110.81ms; guard source unchanged |
| candidate7 keepalive9 / edges11 |106 /60 passed; finite parser/origin/replay/rate/compact-tick paths; rate burst24 accepted/9 E_RATE in0.557s |
| candidate8 controller8 |8 passed; actual served JS over AP60.04s,331 move requests/46 beats/22 statuses,286 fixture ACKs, median59.08/max898.92ms; no Windows injection |
| candidate9 stream9a |68 passed; framing/ownership/revocation/expiry plus30s actual served Scheduler+Stream,289 moves/14 beats/13 statuses,226 fixture ACKs, median36.37/max1283.05ms; no Windows injection |
| candidate9 stream9b |Failed at135.69s on action reply timeout;614 moves/120 beats/59 statuses; healthy board did not establish five-minute reliability |
| candidate11 stream11a |55 assertions passed,1 failed at116.18s on heartbeat reply timeout; unhandled WLAN restore error retained; no completed five-minute pass |

Earlier broad physical10/11/12, keepalive10 and other interrupted runs remain failed/incomplete. Candidate8 initial verification matched components but observed safe mode after repeated verifier resets. Exact cause was unproven; trusted USB SAFE CLEAR followed healthy checks. The verifier was changed to one multi-component session, without weakening boot protection; candidate11 final health passed.

The owner reported that switching this laptop to the ESP32 AP interrupts Codex Internet. That topology is now prohibited; it does not prove every preceding stall had that sole cause. Legacy laptop/AP suites are blocked, not rerun or relabelled passed. Current USB checks use the correct topology, but cannot establish phone radio/controller reliability.

### Actual owner iPhone evidence

iPhone12Pro; browser family not yet supplied. Candidate5 movement felt slow and foreground pairing dropped around42s. Candidate8 native3 first observed session lasted about42s with227 successful host actions(223 movements/4 clicks), ending E_TARGET. Exact focus cause is unknown; target protection was retained. The owner said “feels better.”

Candidate8 second session observed about41s and confirmed the TEST8 marker, but the owner reported **“Request timed out at /action; input stopped - fresh local approval required.”** Last Windows movement id275 was OK; later device reason was controller_timeout. A zero HTTP send-error count proves neither browser receipt nor user-perceived success. These failures are preserved in native3 and mobile-candidate8 JSON evidence.

Current `native5/session.jsonl` has not observed an approved phone session at this snapshot. USB is connected, AP on and controlOFF; the isolated window is ready. The owner was asked to test TEST11, movement/click/scroll and full five-minute foreground stability with the laptop remaining on Internet/USB. No current iPhone pass is claimed.

## Remaining acceptance and release gates

1. Actual current iPhone foreground mouse/click/scroll/text and sustained full five-minute grant, with browser identified. Confirm intentional grant expiry versus early timeout and fresh-approval recovery. At least100 current real controlled actions should be observed; do not count empty USB polls.
2. Owner-assisted current browser-close, phone Wi-Fi loss and **literal USB cable disconnect/reconnect** checks: release/revoke, no stale authorization, local input usable and fresh approval afterward. Earlier software serial close and parent crash are separately passed evidence, not a literal unplug result. Device restart/defaultOFF is physically observed; no active-input cable-loss result is invented.
3. Re-audit final source/binary/preservation and credential fields after manual evidence, then leave native desktop USB-connected, firmware running and controlOFF. Commit locally and package only once required gates pass. No push or external message is authorized.

Optional Comfy discovery is skipped while its existing backend is off. Macros/cancellation are skipped because macros were deferred. Multiple phone/browser families, overnight endurance, real external media playback/slide-deck semantics and previous-image restore remain unexecuted coverage, not successful tests. Exact per-event timing and RF/driver causality are not inferred from finite samples.

## Files and reproduction

Core additions: `firmware/core/remote_pc.*`, `remote_http.cpp`, `remote_stream.*`, `remote_web/`, generated `remote_assets.h`; existing registry/protocol/system/network admission integrations. Host additions: `desktop/remote_actions.py`, `remote_windows.py`, `remote_agent.py`, `remote_wire.py`, `remote_page.py`, guard link/process and worker/launcher/wireless integration. No daily-start compilation/flashing was added.

Validation/recovery: fresh-label `validate_remote_usb.py`, `verify_flash07.py`, application-only `upload_core_verified.py`, `audit_phase07.py`, known-field `audit_public_evidence07.py`, optional developer JS tests, preserved historical physical/Windows/guard tools, observer, network policy and fail-closed release gate. Reports: README/AGENTS/CORE_ARCHITECTURE/PROTOCOL/RESOURCE_BUDGET/WIRELESS_SERVICES/ROADMAP and REMOTE_PC/REMOTE_PC_SECURITY/this report. Full inventories/hashes are in `artifacts.json`; raw results/provenance in `summary.json` and per-run directories.

Use the existing venv. Close serial clients for exclusive tests, retain fresh evidence labels and never run laptop network-switching fixtures. See REMOTE_PC.md for exact reproduction commands. Raw backups/credentials/local approval paths are excluded from release. The known-field evidence scan is limited to JSON/JSONL and is not a universal secret detector.

## Phase 0.8 recommendations

Close the current phone/disconnect gates first. Then design Firmware Hub around exact device identity, compatible component/partition manifests, verified private backups, explicit previews, app-only installation and physically tested interrupted-install/restore recovery. Do not advertise OTA/rollback from the unused second slot. Preserve existing storage offsets and avoid erase-chip/migration. Expand mobile/browser/endurance coverage and profile active whole-desktop CPU/RSS before raising concurrency or input rates; retain independent guards/leases and fresh consent.

## Final acceptance continuation — owner-confirmed session

The owner confirms the actual iPhone12Pro Chrome foreground session lasted the complete five-minute grant. `repair071/accept071b-extracted.json` correlates approval at host692027.0976–692047.9601ms, device remaining299982→11ms, then grant_expired at host992136.3197ms. The sampled active span299.526s excludes sampling edges; it is not an early failure. No intervening unexpected disconnect is observed in this grant. A preceding1.117s session ended E_TARGET and remains separate.

This grant recorded73 successful actual Windows actions:67 movements,1text,5keys. That is below100 and does not include instrumented click/scroll coverage. The owner subsequently confirmed browser closure stops the connection; a fresh native observation showed controlDISABLED/controller_disconnected/USBconnected. That later activity exceeded the16MiB observer cap, so no extra measured actions or held-input state are fabricated. The next observer omits duplicated history from snapshots while retaining individual action rows and the same finite log cap. Firmware is unchanged. Fresh approval after expiry is owner-reported, with further instrumentation pending.

Browser final rolling RTT median29/p95161/max294ms; lifetime666 replies, quantiles over last256. Request-start→exact observed-ACK median626.5/p95719/max719ms over10exact observations;63 unobserved IDs are not counted as ACK measurements. This includes acknowledgement observation/transport, not an exact OS-injection clock. Host API73samples median0.6357/p951.2458/max164.8435ms.67moves/300s=0.2233 moves/s over the entire grant including idle time, not maximum throughput. Browser coalesced206, staleDropped0, localqueueHWM1/pendingHWM1/eventloopdelaymax8ms. Device queueHWM2, maxqueue258ms, delivery→ACK271ms, handlermax1468us, receive3ms/send230ms/Coregap231ms/controllergap843ms.

During that grant free heap202876–206156B, historicalminimum189484B, largest110580B,12tasks, sampledloopstacklow3808B; integrity/watchdog true and safeModeOFF throughout. Whole-desktop CPU median14.6/p9523.2/max27.7%, RSS median147/p95148/max148MiB from548 snapshots (repeated telemetry samples, not independent profiles). Host histogram counters are process-lifetime; they must not be presented as this session's isolated maxima. Independent clocks were not subtracted.

Current abrupt-parent-exit guard validation **passed4 actual checks**, `r071guardB/results.json`: Shift held in its approved isolated fixture, parent exit73, independent release and guard exit. Observed release/exit completion after parent exit: 61.793ms (combined observation boundary). Repeated physical Flash verification `repair071b-closure2.json` passed all four digests and healthy0.7.1 boot117 without rebuild/upload. The first closure-verification attempt encountered busy COM5 after a UI close did not execute; its original log is retained, and the fresh retry ran after the desktop actually closed.

Still pending: instrumented>=100/click/scroll/fixedmarker, fresh consent/release after physical WiFi/USB/localSTOP, final audits and readiness. Phase0.7/0.7.1 remain OPEN and no completion commit/package exists.

Closure audit snapshot: current source/component/preservation audit passed1,776 checks across1,743 protected files using repair071b-closure2; credential scan closure071-interim checked189 JSON/JSONL files, zero findings/parse errors. The new accept071c observer is running; repeat credential/readiness checks after final physical evidence. No firmware rebuild/upload, WLAN mutation, completion commit or release package occurred.

## Phase 1.0 candidate status — 2026-12-10

Still OPEN. Owner confirmations of browser closure/local usability and later authorization were received, but the current packaged1.0.0 observer showed0requests/0executed actions/no sandbox/no grant; no additional measured phone coverage is claimed. The owner subsequently could not continue physical steps. Preserve the earlier valid300s grant/intentional expiry and73 action records. Required >=100/click/scroll, separately observed browser/Wi-Fi/literal USB/STOP/release/fresh approval coverage remains blocked. Software reconnect and idle authorizationOFF do not satisfy these gates.

The new packaged console guardian passed actual isolated Shift/parent-exit73/release/guardian-exit checks (combined completion observed41.978ms); its body and all safety deadlines are unchanged. Fresh packaged Firmware Hub read+verify backed up five private regions, matched all4 approved physical firmware components, and preserved27typed NVS entries apart from boots. Source/public preservation audit and candidate tests are in data/phase10. No firmware rebuild/upload or laptop network modification. The owner authorized a clearly labelled Phase1.0 release candidate when mandatory acceptance cannot finish; the original phase07_release_gate remains unchanged and final promotion is refused. See PHASE_1.0_REPORT.md for exact scope/limits; this is not a Phase0.7 completion certificate.
