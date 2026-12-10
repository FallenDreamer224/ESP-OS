# Remote PC — Phase 0.7

Remote PC follows phone browser → ESP32 owner AP → embedded coordinator → trusted USB → visible Windows agent → locally approved action. The laptop retains its ordinary Internet connection. **Never connect this laptop to the ESP32 AP or modify its WLAN profiles.** The iPhone alone joins the AP. No mobile installation, Internet service or extra hardware is required.

## Start and pair

1. Run `START_ESP_OS.bat`, choose Auto-detect and **Connect device** over USB. Startup does not grant control.
2. Open Remote PC and **Start controller page (control stays disabled)**. Existing AP credentials can be viewed locally in Wireless services over USB. Join the AP from the phone and remain connected despite its lack of Internet.
3. On the phone open `http://192.168.4.1:7342`. Reload after a firmware update. HTTP and the active WebSocket have no TLS; use an owner-controlled trusted local AP.
4. Select only required capabilities in Windows. Telemetry alone is selected initially. Approve the intended input window or **Open and approve isolated input test window**. Approval identifies the exact HWND, PID and executable; it is temporary.
5. Choose **Enable for a new pairing**. Enter the displayed six-digit code on the phone within 60 seconds. Compare the pending request and **Approve matching pending request (5 minutes)** within 30 seconds.
6. Bring the approved input window to the foreground before sending input. Keep it there. Changing to an unrelated window can correctly revoke input with `E_TARGET`.
7. Use the local emergency STOP, authorization banner STOP or **Disable / revoke all** to end control. A new session always needs fresh enable and matching approval. A five-minute grant expires intentionally; timeouts before then remain a reliability failure to investigate.

Codes and credentials belong only in the local controls, never chat, exported logs or screenshots. Page reload, USB loss, device/host restart or permission changes do not restore old consent. The current iPhone stability result and remaining phase gates are in [PHASE_0.7.1_REPORT.md](PHASE_0.7.1_REPORT.md).

## Capabilities

| Mask | Capability | Actions |
| ---: | --- | --- |
| 1 | Mouse | Relative motion; left/right/middle and double-left click; vertical/horizontal scroll; bounded button down/up and short drag |
| 2 | Keyboard | Bounded Unicode text, navigation, enter/escape/tab/space/backspace/delete, Shift/Ctrl/Alt down/up, select-all/undo/redo |
| 4 | Media | Play/pause, next, previous, stop, actual endpoint volume up/down/mute/unmute |
| 8 | Presentation | Start/F5, next, previous, end/Escape in an approved presentation profile; browser elapsed timer |
| 16 | Launcher | At most eight locally approved EXE identifiers; no remote paths, arguments or allowlist edits |
| 32 | Telemetry | Measured host CPU/RAM/system-drive usage/uptime/battery, supported NVIDIA metrics, volume and whole ESP OS process CPU/RSS |

Text is 1–48 UTF-8 bytes, sent as Windows UTF-16 packets per Unicode code point. Controls, surrogate code points and formatting characters are rejected. Accented and supplementary characters were tested in the isolated Windows fixture. Ordinary keys follow the active Windows layout. Elevated windows and UAC are unsupported. There is no keyboard capture, clipboard reading or screenshot collection.

Individual movement is ±128 per axis, embedded adjacent aggregation ±256, local sensitivity 0.25–3, scroll ±5. Pointer actions stay inside the approved foreground window; PyAutoGUI corner fail-safe is preserved. Modifier holds are at most 750 ms and mouse buttons two seconds. A held modifier blocks other input except release; a held button permits only movement/release. Long drags are deliberately bounded.

Application approvals store local paths and checked size/mtime/PE identity, not remote authorization. Missing/changed EXEs require new local approval. Interpreters and OS/security tools, including ordinary renamed PE interpreters, are refused. Only known trusted installed programs should be approved; an allowlist does not establish arbitrary software safety. Catalog/capability changes revoke existing control. Optional macros and QR remain deferred.

## Bounded transport and safety

Pair/claim use same-origin HTTP. Granted control uses one authenticated `/stream` WebSocket on port 7342. The volatile token is supplied in an upgrade header; it is never put in a URL or echoed to the client. Each application message retains exact next sequence, token/IP ownership, capability validation and the existing action grammar. No fallback, reconnect or uncertain action replay occurs.

The browser admits one main request and one independent presence request, at most two pending stream replies, four unsent discrete actions and one coalesced motion. Main actions are capped at 20/s; the embedded queue is eight and action rate 24/s. Unsent motion older than 250 ms and ordinary actions older than 500 ms are discarded. Releases take priority. Reply and receive watchdogs remain two seconds. Pair/claim HTTP uses a five-second request timeout; this does not extend authorization.

All four sockets are shared between HTTP and the single stream. HTTP requires explicit lengths and bounded headers/bodies. Confirmed idle sockets have three seconds; unconfirmed and partial requests 800 ms. Static program-Flash assets yield between chunks of at most 1,024 bytes with a three-second total lifetime. Small JSON and stream TX retain a 500 ms deadline. The shared arena provides a bounded 2,048-byte stream TX queue; masked complete text frames are at most 160 bytes. Unsupported frame forms fail closed. See [PROTOCOL.md](PROTOCOL.md) for the exact profile.

