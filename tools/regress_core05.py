"""Physical ESP OS 0.2 acceptance run. Never treats simulated data as hardware."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from desktop.protocol import Client,SerialTransport,ProtocolError

ROOT=Path(__file__).resolve().parents[1]

def connect(evidence):
    for attempt in range(5):
        c=None
        try:
            c=Client(SerialTransport(),evidence);c.hello();return c
        except Exception:
            if c:c.close()
            if attempt==4:raise
            time.sleep(1)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--cycles',type=int,default=30);parser.add_argument('--soak',type=int,default=180);parser.add_argument('--label',default='core-release');args=parser.parse_args()
    if not args.label.isascii() or not args.label.replace('-','').isalnum() or len(args.label)>16:raise ValueError('Short ASCII label required')
    folder=ROOT/'data/phase05'/args.label;folder.mkdir(parents=True,exist_ok=True)
    result={'tests':[],'samples':[],'cycles':args.cycles,'soak_requested':args.soak,'build':json.loads((ROOT/'builds/core/sha256.json').read_text())}
    path=folder/'hardware.json'
    if path.exists():raise RuntimeError('Fresh evidence label required')
    def save():path.write_text(json.dumps(result,indent=2))
    def check(name,condition,detail=''):
        result['tests'].append({'name':name,'status':'passed' if condition else 'failed','detail':detail});save();print(result['tests'][-1]['status'].upper()+': '+name+' '+str(detail),flush=True)
        if not condition:raise AssertionError(name)
    with (folder/'hardware.jsonl').open('w',encoding='utf-8') as evidence:
        c=connect(evidence)
        def request(command,code='OK'):
            r=c.request(command);check(command.split()[0],r['code']==code,r['code']);return r['data']
        def status(stage):
            r=request('STATUS');result['samples'].append({'stage':stage,**r});save();return r
        try:
            check('negotiation_rejects_unknown_version',c.request('HELLO 99')['code']=='E_VERSION')
            check('negotiation_v1',c.hello()['protocol']==1)
            if request('STATUS')['safe_mode']:request('SAFE CLEAR')
            baseline=status('idle_initial');result['idle']=baseline
            check('actual_hardware',baseline['flash']==4194304 and baseline['cores']==2 and baseline['cpu_mhz']==240)
            check('watchdog_subscribed',baseline['watchdog'])
            request('UNKNOWN','E_COMMAND');request('PING extra','E_INPUT');request('START absent','E_NOT_FOUND')
            apps=request('APPS');check('planned_apps_unavailable',sum(not a['available'] for a in apps)==4)
            request('START image-ai','E_UNAVAILABLE');request('START neural-lab');request('STOP neural-lab');request('START oversize-demo','E_RESOURCE');request('STOP pulse','E_STATE')
            c.sequence+=1;c.transport.write(f'{c.sequence} '.encode()+b'X'*230+b'\n')
            # Parse the deliberately oversized device response by ID, bypassing the host's safety limit.
            raw=b'';deadline=time.monotonic()+3
            while b'\n' not in raw and time.monotonic()<deadline:raw+=c.transport.read()
            check('oversized_request_rejected',json.loads(raw)['code']=='E_FRAME')
            c.transport.write(b'999 P');time.sleep(1.7);request('PING');check('incomplete_timeout_recovers',True)
            request('SET label Phase02Persist');request('SET floor 65536');request('SET block 32768');request('SET floor 1','E_VALUE');request('FS_CHECK')
            request('SET block 200000');request('START pulse','E_RESOURCE');request('SET block 32768')
            idle=[]
            for i in range(args.cycles):
                app='pulse' if i%2==0 else 'counter'
                request('START '+app);request('START '+app,'E_STATE');request('START '+('counter' if app=='pulse' else 'pulse'),'E_RESOURCE')
                status('active_'+app);time.sleep(.12);listed=request('APPS');a=next(a for a in listed if a['id']==app);check('task_executes',a['ticks']>0 and a['stack_highwater']>0)
                request('STOP '+app);time.sleep(.08);idle.append(status('stopped')['heap'])
            check('repeated_cleanup_stable',max(idle[2:])-min(idle[2:])<4096,str(idle))
            request('START fault-demo');time.sleep(.5);a=next(a for a in request('APPS') if a['id']=='fault-demo');check('failed_application_contained',a['state']=='failed' and a['error']=='E_APP_FAILURE');request('START pulse');request('STOP pulse')
            for i in range(5):
                request('START wifi');r=status('wifi_active');check('radio_has_headroom',r['heap']>65536 and r['largest']>32768);request('STOP wifi');time.sleep(.2);status('wifi_stopped')
            request('SAFE ON');request('START pulse','E_SAFE_MODE');request('SAFE CLEAR')
            c.close();c=connect(evidence);check('serial_reconnect',True)
            request('START pulse');start=time.monotonic()
            while time.monotonic()-start<args.soak:
                r=status('soak');check('soak_integrity',r['heap_integrity'] and not r['safe_mode']);time.sleep(2)
            result['soak_actual']=time.monotonic()-start;request('STOP pulse')
            boot=status('before_restart')['boots'];request('RESTART');time.sleep(2);c.close();c=connect(evidence);r=status('after_restart');check('restart_settings_filesystem',r['boots']==boot+1 and r['label']=='Phase02Persist' and r['fs_ready']);request('FS_CHECK')
            request('WDT_TEST CONFIRM');time.sleep(7);c.close();c=connect(evidence);r=status('after_watchdog');check('physical_watchdog_and_safe_boot',r['safe_mode'] and r['reset_reason'] in [4,6]);request('START pulse','E_SAFE_MODE');request('SAFE CLEAR')
            result['final']=status('final_idle');check('final_ready',not result['final']['safe_mode'] and not result['final']['wifi']);save()
        except Exception as exc:
            result['tests'].append({'name':'hardware_run','status':'failed','detail':repr(exc)});save();raise
        finally:c.close()
    print(dict(Counter(t['status'] for t in result['tests'])))

if __name__=='__main__':main()
