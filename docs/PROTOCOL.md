# ESP OS protocol 1

USB serial: 115200 baud, 8N1. Local TCP: WPA2 diagnostic AP, port 7341, one client. Both transports use the same dispatcher. USB is the bootstrap and recovery transport. The desktop protocol client accepts either transport; the desktop UI currently connects over USB only.

Request: `<positive uint32 id> <COMMAND> [arg1] [arg2]\n`. ASCII only; 192 bytes maximum excluding newline. CR is ignored. IDs must be decimal and nonzero. Tokens cannot contain whitespace. Commands have strict argument counts; settings strings accept only letters/digits/underscore, up to 32 characters. Partial frames expire after 1500 ms; oversized frames are drained through newline. Invalid frames without a usable ID use response ID zero.

Response, one JSON line, maximum 4096 bytes:

```json
{"v":1,"id":42,"ok":true,"code":"OK","data":{}}
```

Boot notification: `{"event":"boot","firmware":"0.2.0","protocol":1}`. SDK/ROM logs may appear outside JSON. The host bounds its receive buffer, ignores noise/foreign IDs, and detects a boot event as a restart. A request has a 3 second deadline by default; timeouts and I/O failures close the connection in the desktop worker, which retries every 2 seconds. Serial commands are serialized through one worker queue (32 entries). The GUI thread never waits on serial I/O.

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

Wi-Fi is off until `START wifi` is admitted over USB. `NETKEY` provisions a random per-device 128-bit token stored in the core NVS namespace. The AP uses the first 16 hex characters as its WPA2 password; TCP authentication uses the full 32-character token, compared without early character mismatch exits. An unauthenticated client has 5 seconds and three receive attempts. An authenticated idle connection expires after 15 seconds. One client/socket and one fixed frame buffer are maintained. The caller cannot stop its own Wi-Fi transport through TCP.

Secrets are omitted from automated JSONL evidence. The AP offers no Internet routing, arbitrary file access, firmware installation, or computer-control endpoint. TCP itself is not TLS: WPA2 plus a local bearer token is the tested local foundation, not an Internet-exposed security architecture. Key rotation, TLS, multi-client support and network UI controls are future work. Never place this service directly on an untrusted network.

## Measured telemetry boundaries

Heap/frequency/chip/Flash/filesystem and task-count APIs return real device values. Stack watermark and task tick counts are provided where available. CPU utilization is deliberately unavailable; no percentage is synthesized. `bluetooth:false` is the build's unavailable/off state, not an external RF measurement. Planned apps report `available:false`, never a synthetic running state.

Graceful shutdown to USB maintenance is provided by SAFE ON: applications stop and release their resources while Core telemetry/watchdog/USB remain available. The board cannot electrically remove its own USB power without additional hardware.