Negotiated `RP_TICK` combines ACK-before-next-delivery in one USB call. The worker schedules polling from completion and updates full details less frequently; I/O stays off the Qt event loop. Checked `SetCursorPos` avoids an artificial pointer delay while retaining target, boundary and corner checks. No runtime dependency was added.

| Independent limit | Duration |
| --- | ---: |
| Embedded host heartbeat | 1.5 s |
| Controller heartbeat | 2.5 s |
| Queued action / delivered ACK | 1 s |
| Windows contact lease | 1.2 s |
| Guard heartbeat | 600 ms |
| Modifier / mouse hold | 750 ms / 2 s |
| Pairing code / pending request | 60 s / 30 s |
| Desktop grant | 300 s |

Local STOP sets cancellation before waiting for the executor lock. Text checks cancellation between characters. Explicit Down is armed first in a separate **visible UP-only guard** using a private inherited pipe. It can release only registered controls and watches parent death, heartbeat and hold limits. It has no listener, down/typing/launch API or persistence. Guard loss revokes input. USB/mobile loss, expiry, overflow, target rejection, restart and shutdown release/discard/revoke. Executed OS effects cannot be undone and are never automatically resent.

Storage mutations revoke before Flash writes. Finish storage work, then enable/approve again. Compute/read-only coexistence is subject to existing memory admission; simultaneous maximum workloads are not promised. The AP explicitly uses 20 MHz on existing channel 1 with unchanged credentials and one-client limit. This is a measured configuration change, not proof that every radio stall is resolved.

## Modules and reproduction

Embedded `remote_pc.*` owns session/action state; `remote_http.cpp` serves the AP parser/assets; `remote_stream.*` provides the bounded stream; `remote_web/` sources generate `remote_assets.h` in program Flash. Windows `remote_actions.py`, `remote_windows.py`, `remote_agent.py`, `remote_wire.py`, `remote_guard_link.py`, `remote_guardian.py` and `remote_page.py` separate grammar, OS enforcement, consent/execution, decoding, guard and UI. `ServicesWorker` serializes USB.

```powershell
.\scripts\build-core.ps1
# Exclusive port access; fresh label; verified application-only upload:
.\.venv\Scripts\python.exe tools/upload_core_verified.py --label freshBuild
.\.venv\Scripts\python.exe tools/generate_remote_assets.py --check
.\.venv\Scripts\python.exe -m pytest tests -q
node --test tests/controller_scheduler.test.cjs tests/controller_stream.test.cjs
# Close desktop first; these do not change laptop networking:
.\.venv\Scripts\python.exe tools/validate_remote_usb.py --label freshUSB --soak 60
.\.venv\Scripts\python.exe tools/verify_flash07.py --label freshVerify
```

`validate_remote_usb.py` runs lifecycle/lease/resource and previous-app regressions without OS input. Its 100 empty ticks are **not** action lifecycle tests. The earlier `validate_remote*` AP/Windows tools use the now-blocked laptop/AP helper and must not be bypassed. Their historical results remain evidence with exact candidate provenance. `validate_remote_guard.py` is a separate explicit isolated abrupt-parent-exit test, not daily operation. Node is an existing developer-test runtime, not a desktop dependency.

Use the phone and production visible agent for current end-to-end tests while the laptop stays on Internet/USB. No OTA/rollback, Firmware Hub, station mode, wider-network control or TLS is implemented. Read [REMOTE_PC_SECURITY.md](REMOTE_PC_SECURITY.md) before changing these boundaries.

## Phase 0.7.1 diagnostics and repair

Current firmware0.7.1 fixes the native Window timer receiver used by iPhone Chrome; **reload the page after upload**. The two-second stream deadlines are unchanged. The host input lock is separate from its short state lock and an independent20ms safety thread enforces the same1.2s contact lease. New enable waits for previous device teardown and input release. A blocked executor cannot silently renew authorization. Terminal rejection reasons are preserved; target rejection includes a numeric cause without window titles/paths.

At most two replies remain pending. Urgent release/disconnect uses the existing second slot and ordinary actions wait until it completes. Monotonic receive checks enforce overdue replies even when timers are delayed. Hiding/closing the page stops control and requires fresh local approval. HTTP backpressure cannot busy-wait on the Core task for the small reply lifetime.

USB-only negotiated RP_DIAG adds fixed numeric queue/receive/delivery/ACK/handler/send stages and browser-reported rolling latency counters. Browser/device/host clocks are independent. See PROTOCOL.md for the schema. `tools/observe_remote071.py --label freshName` launches the visible native app with bounded passive evidence; it does not inject inputs or synthesize ACKs. It records fixture text length and TEST071 marker presence only. Physical acceptance still requires the owner; no laptop/AP switching fixture is permitted.
