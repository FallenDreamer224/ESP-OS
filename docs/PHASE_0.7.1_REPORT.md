# ESP OS — Phase 0.7.1 repair and acceptance report

## Owner-authorized Phase 0.8 continuation — December10,2026

The owner explicitly authorized Firmware Hub despite remaining Phase0.7 coverage. Earlier text prohibiting0.8 is historical and superseded for development scope only. Phase0.7/0.7.1 release gates remain unchanged and formally incomplete. The five-minute grant/73 measured actions and passed guard remain actual evidence; missing100-action/category and separate physical disconnect/release/fresh-consent records are tracked for Phase1.0. No success evidence/package is invented. Firmware Hub has separate compact physical acceptance in PHASE_0.8_REPORT.md. Development checkpoints do not certify Phase0.7 closure.

## Formal closure verification — December 9, 2026

**Phase0.7 and Phase0.7.1 are not formally closed in this checkout; Phase0.8 must not begin.** The owner confirms Final Acceptance has already been completed. This statement is recorded as owner confirmation, separately from the available instrumented records; it does not establish a missing measured action count or a release artifact.

Read-only review found summary.complete=false, mobile_status=full_grant_passed_remaining_coverage_pending and required gates still pending. The existing release policy rejects the summary as incomplete. Git HEAD is0e9bcc5 (Phase0.6); all local refs contain no Phase0.7 completion commit and the working tree has uncommitted/untracked implementation/evidence. No Phase0.7/0.7.1 release archive was found in the repository or attached workspace, including outputs. Therefore no successful release package can be validated.

The full five-minute grant/intentional expiry and73 successful actual actions remain supported by accept071b; guardB and closure2 component verification passed. The latest accept071c snapshot contains zero controlled actions/sessions and shows USB connected/controlOFF, no held inputs. Current records do not establish the remaining>=100/category coverage, separately observed Wi-Fi-loss/literal USB unplug-reconnect/local STOP/release/fresh-consent gates. Owner-confirmed completion is preserved without relabelling missing instrumentation as measured success. No successfully completed test was repeated, firmware rebuilt/uploaded, safety setting changed or working function modified in this review.

Reconcile the existing final acceptance records/commit/package from their actual location before changing formal status. Do not repeat passed tests merely because these local records are stale. Machine-readable verification: data/phase07/repair071/formal-status-verification.json. This verification supersedes earlier statements that a new owner retest is necessarily required: locating and reconciling already completed evidence comes first.

December 9, 2026, America/Mexico_City. **Phase 0.7 remains OPEN.** This is a working acceptance report; mandatory phone/disconnect gates are listed below. No completion commit or successful release package exists. Phase 0.8 has not begun.

## Current build and physical evidence

Installed **repair071b**, firmware0.7.1/Protocol1, SHA-256:

`1cee54a5e754522232bc8c94ab619b7262125a138041fc9858a3eb35fcfa2705`

Linked firmware1,155,752B; actual image1,155,904B; static globals56,616B. The unchanged1,900,544B app slot leaves744,792B linked or744,640B actual-image capacity. Program-Flash HTML/CSS/JS payload28,102B. Build/upload evidence: `repair071b-compile.txt`, `repair071b-upload.txt`, `repair071b-binaries.json`. `repair071b-verified.json` records all four matching physical component digests and a healthy0.7.1 boot (boot116, safe modeOFF, heap integrity/watchdog/filesystem true, radiosOFF). No embedded source change followed this build.

Hardware remains ESP32-D0WD-V3 revision3.1, dual-core240MHz,4MiB Flash,no PSRAM,CH340 auto-detected COM5. Existing Python3.13.7/venv,Arduino CLI1.5.1,ESP32 Core4.0.0 and locked dependencies are unchanged. Node and MSVC were already installed and are developer-test tools, not runtime dependencies. No module/sensor/display/SD card/cloud service was introduced.

Uploads rewrote application sectors only. No erase-chip, LittleFS format, partition migration, eFuse, encryption or secure-boot change occurred. Candidate11 and the first0.7.1 image were preserved as ignored local recovery components/source snapshots before replacement. Phase0.1–0.6 data/configuration/recovery remain protected by the preservation audit.

## Root-cause findings

