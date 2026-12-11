# ESP OS development rules

- Use English for code, identifiers, and technical documentation.
- Work in phases. Phase 0.7 implements Remote PC with explicit local consent and a visible Windows agent; consult docs/ROADMAP.md before expanding scope. Preserve Phase 0.1 diagnostics as a separate target.
- Hardware baseline: ESP32 DevKit V1, ESP32-D0WD-V3 rev 3.1, 240 MHz, 4 MB Flash, CH340 USB serial. Do not assume a fixed serial port; auto-detect and refuse ambiguous matches.
- Require no external modules, sensors, screens, SD cards, paid services, or cloud services.
- Use the existing `.venv/Scripts/python.exe`. Preserve requirements-lock.txt, configs/hardware.conf, and existing working settings. Add only necessary dependencies with an explicit rationale.
- Never modify eFuses, secure boot, or Flash encryption. Never issue a whole-chip Flash erase without explicit user authorization.
- Firmware uploads may rewrite application/bootloader/partition sectors. Never silently format storage. `initialize-filesystem.ps1` is an explicit first-install operation that overwrites ONLY the dedicated filesystem partition.
- Keep the diagnostic firmware USB-controlled and recoverable through the ROM serial bootloader. Host control is allowed only through the Phase 0.7 separately approved local AP -> ESP32 -> trusted USB -> visible Windows agent path; never add generic TCP/BLE/Classic Bluetooth host control.
- Use bounded serial frames, request IDs, finite communication timeouts, and explicit error results. Keep hardware operations separate from the host protocol.
- Keep C++ modules small and avoid unnecessary allocations, long critical sections, and busy loops. FreeRTOS tasks must yield and have bounded completion waits.
- Record before/after heap, historical minimum, largest free block, and heap integrity for subsystem tests. Nominal 520 KB SRAM is not the application heap budget.
- Radio coexistence and persistence changes must be retested on physical hardware. Simulations and unit tests cannot establish hardware success.
- Distinguish passed, failed, skipped, and blocked tests. Retain raw serial evidence and actual tool output; never invent measurements.
- Preserve recovery artifacts, checksums, partition layout, and upload instructions. Never switch a partition layout on an existing data-bearing device without a migration/backup plan.
- Inspect logs/environment.txt, configs/hardware.conf, requirements-lock.txt, and docs/PHASE_0.1_REPORT.md before hardware work. Close serial clients before flashing.
- Run applicable host tests and physical diagnostics, update reports, and create the initial commit only after successful validation of the executed core checks. Clearly document coverage limits.

## Commands

```powershell
.\.venv\Scripts\python.exe tools/validate_environment.py
.\scripts\build.ps1
.\scripts\upload.ps1
# First install only; overwrites the dedicated LittleFS partition:
.\scripts\initialize-filesystem.ps1
.\.venv\Scripts\python.exe tools/hardware_diagnostic.py --cycles 6 --soak-seconds 180
.\.venv\Scripts\python.exe -m pytest tests -q
```

## Production Core rules

- Use scripts/build-core.ps1 and upload-core.ps1 for firmware/core; scripts/build.ps1 and upload.ps1 remain diagnostic-only.
- Preserve data/phase01, diagnostic sources/configuration and recovery/phase01 images. Never overwrite historical evidence when rerunning validation.
- Read docs/CORE_ARCHITECTURE.md, PROTOCOL.md, RESOURCE_BUDGET.md and PHASE_0.2_REPORT.md before core changes.
- Production omits Bluetooth; do not reserve or initialize it by default. All radios and apps start off.
- No partition migration without evaluated layouts, verified affected-data backups and a tested restore method. No OTA rollback or independent recovery claims without implementation and physical evidence.
- Protocol 1 uses 192-byte requests, 4096-byte responses, strict IDs/arity, finite deadlines, negotiation and structured errors. USB remains primary. Network commands require authentication and must not reveal bootstrap credentials.
- Desktop I/O stays in the worker thread; never block the Qt event loop. Offline cards must not show invented connected telemetry.
- Keep static apps trusted and bounded; admission estimates are not memory protection. Never free live task resources after a failed stop.
- Validate task cleanup, resource rejection, safe mode, settings/filesystem persistence, watchdog and GUI communication on actual hardware. WDT_TEST CONFIRM deliberately resets the board; do not run it during ordinary desktop use.
- Run host regressions and applicable physical acceptance tests, report passed/failed/skipped/blocked separately, and commit only after validation.

