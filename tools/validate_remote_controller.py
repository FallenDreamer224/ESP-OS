"""Actual served controller scheduling on AP/USB; fixture ACKs, no Windows input."""
import argparse,json,secrets,subprocess,sys,threading,time
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from validate_core import connect
from wlan_phase04 import device_network
from desktop.remote_wire import decode_tick

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--label',required=True);a=p.parse_args();assert a.label.isascii() and a.label.isalnum() and len(a.label)<=16
 d=ROOT/'data/phase07'/a.label;d.mkdir(exist_ok=True);target=d/'results.json';assert not target.exists();record={'role':__doc__,'build':json.loads((ROOT/'builds/core/sha256.json').read_text()),'tests':[],'host_fixture_acked':0,'host_fixture_errors':[]};key=secrets.token_hex(16);lock=threading.RLock();stop=threading.Event();live=threading.Event();ticker=None;process=None
 def save():target.write_text(json.dumps(record,indent=2)+'\n')
 def check(name,ok):record['tests'].append({'name':name,'status':'passed' if ok else 'failed'});save();assert ok,name
 with (d/'serial.jsonl').open('w') as evidence:
  c=connect(evidence)
  def rpc(command):
   with lock:
    reply=c.request(command,timeout=.7)
    if not reply['ok']:raise RuntimeError(command.split()[0]+':'+reply['code'])
    return reply['data']
  def service():
   ack='-'
   while not stop.wait(.03):
    if not live.is_set():continue
    try:
     value=decode_tick(rpc('RP_TICK '+key+' '+ack))
     if ack!='-':record['host_fixture_acked']+=1
     action=value['action'];ack=str(action['id'])+',OK' if action else '-'
    except Exception as ex:record['host_fixture_errors'].append(type(ex).__name__);stop.set();return
  web=requests.Session();web.trust_env=False
  def post(path,body):return web.post('http://192.168.4.1:7342'+path,data=body,headers={'Origin':'http://192.168.4.1:7342','Content-Type':'text/plain'},timeout=5).json()
  try:
   for name in ['remote-pc','wifi']:c.request('STOP '+name)
   rpc('START wifi');rpc('START remote-pc');credentials=rpc('NETKEY')
   with device_network(credentials,record):
    enabled=rpc('RP_ENABLE '+key+' 1,300');live.set();ticker=threading.Thread(target=service,daemon=True);ticker.start();nonce=secrets.token_hex(16);pending=post('/pair',enabled['pairing_code']+' '+nonce);check('pending_requires_local_grant',pending.get('ok') and bool(pending.get('pending')));rpc('RP_ALLOW '+key+' '+str(pending['pending'])+',1,300');claim=post('/claim',nonce);check('fresh_fixture_claim',claim.get('ok') and bool(claim.get('token')))
    process=subprocess.Popen([r'C:\Program Files\nodejs\node.exe',str(ROOT/'tools/validate_remote_scheduler.cjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    output,errors=process.communicate(json.dumps({'token':claim['token']}),timeout=70);result=json.loads(output);record['controller']=result;check('served_scheduler_60s',process.returncode==0 and result['seconds']>=60 and not result['error']);check('local_queues_bounded',result['max_queue']<=4 and result['max_pending_motion']<=1 and result['outstanding']==0);check('actual_motion_and_idle_beats',result['requests'].get('/action',0)>50 and result['requests'].get('/beat',0)>20);record['remote']=rpc('RP_STATUS');record['HTTP']=rpc('RP_HTTP');record['hardware']=rpc('STATUS');check('session_alive_after_run',record['remote']['active']);check('fixture_no_errors',not record['host_fixture_errors']);check('heap_integrity_watchdog',record['hardware']['heap_integrity'] and record['hardware']['watchdog'])
  except Exception as ex:
   record['error']=repr(ex)
   try:record['failure_remote']=rpc('RP_STATUS');record['failure_HTTP']=rpc('RP_HTTP')
   except Exception:pass
   save();raise
  finally:
   if process and process.poll() is None:process.kill();process.communicate()
   stop.set()
   if ticker:ticker.join(1.5)
   c.evidence=None
   for name in ['remote-pc','wifi']:c.request('STOP '+name)
   c.close();save()
 print('PASS',len(record['tests']))
if __name__=='__main__':main()