| Finding | Evidence and correction | Scope of conclusion |
| --- | --- | --- |
| Windows executor held the state/UI lock; contact checking ran in that same executor | A synthetic blocked adapter left the old agent enabled after1,351ms without contact and blocked `view()` for1,351ms. The staged correction returned `view()` in0.1175ms and revoked independently. State and input locks are now separate; a20ms safety thread checks the unchanged1.2s lease. A busy executor prevents new enable until release completes, and the existing UP-only guard receives cancellation independently. | Reproduced host scheduling defect. This does not explain all previous RF/fixture timeouts. Fault-injection timing is not phone latency. |
| HTTP backpressure could occupy Core for its entire500ms send lifetime | Actual `Output` source under socket stubs blocked501 simulated ms on EAGAIN. The correction fails that small HTTP response immediately and yields; the same stub test reports0 simulated ms blocked. Static asset and stream sends retain their bounded nonblocking behavior. | Proven blocking path under injected backpressure; physical occurrence in a specific old mobile session is not established. |
| Host rejection could be hidden by generic revocation | The old executor disabled/cleared state before its queued failed ACK was consumed; disabled service sent generic RP_REVOKE. Terminal results are now stored atomically with revocation and sent once through RP_ACK. Repeated revoke preserves an existing device expiry/error reason. Numeric target-rejection causes were added without exposing private HWND titles/paths. | E_TARGET checks remain intact. Historical focus/pointer causes lacking this instrumentation remain unknown. |
| Fresh enable could replace a key before old ownership teardown | New enable refuses E_BUSY until device teardown and input release finish. Generation/contact are rechecked before conditional watchdog decisions. | Regression-tested host race correction; no automatic reauthorization or retry was added. |
| Release could wait behind an ordinary reply | An urgent release/disconnect can use the existing second stream slot; ordinary input remains serialized and presence respects the same two-reply bound. Unsent matching Down/Up still cancels locally. | Software scheduling tests prove the bound/priority; real current phone behavior requires the acceptance run. |
| Delayed browser timers could admit an overdue reply | Receive handling now checks monotonic request/receive age as well as timer callbacks. The same2,000ms limits apply even if the browser event loop delays a callback. | Stricter enforcement of existing limits, not a deadline expansion. |
| Local page unavailable after starting Wi-Fi alone | Native UI showed AP active/one client, but Remote PC diagnostics unavailable. Starting the controller service returned OK; the owner confirmed Remote PC appeared in Chrome at `http://192.168.4.1:7342`. Generic TCP7341 is not a web page. Misleading Windows-network instructions were corrected for subsequent desktop launches. | Actual iPhone page-load pass only; it is not an input/stability pass. |
| Actual iPhone failed before WebSocket initialization | The owner reported “Call only Window.setTimeout on instances of Window.” `accept071a` recorded no opened stream, no stream frames and no actual input. The stored unbound native timer was called as `this.setTimer` on the stream object. Both default timer functions now call their native methods through `globalThis`. A strict Window-receiver regression reproduces the original message and verifies open/reply/close cleanup. | A concrete browser compatibility defect, repaired in candidate repair071b. Actual iPhone retest is still required. |

### Earlier failures are not a single established radio cause

`repair071/prior-analysis.json` separates candidate5/native2, candidate8/native3, stream9a/9b, stream11a and native5. Native5 had2,213 snapshots across2,212.78s and **no phone session**. Native3's first observed session had227 successful actions and a later E_TARGET; its second had47 newly observed successful actions after global history-ID deduplication. Retained history entries must not be counted again as new actions in the next session.

The earlier scripted Node/AP fixtures failed after135.69s(action reply timeout) and116.18s(receive-heartbeat timeout), while the device remained healthy and queues were empty at later capture. They used local candidate scheduler source with real AP/USB and fixture ACKs, not actual iPhone/Windows input. A zero kernel-send-error count does not establish browser receipt. Strong sampled RSSI does not isolate RF/driver behavior. Their laptop/AP topology also interrupted Codex Internet and is now prohibited. No legacy network-switching fixture was rerun or relabelled passed.

The new measurements are intended to distinguish receive stalls, Core scheduling, USB service gaps, host execution, target refusal and intentional expiry. Where the earlier evidence lacks those stages, the report leaves causality unresolved.

## Diagnostic design and safety boundaries

The browser keeps at most256 RTT and exact observed-ACK latency samples,16 outstanding measurement IDs and bounded counters. It reports a fixed15-uint32 vector on authenticated presence frames. Median uses the middle average; p95 uses nearest rank over the retained window. Exact ACK observations count only the ID actually reported; skipped/cancelled or unobserved IDs are not fabricated as executions. These browser-reported metrics are diagnostic inputs, never authorization.

The device stores eight numeric sequence-correlated rows inside the existing Remote arena. Each row records sequence/route, receive clock, admitted action ID, queue residence, delivery/ACK clocks, handler time, TX time and stage flags. RP_DIAG is USB-only and bounded. It also reports queue high-water, heartbeat/Core gaps, receive/send maxima and overwrite counts. Partial frames remain800ms, stream TX500ms, total sockets4 and queue8. State including diagnostics is2,144B, an increase392B within the unchanged6,144B arena; parser1,536B plus TX2,048B leave416B of arena headroom.

