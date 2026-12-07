"""Create Phase 0.2 report from executed evidence; missing groups stay blocked."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import statistics
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'data/phase02'
def main():
    hw=json.loads((DATA/'hardware.json').read_text());groups={'Core hardware':hw['tests']}
    for label,name in [('Authenticated Wi-Fi','wifi'),('Live desktop','desktop-live'),('Flash filesystem','filesystem'),('Power cycle','power-cycle'),('Final desktop readiness','final-readiness')]:
        path=DATA/(name+'.json')
        groups[label]=json.loads(path.read_text()).get('tests',[]) if path.exists() else [{'name':name,'status':'blocked','detail':'Not yet executed'}]
        if not groups[label]:groups[label]=[{'name':name,'status':'blocked','detail':'Waiting for physical action/completion'}]
    grouped={}
    for s in hw['samples']:grouped.setdefault(s['stage'],[]).append(s)
    compile_text=(ROOT/'logs/core-compile.txt').read_text();size=int(re.search(r'Sketch uses (\d+)',compile_text).group(1));binary=ROOT/'builds/core/core.ino.bin'
    metadata={'firmware_size':size,'image_bytes':binary.stat().st_size,'sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'groups':{k:dict(Counter(t['status'] for t in v)) for k,v in groups.items()},'idle':hw['idle'],'final':hw.get('final'),'stages':{stage:{'samples':len(values),'min_heap':min(s['heap'] for s in values),'max_heap':max(s['heap'] for s in values),'min_largest':min(s['largest'] for s in values),'min_historical':min(s['minimum'] for s in values)} for stage,values in grouped.items()}}
    (DATA/'baseline.json').write_text(json.dumps(metadata,indent=2))
    lines=['# ESP OS — Phase 0.2 report','',f"Report generated from local evidence at {datetime.now(timezone.utc).isoformat()} (UTC).",'',
        '## Implemented outcome','',
        'A separate ESP OS Core production target runs on the physical ESP32 and FreeRTOS. The native PySide6 desktop communicates through the versioned USB protocol. Static application manifests/lifecycle, resource admission, owned task/arena cleanup, bounded events/logs, NVS settings, LittleFS checks, safe startup and watchdog integration are implemented. Wi-Fi starts only on demand and exposes an authenticated local TCP version of the same protocol. Planned end-user applications remain unavailable.','',
        '| Evidence group | Passed | Failed | Skipped | Blocked |','| --- | ---: | ---: | ---: | ---: |']
    for name,counts in metadata['groups'].items():lines.append(f"| {name} | {counts.get('passed',0)} | {counts.get('failed',0)} | {counts.get('skipped',0)} | {counts.get('blocked',0)} |")
    lines+=['','Host regressions: see `data/phase02/host-tests.xml` (existing diagnostic protocol tests plus production client and desktop widget tests). Unit tests use labelled test transports/workers; the hardware, TCP and live desktop evidence are physical. Counts include repeated assertions and must not be read as distinct certified capabilities.','',
        '## Actual build and memory comparison','',
        f"Final linked production firmware: **{size:,} bytes**, versus 1,708,964 in Phase 0.1: reduction **{1708964-size:,} bytes ({(1708964-size)/1708964*100:.2f}%)**. Slot ceiling remains 1,900,544 bytes; remaining linked-image budget is {1900544-size:,} bytes. Flash image (with metadata) is {binary.stat().st_size:,} bytes. Static globals: 53,440 bytes versus 64,048 in the diagnostic build.",'',
        f"Final binary SHA-256: `{metadata['sha256']}`.",'',
        f"Physical production idle free heap: **{hw['idle']['heap']:,} bytes**, largest block **{hw['idle']['largest']:,}**, runtime heap pool **{hw['idle']['heap_total']:,}**. Phase 0.1 radio-off free heap was about 201,112 bytes, a production gain of {hw['idle']['heap']-201112:,} free bytes. Omitted Bluetooth runtime reservations/host and diagnostic probes account for the major reduction; the firmware still links Wi-Fi for explicit activation.",'',
        '| Mode/stage | Samples | Min free bytes | Max free bytes | Min largest block | Historical minimum |','| --- | ---: | ---: | ---: | ---: | ---: |']
    for stage,s in metadata['stages'].items():lines.append(f"| {stage} | {s['samples']} | {s['min_heap']:,} | {s['max_heap']:,} | {s['min_largest']:,} | {s['min_historical']:,} |")
    lines+=['',
        'Historical minima are cumulative until reboot; a fresh post-restart idle minimum cannot erase the low watermark seen in an earlier active stage. Largest-block measurements constrain contiguous allocations. Admission budgets are conservative estimates, not allocator-enforced per-app quotas. Default margins are 65,536 free bytes plus task allowance and a 32,768-byte contiguous block.','',
        '## Executed physical coverage','',
        f"The final hardware run requested {hw['cycles']} Pulse/Counter lifecycle cycles, five Wi-Fi lifecycle cycles and a soak; recorded soak duration: {hw.get('soak_actual','pending')} seconds. It tests negotiation/version rejection, unknown/invalid/oversized frames, incomplete-frame timeout recovery, unavailable apps, invalid transitions, resource conflicts and oversize rejection, configurable margin rejection, task execution/watermarks, cleanup, contained application failure, safe-mode rejection, serial reconnection, NVS settings, filesystem checks, controlled restart and intentional watchdog reset/safe boot."]
    lines.append('')
    for t in hw['tests']:
        if t['name'] in ['repeated_cleanup_stable','failed_application_contained','physical_watchdog_and_safe_boot','restart_settings_filesystem','final_ready']:lines.append(f"- **{t['status']}** — {t['name']}: {t.get('detail','')}")
    for label in ['Authenticated Wi-Fi','Live desktop','Flash filesystem','Power cycle','Final desktop readiness']:
        lines+=['',f'### {label}','']
        lines += [f"- **{t['status']}** — {t['name']}: {t.get('detail','')}" for t in groups[label]]
    if (DATA/'desktop-live.json').exists():
        gui=json.loads((DATA/'desktop-live.json').read_text());intervals=gui.get('timer_intervals_ms',[])
        if intervals:lines+=['',f"Live native desktop event-loop timer: median {statistics.median(intervals):.2f} ms, max {max(intervals):.2f} ms; {gui.get('heartbeat_ticks','pending')} 20-ms heartbeat ticks over {gui.get('elapsed_seconds','pending')} seconds. Serial startup/commands/disconnect/reconnect/restart ran on the actual worker. This is a finite responsiveness check, not a hard real-time Windows guarantee."]
    lines+=['','## Architecture, partitions and recovery','',
        '- Production modules: boot/configuration/telemetry, static application manager, resource ownership, bounded dispatcher/logs, protocol and network adapter. See CORE_ARCHITECTURE.md and PROTOCOL.md.',
        '- Bluetooth is omitted and unavailable in production; diagnostics retain BLE and Classic support. Wi-Fi and applications default off. No fabricated CPU utilization metric is present.',
        '- The exact original partition CSV is retained: two 1,900,544-byte apps and 256 KB LittleFS. Production fits comfortably, so data migration would add risk without a present need. RESOURCE_BUDGET.md compares balanced two-slot and larger single-slot/storage alternatives.',
        '- No migration, filesystem format, whole-chip erase or eFuse/security changes occurred. Bootloader/table/application sectors were written normally. Diagnostic images/sources, the Phase 0.1 report, and all Phase 0.1 evidence remain preserved.',
        '- The readonly Flash filesystem inspection unpacks actual partition bytes, compares the old diagnostic file against Phase 0.1 recovery evidence, and verifies the core persisted file. A verified LittleFS image is retained in ignored backups/phase02.',
        '- USB ROM bootloader recovery remains available. Diagnostic and core builds have separate upload commands. No OTA updater, OTA rollback or independent second-slot recovery app is claimed.','',
        '## Remaining limitations','',
        '- Eight future applications are placeholders, not working functionality. No unrestricted dynamic native loading, inference/simulation/image generation, file server, firmware installer or remote computer-control service is enabled.',
        '- Application failure containment covers cooperative errors and cleanup. Native memory corruption can still crash the whole device; watchdog/safe mode are recovery tools, not process isolation.',
        '- Only production Wi-Fi lifecycle is tested in this phase. Phase 0.1 Bluetooth evidence is preserved; no production Bluetooth support or new peer-radio throughput certification is claimed.',
        '- Local TCP uses WPA2 and a random USB-provisioned token, not TLS. Key rotation, multi-client support and desktop network controls remain future work.',
        '- Current fixed resources: 13 registry entries, 16 queued heartbeat events, 24 log entries with 12 returned, one TCP client, 192-byte input frames, and 4096-byte response cap. Excess heartbeat events may be dropped; no unbounded queue growth occurs.',
        '- Watchdog, safe-start and desktop checks are finite tests, not proof of unattended long-term stability. Any blocked/pending power-cycle item above remains unfinished until actual user-assisted evidence is recorded.','',
        '## Files and Phase 0.3 recommendations','',
        'New firmware/core, desktop modules, build/upload/launch scripts, acceptance tools and tests accompany updated README, AGENTS, architecture/roadmap, PROTOCOL and RESOURCE_BUDGET documentation. Raw evidence and final baseline are in data/phase02. The original firmware/diagnostic and data/phase01 are unchanged.','',
        'Phase 0.3 should harden app/service interfaces and quotas, expand disconnect/TCP abuse/soak coverage, refine desktop settings/log/export behavior, add network-key rotation, define NVS write-endurance policy, and design verified backups/update/migration before choosing a new layout. Preserve all eight planned apps and the no-extra-hardware/local-service baseline.','']
    (ROOT/'docs/PHASE_0.2_REPORT.md').write_text('\n'.join(line.rstrip() for line in lines),encoding='utf-8')
    print(json.dumps(metadata['groups'],indent=2))
if __name__=='__main__':main()