## FileVault and wireless rules

- Preserve all data/phase01 and data/phase02 evidence and reports. New Phase 0.4 acceptance outputs belong under data/phase04; preserve data/phase03.
- Read docs/FILEVAULT.md, WIRELESS_SERVICES.md, STORAGE_DECISION_0.3.md and PHASE_0.3_REPORT.md before storage/wireless changes.
- Never expose physical filesystem paths through ordinary FileVault operations. Keep the virtual / namespace inside /vault and protect system/stage files.
- Preserve 192-byte input/4096-byte output bounds. Transfer chunks are at most 64 bytes, ordered/session-owned, CRC checked and individually acknowledged.
- Upload into the dedicated stage, verify full length and SHA-256 by readback, then rename atomically. Never truncate/delete a valid destination before verification. Downloads use verified local temporary files.
- Enforce quota, max-file/path/depth/entry limits and actual free-space reserve. Metadata costs are real; derive near-full test payloads from measured filesystem allocation.
- Do not free transfer resources unsafely or stop FileVault/Wi-Fi during a transfer. Cancel/timeout/disconnect/boot cleanup must preserve prior valid files.
- Backups require manifests, compatible schema, strict paths/duplicates/size limits and SHA-256 verification before any restore. Preview replacements and require explicit user confirmation.
- Keep progress/logs/telemetry in RAM. No per-chunk NVS writes. Document payload-write budget without inventing Flash erase-cycle counts.
- AP password and TCP token are independent and rotate as one NVS record over USB while Wi-Fi is stopped. Never log credentials; raw NVS backups stay private and ignored.
- Local TCP is not TLS. AP-only trusted local use is the tested baseline. Do not imply Internet/station/TLS support or firmware installation.
- Desktop transfers stay in the worker with bounded jobs, direct cancellation, connection-generation checks and verified local previews. Never show invented file timestamps.
- Keep BioSim, PixelForge and FileVault available in the registry; Neural Lab is activated in Phase 0.5; Image AI is activated in Phase 0.6; Remote PC is activated in Phase 0.7; Firmware Hub and System Center remain explicitly unavailable. Firmware Hub installation remains out of scope until its authorized phase.

- Restore previews must validate union entry limits, directory/file conflicts and conservative directory metadata space before mutation; firmware admission still rechecks actual free space. Budget warm radio-off memory from measured telemetry: network initialization can retain heap/tasks until restart.


## Phase 0.4 creative engines

- Primary BioSim and PixelForge algorithms execute on the physical ESP32; desktop code renders, configures and exports device results only. Neural Lab is Phase 0.5.
- Preserve data/phase01, data/phase02, data/phase03 and their reports; use data/phase04 for new evidence and record the exact tested binary hashes.
- BioSim uses a packed world and fixed organism pool; never allocate per cell/organism. Seeded replay must preserve PRNG, inherited traits and algorithm counters; timing measurements are not deterministic state.
- PixelForge uses indexed-color buffers and bounded integer algorithms; do not substitute host-generated artwork or trained AI images for device output.
- Keep original frame limits/authentication and resource margins. RAM views are immutable, session-owned, bounded, checksummed, ordered, cancellable and expiring; new HELLO/disconnect cleans the previous view.
- Resizing validates free heap and the largest block before and after allocation; reject unsafe concurrency rather than weakening margins. Account for measured radio transient/retained costs.
- Save/load uses FileVault path/quota/staging checks and versioned integrity-checked formats. No per-tick persistence; malformed loads must preserve the current state.

- Read docs/BIOSIM.md and PIXELFORGE.md before engine changes. Preserve deterministic file/version semantics and original protocol bounds; revision-tag cancellation and compare captured image palette/parameters before saving history entries.
- Use fresh Phase 0.4 evidence labels/namespaces; never overwrite earlier failed results or delete unverified user files. Keep raw backups/credentials and local favorites out of Git.

## Phase 0.5 neural rules

- Use data/phase05 for new evidence; preserve data/phase01–04, prior phase reports, environment, diagnostic target, partition CSV and recovery images.
- Physical inference executes on ESP32. Host training/reference/quantization must be labelled. Never fall back silently to PC inference.
- Validate complete NN05 headers, dimensions, offsets, numeric metadata and CRC before candidate activation. Preserve old active models on failure.
- Keep FP32 arithmetic and deterministic INT8/INT16 semantics explicit. Reject unsupported operators; compare complete layer tensors on hardware.
- No per-inference allocations or Flash writes. Account for models, activations, traces, stacks, validation candidates and views; preserve existing margins/radio reserves.
- Standalone physical numerical fixtures must pass before implementing optional BioSim neural behavior. Rule mode and old BS04/BC04 saves remain compatible.

