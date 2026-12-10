# Remote PC security model

## Trust and topology

The owner controls the ESP32, USB cable, visible Windows desktop, local approvals and AP credentials. A phone browser is a separate limited client. The laptop must retain its ordinary Internet connection and use USB; only the phone joins the ESP32 AP. `network_policy.py`, the shared WLAN helper and legacy standalone entry points block laptop WLAN mutations. There is no override. Read-only diagnostics do not authorize network or Windows privacy/security changes.

Generic TCP/FileVault authentication never authorizes host input. Remote host enable/grant/poll/ACK/catalog/telemetry operations are USB-only and bound to an independent volatile capability and serial session. There is no Internet listener, station mode, port forwarding, remote shell, downloaded code, hidden/startup service, input capture or privilege escalation.

HTTP and WebSocket **have no TLS**. WPA2 is not application-layer end-to-end encryption. Malicious AP participants and compromised endpoints can threaten confidentiality/integrity; use only an owner-controlled trusted local AP with matching local approval. Local administrators, compromised Windows/kernel/browser extensions, malicious approved executables and stolen USB/device are outside this boundary. NVS is unencrypted. Private raw NVS/LittleFS backups, credentials and local application paths are excluded from Git/releases.

## Pairing and ownership

Local USB enable uses a new Python `secrets` 128-bit host capability. With Wi-Fi active the ESP32 creates a single-use six-digit code, expiring after 60 seconds; three failures revoke. Correct code use creates a 30-second pending request bound to IP/nonce, without action permission. Windows must approve the matching ID and capability subset. The device creates a volatile 128-bit browser token, returned once to the same requester. Browser nonces use `crypto.getRandomValues`. RF-active entropy conditions are described in [ESP32 random number generation](https://docs.espressif.com/projects/esp-idf/en/latest/esp32/api-reference/system/random.html).

Credentials stay in RAM, outside URLs/static assets/ordinary logs. HTTP uses `Authorization: Bearer`; the WebSocket upgrade uses `Sec-WebSocket-Protocol: esp-os-remote-v1, auth.<token>` and echoes only the public protocol. Authenticated messages require the exact next nonzero sequence, live token/session and same IP. Reload/reconnect cannot resume consent. Revocation clears queued work and no uncertain action is automatically replayed. Diagnostic serial action payloads are redacted; activity history records ID/kind/result/duration, not typed text. The explicit native acceptance observer records only its own isolated fixture text length and fixed TEST071 marker presence and is not the ordinary launcher.

## Network parser and persistent stream

HTTP Host must be exactly `192.168.4.1:7342`; POST and stream Origin exactly `http://192.168.4.1:7342`. No CORS is offered. Foreign/missing/null origins, preflight, URL secrets, duplicate lengths, chunked bodies, invalid/oversized framing and unsupported forms are rejected. Origin supplements token/IP/sequence checks; it cannot protect a compromised authorized origin. See [OWASP CSRF guidance](https://github.com/OWASP/CheatSheetSeries/blob/master/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md).

HTTP has a 1,536-byte parser, 1,200-byte header/160-byte body limits and at most four total sockets. Empty preconnections cannot block ready peers. Partial reception is limited to 800 ms; small JSON TX to 500 ms. Static assets stream with bounded per-tick work and three-second total send lifetime. No per-connection unbounded allocation is introduced.

The stream upgrade validates key/version 13, headers, exact origin/host and a live granted token/IP. Only one stream is allowed within the same four-socket budget. Masked FIN text messages are at most 160 bytes; fragmentation, binary, RSV, nonminimal lengths, bad opcodes, malformed text/close data and oversize frames close/revoke. Ping/pong and valid close frames are bounded to 125 bytes; all incoming frames are rate bounded. The 169-byte RX buffer and shared 2,048-byte TX arena are fixed. Nonblocking TX sends at most 512 bytes per drain and expires at 500 ms; partial RX expires at 800 ms. See [RFC 6455](https://www.rfc-editor.org/rfc/rfc6455.html) for the underlying handshake/frame specification; this service intentionally supports a restricted message profile.

Browser pending replies are bounded to two so presence can proceed while one action reply is pending. Browser reply/receive limits remain **two seconds**. An automatically reviewed proposal to raise them to three seconds was rejected as weakening safety-relevant limits without explicit authorization; it was never applied. Embedded/Windows/guard deadlines were preserved. A stall still stops input and requires fresh consent.

CSP permits the exact local WebSocket origin, local scripts/styles, prohibits framing and other sources. `no-store`, `nosniff`, no-referrer and restrictive permissions headers are sent. No CDN, analytics or third-party font is used. A hostile AP participant can reduce availability; no Internet-scale denial-of-service guarantee is claimed.

## Windows enforcement

Windows independently checks strict action grammar, UTF-8/character classes, lengths, numeric bounds, permission, generation/session/monotonic ID, age and local target. Payloads are never evaluated as scripts, shell or unrestricted command arguments. The launcher exposes immutable IDs/labels, not paths; local EXE approvals are size/mtime and PE-identity checked. Interpreters and OS/security programs, including ordinary renamed interpreters, are refused. An allowlist does not prove unknown software harmless.

Mouse/keyboard require the exact approved visible foreground HWND with the same PID/executable. Pointer clicks also check the root window under the point. Standard dialogs, unrelated foreground apps and OS/security surfaces are refused. Presentation requires the approved profile. A title alone is not identity. Local approvals are temporary; permission/catalog changes revoke. Supported Windows APIs cannot bypass integrity levels/UIPI: [SendInput](https://learn.microsoft.com/windows/win32/api/winuser/nf-winuser-sendinput), [KEYBDINPUT](https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-keybdinput). Ordinary use does not need administrator privileges; UAC/elevated input is unsupported.

## Release, cancellation and failure

Host heartbeat 1.5 s, controller 2.5 s, queued action/ACK 1 s, independent Windows contact 1.2 s, guard heartbeat 600 ms, modifier hold 750 ms and mouse hold two seconds remain independent. Queues/rates are bounded, delivered actions have one delivery, and no timeout retry is automatic. Local STOP sets cancellation before the input lock; text checks it between characters. Short key down/up packets share one API batch. Executed effects cannot be rolled back.

Explicit Down is armed before injection in a separate **visible UP-only guard** using a private inherited pipe. It watches parent process death/EOF, heartbeat and hold durations. It can release registered controls, never press/type/move/launch or accept network input. Guard death causes revocation. The actual abrupt-parent-exit fixture observed Shift release and guard exit; this is finite evidence, not a kernel/driver failure guarantee.

USB loss, mobile loss/close, expiry, restart, shutdown, overflow, target loss and host rejection release/discard/revoke. Pagehide sends best-effort disconnect; leases cover unsent closure. Storage mutation revokes before Flash commits so input safety does not depend on filesystem latency. Fresh local approval follows storage work.

## Privacy, testing and residual limits

No global key hook, clipboard reading, screenshot collection, browsing history, process list or private filename/window-title telemetry is introduced. Numeric host monitoring uses psutil and existing NVIDIA tooling with fixed arguments/timeouts. Unsupported metrics are unavailable. Whole ESP OS process CPU/RSS is not isolated agent usage or a GPU allocation peak.

Test reports separate host checks, physical protocol/ACK fixtures, actual scoped Windows input and real owner phone observations. Failed attempts remain failed; blocked laptop/AP tools remain blocked. Current mobile reliability needs a real phone result. Literal cable unplug, external media/slide outcomes, multiple mobile browsers and overnight endurance are not silently covered by software-close or short fixtures. Optional macros/QR, TLS, unrestricted control, station/Internet services, UAC and Firmware Hub/OTA remain outside this implementation.

## Phase 0.7.1 enforcement and diagnostic scope

The20ms safety checker is independent of the input executor. It revokes on the unchanged1.2s lease, hold expiry, guard failure or target loss. STOP sets cancellation before input-lock acquisition; the existing UP-only guardian gets an independent release-and-exit signal. New enable refuses while previous input release/device ownership teardown is pending. Generation/contact are rechecked before watchdog revocation and stale ACKs cannot authorize a new generation. None of these changes expand permissions or deadlines.

RP_DIAG is USB-only, negotiated and numeric. Eight device rows,256 browser metric samples/16 waiting measurement IDs and128 host trace entries are bounded. Diagnostic vectors are never trusted as authorization. No secrets, typed-text payloads, private titles/paths or global keystrokes are collected. The explicitly launched acceptance observer logs at most16MiB on the PC; it does not write per-action Flash records. Separate clocks must not be subtracted. A zero socket-send-error count is not proof of browser receipt.

The actual iPhone timer receiver failure was corrected by calling native timer methods through globalThis; open/reply/receive remain2,000ms. Current mandatory phone/physical-disconnect acceptance remains OPEN in PHASE_0.7.1_REPORT.md. Earlier guard/Windows results remain historically valid but do not replace current required retests.
