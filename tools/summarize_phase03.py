"""Summarize recorded Phase 0.3 evidence; never run hardware or invent results."""
from collections import Counter
import hashlib,json,re,shutil,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'data/phase03'
def read(name):return json.loads((D/name).read_text(encoding='utf-8'))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,data):path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
def main():
    protected=['data/phase01','data/phase02','firmware/diagnostic','recovery/phase01','docs/PHASE_0.1_REPORT.md','docs/PHASE_0.2_REPORT.md','requirements-lock.txt','configs/hardware.conf','configs/diagnostic.json']
    diff=subprocess.check_output(['git','diff','--name-only','039cf8e','--',*protected],cwd=ROOT,text=True).strip()
    previous=json.loads((ROOT/'data/phase02/artifacts.json').read_text(encoding='utf-8'))['binaries']
    phase02={p.name:digest(p) for p in (ROOT/'recovery/phase02').glob('*.bin')}
    write(ROOT/'recovery/phase02/sha256.json',phase02)
    preservation={'baseline':'039cf8e','protected_paths':protected,'changed':diff.splitlines(),'tests':[{'name':'historical_evidence_diagnostics_configuration_unchanged','status':'passed' if not diff else 'failed'},{'name':'preserved_phase02_components_match_recorded_hashes','status':'passed' if phase02 and all(previous.get(k)==v for k,v in phase02.items()) else 'failed'},{'name':'production_partition_csv_unchanged','status':'passed' if (ROOT/'firmware/core/partitions.csv').read_bytes()==(ROOT/'firmware/diagnostic/partitions.csv').read_bytes() else 'failed'}]}
    write(D/'preservation.json',preservation)
    for source,target in [('core-compile.txt','compile.txt'),('core-upload.txt','upload.txt'),('phase03-fs-read.txt','filesystem-read.txt'),('phase03-fs-extract.txt','filesystem-extract.txt')]:shutil.copy2(ROOT/'logs'/source,D/target)
    binary=json.loads((ROOT/'builds/core/sha256.json').read_text())
    artifacts={'sources':{p.relative_to(ROOT).as_posix():digest(p) for folder in ['firmware/core','desktop','tools','scripts','configs','tests'] for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts},'binaries':binary,'physical_application':read('flash-verification.json'),'provenance':'The full FileVault/core regressions preceded the final network-only batching/authentication hardening. FileVault logic was unchanged; final-binary USB, Wi-Fi, GUI, filesystem, cold-power and readiness checks followed. filevault-tested-build.json identifies the earlier binary.'}
    write(D/'artifacts.json',artifacts)
    sources=[('Core regression','core-regression/hardware.json'),('FileVault acceptance','filevault.json'),('Final Wi-Fi/TCP','wireless.json'),('Final USB','final-usb.json'),('Live desktop worker','desktop.json'),('Desktop TCP and reconnect','desktop-wireless.json'),('Final backup/restore preflight','final-backup.json'),('Physical filesystem inspection','filesystem.json'),('Physical application verification','flash-verification.json'),('Cold power loss','power-cycle.json'),('Preservation audit','preservation.json'),('Final connected readiness','final-readiness.json')]
    groups=[]
    host=ET.parse(D/'host-tests.xml').getroot();cases=host.findall('.//testcase');hc=Counter('failed' if c.find('failure') is not None or c.find('error') is not None else 'skipped' if c.find('skipped') is not None else 'passed' for c in cases)
    groups.append({'name':'Host pytest','source':'host-tests.xml','counts':dict(hc)})
    for label,name in sources:
        d=read(name);groups.append({'name':label,'source':name,'counts':dict(Counter(t['status'] for t in d['tests']))})
        if d.get('error'):raise RuntimeError(f'Unresolved final evidence error: {name}')
    counts=Counter()
    for g in groups:counts.update(g['counts'])
    if counts['failed'] or counts['blocked']:raise RuntimeError('Validation has unresolved failures/blocks')
    native=read('native-session.json');jobs=native['jobs'];native_checks=[]
    for suffix in ['txt','png']:
        local=D/f'native-preview.{suffix}'
        for op in ['upload','preview']:
            matching=[j for j in jobs if j['operation']==op and j['args'].get('path')==f'/native-preview.{suffix}']
            ok=bool(matching) and matching[-1]['value']['sha256']==digest(local)
            native_checks.append({'name':f'native_{op}_{suffix}_known_sha256','status':'passed' if ok else 'failed'})
    native_checks.append({'name':'native_folder_navigation_response','status':'passed' if any(j['operation']=='list' and j['args']['path']=='/accept' for j in jobs) else 'failed'})
    native_evidence={'tests':native_checks,'observed_actions':['Opened native Windows multi-file dialog and uploaded deterministic text/image fixtures to the physical ESP32.','Double-clicked text file; read the expected two-line local preview.','Double-clicked PNG; observed the expected deterministic gradient.','Double-clicked accept folder; breadcrumb and physical child listing updated.'],'method':'Computer Use skill, native Windows input and screenshots; verified worker job records in native-session.json. GUI delete/credential dialogs were not exercised through Computer Use.'}
    write(D/'native-ui.json',native_evidence)
    if any(t['status']!='passed' for t in native_checks):raise RuntimeError('Native validation evidence missing')
    skipped=[{'name':'Reinstall Phase 0.1 Bluetooth/BLE/Classic RF matrix','status':'skipped','reason':'Production deliberately omits Bluetooth; original physical evidence, firmware and host regressions preserved. No new RF result claimed.'},{'name':'Optional station mode','status':'skipped','reason':'Deferred pending LAN credential provisioning/threat model/AP+USB coexistence validation.'},{'name':'TLS/application encryption','status':'skipped','reason':'Not implemented; requires certificate/pinning/handshake peak/stack and recovery measurements. Trusted local WPA2 AP only.'}]
    write(D/'summary.json',{'automated_groups':groups,'automated_counts':dict(counts),'native_record_checks':native_checks,'optional_coverage':skipped,'unresolved_failed':0,'unresolved_blocked':0})
    usb=read('final-usb.json');wifi=read('wireless.json');vault=read('filevault.json');gui=read('desktop.json');co=read('coexistence.json')['samples'];power=read('power-cycle.json');ready=read('final-readiness.json')
    compile_text=(D/'compile.txt').read_text(encoding='utf-8');linked=int(re.search(r'Sketch uses (\d+)',compile_text)[1]);static=int(re.search(r'Global variables use (\d+)',compile_text)[1]);remaining=1900544-linked
    mem={'firmware_linked_bytes':linked,'firmware_delta_bytes':linked-1039364,'application_image_bytes':(ROOT/'builds/core/core.ino.bin').stat().st_size,'app_partition_bytes':1900544,'remaining_linked_bytes':remaining,'static_bytes':static,'static_delta_bytes':static-53440,'runtime_heap_pool':usb['samples'][0]['heap_total'],'idle_heap':usb['samples'][0]['heap'],'vault_heap':next(x['heap'] for x in usb['samples'] if x['stage']=='vault_active'),'usb_transfer_heap_min':min(x['heap'] for x in usb['samples'] if x['stage'] in ['upload','download']),'wifi_transfer_heap_min':min(x['heap'] for x in wifi['samples']),'historical_min_wifi_stress':min(x['minimum'] for x in wifi['samples']),'largest_min':min(x['largest'] for x in usb['samples']+wifi['samples']),'loop_stack_watermark_min':min(x['loop_stack_highwater'] for x in usb['samples']+wifi['samples']),'warm_heap':usb['warm_heap'],'throughput':usb['transfers']+wifi['transfers'],'final':ready['status']}
    write(D/'baseline.json',mem)
    table='\n'.join(f"| {g['name']} | {g['counts'].get('passed',0)} | {g['counts'].get('failed',0)} | {g['counts'].get('skipped',0)} | {g['counts'].get('blocked',0)} | `{g['source']}` |" for g in groups)
    speed='\n'.join(f"| {t['transport']} | {t['direction']} | {t['size']:,} | {t['seconds']:.3f} | {t['bytes_per_second']:.1f} |" for t in mem['throughput'])
    budget=f'''# Current resource budget - Phase 0.3

Measured on the physical ESP32-D0WD-V3 rev 3.1 at 240 MHz, 4 MiB Flash, no PSRAM. Existing Core 4.0.0 and dependencies are unchanged. Source/binary hashes: data/phase03/artifacts.json. Earlier measurements remain in PHASE_0.1_REPORT.md and PHASE_0.2_REPORT.md.

| Measurement | Phase 0.2 baseline | Final Phase 0.3 |
| --- | ---: | ---: |
| Linked firmware | 1,039,364 B | {linked:,} B (+{linked-1039364:,}) |
| Static globals | 53,440 B | {static:,} B (+{static-53440:,}) |
| Remaining linked app budget | 861,180 B | {remaining:,} B |
| Runtime heap pool | 334,624 B | {mem['runtime_heap_pool']:,} B |
| Idle free heap | 284,092 B | {mem['idle_heap']:,} B |
| FileVault active, warm | unavailable | {mem['vault_heap']:,} B |
| Wi-Fi AP + FileVault, no TCP client | approximately 226,724 B (Wi-Fi only) | {co[2]['heap']:,} B |
| USB transfer sampled free-heap minimum | unavailable | {mem['usb_transfer_heap_min']:,} B |
| Wi-Fi transfer sampled free-heap minimum | unavailable | {mem['wifi_transfer_heap_min']:,} B |
| Historical minimum after TCP slow-reader/stress | unavailable | {mem['historical_min_wifi_stress']:,} B |
| Smallest sampled largest free block | 110,580 B | {mem['largest_min']:,} B |
| Smallest loop stack watermark in final USB/TCP tests | unavailable | {mem['loop_stack_watermark_min']:,} B |

The runtime pool is not the nominal 520 KiB SRAM. Linker RAM, available heap, historical minimum and largest block are different measurements. The lower TCP historical minimum includes network/slow-reader allocation peaks, not only file buffers. After Wi-Fi shutdown this run retained approximately 19 KiB and three additional network-related tasks while the radio was off; this persisted beyond the immediate stop interval. A cold restart returned to the fresh idle baseline. Budget future modules against actual warm telemetry, not an assumption of full radio-off reclamation. Repeated transfer checks show stable heap and valid allocator state, not a lifetime leak guarantee.

FileVault declares 2,048 B admission budget and owns Vault=64. No extra FileVault task is created. Embedded file/hash scratch is 256 B; TCP TX batching is separately 256 B; payload chunks are 64 B, encoded at 128 hex characters. Files/crypto/Core objects allocate additional bounded memory; the buffers are not the whole subsystem cost. Ten warm post-transfer samples were identical at {usb['warm_heap'][0]:,} B. Final connected Core has {ready['status']['tasks']} tasks.

Admission margins remain: 65,536 B free floor, 32,768 B largest-block minimum, plus 6,144 B allocator/task allowance. Pulse reserves 4 KiB, Counter 8 KiB with 3 KiB stacks; Wi-Fi declares 60 KiB, FileVault 2 KiB. These are conservative admission estimates for trusted static modules, not MPU isolation or hard allocator quotas. Bluetooth remains omitted. Future model arenas must fit both the measured remaining heap and contiguous-block budget with radio activity; do not spend all current headroom.

## Partition layout - retained

| Region | Offset | Bytes |
| --- | --- | ---: |
| NVS | 0x9000 | 20,480 |
| OTA metadata | 0xe000 | 8,192 |
| app0 | 0x10000 | 1,900,544 |
| app1 | 0x1e0000 | 1,900,544 |
| LittleFS (legacy spiffs label) | 0x3b0000 | 262,144 |
| Core dump | 0x3f0000 | 65,536 |

No migration, autoformat or whole-chip erase. A second slot does not imply implemented OTA/rollback/recovery firmware. See STORAGE_DECISION_0.3.md for balanced 2x1.5 MiB/896 KiB FS, single 2 MiB/1,920 KiB FS, and single 3 MiB/896 KiB FS alternatives and migration prerequisites. Current limits are 96 KiB/file, up to 192 KiB logical quota, 64 entries and 24 KiB actual-free staging reserve. Physical near-full usage reached 233,472/262,144 B and rejected further writes safely.
'''
    (ROOT/'docs/RESOURCE_BUDGET.md').write_text(budget,encoding='utf-8')
    report=f'''# ESP OS Phase 0.3 validation report

Validation date: 2026-12-06 (America/Mexico_City). Project: C:\\Users\\yev\\Documents\\ESP-OS. Baseline commit: 039cf8e. Hardware: physical ESP32-D0WD-V3 rev 3.1, dual-core 240 MHz, 4 MiB Flash, no PSRAM, CH340 automatically detected as COM5.

## Outcome

FileVault is implemented and installed as the first working end-user application. The native Windows desktop performs real USB/authenticated TCP transfers, file/folder operations, streaming verification, cancellation, backup/restore previews and local text/image previews. Independent network credentials rotate over trusted USB. The original partition layout, Phase 0.1/0.2 evidence/configuration and diagnostic recovery target remain preserved. Core and FileVault are running with the native desktop connected over USB at final readiness capture.

No package upgrade, external hardware, paid cloud, filesystem format, whole-chip erase, eFuse/security setting change, Bluetooth initialization or firmware-installation service was introduced.

## Executed tests

All references below are relative to data/phase03. Negative-command tests pass only when the expected rejection occurred on actual hardware. Host pytest is distinguished from hardware/GUI tests.

| Group | Passed | Failed | Skipped | Blocked | Evidence |
| --- | ---: | ---: | ---: | ---: | --- |
{table}

Automated total: **{counts['passed']} passed, {counts['failed']} failed, {counts['skipped']} skipped, {counts['blocked']} blocked** within these executed suites. Native session records independently validate {len(native_checks)} upload/preview/navigation SHA/path outcomes; Computer Use observations confirm the actual native dialog, text preview, gradient image preview and folder breadcrumb. These are not counted again in the automated total. Three explicitly skipped optional/diagnostic coverage items are listed below.

The 488-assertion Core regression and 302-assertion FileVault suite ran on the earlier Phase 0.3 acceptance build before final network auth/output hardening. FileVault logic was unchanged afterward. Final-binary USB (8 assertions), Wi-Fi (76), GUI (11), raw filesystem, Flash digest, cold-power and readiness checks followed. filevault-tested-build.json and artifacts.json document provenance; do not describe every earlier assertion as executed against the final hash.

Core regression covers protocol bounds/version/arity, resource rejection, application start/stop cleanup, safe startup, NVS persistence, watchdog reset/recovery, 30 lifecycle cycles and a {read('core-regression/hardware.json')['soak_actual']:.3f}-second soak. The separate Phase 0.1 Bluetooth/RF firmware was not reinstalled; preserved evidence and its host tests remain valid historical coverage, not new RF execution.

FileVault acceptance covers 50 mixed lifecycle cycles (0, 1, 63, 64, 65, 127 and 1024 B), binary hashes, nested directories, duplicates, nonempty directories, invalid/protected/traversal/percent paths, malformed transfer headers, wrong IDs/length/order/CRC/hash, active-transfer conflicts, cancellation, USB close/reopen, 15-second inactivity expiry, restart staging cleanup, quota/max-size limits, 96 KiB upload/download, nearly full storage and insufficient-space rejection, backup verification/restoration and corrupted-archive rejection. Additional final USB checks cover paginated enumeration of 10 directories and a rejected moved subtree exceeding depth limits.

USB sustained validation lasted {vault['sustained_seconds']:.3f} seconds with {vault['sustained_transfers']} transfers; final Wi-Fi stability lasted {wifi['sustained_seconds']:.3f} seconds with {wifi['sustained_cycles']} verified upload/download cycles. The FileVault suite recorded {vault['payload_uploaded']:,} explicitly tracked committed upload payload bytes; this counter excludes backup restore, other suites, staging and metadata. It is not a Flash wear or erase-cycle measurement.

Desktop live acceptance used a real PySide6 window/worker and physical device: upload, cancellation preserving the old file, download SHA, verified backup, progress queue, transport-switch cancellation, cleared offline telemetry and reconnect. It ran {gui['duration']:.3f} seconds with {gui['heartbeat_ticks']} GUI heartbeat ticks; maximum 100 ms probe interval after startup was {max(gui['timer_ms'][3:]):.1f} ms. No mocked data was used for this acceptance test. Native Windows input separately uploaded two deterministic fixtures through the actual multi-file dialog and opened downloaded text/PNG previews. OS drag/drop and every destructive modal were not individually exercised through Computer Use; implementation and automated file-operation coverage are separate claims.

A separate real desktop TCP test authenticated after USB provisioning, transferred and verified a deterministic file, observed actual queue progress, checked event-loop responsiveness, stopped/restarted the AP over USB and verified automatic TCP reconnection without a new connect command. USB-only provisioning was rejected over TCP, the original Windows Wi-Fi connection was restored and Wi-Fi was stopped afterward. Desktop-wireless evidence is separate from direct protocol-client Wi-Fi measurements.

## Physical power-loss and recovery

The user unplugged USB for at least 10 seconds and reconnected during a staged replacement. Port absence was observed; boot count changed {power['before']['boots']} to {power['after']['boots']}, reset reason was {power['after']['reset_reason']} (cold power), safe mode was false, and the original {power['original']['size']:,}-byte file retained SHA-256 `{power['original']['sha256']}`. {power['staged_bytes_before_loss']} bytes had been acknowledged into the replacement stage. The stage was cleared, settings/independent credentials persisted and the desktop reconnected. The {power['disconnect_seconds']:.3f}-second recorded reconnect/verification interval includes host detection/retry and is not a precise electrical outage measurement. This validates interruption during staging, not every possible power-loss instant inside the rename/Flash hardware operation.

Read-only extraction of the physical LittleFS image confirmed diagnostic.txt still matches the Phase 0.1 token and core-state.txt remains Phase02Persist. Esptool verified the final app image digest at 0x10000. USB ROM recovery and the previous component binaries/checksums remain available; no whole-layout migration/rollback is claimed.

## Actual memory and Flash baseline

| Measurement | Bytes |
| --- | ---: |
| Linked firmware | {linked:,} |
| Increase over Phase 0.2 | {linked-1039364:,} |
| App binary including image overhead | {mem['application_image_bytes']:,} |
| Remaining linked app capacity | {remaining:,} |
| Static globals / increase | {static:,} / {static-53440:,} |
| Runtime heap pool | {mem['runtime_heap_pool']:,} |
| Idle free heap | {mem['idle_heap']:,} |
| FileVault active/warm | {mem['vault_heap']:,} |
| FileVault + AP, no TCP client | {co[2]['heap']:,} |
| FileVault + AP + Pulse | {co[3]['heap']:,} |
| Sampled USB transfer free-heap minimum | {mem['usb_transfer_heap_min']:,} |
| Sampled Wi-Fi transfer free-heap minimum | {mem['wifi_transfer_heap_min']:,} |
| Historical heap minimum after TCP stress | {mem['historical_min_wifi_stress']:,} |
| Final warm radio-off connected heap | {ready['status']['heap']:,} |
| Smallest sampled contiguous free block | {mem['largest_min']:,} |
| Smallest final USB/TCP loop stack watermark | {mem['loop_stack_watermark_min']:,} |

The two fixed scratch buffers are 256 B for file/hash I/O and 256 B for batched socket output; each protocol chunk carries at most 64 B. No uploaded/downloaded file is allocated whole in RAM. SHA-256 uses the already installed Core Hash library; no embedded dependency was added. Heap integrity remained true. Ten warm USB samples were all {usb['warm_heap'][0]:,} B. The active FileVault service adds no task; Wi-Fi creates SDK tasks. After Wi-Fi shutdown, observed heap remained about 19 KiB below the fresh FileVault baseline and task count remained 10 instead of 7; the final radio-off connected snapshot records this warm state. A cold restart returned to the fresh idle baseline. This is a measured retention cost, not proof of a progressive leak or complete radio-off memory reclamation. No indefinite leak-free/lifetime claim is inferred from this bounded soak.

Resource floor 65,536 B, contiguous margin 32,768 B and allowance 6,144 B are preserved. RESOURCE_BUDGET.md and baseline.json distinguish static/linker memory, runtime free heap, historical minimum and contiguous limits.

## Measured throughput

Each benchmark transferred deterministic 65,536-byte content with SHA-256 verification. Timings include protocol acknowledgment, CRC/SHA, storage, host serial/network and sampled USB telemetry overhead; they are not raw link-rate estimates.

| Transport | Direction | Payload B | Seconds | B/s |
| --- | --- | ---: | ---: | ---: |
{speed}

The earlier 96 KiB maximum-file USB acceptance measured 2,410.7 B/s upload and 2,118.4 B/s download. Results vary with host scheduling, AP conditions and metadata; the bounded hex/stop-and-wait protocol favors simplicity and low memory over bulk throughput.

## Storage decision and endurance

Retain dual 1,900,544-byte app slots, NVS 0x9000/20,480 B, OTA metadata 0xe000/8,192 B, app0 0x10000, app1 0x1e0000, LittleFS 0x3b0000/262,144 B and core dump 0x3f0000/65,536 B. The partition CSV is unchanged. Storage alternatives and exact offsets/capacities are compared in STORAGE_DECISION_0.3.md; none was migrated.

FileVault virtual / is isolated inside physical /vault. Max file 98,304 B, configurable logical quota 4,096-196,608 B, 64 entries, depth four, bounded ASCII paths, 24,576 B actual-free staging reserve. Near-full allocated usage reached 233,472/262,144 B; overflow was rejected without damaging valid files. Directory metadata and simultaneous old/staged copies make quota different from guaranteed usable payload capacity.

Uploads stage, verify byte count and SHA by independent readback, then rename. Disconnect/cancel/timeout/boot removes only the stage. Mount failure never autoformats. Backups verify schema/protocol, paths, parents, sizes, hashes, duplicates, unexpected/missing entries and capacity before restore preview/confirmation. Per-file replacement is atomic; multi-file restore is not a whole-batch transaction. Raw NVS/LittleFS preinstall backups remain local/ignored; NVS contains secrets. FileVault archives omit NVS/system data.

Progress, logs and telemetry stay in RAM; no per-chunk NVS writes. Settings persist only on explicit changes; boot counter/markers retain their known per-boot cost. Payload totals do not establish erase counts or Flash lifetime. Full migration/restore procedures require separate future physical validation before changing layout.

## Security decisions and skipped coverage

USB remains trusted provisioning/recovery. AP password and TCP bearer token are independently generated 32-hex-character values and rotate together in one NVS record with Wi-Fi stopped. Secrets are masked in volatile desktop controls, redacted from ordinary logs/evidence and not saved by the desktop. NVS is unencrypted; no eFuse/Flash-security change was made. WPA2 protects the link, but there is **no TLS/application encryption**. Use only owner-controlled trusted local AP networks; do not expose this port to the Internet. Auth is one owner role, not multi-user authorization.

TCP has one client, a 5-second authentication deadline, three failed complete-auth-request limit, 15-second idle timeout, bounded framing and one dispatch per loop. The final output path uses 256 B batching and a 200 ms nonblocking write deadline/4096 B response guard. Fragmented AUTH and a stalled reader were physically exercised without watchdog reset. Source restrictions and trust boundaries are detailed in WIRELESS_SERVICES.md.

Skipped: optional station mode (LAN provisioning/exposure/coexistence not implemented), TLS (certificate/pinning/handshake/stack/recovery budget untested), and reinstalling the Phase 0.1 Bluetooth/RF matrix. These are not successful tests. No unresolved required failure/block remains in the executed final suites. Cross-machine driver coverage, long-term endurance, rename-instant power injection and whole-layout migration are outside the measured coverage.

## Issues found and corrected

The first near-full test assumed payload capacity without metadata; it was corrected to derive the fill from actual allocated free space. A TCP quota test expected USB-only rejection while a transfer was busy; the existing busy guard correctly took precedence, so the role test moved to idle state. Initial evidence is retained in initial-* files.

Review found fragmented authentication was being counted by receive event; it now counts complete failed authentication requests. A non-reading TCP peer could block output too long. Nonblocking output/total deadline was added; the first byte-at-a-time variant caused a sustained TCP disconnect and was replaced with bounded 256 B batching. The complete final 76-assertion Wi-Fi rerun passed. A subsequent test restart encountered its own leftover fixture; the runner now verifies its known SHA before cleaning that fixture. before-buffer-*, before-resume-* and wireless-before-deadline.* preserve intermediate results; they are not silently counted as final successes.

Final backup preflight review added union entry-count admission, early directory/file conflict checks and a conservative directory-metadata allowance. Three focused host regressions cover these cases, and final-backup.json records physical backup/preview/restore/hash validation with the updated host client. The desktop private-address guard was also made explicitly IPv4, matching its documented transport policy.

## Implementation/files and next phase

Firmware: vault.cpp/.h, wireless.cpp/.h, managed registry/resource adapters, session-aware bounded protocol, stage cleanup and safe socket writes. Desktop: filevault.py streaming/archive client, services_worker.py USB/TCP/generation/cancel management, vault_page.py browser/queue/previews, wireless_page.py provisioning/configuration/rotation, dashboard/log export integration. Tools: filevault_cli.py, physical FileVault/TCP/GUI/power/final USB checks, Phase 0.3 Core regression clone, read-only Flash inspection and this evidence summarizer. Build scripts remain reproducible against the preserved environment; compiler-cache reuse is restricted to the task-owned temporary build directory.

Documentation: README.md, AGENTS.md, FILEVAULT.md, WIRELESS_SERVICES.md, STORAGE_DECISION_0.3.md, PROTOCOL.md, CORE_ARCHITECTURE.md, RESOURCE_BUDGET.md, ROADMAP.md and this report. Recovery component hashes and raw/structured evidence are included. Earlier phase evidence/reports remain byte-preserved.

For Phase 0.4, define Neural Lab's tensor/arena/stack budget using the measured contiguous headroom, first with tiny deterministic inference fixtures. Continue FileVault connection/endurance hardening and evaluate TLS/station mode before wider LAN use. Reconsider partitions only when real assets exceed current limits and verified migration/restoration is physically tested. Keep all eight planned applications; Firmware Hub installation remains Phase 0.8. No other future application is presented as implemented.
'''
    (ROOT/'docs/PHASE_0.3_REPORT.md').write_text(report,encoding='utf-8')
    print(json.dumps({'automated':dict(counts),'native_record_checks':len(native_checks),'linked':linked,'static':static,'remaining':remaining},indent=2))
if __name__=='__main__':main()