- Neural world creation must use the single checked `BIO_NEW <config> NEURAL` candidate/swap; never replace an existing world via a preliminary rule-world reset. Failed admission must preserve its CRC.
- Selecting/importing an integer-only model must clear unrelated FP32 training/calibration weights. Label reference results, raw scores and mathematically supported probabilities explicitly; verify captured model identity before physical tensor comparison.
- Host request deadlines are 3 seconds on USB and 8 seconds on local TCP, with explicit caller overrides. Never automatically resend a timed-out mutation. Preserve device authentication, partial-frame/send/session deadlines.
- New physical acceptance suites must record the exact firmware component hashes and use fresh output/fixture labels. Keep incomplete/failed evidence separate from selected final passes; distinguish native OS input, automated real-widget flows and host tests.

## Phase 0.6 Image AI rules

- Preserve data/phase01–05, prior reports/configuration/diagnostics, partitions and recovery images. New evidence uses fresh data/phase06 labels.
- ESP32 owns bounded authoritative queue metadata; diffusion/workflows/prompts/full PNGs stay on the authorized host. No per-progress Flash writes or per-job embedded allocations.
- Keep loopback-only backend origins, typed reviewed built-in workflows and bounded HTTP/output data. Imported workflows remain inert. No automatic custom nodes, model downloads, upgrades or backend startup.
- Persist uncertainty before POST; never automatically resend timed-out submissions. Reconcile the same acknowledged UUID. Verify device reference before mutating/submitting a restored row; numeric IDs alone are unsafe after restart.
- Cancel only owned backend UUIDs. Never send global interruption; disable running cancellation unless per-prompt semantics/source compatibility were verified.
- Keep all device I/O in the existing worker and backend I/O off the Qt event loop. Retain finite deadlines, redaction, margins and independent USB access if backend unavailable.
- Private owner capability/history/backups stay ignored. Prompt retention must be visible/configurable. Confirm local gallery deletion and preserve backend originals.
- Label deterministic backend fixtures, host tests, native Windows interactions and actual diffusion separately. No claims of GPU peak allocation, literal cable/interpreter interruption, OOM or maximum coexistence without executed evidence.
- START_ESP_OS.bat uses the existing venv from any cwd and never compiles/uploads/erases. Remote PC is implemented in Phase 0.7; Firmware Hub remains Phase 0.8.


## Phase 0.7 Remote PC rules

- Read REMOTE_PC.md and REMOTE_PC_SECURITY.md before host-control changes. Preserve prior phases, environment, diagnostics, partitions and recovery. New evidence belongs in data/phase07 with fresh labels.
- Default OFF; no persisted authorization, hidden agent, startup service, shell, remote arguments, unrestricted executable launching, screenshot collection, clipboard reading or keylogging.
- Separate volatile USB host capability, single-use pairing code, explicit matching local approval, capability masks, IP/token ownership, exact sequences, expiration and bounded queue/rate/deadlines are mandatory. Generic network authentication never grants PC control.
- Validate actions independently on ESP32 and Windows. Input requires the exact approved foreground HWND/PID/path; refuse standard dialogs, unrelated apps, interpreters and security surfaces. Preserve PyAutoGUI fail-safe and Unicode/control-character bounds.
- Keep local STOP independent of the remote controller. Set cancellation before waiting for input locks. Explicit Down must be armed in the visible UP-only guard first. Preserve guard parent/heartbeat/deadline monitoring and fail closed if it exits.
- Release/discard/revoke on disconnect, expiry, overflow, target loss, rejected input, shutdown or reboot; never automatically retry a timed-out action or silently restore old consent.
- Storage mutations revoke and release before Flash writes; fresh local enable/approval follows. Preserve worker serialization and leases between read-only transfer requests; do not weaken safety deadlines to hide stalls.
- AP-only trusted local HTTP is not TLS. Preserve exact Host/Origin checks, strict bounded parser, volatile header-only credentials, no URL secrets and no ordinary credential/typed-text logging. Never expose private paths/titles through telemetry.
- Run input tests only in a visible explicitly approved isolated fixture. Record protocol fixture ACKs, actual Windows input, real mobile user observations and unexecuted coverage separately. Preserve failed attempts and exact tested binary hashes.
- Run host regressions, physical acceptance, read-only Flash verification and preservation audit before committing/packaging. Leave production firmware running, desktop USB-connected and control disabled unless the owner explicitly starts a fresh session.