Windows keeps a128-event numeric ring and fixed histogram counters for USB RTT, polling gaps, host queue/execution and safety scheduling. The acceptance observer records monotonic host-relative times and nonsecret IDs/codes. It records only fixture text length and presence of the fixed TEST071 marker, not entered text. Logging is bounded on the PC; diagnostics do not write frequent ESP32 Flash records.

Browser, device and host clocks are independent. Durations are measured within each clock and correlated by sequence/action/session IDs. No unrelated timestamps are subtracted. Phone request-start to *observed* embedded ACK includes sampling/transport delay and is not an exact OS-injection timestamp. Host API duration is a different boundary. Whole-desktop CPU/RSS includes Qt and all application threads; it is not isolated agent usage.

All original authorization, action, hold, queue and resource limits remain. The historical proposed2→3-second relaxation was automatically rejected and was never applied. The timer repair changes its receiver, not its duration. No uncertain keyboard/mouse action is retried, no unauthenticated fallback exists, and foreground/PID/executable checks, PyAutoGUI fail-safe, local consent and visible UP-only guard remain. Hidden/page-close handling stops control and requires fresh approval.

The laptop retains its ordinary Internet/network/profiles/routing/DNS/adapter settings and uses trusted USB. Only the iPhone joins the ESP32 AP. Existing network-policy guards remain enforced. HTTP/WS are trusted-local without TLS; generic TCP authentication does not grant computer control.

## Executed checks and limitations

| Selected suite | Passed | Failed | Skipped | Boundary / evidence |
| --- | ---: | ---: | ---: | --- |
| Python host | 200 | 0 | 0 | `repair071/host-timer-b.xml`, including network policy, release gates, independent cancellation and privacy |
| Browser JavaScript | 23 | 0 | 0 | `repair071/controller-window-timers-b.txt`; scheduler/stream and strict native timer receiver |
| Actual C++ source with API/socket/crypto stubs | 61 | 0 | 0 | `repair071/cpp-installedA.json`; source digests still match candidateB, no physical RF claim |
| Current physical USB regressions | 533 | 0 | 1 | `r071usbC/results.json`, serial.jsonl; no PC network change or OS input |
| Physical component digests and boot | 5 | 0 | 0 | `repair071b-verified.json` |
| **Selected assertions** | **822** | **0** | **1** | Required physical phone/disconnect gates are separate and incomplete |

USB regressions include20 lifecycle cycles, defaultOFF/restart/lease/fresh HELLO invalidation, strict invalid owner/ACK/catalog/telemetry requests, and100 empty compact ticks. Focused physical regression covers Core; FileVault512B SHA-verified roundtrip and removal of its own fixture; rule and neural BioSim; PixelForge32²;100 saved XOR inferences; embedded Image AI job coordination with explicitly synthetic backend events; modest coexistence and resource rejection preserving the existing world CRC. The temporary200,000B admission test floor was restored to65,536B. Existing creative apps were checked before tests to avoid replacing a user runtime.

The sole skip is optional ComfyUI discovery because the existing backend at127.0.0.1:8188 was unavailable. ComfyUI was not started. The60.0952123-second USB/status soak returned99 healthy samples, with heap integrity/watchdog true and safe modeOFF. This is not an active mobile input soak.

The current preservation/provenance audit passed1776 assertions across1743 protected baseline files; all four component/source-cache and partition checks passed. The known-field credential scan checked181 JSON/JSONL files with zero findings/parse errors. This is a snapshot while the acceptance log is live; repeat after final phone evidence. It is not a universal secret detector.

Counts include repeated assertions and are not unique hardware capabilities. Empty USB ticks are not remote action lifecycles. Synthetic embedded Image AI submitted/completed events are not diffusion generation; optional discovery does not start ComfyUI.

Preserved nonpassing attempts: r071usbA had401 passes then an early BioSim completion assertion; raw data showed tick11 while the scheduled20 steps were still completing. The corrected fresh run polls completion without resending BIO_STEP. The first component verifier matched all four images but its obsolete0.7.0 comparison failed the healthy0.7.1 boot; the explicit-version retry is separate evidence. r071guardA was interrupted when the owner pressed Escape; its child was cancelled, so no current guard pass is claimed from that attempt. First iPhone acceptance failed on the native timer receiver error before input. Every original file remains available.

## Measured memory and performance baseline

