# Protocol 1 — Phase 0.5 extensions

Core commands and framing below remain supported. The production firmware version is 0.5.0. HELLO additionally advertises filevault, chunk64 and net_rotation. The parser's token buffers were redesigned within the unchanged 192-byte frame: up to 80 bytes in arg1 and 129 in arg2, subject to the total frame limit and strict command validation. Request IDs remain positive uint32 values; the host wraps only between completed requests. Responses remain capped at 4096 bytes.


## Neural extensions

HELLO advertises neural_lab/nn05. NN_CAPS, NN_CHECK path, NN_LOAD path, NN_UNLOAD, NN_STATUS, stopped-only NN_CORE 0|1, NN_INPUT offset csv, NN_RUN repetitions, NN_CANCEL job and NN_VIEW reuse Protocol 1, AUTH/HELLO, FileVault and immutable ASSET protection. FV_LIST/FV_STAT enumerate and hash stored model files. Model/job ownership, numeric formats, exact argument bounds, raw layer-trace layout and additional E_MODEL*/E_OPERATOR/E_NUMERIC errors are specified in NEURAL_MODEL_FORMAT.md. Physical jobs are asynchronous; cancellation/disconnect never substitutes reference output. Activation is global to the trusted owner, while job/input/view ownership follows the negotiated session.

BIO_NEURAL ON|OFF creates a checked seeded replacement with rule/default or bounded neural mode. BIO_GENOME organism-id inspects 56 genes plus eight current observations/four outputs without advancing simulation. BIO_STATUS adds neural, policy_evaluations, gene_mutations, genome_bytes and policy_architecture. Old BS04/BC04 saves remain supported; BS05/BC05 extension layout/validation is in NEURAL_BIOSIM.md. Original request/response bounds, authentication, quotas, recovery and safety margins remain.

## Creative engine commands

HELLO additionally advertises biosim, pixelforge and asset1536. Existing version 1 framing, 192-byte input, 4,096-byte response, USB trust and TCP AUTH→HELLO requirements are unchanged. No engine mutation is allowed in safe mode; status, inspection, pause/cancel remain available. Start apps explicitly or use the desktop's managed startup. Commands return structured errors, including E_STATE for absent/busy state, E_RESOURCE for insufficient memory, E_BUSY for an owned view/transfer, E_SAVE for incompatible/corrupt BioSim saves and E_TRANSFER for incorrect ownership/revision.

| Command | arg1 | arg2 | Behavior |
| --- | --- | --- | --- |
| BIO_STATUS | none | none | Actual config/population/counters/traits/timing/arena/heap/stack/core/epoch/CRC |
| BIO_NEW | width,capacity,initial,seed,environment,mutation,regeneration,food,hazards,rate | none | Checked candidate creation; seed is uint32 |
| BIO_RUN | ticks/s, 1–200 | none | Autonomous run; measured rate can be lower |
| BIO_PAUSE / BIO_CANCEL | none | none | Pause/cancel pending stepping |
| BIO_STEP | count, 1–20000 | none | Queue exact bounded worker steps, then pause |
| BIO_RESET | none | none | Recreate current seed/configuration |
| BIO_INSPECT | organism ID | none | Actual compact traits, cell, energy, age, health, lineage/generation |
| BIO_VIEW | epoch:tick or - | none | Immutable full/delta world and all active organism tuples |
| BIO_SAVE | encoded FileVault path | state or config; append :replace for explicit replacement | Versioned integrity-checked staged save; pauses world |
| BIO_LOAD | encoded FileVault path | none | Validate whole candidate; preserve current state on failure |
| BIO_CORE | 0 or 1 | none | Change worker placement only while app stopped |
| PIX_STATUS | none | none | Actual params/palette/revision/progress/timing/CRC/heap/arena/stack/core |
| PIX_GEN | category,width,seed,colors,preset,symmetry,noise,variation,outline,shading,density,complexity,detail,transparent | custom RGB hex or - | Begin bounded generation; ACK includes revision |
| PIX_CANCEL | optional revision | none | Correct revision cancels it; stale revision fails E_TRANSFER |
| PIX_VIEW | none | none | Immutable finished indexed data, revision, palette and CRC |
| PIX_SAVE | encoded FileVault path | optional CONFIRM | Save current finished PX04; existing destination requires CONFIRM |
| PIX_CORE | 0 or 1 | none | Change worker placement only while app stopped |

Bio environment 0–6 means uniform, clustered, islands, desert, forest, hazards and randomized. Width 16 fallback/32/64/96/128, pool 16–1024 and at most world cells; initial ≤ pool, mutation 0–1000 per thousand, regeneration 0–64, food 0–15, hazards 0–100. Pixel category 0–32 and width 8/16/24/32/48/64/96/128; palette 2–16 colors, preset 0–5; symmetry 0–3; percentage parameters 0–100; outline/transparency 0/1; shading 0–100; complexity 1–16 and detail 0–16. Custom RGB is exactly colors×6 hex characters. The full request must still fit 192 bytes. See BIOSIM.md/PIXELFORGE.md for precise semantics.

### Immutable RAM views