## Laptop Internet connection — owner instruction

- Never switch the laptop to ESP-OS-Core or another ESP32 access point. Do not change, disconnect, add or remove laptop WLAN profiles. The laptop must retain its ordinary Internet connection so Codex remains reachable.
- Use trusted USB serial for laptop-to-ESP32 communication. Use the owner's iPhone for actual ESP32 AP/controller testing; request manual phone interaction when necessary.
- Automated PC-to-AP fixtures are blocked under this topology, not passed or silently rerun with a network override. The shared network helper and standalone legacy WLAN-test entry points enforce this rule.
- Do not run legacy Wi-Fi switching tools or bypass network_policy.py. A future change to this constraint needs an explicit new owner instruction. Read-only diagnostics are allowed; no Windows privacy/security setting changes are authorized.

## Phase 0.7 transport and acceptance continuation

- Current production uses exact-origin HTTP pairing plus a single authenticated bounded WebSocket stream on AP port7342. Header-only credentials, exact sequences, token/IP ownership and independent host/action/hold deadlines remain mandatory. No automatic reconnect, replay or uncertain fallback.
- Browser stream open/reply/receive watchdogs remain2000ms. The proposed3000ms expansion was automatically rejected and was never applied. Do not reinterpret general continuation as approval for that safety-limit change.
- Keep current-image USB/host/JS/Flash results distinct from earlier-candidate AP/Windows fixtures and actual phone observations. Empty USB ticks do not count as remote actions. Do not close Phase0.7 until the required current iPhone stability and manual disconnect/recovery gates are physically observed.
- Preserve the fail-closed phase07_release_gate. A final package requires complete=true, successful required readiness checks, mobile_status=passed, final native controlOFF, current source/binary/preservation audit and a clean validated local commit. Optional legacy laptop/AP tests remain blocked by owner topology, without an override.

## Phase 0.7.1 repair rules

- Phase0.7 remains OPEN until current actual iPhone five-minute/100-action acceptance, required physical disconnect/recovery/STOP gates, regressions, component/source/preservation/credential audits and final USB-connected/controlOFF readiness pass. Do not begin Phase0.8 or produce a completion commit/package early.
- Keep input execution separate from short state/UI locks; safety/contact checks must run independently of a blocked executor. Do not renew consent while previous input release/device ownership teardown is pending.
- Call native browser timers with a valid Window receiver (for example globalThis.setTimeout through a wrapper). Preserve the existing2,000ms stream deadlines; any proposed safety deadline change requires separately documented justification and explicit owner authorization.
- Keep all diagnostics numeric/bounded/payload-free. Browser/device/host clocks are independent; correlate sequence/action/session IDs and never subtract unrelated timestamps. Exact ACK sampling is not a complete OS-execution counter. Empty USB ticks, host socket stubs and prior candidates are not current real phone actions.
- Use fresh evidence labels; preserve failed/incomplete attempts, source hashes and original owner error messages. Phone testing uses the owner's iPhone12Pro Chrome while the laptop remains on ordinary Internet/USB. No laptop WLAN/profile/adapter/routing/DNS changes or legacy overrides.

## Phase 0.8 owner authorization

The owner explicitly authorizes Firmware Hub development despite remaining Phase0.7 acceptance coverage. The older prohibition on beginning0.8 is superseded by this instruction. Keep Phase0.7/0.7.1 formally OPEN and their release gate unchanged. Carry outstanding100-action/category, physical Wi-Fi/USB/STOP/release/fresh-consent coverage to Phase1.0. No fabricated completion commit or successful Phase0.7 package. Preserve repair071b and the existing partition map; Firmware Hub is a host USB application, with no network flashing endpoints.

## Phase 0.8 validated scope and Phase1.0 debt

- Owner explicitly authorized0.8 despite incomplete0.7 evidence. Preserve the Phase0.7 release gate and outstanding physical/input coverage for Phase1.0; development checkpoints never certify it.
- Firmware Hub is a desktop USB/ROM tool; no network endpoint, startup flashing, imported script execution, arbitrary layout migration, erase-chip, autoformat or security/eFuse changes. Keep repair071b0.7.1 and the existing partition map.
- Require exact component metadata/hashes and explicit local preview/consent. Normal install writes app0 only after verified private snapshots and unchanged protected-component checks. Restore is explicit, same-device and backed up first; cancellation during writes is deferred through verification, not atomic rollback.
- Preserve actual failed attempts. NVS user entries must match; only typed boots/booting in esp-os-core may differ across boot transitions. Never relabel missing credentials/file comparisons as preserved data.