Cold free heap280,308B; boot historical minimum250,620B; heap pool331,180B; largest block110,580B. Same-boot `r071usbC` stages:

| Stage | Free B | Historical minimum B | Largest B | Tasks |
| --- | ---: | ---: | ---: | ---: |
| initial | 280,308 | 250,620 | 110,580 | 7 |
| radio_off | 280,308 | 250,620 | 110,580 | 7 |
| AP_only | 222,980 | 222,548 | 110,580 | 11 |
| AP_remote_idle | 211,408 | 210,848 | 110,580 | 12 |
| modest_coexistence | 179,492 | 174,404 | 110,580 | 16 |
| post_regression_idle | 211,408 | 94,412 | 110,580 | 12 |
| final_cleanup | 260,400 | 94,412 | 110,580 | 10 |

Modest coexistence:179,492B free,16tasks. Final cleanup:260,400B free,10tasks, minimum94,412B, largest110,580B. All20 lifecycle cleanup samples returned222,980B (range0B). The99-sample USB soak free-heap range was211,408–211,408B. Mixed-regression main-loop stack low-water2,784B. SDK radio retention persists after stop; the initial cold stage is not a warm radio-off comparison. Historical minimum spans transient/larger creative fixtures, not a per-subsystem peak.

100 unpaired empty USB ticks: median23.36965ms, max24.30050ms. They are **not remote action latency**. Current phone-to-host med/p95/max, movement throughput and active whole-desktop CPU/RSS remain pending actual input evidence. No previous candidate's phone/Windows timing is substituted.

LittleFS262,144B total/155,648B sampled used. Partitions remain NVS0x9000/20,480B, metadata0xe000/8,192B, app0x10000 and app1x1e0000 each1,900,544B, LittleFS0x3b0000/262,144B and coredump0x3f0000/65,536B. Partition component SHA-256 `f26d55c34a06f24ed917555cc4608a87f7c2300a6a71e20153d6dd43816e2f18`. A second app slot is not an OTA/rollback implementation. All65,536B free/32,768B contiguous reserves and existing task/radio admission limits remain unchanged.

## Actual phone and disconnect acceptance

Phone: owner's iPhone12Pro, **Chrome** (version not supplied). Page loading is confirmed. The failed timer attempt and any subsequent current-firmware sessions are separate labels.

- `accept071a`: failed before WebSocket open on the actual Window timer receiver error. No actual input or five-minute pass was recorded. Two short sessions must not be merged into one continuous session.
- `accept071b`: fresh current-firmware observer prepared with USB connected, AP/controller service started, controlOFF and an approved isolated input window. Owner retest has been requested after Chrome reload. No completed phone session is claimed at this report snapshot.
- Current guard crash recheck, phone-close, phone Wi-Fi-loss, literal USB unplug/reconnect and local emergency STOP remain pending, with fresh local authorization after each relevant interruption.

Required remaining gates are a full300-second foreground grant with at least100 current actual successful actions, left/right click/scroll/TEST071 input, intentional expiry and fresh approval; separate browser-close, phone Wi-Fi-loss, literal USB unplug/reconnect and local emergency STOP with held-input release/no stale authorization; completion of current guard validation; final component/source/preservation/credential audits; and final desktop USB-connected/controlOFF. Software serial closure is not literal cable removal. Multiple browser families, overnight endurance and external media/slide-deck semantics remain additional unexecuted coverage, not successes.

No completion commit/package may be produced while a mandatory gate is incomplete. The existing release gate remains fail closed. No external push is authorized.

## Reproduction and files

Use the existing venv; close serial clients for exclusive tests and use fresh labels:

```powershell
.\scripts\build-core.ps1
.\.venv\Scripts\python.exe tools/upload_core_verified.py --label freshRepair
.\.venv\Scripts\python.exe tools/validate_remote071_usb.py --label freshUSB --soak 60
.\.venv\Scripts\python.exe tools/verify_flash07.py --label freshVerify --expected-firmware 0.7.1
.\.venv\Scripts\python.exe -m pytest tests -q
node --test tests/controller*.test.cjs
# Optional existing MSVC developer tool; API/socket/crypto stubs, not RF:
.\.venv\Scripts\python.exe tools/test_remote_cpp.py --label freshCpp
```

Production changes are in Remote PC C++ coordinator/HTTP/stream/diagnostics and program-Flash web assets, Windows agent/diagnostics/guard link/target checks and connection guidance. New regression cases and replay utilities accompany raw evidence under data/phase07/repair071, r071usb* and repair071*-verification/upload files. Existing app identities, environment/configuration, partitions and USB ROM recovery are preserved. Firmware Hub and Phase0.8 remain deferred until these acceptance gates close.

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