BIO_VIEW/PIX_VIEW return id, size, crc (unsigned decimal CRC-32), chunk:1536, kind and metadata. Each view owns a bounded RAM copy, not a mutable worker pointer. The session/transport which created it alone may read/end/cancel it. It expires after 15 seconds without a read. New HELLO, disconnect and shutdown clean it. Only one view exists globally. An app cannot stop while its view is active; cancel first. Generation may continue without changing an earlier immutable image view.

| Command | arg1 | arg2 | Behavior |
| --- | --- | --- | --- |
| ASSET_READ | id:offset | length 1–1536 | Ordered base64 data, explicit offset/length, chunk CRC |
| ASSET_END | id | expected whole CRC | Require complete length/checksum, release RAM |
| ASSET_CANCEL | id | none | Session-owned cancellation/release |

Bio full grid is width² bytes (food low four bits, terrain in upper bits); delta records are little-endian u16 cell + u8 grid value. Delta is sent only for the session's known epoch/tick baseline and when smaller; otherwise a full view is sent. Active organisms follow the grid section as 12-byte little-endian `<IIHH>` id,lineage,cell,energy tuples. Metadata supplies mode, grid bytes/count, population, epoch and tick; the host validates lengths/positions/duplicates and retains the baseline. No per-cell request or JSON cell array is needed. Pixel bytes are one palette index per cell, row-major; metadata includes width, colors, RGB hex, revision and transparency. Desktop checks parameter/revision/palette agreement and CRC before display/export.

Payloads are base64 (maximum 2,048 encoded characters per chunk), streamed into the existing 256-byte socket TX batch. Both chunk and whole checks use the existing IEEE reflected CRC-32. Host metadata records SHA-256 as well. This visualization path leaves persistent FileVault transfers at 64 bytes/hex and does not write Flash during views/progress. The measured timing comparison and transfer sizes are in PHASE_0.4_REPORT.md.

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

Boot notification: `{"event":"boot","firmware":"0.5.0","protocol":1}`. SDK/ROM logs may appear outside JSON. The host bounds its receive buffer, ignores noise/foreign IDs, and detects a boot event as a restart. A request has a 3 second deadline by default; timeouts and I/O failures close the connection in the desktop worker, which retries every 2 seconds. Serial commands are serialized through one worker queue (32 entries). The GUI thread never waits on serial I/O.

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

Neural world creation uses `BIO_NEW <10-field-config> NEURAL` as one checked candidate allocation and atomic state swap. A rejected capacity or allocation leaves the original world intact. `BIO_NEW <config>` remains rule-based; `BIO_NEURAL ON/OFF` resets the current configuration with the same candidate protection.

Host response deadlines remain finite: 3 seconds for USB and 8 seconds for local TCP to tolerate measured Wi-Fi response jitter. An explicit caller deadline overrides the default. Requests are never automatically resent; a timeout reaches the worker error/reconnect path, avoiding duplicate mutations. Firmware partial-frame, send and session deadlines are unchanged.

## Phase 0.6 Image AI extension

Firmware 0.6.0 advertises image_ai within Protocol 1. Existing 192-byte requests, 4096-byte responses, IDs, negotiation, finite deadlines and TCP AUTH remain unchanged. All mutations require the bound owner/session; USB is trusted primary. IA_BIND capability is redacted like AUTH.

| Command | Arguments / behavior |
| --- | --- |
| IA_CAPS | Fixed queue/limits; can query before app start |
| IA_BIND | 32 lowercase hex private host capability; one active owner session |
| IA_BACKEND | ON or OFF; ON liveness expires after 20 seconds |
| IA_NEW | reference32hex width,height,steps,batch,seed,ttlSeconds |
| IA_LIST | Epoch, capacity4, queue bytes, memory/stack and bounded jobs |
| IA_STATUS | uint32 job ID; returns compact actual metadata/reference |
| IA_STATE | id submitted:UUID, running, completed:SHA256, failed:code, cancelled or interrupted:code |
| IA_PROGRESS | id done,total; running state only, bounded actual integer sampler events |
| IA_CANCEL | id; queued cancels immediately, submitted/running requests backend acknowledgment |
| IA_RECON | id existingUUID; only interrupted with exactly the acknowledged UUID |
| IA_DROP | terminal id; explicitly free queue slot |

Embedded bounds: dimensions64–1024 multiples8, steps1–100, batch1–2, uint32seed, TTL10–600 seconds. The conservative host preset further limits each dimension512 and batch1. Full queue returns E_QUEUE_FULL; duplicate reference E_EXISTS; bad transitions E_STATE; owner/session mismatch E_OWNER; unsafe memory E_RESOURCE. Submitted requires backend ON. No full prompts/workflows/images travel to the device. Terminal completion carries an output SHA.

Valid paths are queued→submitted→running→completed, queued→cancelled, submitted/running→cancelled only after cancel request/ack, nonterminal→failed/interrupted and interrupted→submitted only through matching IA_RECON. Direct submitted→completed is permitted when cache/history completes before a running event. Repeated submitted is rejected. HELLO/disconnect interrupts live records/unbinds; service restart clears queue and changes epoch. Stable host references prevent numeric-ID reuse from mutating a different job. Host state is reconciliation evidence, not a substitute for the physical queue.