## Phase 0.9 desktop integration

- Keep existing page identities/worker ownership; shell_ui.py provides shared navigation/theme/System Center. Host-only Firmware Hub/System Center open desktop pages, not MCU START commands.
- STATUS retains1s completion-based target, details3s, logs on-demand/view; do not weaken active Remote PC/guard deadlines. Presentation caching must still update active/visible authorization banners.
- Label unavailable utilization/task CPU/full Flash usage; app arena/budget/stack fields have distinct meanings. Preserve65536/32768B reserves and user data.
- No Phase1.0 packaging until explicitly requested; carry Phase0.7 acceptance debt without fabricated passes. Do not rerun destructive0.8 recovery for cosmetic-only changes.

## Phase 1.0 desktop packaging

- Desktop1.0.0 is separate from unchanged repair071b0.7.1. No firmware rebuild for desktop versioning. Normal startup and installer/uninstaller never open Flash workflows.
- Frozen public assets live beside ESP OS.exe; mutable profiles/private backups default to LocalAppData/ESP OS outside install. Preserve source-project data paths and never automatically export owner content into packages.
- Keep the separate console tools/ESP OS Tools.exe for fixed esptool and UP-only guardian dispatch; windowed GUI stdout/stdin cannot replace private console pipes. Preserve original guard/action/contact/hold deadlines.
- Package only explicit public allowlists; exclude credentials/NVS/LittleFS backups, approvals/journals, model checkpoints/datasets and user paths. Include applicable dependency licenses/source. Uninstall deletes owned files/empty directories only and preserves profile data.
- Final release still requires the unchanged Phase0.7 release gate. The owner authorized a labelled1.0.0-rc.1 candidate while physical phone coverage is blocked; never infer final acceptance from owner confirmation without the required instrumented records. No external push.

## PixelForge1.1 development

- Preserve v1.0.0-rc.1/recovery-phase08/distribution as baseline; develop on separate branch. Advanced rendering stays meaningful ESP32 work; label Windows crop assembly/export separately.
- PIX_ADV31fields fit existing80/129-byte tokens/192-byte frames. Keep legacy status/view/PX04 separated from128-color rectangular output, and preserve all33golden outputs.
- One output crop≤16384B, no per-pixel allocation, original task/radio/heap reserves. Only physically tested native/crop limits are exposed; no512/1024/animation/editor/native-import claims. Keep fresh data/phase11 evidence and actual image galleries; never replace them with host/AI art.
- Final app-only writes need verified private backup/protected components; no partition/eFuse/format/erase changes. Do not reopen0.7acceptance or promote a final release from this checkpoint.


## PixelForge Studio 2.0 checkpoint

- Preserve a03443a/recovery-phase11 and v1.0.0-rc.1. Studio20 is a development subset; read PHASE_2.0_REPORT/PIXELFORGE_LIMITATIONS and the compact journal before expanding it. Do not certify deferred rigs/worlds/nodes/VM or unrelated0.7 gates.
- Keep PF11 kinds0–6 and33goldens exact. New fixed geometry kinds7–9 use bounded analytic/rasterized components, no per-pixel allocation or full depth buffers. Only measured≤128crops/≤256assembly are exposed.
- PIX_CVIEW is explicit negotiated RLE8-v1 with raw fallback, encoded and decoded CRCs and unchanged session/transport/deadlines. Never weaken authentication/reserves for throughput.
- Schema2 assets include renderer version; normalize crop coordinates from whole-asset identity. Historical PF11 pixel+palette favorites need exact recognized legacy content checks; do not accept arbitrary mismatches.
- Windows edits/planning/palettes must keep ESP32 source bytes immutable and host/hybrid provenance explicit. Validate before allocation. Enforce combined undo/redo budget, project/canvas/layer limits and unsaved-close cancellation. Imported content remains inert.
- Preserve failed candidate galleries, finite measurement scope and exact tested hashes. New evidence uses fresh data/phase20 labels; no raw backups/credentials in Git/packages. App-only updates need fresh within-transaction verified snapshots and protected-component checks. Preserve laptop networking and leave USB/RemotePCOFF at handoff.
