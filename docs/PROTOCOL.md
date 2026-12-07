# Protocol 1 — Phase 0.3 extensions

Core commands and framing below remain supported. The production firmware version is 0.3.0. HELLO additionally advertises filevault, chunk64 and net_rotation. The parser's token buffers were redesigned within the unchanged 192-byte frame: up to 80 bytes in arg1 and 129 in arg2, subject to the total frame limit and strict command validation. Request IDs remain positive uint32 values; the host wraps only between completed requests. Responses remain capped at 4096 bytes.

## FileVault commands

| Command | arg1 | arg2 | Result |
| --- | --- | --- | --- |
| FV_STATUS | none | none | Actual quota/usage/entries, active transfer ID/offset/size and fixed buffer/chunk limits |
| FV_LIST | encoded virtual path | zero-based cursor | Up to 8 actual entries, null timestamps, next cursor or -1 |
| FV_STAT | path | none | Size/type and full device SHA-256 for files |
| FV_MKDIR | path | none | Create directory; duplicates fail |
| FV_DELETE | path | none | Delete a file or empty directory; root/system paths protected |
| FV_RENAME | source path | destination path | No implicit replacement; validate moved subtree bounds |
| FV_QUOTA | bytes | none | USB only; 4096–196608 and not below current user usage |
| FV_PUT | destination path | size:sha256 | Admit one staged upload; return transfer ID and 64-byte chunk limit |
| FV_CHUNK | id:offset:length:crc32 | hex payload | Exact ordered bytes (1–64), CRC-32 and ACK; no file-sized allocation |
| FV_GET | source path | none | Begin download; return ID, size and SHA-256 |
| FV_READ | id:offset | length | Ordered 1–64 bytes, explicit length, CRC-32 and hex data |
| FV_END | transfer ID | sha256 | Verify full length/hash and commit upload, or close completed verified download |
| FV_CANCEL | transfer ID | none | Session-owned cancellation and staged cleanup |

Path rules and limits are in FILEVAULT.md. Paths use percent encoding for spaces; all commands still fit the total 192-byte input bound. CRC-32 uses the standard IEEE reflected polynomial and matches Python zlib.crc32. Hashes are lowercase SHA-256 hex. A single transfer belongs to an internal negotiated session and transport; guessing a numeric transfer ID does not confer ownership.

Additional errors: E_SERVICE (FileVault not started), E_BUSY (conflicting operation/transfer), E_TRANSFER, E_ORDER, E_LENGTH, E_CRC, E_HASH, E_PATH, E_PROTECTED, E_SPACE, E_EXISTS, E_NOT_EMPTY and E_TYPE. Host backup/cancellation/capacity errors include E_BACKUP, E_CANCELLED, E_CONFIRM and E_SIZE. Permission checks and active-transfer guards can take precedence over a later command-specific check; a denied command never performs the requested mutation.

## Wireless extensions

NETINFO takes no arguments and returns actual AP mode/state/address/client count/port and tls:false. NETCONFIG <ssid> is USB-only while Wi-Fi is stopped; supported SSIDs are 1–32 ASCII letters/digits/dash/underscore. NETROTATE CONFIRM atomically replaces the persisted independent AP password/TCP token pair while Wi-Fi is off and no transfer is active. NETKEY remains USB-only but now provisions a separate 32-character AP password as well as the 32-character token. Ordinary logs/evidence redact secrets. Desktop UI exposes USB/TCP selection, masked provisioning, explicit clipboard copy with timeout, rotation and reconnection.

## Framing and Core commands

USB serial: 115200 baud, 8N1. Local TCP: owner-controlled WPA2 AP, port 7341, one client. Both transports use the same dispatcher. USB is the provisioning/recovery transport; the desktop supports both transports.

Request: `<positive uint32 id> <COMMAND> [arg1] [arg2]\n`. ASCII only; 192 bytes maximum excluding newline. CR is ignored. IDs must be decimal and nonzero. Tokens cannot contain whitespace. Commands have strict argument counts; settings strings accept only letters/digits/underscore, up to 32 characters. Partial frames expire after 1500 ms; oversized frames are drained through newline. Invalid frames without a usable ID use response ID zero.

Response, one JSON line, maximum 4096 bytes:

```json
{"v":1,"id":42,"ok":true,"code":"OK","data":{}}
```

Boot notification: `{"event":"boot","firmware":"0.3.0","protocol":1}`. SDK/ROM logs may appear outside JSON. The host bounds its receive buffer, ignores noise/foreign IDs, and detects a boot event as a restart. A request has a 3 second deadline by default; timeouts and I/O failures close the connection in the desktop worker, which retries every 2 seconds. Serial commands are serialized through one worker queue (32 entries). The GUI thread never waits on serial I/O.

Start each connection with `HELLO 1`. Unknown versions fail with E_VERSION. Successful HELLO returns the MAC-derived device ID, selected protocol, firmware version, frame limits, and capability list. No state-changing command can run before negotiation. The USB firmware session persists across host port closes; clients nevertheless always renegotiate on open. TCP requires AUTH before HELLO.

| Command | Arguments | Behavior |
| --- | --- | --- |
| HELLO | 1 | Negotiate protocol/capabilities/identity |
| PING | none | Round-trip liveness |
| STATUS | none | Actual heap, largest block, historical minimum, frequency, chip information, Flash/filesystem, uptime, tasks, watermark, owners, radio and boot state, settings |
| APPS | none | Static manifests, availability, state, errors, resource requests, worker ticks/watermark and before/after heap |
| START / STOP | app ID | Admission-controlled initialization/start and cooperative stop/cleanup |
| LOGS | none | Last 12 entries from the 24-entry bounded log ring |
| SET | label/value, floor/bytes, block/bytes | Validated NVS-backed settings; label 1–32 alphanumeric/underscore; floor 32768–200000; block 16384–200000 |
| FS_CHECK | none | Dedicated temporary file write/read/rename in mounted LittleFS; never formats |
| NETKEY | none | USB only: retrieve randomly generated AP password and full TCP bearer token |
| AUTH | 32-character token | TCP only: authenticate before HELLO; incorrect token rejected |
| SAFE | ON or CLEAR | USB only: stop active apps, persist or clear minimal-startup mode |
| RESTART | none | USB only: stop applications, acknowledge, then restart |
| WDT_TEST | CONFIRM | USB-only physical test: acknowledge, stop feeding loop watchdog, reset into safe mode |

E_INPUT, E_FRAME, E_COMMAND, E_HANDSHAKE, E_VERSION, E_VALUE, E_NOT_FOUND, E_UNAVAILABLE, E_STATE, E_RESOURCE, E_SAFE_MODE, E_INIT, E_TASK_TIMEOUT, E_APP_FAILURE, E_FS, E_NVS, E_USB_ONLY, E_AUTH and E_TRANSPORT are structured device error codes. Client-only errors include E_TIMEOUT, E_RESTART, E_DEVICE and E_DISCONNECTED. A successful transport exchange can contain a negative command result; the UI shows the code.

## Authenticated local Wi-Fi

Wi-Fi is off until `START wifi` is admitted over USB. `NETKEY` provisions independent 32-hex-character AP password and bearer token, persisted as one NVS record. TCP authentication compares the full token without early mismatch exits. An unauthenticated client has 5 seconds and at most three failed complete requests. An authenticated idle connection expires after 15 seconds. Fragmented frames are accepted within the 1500 ms partial-frame timeout.

One client/frame and one 256-byte TX batching buffer are maintained. Dispatch is limited to one complete TCP request per tick. Nonblocking socket output has a 200 ms deadline and a 4096-byte total limit; a stalled reader is disconnected and its transfer cleaned. The caller cannot stop its own Wi-Fi transport over TCP. See WIRELESS_SERVICES.md for provisioning, rotation and threat model. There is no TLS, station mode, multi-client support, firmware installer or host-control endpoint.

## Measured telemetry boundaries

Heap/frequency/chip/Flash/filesystem and task-count APIs return real device values. Stack watermark and task tick counts are provided where available. CPU utilization is deliberately unavailable; no percentage is synthesized. `bluetooth:false` is the build's unavailable/off state, not an external RF measurement. Planned apps report `available:false`, never a synthetic running state.

Graceful shutdown to USB maintenance is provided by SAFE ON: applications stop and release their resources while Core telemetry/watchdog/USB remain available. The board cannot electrically remove its own USB power without additional hardware.
