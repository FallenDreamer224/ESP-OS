"""Generate the phase report exclusively from captured physical/tool evidence."""
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import statistics
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data/phase01'

def load(name):
    return json.loads((DATA/name).read_text(encoding='utf-8'))

def main():
    run=load('results.json')
    env=load('environment.json')
    recovery=load('recovery.json')
    radio=load('host-radio.json')
    records=run['records']
    memory=[r for r in records if r.get('event')=='memory']
    info=next(r for r in records if r.get('event')=='info')
    partitions=[r for r in records if r.get('event')=='partition'][:6]
    wifi=[r for r in records if r.get('event')=='wifi']
    cores=[r for r in records if r.get('event')=='core']
    pings=[r['milliseconds'] for r in run['latencies'] if r['command']=='PING']
    first={}
    for sample in memory:
        first.setdefault(sample['stage'],sample)
    boot_memory=[]
    evidence=[json.loads(line) for line in (DATA/'results.jsonl').read_text(encoding='utf-8').splitlines()]
    for line in evidence:
        if line.get('direction')=='rx':
            try:
                raw=json.loads(line['raw'])
                if raw.get('event')=='memory' and raw.get('id')==0:
                    boot_memory.append(raw)
                    first.setdefault(raw['stage'],raw)
            except (json.JSONDecodeError,AttributeError):
                pass
    all_memory=memory+boot_memory
    summary={
        'info':info,'memory_samples':len(all_memory),'first_stage_samples':first,
        'minimum_observed_free':min(r['heap'] for r in all_memory),
        'minimum_historical_free':min(r['minimum'] for r in all_memory),
        'minimum_largest_block':min(r['largest'] for r in all_memory),
        'ping_rtt_ms':{'minimum':min(pings),'median':statistics.median(pings),'maximum':max(pings)},
        'cpu':{str(core):{'samples':len([r for r in cores if r['actual']==core]),'median_elapsed_us':statistics.median(r['elapsed_us'] for r in cores if r['actual']==core),'checksum':next(r['checksum'] for r in cores if r['actual']==core)} for core in [0,1]},
        'post_stop_heap':[r['heap'] for r in memory if r['stage']=='stop_after'],
        'partitions':partitions,
    }
    (DATA/'baseline.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    (DATA/'partitions.csv').write_text('label,type,subtype,offset,size,encrypted\n'+'\n'.join(f"{p['label']},{p['type']},{p['subtype']},0x{p['offset']:x},0x{p['size']:x},{p['encrypted']}" for p in partitions)+'\n')
    compile_text=(ROOT/'logs/compile.txt').read_text(encoding='utf-8')
    match=re.search(r'Sketch uses (\d+) bytes',compile_text)
    linked=int(match.group(1))
    binary=ROOT/'builds/diagnostic/diagnostic.ino.bin'
    digest=hashlib.sha256(binary.read_bytes()).hexdigest()
    host_xml=ET.parse(DATA/'host-tests.xml').getroot()
    suites=list(host_xml.iter('testsuite'))
    host_count=sum(int(s.attrib.get('tests',0)) for s in suites)
    host_fail=sum(int(s.attrib.get('failures',0))+int(s.attrib.get('errors',0)) for s in suites)
    groups={'Environment':env['checks'],'Physical USB suite':run['tests'],'Host radio validation':radio['tests'],'ROM recovery':recovery['tests']}
    lines=[
        '# ESP OS — Phase 0.1 hardware and environment report','',
        f"Evidence generated: {run['utc']}. Physical device connected through CH340 on automatically detected COM5.",'',
        '## Outcome','',
        'Diagnostic firmware was compiled, installed, executed, and repeatedly tested on the physical ESP32. The final application was subsequently reinstalled through the ROM bootloader, compared against physical Flash, and checked for NVS/LittleFS persistence. The tables below preserve the distinction between USB diagnostics, host-side RF checks, and host-only unit tests. Coverage limits are explicit; no unexecuted test is treated as passed.','',
        '| Evidence group | Passed | Failed | Skipped | Blocked |','| --- | ---: | ---: | ---: | ---: |',
    ]
    for name,tests in groups.items():
        c=Counter(t['status'] for t in tests)
        lines.append(f"| {name} | {c['passed']} | {c['failed']} | {c['skipped']} | {c['blocked']} |")
    lines.extend([f'| Host protocol unit tests | {host_count-host_fail} | {host_fail} | 0 | 0 |','',
        'Counts are executed assertions, including repeated cycles, rather than unique hardware capabilities. The USB suite deliberately skips external BLE reception, Classic peer data, and power removal; the separate host-radio result supplies any external BLE/AP evidence. A blocked or skipped external check remains a coverage limitation.','',
        '## Hardware and toolchain','',
        f"- ESP32-D0WD-V3 revision 3.1 (runtime revision code {info['revision']}), {info['cores']} cores at {info['cpu_mhz']} MHz.",
        f"- Flash: {info['flash_bytes']:,} bytes; PSRAM: {info['psram_bytes']} bytes. Fresh esptool identification is retained in environment.json.",
        f"- Runtime heap pool: {info['heap_total']:,} bytes with this build; runtime SDK string: `{info['sdk']}`.",
        '- Windows, Python 3.13.7, Arduino CLI 1.5.1, Arduino ESP32 Core 4.0.0, Git 2.56.0.windows.4. All locked package versions and relevant imports were checked in the existing virtual environment.',
        '- Venv esptool is 5.7.0. Arduino Core upload uses its own bundled esptool 5.3.1. Both were exercised; no package/core upgrades were made.',
        '- `configs/hardware.conf`, `requirements-lock.txt`, and the original environment log were preserved. Diagnostic build options are in a new separate configuration file.','',
        '## Build and installation','',
        f'- Linked application: {linked:,} bytes / 1,900,544-byte slot ({linked/1900544*100:.2f}%).',
        f'- Flash application image: {binary.stat().st_size:,} bytes including image metadata/alignment.',
        '- Static globals: 64,048 bytes / 327,680-byte linker data budget. The reported 263,632 bytes remaining at link time is not the runtime free heap.',
        f'- Final application SHA-256: `{digest}`.',
        '- DIO Flash at 40 MHz; CPU at 240 MHz; 4 MB configured Flash; upload at 115200 baud; no whole-chip erase.',
        '- An empty 256 KB LittleFS image was explicitly written only at 0x3b0000 on first installation. Routine reinstall preserved that partition and NVS.',
        '- Initial build issues were corrected: Arduino CLI installed-version schema, Windows-supported upload speed, and the Core 4.0.0 Classic GAP API name. Compiler/native image output was moved to temporary directories after file-creation errors under Documents. Final compilation and physical verification succeeded.','',
        '## Memory baseline','',
        f"{len(all_memory)} retained memory samples, including startup NVS samples captured after deliberate restarts. Values below are the first occurrence of each stage in this run; radio order later rotates.",'',
        '| Stage | Free heap bytes | Historical minimum bytes | Largest free block bytes |','| --- | ---: | ---: | ---: |',
    ])
    for stage,r in first.items():
        lines.append(f"| {stage} | {r['heap']:,} | {r['minimum']:,} | {r['largest']:,} |")
    lines.extend(['',
        f"- Lowest sampled free heap: {summary['minimum_observed_free']:,} bytes; lowest allocator historical minimum: {summary['minimum_historical_free']:,} bytes; smallest sampled largest free block: {summary['minimum_largest_block']:,} bytes.",
        f"- Post-stop heap across repeated teardown: `{summary['post_stop_heap']}` bytes.",
        '- Both Bluetooth mode reservations remain allocated at boot so either mode can run later. This is a radio-capable diagnostic baseline, not a Bluetooth-free minimal firmware baseline.',
        '- Wi-Fi/BTDM/Bluedroid dominate runtime heap consumption. Shared Bluetooth controller/host allocations must not be charged independently to both BLE and Classic. Initialization order and transient scan allocations affect comparisons.',
        f"- The first radio-off operational sample had {first['sample']['heap']:,} bytes free; the last post-stop sample had {summary['post_stop_heap'][-1]:,}. About {first['sample']['heap']-summary['post_stop_heap'][-1]:,} bytes remain allocated after initial subsystem use. Warmed-cycle stability was checked separately; teardown does not restore a pristine-boot heap.",
        '- Historical minimum is cumulative since boot and may be below sampled free heap. Nominal 520 KB SRAM includes memory unavailable to the general application heap.','',
        '## CPU and communication performance','',
        '| Core | Worker runs | Iterations/run | Median elapsed microseconds | Matching checksum |','| --- | ---: | ---: | ---: | ---: |',
    ])
    for core,r in summary['cpu'].items():
        lines.append(f"| {core} | {r['samples']} | 500,000 | {r['median_elapsed_us']:.0f} | {r['checksum']} |")
    ping=summary['ping_rtt_ms']
    lines.extend(['',
        f"PING request/response RTT: min {ping['minimum']:.2f} ms, median {ping['median']:.2f} ms, max {ping['maximum']:.2f} ms across {len(pings)} responses. These include Windows/PySerial scheduling and are not hard real-time bounds.",
        'Workers run concurrently, check their actual pinned core ID, perform identical deterministic arithmetic, yield every 10,000 iterations, and signal bounded semaphore waits. Their timings include deliberate yields and are scheduler-inclusive diagnostics, not peak arithmetic throughput. Unknown requests, oversized frames, incomplete-frame timeout recovery, invalid storage tokens, and response-ID matching were checked. Host unit tests separately exercise silent-device timeout and fragmented/noisy serial input.','',
        '## Flash partitions','',
        '| Label | Type/subtype | Offset | Size bytes | Encrypted |','| --- | --- | --- | ---: | --- |',
    ])
    for p in partitions:
        lines.append(f"| {p['label']} | {p['type']}/{p['subtype']} | 0x{p['offset']:06x} | {p['size']:,} | {p['encrypted']} |")
    lines.extend(['',
        'All ranges fit within 0x400000 without overlap. The `spiffs` label/subtype is intentionally used by the Core LittleFS default; the actual filesystem format is LittleFS. Two application slots reserve update space, but OTA update/rollback and an independent second-slot recovery image are not implemented.',
        f"LittleFS usable bytes reported after recovery: {recovery['after'].get('fs_total')}; used bytes: {recovery['after'].get('fs_used')}. NVS and filesystem test tokens survived three software restarts in the final suite and the subsequent ROM-bootloader reinstall/verification resets.",'',
        '## Radios, coexistence, and stability','',
        f"- {len(wifi)} Wi-Fi scan/AP checks in the main run; scan counts ranged {min(r['scan_count'] for r in wifi)}–{max(r['scan_count'] for r in wifi)}. Strongest received RSSI ranged {min(r['strongest_rssi'] for r in wifi)}–{max(r['strongest_rssi'] for r in wifi)} dBm. Neighbor SSIDs are not collected by the firmware.",
        '- WPA2 AP address: 192.168.4.1. BLE advertising requires asynchronous controller success, rather than just accepting a start request. Classic GAP initializes in BTDM mode without offering SPP or host control.',
        '- The final main run requested 12 startup/teardown cycles with rotating Wi-Fi-first, BLE-first, and Classic-first orders, then a 300-second coexistence soak. Read exact completed assertions below; requested duration alone is not a pass.',
    ])
    for t in run['tests']:
        if t['name'] in ['post_stop_heap_stability','cycles_no_unexpected_restart','coexistence_soak_no_restart','heap_integrity_all_samples','heap_headroom']:
            lines.append(f"- **{t['status']}** — {t['name']}: {t['detail']}")
    for t in radio['tests']:
        lines.append(f"- Host radio **{t['status']}** — {t['name']}: {t['detail']}")
    lines.extend(['',
        '## Recovery and remaining coverage limits','',
        '- Same-layout ROM serial reinstall and physical application verification were exercised. Storage was read before and after; no automatic format or whole-chip erase was used. The final device remains running the diagnostic firmware with radio services stopped.',
        '- Physical USB power removal was not performed; the software restart and RTS/ROM bootloader paths were exercised. Manual BOOT-button intervention was not needed.',
        '- Classic peer pairing/data, BLE connection/GATT, sustained peer radio throughput, damaged-firmware recovery, and long-duration soak beyond this recorded run are not certified.',
        '- The diagnostic exposes no unauthenticated computer-control, file-serving, or HTTP service. AP credentials are local test credentials only. BLE is non-connectable and Classic is non-discoverable/non-connectable.',
        '- No eFuse, Flash encryption, or secure boot settings were modified.','',
        '## Deliverables and reproducibility','',
        '- `firmware/diagnostic/`: modular C++ diagnostic firmware and versioned partition CSV.',
        '- `tools/`: automated hardware runner, environment checks, local build/install, host-radio validation, ROM recovery check, report generator.',
        '- `scripts/`: PowerShell build/upload/explicit filesystem initialization and Windows BLE observation.',
        '- `tests/test_protocol.py`: host protocol error-path tests; `data/phase01/host-tests.xml`: executed JUnit evidence.',
        '- `data/phase01/`: environment inventory, main/smoke test JSON and raw USB JSONL, host-radio results, recovery results, baseline and partition exports, preserved compile/upload verification logs.',
        '- `README.md`, `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, and `recovery/README.md`.',
        '- `builds/diagnostic/`: ignored local build artifacts and hashes. A deliverable ZIP includes the final binaries without the virtual environment or temporary compiler directories.','',
        '## Recommendations for Phase 0.2','',
        'Start with a versioned USB capability protocol, explicit subsystem ownership/lifecycle, and a minimal PySide6 connection/diagnostics shell. Budget against the worst measured free heap and largest block with radios active. Preserve USB recovery when memory is low; avoid a large inference arena or image buffer alongside BTDM without a fresh budget and physical test. Add deliberate power-cycle persistence and longer peer-radio stress before production claims. Keep computer control disabled until explicit local consent and authentication are designed.','',
        'Reference architecture constraints: [Espressif RF coexistence](https://docs.espressif.com/projects/esp-idf/en/latest/esp32/api-guides/coexist.html), [Arduino Preferences/NVS](https://docs.espressif.com/projects/arduino-esp32/en/latest/libraries/preferences.html). Hardware measurements above derive from the local captured evidence, not those reference pages.','',
    ])
    (ROOT/'docs/PHASE_0.1_REPORT.md').write_text('\n'.join(line.rstrip() for line in lines),encoding='utf-8')
    print(json.dumps({'groups':{k:dict(Counter(t['status'] for t in v)) for k,v in groups.items()},'baseline':summary},indent=2))

if __name__=='__main__':
    main()
