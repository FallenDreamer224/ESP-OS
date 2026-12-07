# FileVault 0.3

FileVault is a real, explicitly activated ESP OS service. Start it from Applications or the FileVault page; it remains off after boot until requested. It operates on internal LittleFS only and requires no SD card or external module.

## User storage and limits

User paths are virtual: `/` maps to physical `/vault`. Existing Core settings/files and diagnostic/recovery data are outside this namespace. `system`, hidden components, `diagnostic.txt` and `core-state.txt` are reserved. Ordinary operations cannot reach them. Paths reject traversal, repeated separators, malformed percent encodings, NUL, backslashes, unsupported characters and excessive depth/length.

- File limit: **98,304 bytes (96 KiB)**.
- Default/max user quota: **196,608 bytes (192 KiB)**; USB-configurable minimum 4,096 bytes.
- Namespace limit: **64 files and directories combined**, four path components, 32 characters per component, 63 decoded path characters, 80 encoded bytes.
- Names support ASCII letters/digits, spaces, dot, dash and underscore. Leading-dot components and reserved names are rejected. Percent-encoding transports spaces; unsupported Unicode names fail explicitly.
- Directory listings are paginated at eight entries. File sizes and hashes are actual device values; unavailable timestamps are returned as `null` and shown as unavailable.
- Free-space admission preserves **24,576 bytes** plus actual existing filesystem allocations. A replacement needs room for the entire staged file while retaining the old valid file. Directory metadata consumes space independently of the user payload quota.

The desktop provides folder/breadcrumb navigation, native file/folder icons, filtering, multi-file selection, file upload/download, new files/folders, rename, nonrecursive deletion of empty directories, refresh, a bounded transfer queue, measured progress/speed, cancellation and local text/image previews after verified download. Drag/drop accepts local files, not recursive directory imports. Folder trees can be backed up/restored through the archive workflow. Destructive replacement/deletion requests require confirmation in the UI.

## Streaming and commit semantics

Transfers use the existing protocol-1 line framing: maximum 192-byte requests and 4096-byte responses remain enforced. Each acknowledged chunk carries up to 64 payload bytes, hex encoded, with transfer ID, expected offset, explicit length and CRC-32. Hex encoding and stop-and-wait are deliberate tradeoffs: no binary/parser mode switch, no unbounded socket/file buffering, and the same implementation on USB and TCP. Throughput is measured rather than inferred from baud/link rate.

Only one global transfer is admitted at a time. It belongs to an authenticated/negotiated transport session, not merely a client-supplied transfer ID. The embedded I/O/hash buffer is 256 bytes; no file-sized allocation occurs. SHA-256 uses the installed Arduino Core Hash library's SHA256Builder. Host upload/download/backup code also streams files in bounded blocks.

Uploads write `/.fv-stage.tmp`, leaving the existing destination intact. Completion requires exact byte count, SHA-256 agreement with the begin request and completion request, and an independent staged-file readback hash. Only then does LittleFS rename the stage over the target. [Upstream LittleFS](https://github.com/littlefs-project/littlefs#usage) documents rename as atomic; cancellation/disconnect/restart and physical power-interruption tests determine the actual coverage in PHASE_0.3_REPORT.md. No whole-filesystem transaction or guaranteed immunity to failing Flash hardware is implied.

Download metadata includes the device-computed SHA-256. The client validates every ordered chunk and the final digest, writes a temporary local file beside the destination, flushes it, then uses `os.replace`. Existing local content remains unchanged on failure/cancellation. Interrupted transfers restart from the beginning; byte-range resume across connections is not implemented.

Active transfers reject conflicting metadata changes, FileVault/Wi-Fi shutdown and Core filesystem probes. Explicit USB restart/safe mode first cancels the transfer. TCP disconnect and new negotiation release the old session; inactivity expires after 15 seconds. USB port close cannot always be sensed by firmware immediately: a new HELLO or the timeout performs cleanup. Boot removes only the known stale stage; mount failure never triggers formatting.

## Verified backups and restore

The portable ZIP contains `manifest.json` and `files/<virtual path>`. Manifest fields identify format `esp-os-filevault`, schema 1, protocol 1, source device, directories, file sizes and SHA-256 digests. Only files in the user namespace are included; NVS credentials and system files are not FileVault backup content.

Before restore, the client verifies the entire manifest/archive: compatibility, every size/hash, path policy, directory parents, duplicate/missing/unexpected entries, file/entry/total limits, and device capacity/quota/staging reserve. Preview also checks the combined existing/restored entry count, directory/file conflicts and conservative 8 KiB allocation allowance per new directory. This is a conservative preflight estimate; the firmware rechecks actual space at every operation. It never blindly extracts ZIP paths. A restore preview lists replacement targets and requires explicit confirmation. Each restored file uses the same verified atomic upload path. A multi-file restore is **not** an all-or-nothing filesystem transaction; already completed files remain committed if a later operation fails. Backups capture verified per-file contents, not a global live-filesystem snapshot while another client is editing it.

## Endurance and recovery

Telemetry, transfer progress and logs remain in RAM. No per-chunk NVS state or persistent journal is written. Quota/SSID/credential changes occur only on explicit commands; unchanged quota/SSID values are not rewritten. Upload data and required filesystem metadata are written only for requested file operations. The legacy Core boot counter/startup marker remains a small per-boot NVS cost.

The validation workload uses deterministic small files for at least 50 mixed cycles, a bounded sustained test and a few large benchmarks. Reports distinguish payload bytes committed from actual Flash program/erase cycles, which are not instrumented. No unsupported lifetime/erase-cycle guarantee is made for the installed Flash chip.

The original partition map is retained; see STORAGE_DECISION_0.3.md. ROM USB recovery and preserved diagnostic/Core component images remain available. FileVault does not install firmware. See `recovery/README.md` and `tools/filevault_cli.py` for local backup, preview and explicit restore commands.

Reference: [LittleFS atomic file operations](https://github.com/littlefs-project/littlefs). Actual test results remain the authoritative evidence for this build/device.
