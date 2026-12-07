"""Build reports solely from recorded Phase 0.4 evidence; does not run hardware."""
from collections import Counter
import hashlib,json,re,shutil,statistics,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'data/phase04';BASE='56b04fe99bc255d2c024393acf18bd5ec98899dc'
def read(name):return json.loads((D/name).read_text(encoding='utf-8'))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
def text(p,t):p.write_text(t.strip()+'\n',encoding='utf-8')

def main():
    protected=['data/phase01','data/phase02','data/phase03','firmware/diagnostic','recovery/phase01','recovery/phase02','docs/PHASE_0.1_REPORT.md','docs/PHASE_0.2_REPORT.md','docs/PHASE_0.3_REPORT.md','requirements-lock.txt','configs/hardware.conf','configs/diagnostic.json','configs/core.json','firmware/core/partitions.csv']
    changed=subprocess.check_output(['git','diff','--name-only',BASE,'--',*protected],cwd=ROOT,text=True).strip().splitlines()
    previous=json.loads((ROOT/'data/phase03/artifacts.json').read_text())['binaries'];recovery={p.name:digest(p) for p in (ROOT/'recovery/phase03').glob('*.bin')}
    write(ROOT/'recovery/phase03/sha256.json',recovery)
    secret_files=[]
    for p in D.rglob('*'):
        if p.suffix not in ['.json','.jsonl','.txt','.xml']:continue
        content=p.read_text(encoding='utf-8',errors='replace')
        if re.search(r'"(?:password|token)"\s*:\s*"[a-fA-F0-9]{32}"',content) or re.search(r'AUTH [a-fA-F0-9]{32}',content):secret_files.append(p.relative_to(ROOT).as_posix())
    preservation={'baseline':BASE,'protected_paths':protected,'changed':changed,'credential_scan_matches':secret_files,'tests':[
        {'name':'prior_evidence_diagnostics_configuration_unchanged','status':'passed' if not changed else 'failed'},
        {'name':'preserved_phase03_components_match_original','status':'passed' if len(recovery)==4 and all(previous.get(k)==v for k,v in recovery.items()) else 'failed'},
        {'name':'partition_map_matches_diagnostic','status':'passed' if (ROOT/'firmware/core/partitions.csv').read_bytes()==(ROOT/'firmware/diagnostic/partitions.csv').read_bytes() else 'failed'},
        {'name':'new_evidence_omits_raw_network_credentials','status':'passed' if not secret_files else 'failed'}]}
    write(D/'preservation.json',preservation)
    copies=[('core-compile.txt','compile.txt'),('core-upload.txt','upload.txt'),('phase04-fs-read.txt','filesystem-read.txt'),('phase04-fs-extract.txt','filesystem-extract.txt'),('phase04-live-desktop-final.txt','desktop-final.txt')]
    copies +=[(f'phase04-verify-{n}.txt',f'verify-{n}.txt') for n in ['core.ino.bin','core.ino.bootloader.bin','core.ino.partitions.bin']]
    for source,target in copies:shutil.copy2(ROOT/'logs'/source,D/target)
    binary=json.loads((ROOT/'builds/core/sha256.json').read_text());app_sha=binary['core.ino.bin']
    prod=read('production/hardware.json');wifi=read('wireless/wireless.json');bench=read('benchmarks/benchmark.json');gui=read('desktop2.json');ready=read('final-readiness.json');vault=read('vault-production/filevault.json');core=read('core-production/hardware.json');edges=read('edges/edges.json');native=read('native-observations.json')
    for label,ev in [('production',prod),('wireless',wifi),('benchmarks',bench),('edges',edges),('flash',read('flash-verification.json'))]:
        if ev['build']['core.ino.bin']!=app_sha:raise RuntimeError('Final-binary provenance mismatch: '+label)
    sources=[('Core regression','core-production/hardware.json'),('FileVault regression','vault-production/filevault.json'),('BioSim/PixelForge acceptance','production/hardware.json'),('Engine edge cases','edges/edges.json'),('CPU placement/USB refresh','benchmarks/benchmark.json'),('Authenticated TCP/coexistence','wireless/wireless.json'),('Real PySide6 desktop','desktop2.json'),('Physical filesystem preservation','filesystem.json'),('Physical Flash verification','flash-verification.json'),('Preservation audit','preservation.json'),('Final connected readiness','final-readiness.json')]
    cases=ET.parse(D/'host-tests-final.xml').findall('.//testcase');groups=[{'name':'Host pytest','source':'host-tests-final.xml','counts':dict(Counter('failed' if c.find('failure') is not None or c.find('error') is not None else 'skipped' if c.find('skipped') is not None else 'passed' for c in cases))}]
    for label,name in sources:
        ev=read(name)
        if ev.get('error'):raise RuntimeError('Unresolved final evidence error: '+name)
        groups.append({'name':label,'source':name,'counts':dict(Counter(t['status'] for t in ev['tests']))})
    counts=Counter()
    for g in groups:counts.update(g['counts'])
    if counts['failed'] or counts['blocked']:raise RuntimeError('Final validation contains failure/block')
    earlier=[]
    for label in ['candidate-1','candidate-2','candidate-3','final','release','core-regression','filevault-regression']:
        p=D/label/('filevault.json' if label=='filevault-regression' else 'hardware.json')
        ev=json.loads(p.read_text());earlier.append({'label':label,'source':p.relative_to(D).as_posix(),'counts':dict(Counter(t['status'] for t in ev['tests'])),'error':ev.get('error'),'app_sha256':ev.get('build',{}).get('core.ino.bin'),'images':len(ev.get('images',[]))})
    excluded=[
        {'name':'Predator/prey model','status':'skipped','reason':'Optional; current ecology uses energy/resource competition and inherited behavior.'},
        {'name':'Station mode and TLS','status':'skipped','reason':'Not implemented; owner AP/authenticated local TCP remains the validated boundary.'},
        {'name':'Reinstall Phase 0.1 Bluetooth matrix','status':'skipped','reason':'Separate unchanged diagnostic target; production omits Bluetooth.'},
        {'name':'New physical cold-power injection during engine save','status':'skipped','reason':'Engine persistence was tested with software restart and corrupt-load rejection; prior Phase 0.3 staged-write unplug evidence is preserved, not counted again.'},
        {'name':'Unicore SDK and parallel BioSim implementation','status':'skipped','reason':'Placement benchmark compares two workers on one core against split cores; no separate SDK build/parallel world algorithm.'},
        {'name':'Long endurance and all allocator/network timing combinations','status':'skipped','reason':'Bounded 60-second max-world, 180-second Core and 120-second FileVault soaks do not establish lifetime reliability.'},
        {'name':'Every native modal/export/scaling path and Phase 0.4 GUI TCP clicking','status':'skipped','reason':'Actual native USB workflows and direct physical authenticated TCP engine views were exercised; not every GUI control/Windows configuration was clicked.'}]
    summary={'phase':'0.4','firmware':'0.4.0','application_sha256':app_sha,'automated_counts':{k:counts[k] for k in ['passed','failed','skipped','blocked']},'groups':groups,'native_record_checks':len(native['tests']),'earlier_attempts_excluded':earlier,'coverage_not_executed':excluded,'provenance':'All selected hardware groups ran after the final production build/upload, without any subsequent embedded source/binary change. Core/FileVault legacy result files lack their own build field; production pipeline ordering and copied compile/upload logs establish that association. Final desktop includes a subsequent host-only reconnect-label correction and a complete rerun.'}
    write(D/'summary.json',summary)
    compile_text=(D/'compile.txt').read_text();linked=int(re.search(r'Sketch uses (\d+)',compile_text).group(1));static=int(re.search(r'Global variables use (\d+)',compile_text).group(1))
    all_samples=prod['samples']+wifi['samples']+bench['clean_heap']+[ready['status'],wifi['final']]+[p['system'] for p in bench['placement']]
    mem={'firmware_linked_bytes':linked,'phase03_delta':linked-1054288,'application_image_bytes':(ROOT/'builds/core/core.ino.bin').stat().st_size,'app_partition_bytes':1900544,'remaining_linked_bytes':1900544-linked,'static_bytes':static,'static_delta':static-54280,'runtime_heap_pool':prod['final']['heap_total'],'idle_heap':prod['samples'][0]['heap'],'vault_warm_heap':bench['clean_heap'][0]['heap'],'historical_heap_min_in_selected_samples':min(x['minimum'] for x in all_samples),'loop_stack_highwater_min_in_selected_samples':min(x['loop_stack_highwater'] for x in all_samples),'largest_before_largest_wifi_world_view':wifi['largest_wifi_world']['stats']['largest'],'final':ready['status'],'bio_max_soak':prod['bio_soak'],'bio_benchmarks':prod['bio_benchmarks'],'pixel_by_size':[]}
    for width in [8,16,24,32,48,64,96,128]:
        rows=[m for m in prod['images'] if m['parameters']['width']==width]
        mem['pixel_by_size'].append({'width':width,'images':len(rows),'median_generation_ms':statistics.median(m['device_status']['generation_us'] for m in rows)/1000,'median_work_ms':statistics.median(m['device_status']['work_us'] for m in rows)/1000,'median_transfer_ms':statistics.median(m['transfer_seconds'] for m in rows)*1000,'buffer_bytes':width*width,'arena_bytes':2*width*width,'sampled_heap_min':min(m['device_status']['heap_min'] for m in rows),'stack_min':min(m['device_status']['stack'] for m in rows)})
    write(D/'baseline.json',mem)
    artifact={'sources':{p.relative_to(ROOT).as_posix():digest(p) for folder in ['firmware/core','desktop','tools','scripts','configs','tests'] for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts},'binaries':binary,'physical_application':read('flash-verification.json'),'provenance':summary['provenance']}
    write(D/'artifacts.json',artifact)
    partitions=[('NVS','0x9000',20480),('OTA metadata','0xe000',8192),('app0','0x10000',1900544),('app1','0x1e0000',1900544),('LittleFS (legacy spiffs label)','0x3b0000',262144),('Core dump','0x3f0000',65536)]
    part_table='\n'.join(f'| {n} | {o} | {b:,} |' for n,o,b in partitions)
    write(D/'partitions.json',{'migration':False,'flash_bytes':4194304,'regions':[{'name':n,'offset':o,'bytes':b} for n,o,b in partitions],'csv_sha256':digest(ROOT/'firmware/core/partitions.csv'),'physically_verified_partition_sha256':binary['core.ino.partitions.bin']})
    table='\n'.join(f"| {g['name']} | {g['counts'].get('passed',0)} | {g['counts'].get('failed',0)} | {g['counts'].get('skipped',0)} | {g['counts'].get('blocked',0)} | {g['source']} |" for g in groups)
    bio_table='\n'.join(f"| {b['width']}² | {b['capacity']} | {b['population']} | {b['observed_step_tps']:.1f} | {b['median_us']} | {b['worst_us']} | {b['arena_bytes']:,} | {b['snapshot_bytes']:,} | {b['transfer_seconds']:.3f} | {b['heap']:,} | {b['largest']:,} | {b['stack']} |" for b in prod['bio_benchmarks'])
    pixel_table='\n'.join(f"| {b['width']}² | {b['images']} | {b['median_generation_ms']:.2f} | {b['median_work_ms']:.2f} | {b['median_transfer_ms']:.2f} | {b['buffer_bytes']:,} | {b['arena_bytes']:,} | {b['sampled_heap_min']:,} | {b['stack_min']} |" for b in mem['pixel_by_size'])
    tcp_table='\n'.join(f"| {m['parameters']['width']}² | {m['device_status']['generation_us']/1000:.2f} | {m['transfer_seconds']*1000:.2f} | {m['transfer_bytes']:,} | {m['device_status']['heap_min']:,} | {m['device_status']['largest']:,} |" for m in wifi['images'])
    placement_table='\n'.join(f"| {p['bio_core']} / {p['pixel_core']} | {p['observed_tps']:.2f} | {p['pixel_median_generation_us']/1000:.2f} | {p['seconds']:.3f} |" for p in bench['placement'])
    refresh_table='\n'.join(f"| {p['transport']} | {p['requested_refresh_hz']} | {len(p['frames'])} | {len(p['frames'])/p['seconds']:.2f} | {p['observed_tps']:.2f} | {statistics.median(f['seconds'] for f in p['frames']):.3f} |" if p['frames'] else f"| {p['transport']} | {p['requested_refresh_hz']} | 0 | 0 | {p['observed_tps']:.2f} | — |" for p in bench['refresh']+wifi['refresh'])
    soak=prod['bio_soak'];s=soak['final'];observed=(s['tick']-soak['history'][0]['tick'])/soak['duration'];wh=wifi['largest_wifi_world'];old_table='\n'.join(f"| {x['label']} | {x['counts'].get('passed',0)} | {x['counts'].get('failed',0)} | {x['images']} | {x['error'] or 'Completed, earlier build'} |" for x in earlier)
    memory_table=f'''| Linked firmware | {linked:,} B (+{linked-1054288:,} vs Phase 0.3) |
| Application image including headers | {mem['application_image_bytes']:,} B |
| Remaining linked application slot | {1900544-linked:,} B |
| Static globals | {static:,} B (+{static-54280:,}) |
| Runtime heap pool / idle free | {mem['runtime_heap_pool']:,} / {mem['idle_heap']:,} B |
| Warm FileVault-only free heap | {mem['vault_warm_heap']:,} B |
| Max BioSim arena / PixelForge arena | 59,392 / 32,768 B |
| Historical minimum in selected final samples | {mem['historical_heap_min_in_selected_samples']:,} B |
| Idle largest block / max Wi-Fi-world pre-view block | 110,580 / {wh['stats']['largest']:,} B |
| Lowest selected Core loop stack watermark | {mem['loop_stack_highwater_min_in_selected_samples']:,} B |
| Final connected warm free / largest | {ready['status']['heap']:,} / {ready['status']['largest']:,} B |'''
    budget=f'''# Resource budget — Phase 0.4

Actual ESP32-D0WD-V3 rev 3.1, 240 MHz, 4 MiB Flash, no PSRAM. Exact source/binary hashes: data/phase04/artifacts.json. Prior reports remain historical.

| Measurement | Actual value |
| --- | ---: |
{memory_table}

Nominal 520 KiB SRAM, linker RAM, runtime heap pool, current free heap, historical minimum and largest block are distinct values. The historical minimum includes candidate resize/view/TCP transients and cannot be attributed to one arena alone. Measurements are bounded samples, not a proof of absence of leaks over arbitrary runtimes. Eight post-benchmark samples and ten post-FileVault samples returned identical 281,688 B with valid allocator state. Wi-Fi stopped warm heap was {wifi['final']['heap']:,} B with {wifi['final']['tasks']} tasks; a subsequent reset returned to {mem['idle_heap']:,} B and seven tasks. Retained SDK allocations must be budgeted until restart.

## Explicit allocations and scheduling

BioSim arena = `2*N + ceil(N/8) + 24*capacity`, N=width²: world/previous-grid bytes, occupancy bits, packed organism pool. At 128/1024 this is 59,392 B; default 32/128 is 5,248 B. PixelForge output/scratch = `2*width²`, max 32,768 B, with no RGBA device buffer. Both use a 4,096 B worker stack plus semaphore, static mutex/state and allocator/SDK overhead. Registry heap_request is initial admission, while arena_bytes reports current owned allocation. Task/OS allocations are additional to arena_bytes.

One immutable RAM view is separate: max BioSim full view 16,384+12*1,024=28,672 B; max image view 16,384 B. It expires/cancels and is session-owned. Views do not share mutable worker memory. Saving streams rather than making an extra file-sized image; loading allocates a candidate while preserving the current arena. Scratch is reused; no per-organism allocations and no per-tick Flash writes. BioSim engine metadata includes a fixed 64-tick duration window, not an unbounded statistics history. Desktop histories are bounded to 240 Bio samples/32 images/64 favorites; batches max 100.

Defaults remain free floor 65,536 B, contiguous margin 32,768 B and task/allocator allowance 6,144 B. Creative allocation is capped at 98,304 B and checks both pre/post free heap and the post-allocation largest block. While Wi-Fi is active it reserves another 49,152 B; Wi-Fi startup with creative apps adds 57,344 B. Replacing an arena validates the candidate before freeing the old one, so a valid final target can require stopping first. These are cooperative estimates for trusted modules, not hard memory quotas or process isolation.

Measured concurrent combinations: Bio64/256 + Pixel64 + FileVault over USB; Bio32/128 + Pixel128 + FileVault + AP/TCP; modest Bio/Pixel + FileVault + Pulse. Bio128/1024 replacement while Pixel128/AP were active returned E_RESOURCE and preserved the old world. With PixelForge stopped, Bio128/1024-capacity and 512 initial organisms plus AP/TCP admitted and transferred a {wh['snapshot']['size']:,} B snapshot in {wh['transfer_seconds']:.3f} s. That maximum Wi-Fi capacity was a paused initialization/view test; the 1,024-population multi-generation soak was USB/radio off. Do not generalize this to simultaneous maximum workloads.

## Retained partition map

| Region | Offset | Bytes |
| --- | --- | ---: |
{part_table}

No partition migration, autoformat, whole-chip erase or security-setting change. Two app slots do not imply implemented OTA/rollback. FileVault stays 98,304 B/file, logical quota ≤196,608 B, 64 entries and a 24,576 B actual-free staging reserve; metadata and simultaneous old/staged copies reduce guaranteed payload capacity. See STORAGE_DECISION_0.3.md for evaluated alternatives and migration prerequisites. Bluetooth remains omitted from production. Before future inference, read NEURAL_LAB_PREPARATION.md and validate both free and contiguous headroom under the actual workload.
'''
    text(ROOT/'docs/RESOURCE_BUDGET.md',budget)
    neural=f'''# Neural Lab preparation — Phase 0.5, not implemented

Phase 0.4 adds no neural network engine, model, tensor runtime or ML dependency. BioSim/PixelForge remain deterministic integer algorithms on the ESP32. This document is a proposal requiring future validation.

## Measured starting point

The integrated final firmware has {mem['runtime_heap_pool']:,} B runtime pool; idle {mem['idle_heap']:,} B free, largest block 110,580 B. Bio128/1024 uses 59,392 B; Pixel128 uses 32,768 B before tasks/views. The largest admitted Wi-Fi Bio world recorded {wh['stats']['heap']:,} B free and {wh['stats']['largest']:,} B largest before its snapshot. Selected wireless historical minimum fell to {mem['historical_heap_min_in_selected_samples']:,} B during the mixed test. Post-radio-stop SDK memory is retained until reset. See RESOURCE_BUDGET.md for context; current free heap is not an inference arena guarantee.

Conservatively subtract the 32,768 B contiguous reserve from a 110,580 B idle largest block: at most 77,812 B before allocator overhead, task/heap floor, I/O/views and radio transients. The measured 53,236 B Wi-Fi max-world block leaves only 20,468 B by that conservative subtraction. These are planning bounds, not allocations/inference benchmarks. Begin with ≤32 KiB off-radio and ≤16 KiB on-radio fixtures only after runtime admission; a useful model may need creative apps stopped. No promise that these proposed sizes will pass.

## Arena and numerical contract

Propose one aligned arena lease for transient tensors, layer outputs and scratch, obtained through the manager with a finite lifetime and cancellation. Each module retains its own persistent state. Do not lend an active BioSim/PixelForge mutable arena to inference or silently free it; an exclusive workspace lease must either coexist within measured margins or require an explicit app stop. Retain checked candidate/swap behavior and protect USB/watchdog. Validate actual peak scratch/stack and post-allocation largest block, including RAM views and network startup.

Keep immutable model weights in Flash where practical. A future compact little-endian tensor header should specify magic/version/type/rank, bounded dimensions and byte length, quantization scale/zero point and integrity. Use explicit overflow-checked products, alignment, validated operator set and max tensor/arena sizes. Candidate first types: signed int8 weights/activations, int16 fixed-point states, int32 accumulators with defined saturation/rounding. Q-format integer operations can suit tiny controllers; compare against an independent host reference with stated numerical tolerance and test saturation/zero/extreme cases before optimizing.

Start with tiny dense/activation fixtures, model loading/validation, memory cleanup and finite deterministic inference. Benchmark scalar arithmetic before considering both cores; Phase 0.4 split-worker timing showed no universal speedup. Avoid large ML frameworks until actual requirements justify their Flash/SRAM cost.

## Optional BioSim integration later

An opt-in small policy could map a bounded neighborhood/energy/hazard observation into movement preference. Share immutable weights across organisms and reuse one inference scratch region sequentially, with per-organism inference frequency bounded independently of world size. Store model/version/quantization and needed deterministic state in a new versioned save format. Keep the current behavior model available and compare seeded runs. Such behavior has not been implemented or tested here; no learned behavior or intelligence claim is made.
'''
    text(ROOT/'docs/NEURAL_LAB_PREPARATION.md',neural)
    report=f'''# ESP OS Phase 0.4 — implementation and physical validation report

Session started 2026-12-06 (America/Mexico_City); raw host timestamps continue across midnight. Project C:\\Users\\yev\\Documents\\ESP-OS. Baseline commit {BASE}. Hardware: ESP32-D0WD-V3 rev 3.1, two cores at 240 MHz, 4 MiB Flash, no PSRAM, auto-detected CH340 COM5. Python 3.13.7, existing virtual environment, Arduino CLI 1.5.1/Core 4.0.0 retained. CLI upload used its bundled esptool 5.3.1; explicit read/verify used existing Python esptool 5.7.0.

## Outcome and provenance

BioSim and PixelForge are implemented in C++ and installed on the physical ESP32. The native Windows interface configures, visualizes, inspects, saves/loads, batches and exports actual device results; the PC supplies no primary simulation/art algorithm. FileVault, Core lifecycle, authenticated local wireless, diagnostics and USB ROM recovery remain available. At final capture BioSim, PixelForge and FileVault were active, BioSim was running, the actual desktop was connected over USB and Wi-Fi was off. No new dependency, cloud service, hardware module, Bluetooth initialization, partition migration, autoformat, whole-chip erase, eFuse/secure-boot/encryption change or remote-PC endpoint was introduced.

Final application SHA-256: `{app_sha}`. Linked firmware **{linked:,} B**, image {mem['application_image_bytes']:,} B, static globals {static:,} B. The final app, bootloader and partition table were physically digest-verified. All selected hardware groups below ran after this production upload, without further firmware changes. Core/FileVault legacy runners do not embed a build field; the single sequential production pipeline and copied compile/upload logs associate them with this hash. The engine, edge, wireless and placement files also embed the matching build manifest. A host-only reconnect-label/progress correction followed; host tests and the complete live desktop suite were rerun afterward.

## Final executed test results

Paths below are relative to data/phase04. Negative tests pass when the actual expected rejection is received. Host pytest is distinct from physical and live-GUI tests. Earlier acceptance assertions and native evidence audits are not double-counted.

| Group | Passed | Failed | Skipped | Blocked | Evidence |
| --- | ---: | ---: | ---: | ---: | --- |
{table}

Final selected automated total: **{counts['passed']} passed, {counts['failed']} failed, {counts['skipped']} skipped, {counts['blocked']} blocked**. Eight additional recorded native-result audits passed separately (native-observations.json). Seven explicit unexecuted/optional coverage items appear below; they are not successful tests. No required unresolved failure/block remains in these selected suites.

BioSim acceptance checks exact one-tick energy/age accounting, valid movement/occupancy/terrain, food/statistics sums, reproduction/inherited traits with mutation disabled, seeded full-state replay, mutation frequency at 1,000/1,000 births, multi-generation survival, population/trait distributions, death/hazards/extinction, no spontaneous resurrection, resource regeneration, pause/resume/step/cancel, all world sizes, maximum pool, save/config round trips, deterministic subsequent continuation, corrupted/version-invalid load rejection and current-state preservation. Edge coverage repeats all seven environment seeds, distinguishes their grid hashes, verifies quotas/protected paths/busy saves and persistence after device restart.

PixelForge acceptance generates **100 primary device images** across 33 algorithms/all eight resolutions, with 33 initial deterministic repeats plus focused later generations. All source PNGs and JSON metadata remain in production/artwork. The suite checks indices/buffer lengths/palettes, indexed PNG round trip, transparent/opaque handling, 2–16 palette sizes, custom colors, all symmetry modes, seven terrain tile boundaries (also opaque), maximum lunar/cave/Mandelbrot/Voronoi complexity, invalid parameters, generation cancellation/revision ownership, image transfer CRC, FileVault saves/explicit replacement, sprite-sheet export and repeated switching/cleanup. Host exports use the verified device data. See examples/pixelforge/device-gallery.png and gallery-sources.json for representative sources and hashes.

Streaming checks ordered session-owned IDs, lengths/order/CRC, cancel, 15-second expiry, stop-busy guards, USB reconnect/HELLO cleanup, TCP disconnect cleanup and USB denial of another TCP-owned view. Core regression includes 30 lifecycle cycles, a {core['soak_actual']:.3f} s soak, protocol/arity/limits, resource rejection, settings/filesystem persistence, safe mode and an intentional physical watchdog reset with safe recovery. FileVault regression includes 50 mixed-size cycles, 96 KiB maximum files, wrong IDs/CRC/SHA/order/length, protected paths, cancel/disconnect/expiry/restart stage cleanup, backup/restore, near-full/quota rejection and {vault['sustained_transfers']} sustained transfers over {vault['sustained_seconds']:.3f} s. Explicitly tracked uploaded payload was {vault['payload_uploaded']:,} B, excluding other suites/metadata/staging; this is not a Flash wear measurement.

The final unmocked PySide6 workflow ran {gui['duration']:.3f} s, with {gui['heartbeat_ticks']} GUI heartbeats and maximum post-startup 100 ms probe interval {max(gui['intervals_ms'][3:]):.2f} ms. It validates actual world/inspection, full save/load, pixel-for-pixel preview palette accuracy, four-image batch/history, saving an older selected history entry rather than the latest device buffer, downloaded PX04 SHA, cancellation of a 100-image batch, cleared offline cards, USB reconnect, corrected reconnect label, device restart and restored application state. Native Windows input separately ran/paused/stepped BioSim, selected an organism and viewed real traits; final desktop input generated/reproduced a planet, exported PNG/metadata through the actual save dialog and saved a local favorite. Exported pixels/favorite match the device SHA `{native['export_pixel_sha256']}`. BioSim Run/Pause/Step/inspection native evidence before the final host correction remains in native-session-before-online-fix.json; that correction only changes disconnected/reconnected PixelForge text/progress.

## BioSim measurements

The following radio-off USB cases run 200 queued manual steps. Step throughput includes cooperative yields and status polling; it is not the autonomous requested rate or a device render FPS. Median is the latest up to 64 device tick durations; worst is since new/load. Heap is sampled before the immutable view allocation; bytes/time are actual complete grid+organism transfers. Population is the actual population after 200 ticks, not merely configured capacity.

| World | Pool cap | Final pop | Measured step ticks/s | Median µs | Worst µs | Arena B | View B | USB view s | Heap B | Largest B | Stack B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
{bio_table}

Maximum-pool autonomous forest run: 128×128, capacity 1,024, initial 768, seed 99, mutation 150/1,000, regeneration effort 64, requested 100 ticks/s. Over {soak['duration']:.3f} s the world reached tick {s['tick']:,}, population {s['population']:,}, **{s['births']:,} births, {s['deaths']:,} deaths, {s['mutations']:,} mutation events and generation {s['generation']}**. Approximate observed progression was {observed:.2f} ticks/s from the first sample to final pause divided by the recorded interval; use raw history for recent device tps. Median/worst final tick {s['median_us']:,}/{s['worst_us']:,} µs, cumulative algorithm time {s['execution_us']/1e6:.3f} s, arena {s['arena_bytes']:,} B, free {s['heap']:,} B, largest {s['largest']:,} B, worker stack watermark {s['stack']} B. Accounting exactly satisfies initial + births − deaths = population. No watchdog restart or heap-integrity failure occurred during this run. This is a bounded multi-generation stability test, not a lifetime guarantee or biological realism claim.

Mechanics are simplified inherited energy ecology: adjacent movement/resource sensing/competition, consumption/regrowth, aging, energy cost, reproduction/inheritance/mutation, hazard health damage and death. No predator/prey model is implemented. An extinct, zero-population world stays extinct until new/reset/load; living survivors may recover naturally. Full BS04 v1 saves preserve PRNG/counters/traits; BC04 v1 stores configuration. Loaded timings restart; deterministic CRC excludes performance history. Examples: forest32.bsv/.bsc and evolved64.bsv under examples/biosim.

## PixelForge measurements

Medians below are across the 100 primary images at each size, using different category/seed/palette combinations. Generation elapsed includes FreeRTOS row yields; work is measured algorithm time. Heap minimum is sampled at allocation/row work, not an instrumented instantaneous high-frequency peak. Buffer is indexed output; arena includes separate scratch. Two-color transparency reserves index zero, while opaque two-color silhouettes retain both background and foreground.

| Size | Images | Median generation ms | Median work ms | Median USB transfer ms | Indexed B | Arena B | Sampled min heap B | Worker stack min B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
{pixel_table}

Final authenticated TCP cases use Mandelbrot, complexity 8, with Bio32/128 and FileVault active. These are different workloads from the USB mixed-category medians, so generation-time columns are not a controlled transport comparison; the raw index count per size is comparable. Timings include bounded protocol/host overhead.

| Size | Generation ms | TCP transfer ms | Index B | Sampled min heap B | Largest B |
| --- | ---: | ---: | ---: | ---: | ---: |
{tcp_table}

The 1,536-byte base64 RAM-view path materially reduces stop-and-wait exchanges versus preserved 64-byte hex FileVault transfers. At 128², USB median image-view transfer is {mem['pixel_by_size'][-1]['median_transfer_ms']/1000:.3f} s for 16,384 B. Previous Phase 0.3 final FileVault USB download was 2,165 B/s on 65,536 B; those separate payloads/runs are context, not a controlled same-file A/B test. No large JSON array is sent per cell and no per-pixel requests are made.

## Core placement and visualization

Same Bio64/256 requested 100 ticks/s and six 128² Mandelbrot complexity-16 generations, with measured task core IDs. Both workers on core 0 versus Bio0/Pixel1:

| Bio / Pixel core | Observed Bio ticks/s | Median Pixel generation ms | Trial seconds |
| --- | ---: | ---: | ---: |
{placement_table}

The split configuration was slower for PixelForge in this bounded run; scheduling/contention/cache/host interactions were not individually isolated. Do not claim universal dual-core speedup. Both cases made simulation progress and maintained integrity. Defaults remain Bio0/Pixel1 to keep explicit independent placement; users may compare placement through stopped-only commands. There is no parallelized BioSim-world algorithm or unicore SDK benchmark.

USB refresh cases use Bio64/256 at requested 100 ticks/s; TCP uses Bio32/128 at requested 40 ticks/s. These worlds/rates differ. Each trial lasts approximately six seconds. Requested refresh is distinct from achieved completed snapshots; a high requested value cannot overcome serial bandwidth.

| Transport | Requested view Hz | Frames | Achieved view Hz | Observed Bio ticks/s | Median view s |
| --- | ---: | ---: | ---: | ---: | ---: |
{refresh_table}

The simulation continues independently while USB visualization falls behind requested refresh. Desktop redraws count actual paint events, not device rendering or simulation ticks. Network snapshots and PNG exports contain actual CRC-checked device data.

## Memory, concurrency and Flash

| Measurement | Actual value |
| --- | ---: |
{memory_table}

Maximum tested standalone BioSim pool is 1,024 on 128²; maximum indexed image dimension is 128². BioSim uses one world byte and previous-grid byte per cell, occupancy bitset and 24-byte fixed organism slots. PixelForge uses output+scratch indexed bytes, no device RGBA. Each worker stack is 4,096 B. Immutable transfer copies add up to 28,672 B Bio/16,384 B Pixel. Resizing/load can temporarily retain old and new arenas. All allocations/admission preserve free 65,536, contiguous 32,768 and allowance 6,144 B, plus extra measured radio reserves. Allocation budgets/ownership are cooperative policy, not protection from arbitrary C++ corruption.

USB Bio64/256 + Pixel64 + FileVault, modest engines+Pulse, and TCP Bio32/128 + Pixel128 + FileVault/AP ran successfully. Replacing with Bio128/1024 while Pixel128/AP were active correctly returned E_RESOURCE and kept the old world CRC. With PixelForge stopped, Bio128/1024-capacity plus AP accepted 512 initial organisms: heap {wh['stats']['heap']:,}, largest {wh['stats']['largest']:,} B and {wh['snapshot']['size']:,} B view in {wh['transfer_seconds']:.3f} s. This Wi-Fi maximum is an admission/snapshot result, not a max-population Wi-Fi soak. The lowest selected historical free heap was {mem['historical_heap_min_in_selected_samples']:,} B, only {mem['historical_heap_min_in_selected_samples']-65536:,} B above the free floor; future concurrent features need careful measured budgets. Eight benchmark cleanup samples and ten FileVault samples were identical at 281,688 B. Warm radio-off retained SDK tasks/heap until restart. RESOURCE_BUDGET.md contains the allocation contract.

| Region | Offset | Bytes |
| --- | --- | ---: |
{part_table}

The original partition CSV is unchanged. Physical LittleFS extraction preserved diagnostic.txt's Phase 0.1 token and core-state.txt Phase02Persist. Raw preinstall NVS/LittleFS backups and manifests stay local/ignored; NVS contains secrets. recovery/phase03 retains the four previous production components matching their original hashes; recovery/phase01–02 remain unchanged. No downgrade/whole-layout restore/OTA rollback was executed. esptool verified current app at 0x10000, bootloader 0x1000 and partition table 0x8000. The preexisting upload script writes only intended component sectors and never whole-chip-erases. Firmware remains recoverable with trusted USB ROM upload/BOOT as documented.

Engine saves stay inside FileVault's virtual namespace, with version, length/CRC, protected paths, quota/entry/max-size/actual-free checks, source/readback SHA and staged atomic rename. Existing files require explicit replacement; malformed loads preserve the active world. No per-tick statistics/progress Flash writes. Flash endurance/instant-of-rename power loss are not inferred from finite software tests. Prior Phase 0.3 unplug evidence remains historical; Phase 0.4 restart persistence was executed on the new engine formats.

## Earlier failures and corrected issues

These attempts are retained and excluded from final totals. A runner exception can occur after many passed assertions; it is not silently converted to success.

| Earlier run | Passed assertions | Failed assertions | Primary images | Recorded outcome |
| --- | ---: | ---: | ---: | --- |
{old_table}

candidate-1/2 incorrectly assumed 16 total deaths despite a real birth before extinction; expected accounting now includes births. candidate-3 completed 100 images but then used its stale FileVault client after USB reopen; runner rebinding fixed it. The first FileVault regression tried lowering quota to 4 KiB while existing application saves already used more; E_VALUE was correct, and the test now derives quota from measured current usage. Failed fixtures were exported and only the verified test namespaces were cleaned; unrelated files were retained. archived-fixtures documents this work.

Review found a real opaque two-color defect: forcing zero indices to one collapsed foreground/background. It was demonstrated on the earlier physical binary (archived-fixtures/opaque-before.json) and corrected before final production. Final acceptance and edges assert exact two-color contrast/alpha and opaque tile edges. Generation ACK now includes revision, stale cancellation is rejected, and the client checks requested parameters/revision/palette against the received view. Saving history regenerates captured colors/params and checks its original pixel hash. Copying status/views under mutex then releasing it before transport output improved concurrency; the final firmware includes that change. One host export test exposed transparent RGB loss with alpha compositing in sprite sheets; direct RGBA paste preserves original cell values and final host tests pass. Actual native review found the stale reconnect status/progress; it was fixed and the entire GUI workflow rerun.

## Security and unexecuted coverage

USB remains trusted provisioning/recovery. Independent AP password/token were preserved, authenticated TCP rejected unauthenticated/wrong-token engine commands and NETKEY over TCP, views are session-owned, the PC's original network was restored and temporary AP profile removed. Ordinary evidence redacts credentials; private raw backups/favorites/venv/build cache are ignored. TCP remains owner AP only, one client, finite authentication/idle/partial-frame/output deadlines, no TLS or public host-control service. No security/eFuse setting changed. Native app replacement confirmations and FileVault protection remain.

'''+ '\n'.join(f"- **Skipped — {x['name']}:** {x['reason']}" for x in excluded)+f'''

These exclusions are not blocked required work or claimed passes. Also unmeasured: cross-machine CH340 drivers, every host display scale, sustained multi-hour worlds, counter-wrap extremes, Flash lifetime and arbitrary allocator/network interleavings. The current simulation is simplified and deterministic, with no neural model/predators. Palette control effects depend on category; manual pixel editing is not implemented. FileVault's 256 KiB physical filesystem, quota, metadata and replacement space limit the number of saved worlds/images.

## Deliverables and Phase 0.5

Embedded modules: biosim.cpp, pixelforge.cpp, studio.cpp/.h plus managed registry/resource, protocol, network cleanup and FileVault save adapters. Native modules: studio.py, studio_widgets.py, biosim_page.py, pixelforge_page.py plus worker/navigation/cancellation integration. Physical utilities: validate_creative.py, validate_creative_edges.py, benchmark_creative.py, validate_creative_wifi.py/wlan_phase04.py, validate_creative_desktop.py, regress_core04.py, regress_filevault04.py, inspect_flash04.py and verify_release_flash.py. Build/upload entry points retain the existing configuration; scripts/validate-phase04.ps1 selects validation stages. summarize_phase04.py derives this report from evidence; package_phase04.py packages only a clean committed checkout and verified component images.

Current README, AGENTS, ROADMAP, architecture/protocol/resource docs, BIOSIM.md, PIXELFORGE.md and NEURAL_LAB_PREPARATION.md describe the implementation. data/phase04 includes raw/structured evidence, baseline, partition/artifact/preservation manifests and test summary. examples/biosim holds real versioned saves/configurations; examples/pixelforge holds 33 category PNGs/metadata and a labelled nearest-neighbor gallery. All eight planned app identities remain: three functional end-user apps and five explicitly unavailable future standalone apps. Prior reports/evidence/configuration were audited against {BASE[:7]}.

For Phase 0.5, start Neural Lab with tiny validated int8/int16 fixtures, explicit tensor/version/integrity and saturation/rounding contracts, Flash-resident weights where practical and an admission-controlled shared scratch lease. Do not reuse a live creative arena or spend radio/USB safety reserves. Measure stack/heap/contiguous demand and numerical output against a host reference before expanding models or adding dependencies. A future optional BioSim neural policy must be bounded, versioned and deterministic. Continue endurance/interruption tests; consider TLS/station provisioning or partition migration only in their own validated scope. No Neural Lab engine was implemented in this phase.
'''
    text(ROOT/'docs/PHASE_0.4_REPORT.md',report)
    print(json.dumps({'automated':summary['automated_counts'],'native_record_checks':len(native['tests']),'linked':linked,'static':static,'remaining':1900544-linked,'app_sha256':app_sha},indent=2))

if __name__=='__main__':main()
