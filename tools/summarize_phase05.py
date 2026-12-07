"""Derive Phase 0.5 reports from recorded evidence; never runs hardware."""
import argparse,hashlib,json,re,shutil,statistics,struct,subprocess,xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'data/phase05';BASE='0e4ee350e9c7f14e11813e1425662468a0c1d58a'
def read(n):return json.loads((D/n).read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
def prose(p,t):p.write_text(t.strip()+'\n',encoding='utf-8')
def counts(d):return dict(Counter(t['status'] for t in d['tests']))

def main():
 p=argparse.ArgumentParser();p.add_argument('--desktop',default='desktop');a=p.parse_args()
 protected=['data/phase01','data/phase02','data/phase03','data/phase04','firmware/diagnostic','recovery/phase01','recovery/phase02','recovery/phase03','configs/hardware.conf','configs/diagnostic.json','configs/core.json','requirements-lock.txt','firmware/core/partitions.csv']+[f'docs/PHASE_0.{i}_REPORT.md' for i in range(1,5)]
 changed=subprocess.check_output(['git','diff','--name-only',BASE,'--',*protected],cwd=ROOT,text=True).strip().splitlines();old=json.loads((ROOT/'data/phase04/artifacts.json').read_text())['binaries'];recovery={p.name:sha(p) for p in (ROOT/'recovery/phase04').glob('*.bin')};write(ROOT/'recovery/phase04/sha256.json',recovery)
 secrets=[]
 for file in D.rglob('*'):
  if file.suffix not in ['.json','.jsonl','.txt','.xml']:continue
  s=file.read_text(encoding='utf-8',errors='replace')
  if re.search(r'"(?:password|token)"\s*:\s*"[a-fA-F0-9]{32}"',s) or re.search(r'AUTH [a-fA-F0-9]{32}',s):secrets.append(file.relative_to(ROOT).as_posix())
 preservation={'baseline':BASE,'protected_paths':protected,'changed':changed,'credential_scan_matches':secrets,'tests':[{'name':'previous_phases_configuration_diagnostics_unchanged','status':'passed' if not changed else 'failed'},{'name':'prior_production_components_match_phase04','status':'passed' if len(recovery)==4 and all(old[k]==v for k,v in recovery.items()) else 'failed'},{'name':'partition_map_preserved','status':'passed' if (ROOT/'firmware/core/partitions.csv').read_bytes()==(ROOT/'firmware/diagnostic/partitions.csv').read_bytes() else 'failed'},{'name':'new_evidence_omits_raw_credentials','status':'passed' if not secrets else 'failed'}]};write(D/'preservation.json',preservation)
 for source,target in [('core-compile.txt','compile.txt'),('core-upload.txt','upload.txt'),('phase05-fs-read.txt','filesystem-read.txt'),('phase05-fs-extract.txt','filesystem-extract.txt')]:shutil.copy2(ROOT/'logs'/source,D/target)
 for n in ['boot_app0.bin','core.ino.bin','core.ino.bootloader.bin','core.ino.partitions.bin']:shutil.copy2(ROOT/'logs'/('phase05-verify-'+n+'.txt'),D/('verify-'+n+'.txt'))
 partition_data=(ROOT/'builds/core/core.ino.partitions.bin').read_bytes();partitions=[]
 for offset in range(0,len(partition_data)-31,32):
  magic,kind,subtype,address,size,label,flags=struct.unpack_from('<HBBII16sI',partition_data,offset)
  if magic!=0x50aa:break
  partitions.append({'label':label.split(b'\0')[0].decode('ascii'),'type':kind,'subtype':subtype,'offset':hex(address),'bytes':size,'flags':flags})
 if len(partitions)!=6 or next(x for x in partitions if x['label']=='spiffs')['bytes']!=262144:raise RuntimeError('Unexpected physically verified partition layout')
 write(D/'partitions.json',{'basis':'Parsed compiled partition component whose physical bytes were verified in flash-verification.json','sha256':sha(ROOT/'builds/core/core.ino.partitions.bin'),'flash_bytes':4194304,'partitions':partitions})
 binary=json.loads((ROOT/'builds/core/sha256.json').read_text());app_sha=binary['core.ino.bin'];nn=read('nn-release/neural.json');bio=read('bio-release/biosim.json');creative=read('creative-release/hardware.json');core=read('core-release/hardware.json');vault=read('vault-release/filevault.json');bench=read('capacity-release/neural.json');wifi=read('wireless-release/wireless.json');gui=read(a.desktop+'.json');ready=read('final-readiness.json');training=read('training.json');native=read('native-audit.json')
 for name,data in [('neural',nn),('core',core),('filevault',vault),('biosim',bio),('creative',creative),('benchmark',bench),('wireless',wifi),('flash',read('flash-verification.json'))]:
  if data['build']['core.ino.bin']!=app_sha:raise RuntimeError('Final binary mismatch: '+name)
 sources=[('Final neural numerical/runtime','nn-release/neural.json'),('Neural BioSim','bio-release/biosim.json'),('BioSim/PixelForge regression','creative-release/hardware.json'),('Core/watchdog regression','core-release/hardware.json'),('FileVault regression','vault-release/filevault.json'),('Model capacity/placement/session','capacity-release/neural.json'),('Authenticated TCP/coexistence','wireless-release/wireless.json'),('Actual PySide6 training/device workflow',a.desktop+'.json'),('Physical filesystem preservation','filesystem.json'),('Physical Flash verification','flash-verification.json'),('Preservation audit','preservation.json'),('Final native readiness','final-readiness.json')]
 cases=ET.parse(D/'host-final3.xml').findall('.//testcase');groups=[{'name':'Host pytest','source':'host-final3.xml','counts':dict(Counter('failed' if c.find('failure') is not None or c.find('error') is not None else 'skipped' if c.find('skipped') is not None else 'passed' for c in cases))}]
 for name,path in sources:
  data=read(path)
  if data.get('error'):raise RuntimeError('Unresolved error: '+path)
  groups.append({'name':name,'source':path,'counts':counts(data)})
 total=Counter()
 for group in groups:total.update(group['counts'])
 if total['failed'] or total['blocked']:raise RuntimeError('Unresolved final failure/block')
 excluded=[{'name':'Convolution/pooling/unrestricted graph','status':'skipped','reason':'Optional operators not implemented; dense-only format is explicitly validated.'},{'name':'Integer sigmoid/tanh/softmax','status':'skipped','reason':'Unsupported arithmetic/operator combinations are rejected, not approximated.'},{'name':'Flash-resident weight execution and Flash-vs-RAM timing','status':'skipped','reason':'Persistent files are in Flash; validated active weights are RAM-resident. No mapped/streaming Flash execution claim.'},{'name':'TLS/station/public networking and Bluetooth retest','status':'skipped','reason':'No new service/radio stack; owner AP/TCP and preserved separate diagnostic target only.'},{'name':'New power-cut/endurance/exhaustive interleavings','status':'skipped','reason':'Controlled restarts, finite soaks, malformed inputs and prior historical power-loss evidence do not prove lifetime/rename-instant reliability.'},{'name':'Fitness improvement/general intelligence','status':'skipped','reason':'No causal fitness experiment or realism/intelligence claim; initial rule/neural PRNG consumption differs.'},{'name':'Every native modal/display-scale/driver combination','status':'skipped','reason':'Actual native input and unmocked automated widget flows are distinguished from universal UI/driver coverage.'}]
 earlier=[]
 for label,path in [('standalone before BioSim','standalone/neural.json'),('completed standalone gate','standalone2/neural.json'),('initial FileVault near-full assumption','vault-final/filevault.json'),('initial wireless timeout','wireless/wireless.json'),('pre-atomic-fix neural suite','nn-final/neural.json'),('pre-atomic-fix BioSim suite','bio-candidate/biosim.json'),('incomplete initial GUI harness','desktop.json')]:
  ev=read(path);earlier.append({'name':label,'source':path,'counts':counts(ev),'error':ev.get('error'),'inferences':ev.get('inferences'),'build':ev.get('build')})
 summary={'phase':'0.5','firmware':'0.5.0','app_sha256':app_sha,'automated_counts':{k:total[k] for k in ['passed','failed','skipped','blocked']},'groups':groups,'native_audit_counts':counts(native),'earlier_excluded':earlier,'coverage_not_executed':excluded,'provenance':'Standalone gate was physically passed before BioSim neural code was added. Final selected NN, BioSim, creative, capacity and TCP files embed the final binary hash. Core/FileVault also embed the final build hash and were executed sequentially after that upload. The atomic BIO_NEW NEURAL correction was followed by complete fresh final-binary regressions. All host/native fixes afterward leave the embedded binary unchanged.'};write(D/'summary.json',summary)
 compile_log=(D/'compile.txt').read_text();linked=int(re.search(r'Sketch uses (\d+)',compile_log).group(1));static=int(re.search(r'Global variables use (\d+)',compile_log).group(1));algorithm_cases=[{'configuration':row['configuration'],'result':row['inference'],'upload':row['deployment']['upload']} for row in bench['capacity']]
 sample_status=[nn['initial'],nn['final'],wifi['final'],ready['status'],*bench['cleanup'],*bio['cleanup'],*core['samples'],*vault['samples'],*creative['samples'],*wifi['samples']]
 baseline={'firmware_linked_bytes':linked,'image_bytes':(ROOT/'builds/core/core.ino.bin').stat().st_size,'remaining_linked_bytes':1900544-linked,'static_bytes':static,'phase04_linked_delta':linked-1079080,'phase04_static_delta':static-55192,'runtime_heap_pool':nn['initial']['heap_total'],'initial_heap':nn['initial']['heap'],'historical_min_selected':min(x['minimum'] for x in sample_status),'loop_stack_min_selected':min(x['loop_stack_highwater'] for x in sample_status),'model_capacity':algorithm_cases,'neural_biosim_soak':bio['soak'],'neural_inferences_final_suite':nn['inferences'],'final':ready['status']};write(D/'baseline.json',baseline)
 artifacts={'sources':{p.relative_to(ROOT).as_posix():sha(p) for folder in ['firmware/core','desktop','tools','scripts','configs','tests'] for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts},'binaries':binary,'physical':read('flash-verification.json'),'provenance':summary['provenance']};write(D/'artifacts.json',artifacts)
 examples=ROOT/'examples/neural-biosim';examples.mkdir(exist_ok=True)
 for source,target in [('example-neural.bsv','world32.bsv'),('example-neural.bsc','world32.bsc')]:shutil.copy2(D/'bio-release'/source,examples/target)
 prose(examples/'README.md','''# Physical neural BioSim examples

world32.bsv is a full BS05 v1 save from the physical final firmware: 32² forest, capacity 64, initial 16, seed 99, mutation 1,000 per thousand births, regeneration effort 32, no hazards, after 1,200 ticks. world32.bsc is its configuration-only BC05 v1 companion; loading regenerates seed/genes and resets counters.

Upload through FileVault to a new path, then Load in BioSim. Existing saves require explicit replacement confirmation. The loaded world is paused and the device validates the complete genome/counters/CRC before swapping. Actual deterministic continuation and restart checks are in data/phase05/bio-release; see NEURAL_BIOSIM.md for layout and limitations.
''')
 table='\n'.join(f"| {g['name']} | {g['counts'].get('passed',0)} | {g['counts'].get('failed',0)} | {g['counts'].get('skipped',0)} | {g['counts'].get('blocked',0)} | {g['source']} |" for g in groups)
 capacity_table='\n'.join(f"| {'→'.join(map(str,r['configuration']['topology']))} | {r['configuration']['mode']} | {r['configuration']['parameters']:,} | {r['configuration']['macs']*[4,1,2][r['result']['status']['mode']]:,} | {r['result']['status']['model_bytes']:,} | {r['result']['status']['arena_bytes']:,} | {r['result']['status']['median_us']} | {r['result']['status']['worst_us']} | {r['result']['status']['heap']:,} | {r['result']['status']['largest']:,} | {r['result']['status']['stack']} | {r['result']['raw_max_difference']:.8g} |" for r in algorithm_cases)
 training_table='\n'.join(f"| {d['demo']} | {['FP32','INT8','INT16'][m['mode']]} | {d['split']['test']} | {(str(round(m['accuracy']*100,3))+'%') if 'accuracy' in m else ('MSE '+format(m['mse'],'.7g'))} | {m['file_bytes']} | {m['arena_bytes']} | {m['max_output_deviation_fp32']:.7g} |" for d in training['demos'] for m in d['modes'])
 accuracy_table='\n'.join(f"| {r['demo']} | {['FP32','INT8','INT16'][r['mode']]} | {r['rows']} | {(str(round(r['physical_accuracy']*100,3))+'%') if 'physical_accuracy' in r else ('MSE '+format(r['physical_mse'],'.7g'))} | {max(s['raw_max_difference'] for s in r['samples']):.7g} |" for r in nn['physical_accuracy'])
 placement_table='\n'.join(f"| {r['nn_core']} | {r['bio_core']} | {r['inference']['status']['median_us']} | {r['inference']['status']['worst_us']} | {r['inference']['requested_inferences']/r['inference']['seconds']:.2f} | {r['bio_observed_tps']:.2f} |" for r in bench['placement'])
 transport_table='\n'.join(f"| {label} | {len(rows)} | {statistics.median(r['seconds'] for r in rows)*1000:.2f} | {statistics.median(r['transfer_seconds'] for r in rows)*1000:.2f} | {statistics.median(r['status']['median_us'] for r in rows):.1f} |" for label,rows in [('USB',bench['transport_usb']),('TCP',wifi['neural'])])
 bio_table='\n'.join(f"| {r['width']}² | {r['stats']['population']}/{r['stats']['capacity']} | {r['stats']['genome_bytes']} | {r['stats']['arena_bytes']:,} | {r['step_tps']:.2f} | {r['stats']['median_us']} | {r['stats']['worst_us']} | {r['stats']['heap']:,} | {r['stats']['largest']:,} | {r['stats']['stack']} |" for r in bio['sizes'])
 b=bio['soak']['final'];duration=bio['soak']['seconds'];neural_ops=nn['inferences']+sum(r['inference']['status']['completed'] for r in bench['capacity'])+sum(r['inference']['status']['completed'] for r in bench['placement'])+sum(r['status']['completed'] for r in bench['transport_usb'])+sum(r['status']['completed'] for r in wifi['neural'])+wifi['neural_bio_wifi']['inference']['status']['completed'];write(D/'operation-counts.json',{'selected_direct_neural_completed_operations':neural_ops,'final_neural_suite_operations':nn['inferences'],'neural_BioSim_evaluations_in_recorded_soak':b['policy_evaluations'],'note':'Excludes cancelled/unreported operations, prior standalone runs and GUI jobs; BioSim policy evaluations are reported separately, not double-counted as Neural Lab jobs.'})
 model_timing='\n'.join(f"| {r['configuration']['mode']} | {r['result']['status']['completed']} | {r['result']['status']['total_us']/1000:.3f} | {r['result']['status']['completed']*1e6/r['result']['status']['total_us']:.2f} | {r['configuration']['macs']*r['result']['status']['completed']/r['result']['status']['total_us']:.3f} | {r['upload']['seconds']:.3f} |" for r in algorithm_cases)
 memory_table=f'''| Linked firmware / increase over 0.4 | {linked:,} / {linked-1079080:,} B |
| Image including overhead / app slot | {baseline['image_bytes']:,} / 1,900,544 B |
| Remaining linked capacity | {1900544-linked:,} B |
| Static globals / increase | {static:,} / {static-55192:,} B |
| Runtime heap pool | {baseline['runtime_heap_pool']:,} B |
| Initial final-suite free heap | {baseline['initial_heap']:,} B |
| Lowest historical heap in selected samples | {baseline['historical_min_selected']:,} B |
| Smallest selected main-loop stack watermark | {baseline['loop_stack_min_selected']:,} B |
| Final connected free / largest block | {ready['status']['heap']:,} / {ready['status']['largest']:,} B |'''
 resource=f'''# Resource budget — Phase 0.5

Physical ESP32-D0WD-V3 rev 3.1, 240 MHz, 4 MiB Flash, no PSRAM. Baseline/provenance: data/phase05/baseline.json and artifacts.json. Previous reports remain historical.

| Measurement | Actual value |
| --- | ---: |
{memory_table}

Neural Lab owns Neural=512 and a 4,096-byte managed worker stack. NN05 arena = align4(file) + 8*max_width + 4*sum(layer_outputs) + 4*input_count, maximum format arena 73,728 B. It includes the sole model image (weights, biases, normalization, descriptors), two reusable 32-bit activation buffers, input and all layer outputs. State/mutex/manager/TCB/semaphore costs are separate. No per-inference allocation or Flash write occurs. Loading temporarily retains the old arena plus a complete checked candidate; NN_CHECK frees its candidate before NN_LOAD. One global immutable view adds at most 3,072 B for neural outputs (Bio/Pixel retain their larger existing bounds).

Physically measured capacity cases, excluding task/manager/view overhead:

| Topology | Mode | Parameters | Weight bytes | Model file B | Arena B | Median µs | Worst µs | Free heap B | Largest B | Worker stack B | Raw tensor max error |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
{capacity_table}

These are actual admitted layouts, not a promise that all format-limit shapes or concurrent maxima fit. Active weights are RAM-resident; Flash stores protected model files. Integer biases use INT64, and 32-bit activation/trace slots trade a small bounded scratch cost for aligned uniform access. Quantization lookup tables are not allocated; unsupported nonlinear integer activations are rejected.

Rule BioSim arenas stay 2*N + ceil(N/8) + 24*capacity; neural mode adds 56 bytes/slot and caps capacity at 256: 29,184 B at 64²/256, 55,296 B at 128²/256. Its worker stack is 4,096 B with small fixed policy temporaries; it never borrows an active Neural Lab arena. PixelForge remains two indexed buffers, max 32,768 B. Immutable RAM views and checked resize/save-load candidates are separate costs.

Defaults remain floor 65,536 B, largest-block reserve 32,768 B and task/allocator allowance 6,144 B. Existing extra radio reserves also cover Neural: 57,344 B on AP startup with engines and 49,152 B on engine allocation with AP active. Unsafe model replacement is rejected while preserving the old CRC. Global historical minimum includes candidate, filesystem and SDK/network transients; it is not one arena's peak. Heap/stack samples and finite soaks do not prove lifetime leak freedom. Warm radio-off SDK retention remains until restart.

FileVault keeps its 262,144 B partition, 98,304 B/file and ≤196,608 B logical quota, entry/path/staging limits and pre-admission free-space reserve. Metadata/COW allocation can reduce actual post-commit free space below that pre-admission reserve; the near-full regression observes actual used blocks and verifies further rejection plus the existing file hash. A quota is not guaranteed payload capacity. No partition migration, autoformat or whole-chip erase occurred. The original 2×1,900,544 B app slots, NVS 0x9000/20,480, metadata 0xe000/8,192, app0 0x10000, app1 0x1e0000, LittleFS 0x3b0000/262,144 and core dump 0x3f0000/65,536 are unchanged. USB ROM recovery remains; a second slot does not imply OTA/rollback support.
''';prose(ROOT/'docs/RESOURCE_BUDGET.md',resource)
 report=f'''# ESP OS Phase 0.5 — Neural Lab and embedded neuroevolution

Validation session: 2026-12-07, America/Mexico_City. Baseline commit {BASE}. Actual ESP32-D0WD-V3 rev 3.1, dual-core 240 MHz, 4 MiB Flash, no PSRAM, auto-detected CH340 COM5. Existing Python 3.13.7 virtual environment, NumPy/PySide6/PySerial/Pytest, Arduino CLI 1.5.1 and ESP32 Core 4.0.0 retained; no dependency upgrade. CLI upload uses bundled esptool 5.3.1; Python read/verification uses existing esptool 5.7.0.

## Outcome and exact provenance

Neural Lab is implemented as a native end-user application with network configuration/visualization, bounded datasets, local seeded NumPy training, calibration/FP32/INT8/INT16 conversion, local/device model library, protected deployment, actual embedded inference, batch/cancellation, full intermediate-tensor comparison, metrics and reference tools. No PC inference is substituted for device execution. BioSim additionally supports a seeded/inherited 8-4-4 integer policy with controlled weight mutation, exact genotype inspection and versioned persistence. Rule mode remains default and old BS04/BC04 saves remain loadable. FileVault, PixelForge, Core, original partition/recovery and all eight app identities remain preserved; four end-user apps work and four remain explicitly unavailable.

Final linked firmware {linked:,} B, image {baseline['image_bytes']:,} B, static {static:,} B. Final app SHA-256 `{app_sha}`. Physical app/bootloader/partition verification follows the executed suites. The successful 157-check standalone gate (14,636 physical inferences) ran before BioSim neural code was added, on the 1,090,408-byte standalone build. Final selected NN/Bio/creative/capacity/wireless evidence embeds the final hash; Core/FileVault also embed the final hash and were executed sequentially on that upload. Bio-release is the name of the successful final-hash Bio run. Later host-only fixes and native checks did not change this firmware.

## Final executed results

Evidence is relative to data/phase05. Expected negative rejections are passes; host tests and real-widget workflows are distinct from native Windows input. Earlier failed/superseded attempts are retained and excluded from these totals.

| Group | Passed | Failed | Skipped | Blocked | Evidence |
| --- | ---: | ---: | ---: | ---: | --- |
{table}

Selected automated total: **{total['passed']} passed, {total['failed']} failed, {total['skipped']} skipped, {total['blocked']} blocked**. Native evidence audit: {counts(native)} separately, not counted again. Seven explicit coverage exclusions are below. No unresolved required block/failure remains in the selected suites.

Final neural suite completed **{nn['inferences']:,} physical inferences**, with {len(nn['tests'])} recorded numerical/runtime assertions. Selected direct suites/capacity/TCP record at least **{neural_ops:,} completed Neural Lab operations**, excluding earlier standalone runs, cancelled/unreported work and GUI jobs. Neural BioSim evaluations are a separate count. The neural suite's sustained run lasted {nn['soak']['seconds']:.3f} s. Core regression covers 30 lifecycle cycles and {core['soak_actual']:.3f} s soak, actual watchdog reset/safe recovery, protocol bounds, admission, cleanup, filesystem/NVS, USB reconnect and controlled restart. FileVault rerun covers 50 mixed-size cycles, maximum 96 KiB transfer, CRC/SHA/order/path failures, cancellation/disconnect/expiry/restart cleanup, quota/near-full protection, backup/restore and {vault['sustained_transfers']} transfers over {vault['sustained_seconds']:.3f} s. Creative regression physically repeats mechanics/save/replay/streaming, 100 images plus repeats/all sizes/categories, cancellation and switching; it is not merely preserved historical evidence.

## Numerical semantics and physical validation

NN05 v1 supports 1–6 sequential dense layers, 1–64 input/output dimensions, widths≤128 and explicit FP32 or symmetric INT8/INT16. FP32 handles linear/ReLU/leaky ReLU/sigmoid/tanh/stable softmax. Integer modes support linear/ReLU/leaky ReLU and reject nonlinear combinations. Device input normalization is FP32 and part of the model. Integer scales are powers of two with zero point zero, bias uses the product scale, INT64 accumulation is bounded below 2^51, ties round away from zero, saturation is explicit and huge shifts are guarded. NaN/infinity, bad scales/offsets/shapes/operators/versions/lengths/CRC and unsafe allocation declarations are rejected before activation. Failed replacement preserves the valid active model; no native executable graph is loaded.

Physical fixtures check every layer for dense bias/normalization, zeros, signed/large inputs, all FP32 activations, exact integer half-step rounding, clipping, INT64 extreme bias saturation, multilayer behavior, full model switching/unloading/persistence, malformed metadata and numeric values, restart, finite repeated jobs and cancellation/session ownership. Integer raw traces compare exactly; FP32 full-layer comparisons use justified 2e-5 absolute/relative tolerance, with raw deviations retained. Desktop backprop independently passes finite-difference SGD tests and clipped-gradient cases. See NEURAL_MODEL_FORMAT.md for precise binary/arithmetic rules, not a class-only assertion.

## Training and accuracy

Five synthetic local datasets require no download/license/cloud/sensors. Dataset seed 71, initialization seed 11, shuffle/split seed 17, Adam 0.01, batch 32, normalization fitted on training rows, 450 XOR epochs / 350 other epochs, no L2. Full held-out metrics below are desktop reference evaluations of actual trained/quantized weights; they are not fabricated hardware accuracy. Classifiers use linear logits/cross-entropy; the bounded function uses MSE. Mode 0=FP32, 1=INT8, 2=INT16.

| Demo | Mode | Held-out rows | Full reference accuracy/error | File B | Arena B | Max output deviation vs FP32 |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
{training_table}

Separately, the final board executed the first 16 deterministically held-out rows for each demo/mode, checking every intermediate tensor. These small subset scores are not estimates of generalization and may differ from the full held-out scores above:

| Demo | Mode | Physical rows | Physical subset accuracy/error | Raw tensor max difference |
| --- | ---: | ---: | --- | ---: |
{accuracy_table}

Patterns are three synthetic 3×3 classes with bounded noise; anomaly is synthetic normal/outer-sphere classification. Its raw logit difference is an uncalibrated anomaly score, not reconstruction error/confidence. Reference boundaries are labelled host computations; requested interactive points run on ESP32. Real data provenance and reproducible weights/settings are in examples/neural, training.json and tools/train_neural_examples.py.

## Actual model capacity and performance

All listed layouts physically admitted and produced full-layer agreement. This validates these specific configurations, not every format-limit/concurrency combination. FP32 uses row-major 32-bit weights/biases; integer weights are 8/16-bit, biases INT64. Trace/activation/input costs are included in arena, while task/manager and output view are separate. Algorithm timings cover the inference body on device, including possible interrupts/preemption, excluding transport/GUI and the worker's between-inference yield. Median is the newest up to 64 samples; worst/total are since activation.

| Topology | Mode | Parameters | Weight bytes | Model file B | Arena B | Median µs | Worst µs | Free heap B | Largest B | Worker stack B | Raw tensor max error |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
{capacity_table}

For these 200-inference capacity trials, algorithm throughput is completed count / summed device-body elapsed time. MAC count is the sum of dense weight products; derived MMAC/s includes the rest of the inference body's overhead and is not a hardware peak rating. Upload time is actual staged FileVault upload with verification.

| Mode | Completed | Algorithm total ms | Algorithm inferences/s | Derived MMAC/s | Upload seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
{model_timing}

Placement benchmark uses the same 64→128→80→16 INT8 model, 1,000 inferences, with Bio64/256 requested 100 ticks/s on core 0. It changes only Neural worker placement; it is not a parallel dense algorithm or unicore SDK build:

| Neural core | Bio core | Median infer µs | Worst infer µs | End-to-end infer/s | Observed Bio ticks/s |
| --- | --- | ---: | ---: | ---: | ---: |
{placement_table}

No universal dual-core speedup is inferred. USB/TCP comparison uses the same trained quantized XOR and four vectors, 100 repetitions each. End-to-end includes input commands, scheduling/polling, full layer-view transfer and client work; the TCP/USB trials occurred separately under different background workloads.

| Transport | Trials | Median complete request ms | Median output-view ms | Median device-body µs |
| --- | ---: | ---: | ---: | ---: |
{transport_table}

## Actual neural BioSim

Policy is 8→4 ReLU→4 linear Q5 INT8, 56 bytes/organism for weights and bias genes, cap 256. It ranks four directions from bounded energy/health/age/neighbor-food/occupancy/hazard observations. Existing movement validity, occupancy, costs, feeding, hazards, reproduction, aging and population rules remain authoritative. Seeded genes inherit per birth with one controlled bounded weight mutation at the configured probability. No heavyweight model per organism or borrowed active arena exists; scratch is fixed on the Bio worker stack. BIO_GENOME outputs match the independent general INT8 model reference.

| World | Population/capacity | Gene B/organism | Arena B | Manual step ticks/s | Median tick µs | Worst µs | Free heap B | Largest B | Stack B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
{bio_table}

The {duration:.3f} s autonomous 64²/256-pool run requested 50 ticks/s, seed 99, initial 128, mutation 250/1,000, regeneration 32, no hazards. It reached tick {b['tick']:,}, population {b['population']}, generation {b['generation']}, **{b['births']} births, {b['deaths']} deaths, {b['gene_mutations']} neural weight mutations and {b['policy_evaluations']:,} policy evaluations**. Average device tick elapsed {b['execution_us']/max(1,b['tick']):.2f} µs; median {b['median_us']} / worst {b['worst_us']} µs. Approximate policy evaluations/s {b['policy_evaluations']/duration:.2f}; requested tick rate is distinct from rendering/transfer FPS. No unexpected reset or heap-integrity failure occurred.

Comparable 64²/256/initial64 forest, seed42, mutation150, regeneration32 cases each executed 2,000 manual ticks. Rule mode: {bio['comparison'][0]['step_tps']:.2f} ticks/s, median {bio['comparison'][0]['stats']['median_us']} µs, arena {bio['comparison'][0]['stats']['arena_bytes']:,} B. Neural mode: {bio['comparison'][1]['step_tps']:.2f} ticks/s, median {bio['comparison'][1]['stats']['median_us']} µs, arena {bio['comparison'][1]['stats']['arena_bytes']:,} B. Genomes consume seeded PRNG values during initialization, so initial positions/traits can differ; this is a workload/performance comparison, not a causal fitness test. No fitness/intelligence/biological-realism improvement is claimed.

Full BS05 and config BC05 add a validated 16-byte policy record and genes while retaining old BS04/BC04 support. Physical tests check deterministic initialization, inherited genes with mutation disabled, exact policy outputs, mutation, energy/accounting/occupancy/caps, invalid-genome rejection preserving state, full save/load and equal subsequent CRC, configuration/reset and controlled-restart persistence. examples/neural-biosim contains actual saved files. See NEURAL_BIOSIM.md for exact layout.

## Memory, coexistence, storage and recovery

| Measurement | Actual value |
| --- | ---: |
{memory_table}

No PSRAM is assumed. Keep free floor 65,536, contiguous reserve 32,768 and task allowance 6,144 B plus existing 49,152/57,344 B radio headroom. NN_LOAD temporarily needs both old and new arenas; actual admitted shape is constrained by other apps/current fragmentation, not only parameter count. Forced model admission rejection preserves the prior CRC. Neural Lab + neural BioSim + PixelForge + FileVault ran over USB; modest neural BioSim + Neural Lab + PixelForge + FileVault/AP/TCP was tested, as were radio activation during repeated inference, stale/foreign cancellation rejection and USB/TCP reconnect cleanup. These tests do not promise simultaneous maximum models/worlds/images/radio.

No ordinary inference allocates heap or writes model parameters/telemetry to Flash. Explicit deployment/saves, test settings and existing per-boot NVS markers still write as documented. The original 256 KiB LittleFS, quotas/staging/backup rules and partition CSV remain. Pre-admission storage reserve is not an exact post-commit free-block guarantee: directory/COW metadata costs are real; the near-full tests use measured allocation, reject further writes and verify prior hashes. No migration, autoformat, whole-chip erase, encryption/eFuse/secure-boot change or Bluetooth initialization occurred.

Physical read-only filesystem extraction confirms the legacy Phase 0.1 diagnostic token and Phase02Persist file. Current app/bootloader/partition bytes are digest-verified. recovery/phase04 preserves four previous production components matching original recorded hashes; earlier recovery targets/reports/data/configuration are audited against {BASE[:7]}. No downgrade/OTA/whole-layout restore is claimed. Raw preinstall NVS/LittleFS backups contain private data and remain ignored/local. USB ROM recovery remains available; no firmware-installation/remote-control service was added.

## Native desktop evidence

The unmocked native workflow ran {gui['seconds']:.3f} s, {gui['heartbeat_ticks']} heartbeats, maximum post-startup 100 ms probe interval {max(gui['intervals_ms'][3:]):.2f} ms. It covers actual designer creation, parsed dataset preview, cancellable NumPy training, measured test accuracy, calibration, device upload/activation, full tensor comparison, varied-row batch, FP32 model switching, physical cancellation, errors, model export/import, offline/cache labels and reconnect without host fallback, plus neural-world creation/genotype inspection. These are real QWidget/worker flows with physical hardware, separate from native Windows input.

Native Windows observations and exported-artifact/model audits are in native-audit.json/native-session.json. Native OS input additionally created/imported/trained/calibrated/exported a 42-parameter XOR model, then imported its INT8 file into the connected app and deployed it to /native-05-xor.nn05. Its 100 physical operations matched every tensor exactly, output [-9.25, 0.375] for [0,1], class 1. Export integrity/CRC/SHA and the explicit FP32 training guard are audited. The original window was subsequently closed; the same validated source reopened, activated that existing model and performed a fresh exact 100-operation inference before final readiness capture. The final native window remains connected; the ready capture records actual firmware/watchdog/heap/apps and last neural output. Scores/probabilities and desktop/device roles are explicit. Not every destructive modal, file type or display scale was manually exercised.

## Corrected issues and earlier evidence

The first standalone run passed 58 assertions and 1,834 actual inferences before E_SPACE while repeatedly staging large malformed copies. FileVault correctly refused the staging allocation. That failed attempt is retained; only hash-verified test files were archived/cleaned. The completed standalone rerun used a small active model for malformed-file tests and passed before BioSim integration. Initial FileVault final-binary regression passed maximum-file integrity but assumed positive room for another filler; current saved data already made it near full. Its failed evidence remains in vault-final. The corrected complete reruns vault-final2 and vault-release accept measured zero extra filler capacity and physically verifies overflow rejection plus the unchanged maximum-file SHA.

An initial wireless run passed authenticated neural/creative/file checks before a largest-world status timeout; its error and PC-network restoration are preserved separately. The host TCP response window was increased to a finite 8 seconds (USB remains 3) for observed response jitter, with delayed-response/explicit-timeout/no-resend host tests; device framing/auth/send deadlines remain unchanged. Final TCP evidence is a fresh executed rerun. Neural world creation was changed to a single candidate allocation so even a failed allocation preserves the original world; physical capacity/allocation rejection fixtures verify it.

The first connected GUI harness stalled after 20 successful checks because sentinel 195 escaped its collection gate. It was corrected to 19.5, premature exits now fail, and the entire workflow was repeated with a fresh label. Native inspection also led to readable layer controls, numeric class labels, concise final training metrics and a loss graph scaled to measured small values; complete histories remain in evidence.

Host integration initially encountered a Windows default-encoding error; subsequent reads/writes use explicit UTF-8 and the affected text was corrected. Review also tied probability labels to the captured model rather than a later UI selection, bounded model/dataset reads/decompression, checked the captured model SHA before activation, corrected gradients outside activation clipping and made native genotype inspection pause for a stable selected organism. Host tests include independent finite differences, deterministic training, malformed NN05, dataset text labels, nonfinite inputs, integer rounding/saturation and existing Core/FileVault/creative regressions. Exact integer arithmetic and full tensor comparison are retained; no failed result is recast as a hardware success.

## Explicit coverage limits and Phase 0.6

'''+ '\n'.join(f"- **Skipped — {x['name']}:** {x['reason']}" for x in excluded)+'''

Additional limits: finite 60-second inference/creative, 30-second neural-world, 180-second Core and 120-second FileVault soaks are not multi-hour endurance; counter-wrap extremes and arbitrary allocator/network timings are unmeasured. Quantization calibration can clip unseen distributions. NN05 is dense-only with fixed symmetric zero points; nonlinear activations require FP32. Model storage and replacement space are small; PC datasets are not needlessly copied to Flash. Trusted static C++ apps have cooperative admission, not process/memory isolation. TCP remains one-client authenticated owner AP without TLS; no Internet exposure or host-control endpoint exists.

Deliverables include neural.cpp/.h plus lifecycle/protocol/session integration; neural_model.py, neural_training.py, neural_client.py and the six-tab neural_page.py; bounded BioSim genomes/save/inspection/UI; physical/host acceptance utilities, capacity/coexistence/TCP/native tests, example datasets/models/worlds and exact artifact/partition/preservation manifests. Current README/AGENTS/ROADMAP/PROTOCOL/RESOURCE_BUDGET, NEURAL_LAB.md, NEURAL_MODEL_FORMAT.md and NEURAL_BIOSIM.md describe the final implementation. Build/upload retain the installed environment and original partition configuration. The validated local Git commit and package manifest identify the final release; private backups/venv/cache/local library are excluded.

For Phase 0.6, prioritize longer numerical/endurance and connection/cancellation tests, calibration-range monitoring and versioned operator/save semantics. Evaluate requested future applications against actual model/creative/radio headroom. Consider packed activation buffers, measured weight layouts or Flash execution only after independent numerical and physical validation; do not assume both cores or additional dependencies improve performance. Keep any BioSim learned policy optional, deterministic and bounded. Image AI may use a separately authorized local ComfyUI PC workflow with transparent processing roles; Remote PC and Firmware Hub installation remain in their authorized later phases. Preserve all eight app identities, security boundaries and USB ROM recovery.
''';prose(ROOT/'docs/PHASE_0.5_REPORT.md',report)
 print(json.dumps({'automated':summary['automated_counts'],'native':summary['native_audit_counts'],'linked':linked,'static':static,'direct_completed_operations':neural_ops,'app_sha256':app_sha},indent=2))
if __name__=='__main__':main()
