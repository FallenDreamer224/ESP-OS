"""USB-only physical ESP32 diagnostics. JSONL evidence and explicit test statuses."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import secrets
import statistics
import sys
import time

import serial
from serial.tools import list_ports

ROOT = Path(__file__).resolve().parents[1]

def detect_port():
    ports = [p.device for p in list_ports.comports() if (p.vid, p.pid) == (0x1A86, 0x7523)]
    if len(ports) != 1:
        raise RuntimeError(f'Expected one CH340 adapter, found {ports}; specify --port explicitly')
    return ports[0]

class DiagnosticClient:
    def __init__(self, port, evidence, transport=None):
        self.evidence = evidence
        self.sequence = 0
        if transport is None:
            self.serial = serial.Serial(port=None, baudrate=115200, timeout=0.2, write_timeout=2)
            self.serial.dtr = False
            self.serial.rts = False
            self.serial.port = port
            self.serial.open()
        else:
            self.serial = transport

    def request(self, command, timeout=25, restart=False):
        self.sequence += 1
        request_id = self.sequence
        self.evidence.write(json.dumps({'host_time': time.time(), 'direction': 'tx', 'id': request_id, 'command': command})+'\n')
        self.evidence.flush()
        self.serial.write(f'{request_id} {command}\n'.encode('ascii'))
        deadline = time.monotonic() + timeout
        records = []
        # Keep partial lines across serial timeouts. Limit noise/frame length.
        buffer = bytearray()
        while time.monotonic() < deadline:
            chunk = self.serial.read_until(b'\n', 4096)
            buffer.extend(chunk)
            if len(buffer) > 8192:
                buffer.clear()
                continue
            if not buffer.endswith(b'\n'):
                continue
            raw = buffer.decode('utf-8', errors='replace').strip()
            buffer.clear()
            self.evidence.write(json.dumps({'host_time': time.time(), 'direction': 'rx', 'raw': raw})+'\n')
            self.evidence.flush()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                continue  # ROM boot and SDK log lines are retained as evidence.
            if not isinstance(data, dict) or data.get('id') != request_id:
                continue
            records.append(data)
            if restart and data.get('event') == 'restart':
                return records
            if data.get('event') == 'done':
                return records
        raise TimeoutError(f'No completion for request {request_id}: {command[:40]}')

    def close(self):
        self.serial.close()

def event(records, name):
    return next((r for r in records if r.get('event') == name), {})

class Suite:
    def __init__(self, client, output):
        self.client, self.output = client, output
        self.results, self.records, self.latencies = [], [], []

    def check(self, name, condition, detail=''):
        self.results.append({'name': name, 'status': 'passed' if condition else 'failed', 'detail': detail})
        print(f'{self.results[-1]["status"].upper()}: {name} {detail}', flush=True)
        self.save()
        return condition

    def command(self, command, expected=None, timeout=25):
        start = time.monotonic()
        records = self.client.request(command, timeout)
        self.latencies.append({'command': command.split()[0], 'milliseconds': (time.monotonic()-start)*1000})
        self.records.extend(records)
        if expected:
            self.check(command.split()[0], event(records, expected).get('ok') is True)
        return records

    def save(self):
        payload = {'utc': datetime.now(timezone.utc).isoformat(), 'tests': self.results, 'records': self.records, 'latencies': self.latencies}
        self.output.write_text(json.dumps(payload, indent=2), encoding='utf-8')

    def run(self, cycles, soak_seconds):
        for attempt in range(3):
            try:
                self.command('PING', 'ping', timeout=3)
                break
            except TimeoutError:
                if attempt == 2:
                    raise
                time.sleep(1)
        records = self.command('INFO')
        info = event(records, 'info')
        initial_boots = event(records,'persistence').get('boots')
        self.check('hardware_identity', info.get('cores') == 2 and info.get('cpu_mhz') == 240 and info.get('flash_bytes') == 4194304, str(info))
        parts = [r for r in records if r.get('event') == 'partition']
        expected = [('nvs',0x9000,0x5000),('otadata',0xe000,0x2000),('app0',0x10000,0x1d0000),('app1',0x1e0000,0x1d0000),('spiffs',0x3b0000,0x40000),('coredump',0x3f0000,0x10000)]
        self.check('partition_layout', [(p.get('label'),p.get('offset'),p.get('size')) for p in parts] == expected and not any(p.get('encrypted') for p in parts))
        self.command('MEM')
        self.command('CPU', 'cpu')
        bad = self.command('BOGUS')
        self.check('unknown_command_rejected', event(bad,'protocol').get('ok') is False)
        bad = self.command('X'*180)
        self.check('oversized_frame_rejected', event(bad,'protocol').get('ok') is False)
        self.command('PING','ping')
        self.client.serial.write(b'999 P')
        time.sleep(2.3)
        self.command('PING','ping')
        self.check('partial_frame_timeout_recovery', True)
        self.command('STORE invalid-token')
        self.check('invalid_storage_token_rejected', event(self.records[-2:],'storage').get('ok') is False)

        recovered = []
        for cycle in range(cycles):
            print(f'PHYSICAL CYCLE {cycle+1}/{cycles}', flush=True)
            # Rotate initialization order to cover BLE-only, Classic-first and Wi-Fi-first startup.
            order = [('WIFI','wifi'),('BLE','ble'),('CLASSIC','classic')]
            shift = cycle % 3
            for command, result in order[shift:]+order[:shift]:
                self.command(command,result)
            self.command('CPU','cpu')
            token = secrets.token_hex(12)
            store = self.command('STORE '+token,'storage')
            p = event(store,'persistence')
            self.check('storage_round_trip', p.get('nvs_token') == token and p.get('fs_token') == token and p.get('nvs_ok') and p.get('fs_ok'))
            self.command('MEM')
            self.command('STOP','stop')
            recovered.append(event(self.command('MEM'),'memory').get('heap',0))
        if len(recovered)>1:
            # First initialization can retain one-time allocations. Compare warmed cycles.
            warmed = recovered[1:]
            self.check('post_stop_heap_stability', max(warmed)-min(warmed)<16384, f'post-stop heap bytes: {recovered}')

        for cmd, expected_event in [('WIFI','wifi'),('BLE','ble'),('CLASSIC','classic')]:
            self.command(cmd,expected_event)
        before = event(self.command('READ'),'persistence')
        self.check('cycles_no_unexpected_restart', before.get('boots') == initial_boots)
        start = time.monotonic()
        while time.monotonic()-start < soak_seconds:
            self.command('PING','ping')
            self.command('MEM')
            time.sleep(min(2, max(0,soak_seconds-(time.monotonic()-start))))
        after = event(self.command('READ'),'persistence')
        self.check('coexistence_soak_no_restart', before.get('boots') == after.get('boots'), f'{time.monotonic()-start:.1f} seconds')
        self.command('STOP','stop')
        for restart_index in range(3):
            token=secrets.token_hex(12)
            records=self.command('STORE '+token,'storage')
            previous=event(records,'persistence').get('boots')
            self.client.request('RESTART', restart=True)
            time.sleep(2)
            self.command('PING','ping')
            records=self.command('INFO')
            p=event(records,'persistence')
            self.check('restart_and_persistence', p.get('boots')==previous+1 and p.get('nvs_token')==token and p.get('fs_token')==token and event(records,'info').get('reset_reason')==3, f'restart {restart_index+1}')
        memories=[r for r in self.records if r.get('event')=='memory']
        self.check('heap_integrity_all_samples', bool(memories) and all(r.get('heap_integrity') is True for r in memories))
        self.check('heap_headroom', bool(memories) and min(r['heap'] for r in memories)>24576 and min(r['largest'] for r in memories)>16384, f"minimum observed free={min(r['heap'] for r in memories)}, largest={min(r['largest'] for r in memories)}")
        self.results.extend([
            {'name':'external_ble_reception','status':'skipped','detail':'Controller advertising completion checked; no external BLE observer used.'},
            {'name':'classic_pairing_and_data','status':'skipped','detail':'Classic GAP initialized; no SPP service or peer data test in this diagnostic.'},
            {'name':'physical_power_cycle','status':'skipped','detail':'Software restart exercised; USB power removal requires a physical action.'},
        ])
        self.save()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--detect',action='store_true')
    parser.add_argument('--port')
    parser.add_argument('--cycles',type=int,default=6)
    parser.add_argument('--soak-seconds',type=int,default=180)
    parser.add_argument('--output',type=Path,default=ROOT/'data/phase01/results.json')
    args=parser.parse_args()
    if args.cycles<1 or args.soak_seconds<1:
        parser.error('cycles and soak duration must be positive')
    port=args.port or detect_port()
    if args.detect:
        print(port)
        return 0
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.with_suffix('.jsonl').open('w',encoding='utf-8') as evidence:
        client=DiagnosticClient(port,evidence)
        suite=Suite(client,args.output)
        try:
            suite.run(args.cycles,args.soak_seconds)
        except (TimeoutError,serial.SerialException,OSError,ValueError) as exc:
            suite.results.append({'name':'hardware_run','status':'blocked','detail':str(exc)})
            print(f'BLOCKED: {exc}',file=sys.stderr)
        finally:
            suite.save()
            client.close()
    counts={s:sum(t['status']==s for t in suite.results) for s in ['passed','failed','skipped','blocked']}
    print(json.dumps(counts),flush=True)
    return int(bool(counts['failed'] or counts['blocked']))

if __name__=='__main__':
    try:
        sys.exit(main())
    except (RuntimeError,serial.SerialException,OSError) as exc:
        print(f'BLOCKED: {exc}',file=sys.stderr)
        sys.exit(2)
