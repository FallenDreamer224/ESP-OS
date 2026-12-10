"""Actual bounded persistent-connection HTTP timings; no pairing/host input."""
from pathlib import Path
import argparse,json,sys,time,socket,statistics,http.client,subprocess
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from validate_core import connect
from wlan_phase04 import device_network
def main():
 p=argparse.ArgumentParser();p.add_argument('--label',required=True);a=p.parse_args();assert a.label.isascii() and a.label.isalnum() and len(a.label)<=16
 d=ROOT/'data/phase07'/a.label;d.mkdir(exist_ok=True);target=d/'results.json';assert not target.exists();record={'role':'Actual ESP32 AP/USB persistent HTTP and competing idle socket probe; no authorization/OS input','build':json.loads((ROOT/'builds/core/sha256.json').read_text()),'tests':[],'latencies_ms':[]}
 def save():target.write_text(json.dumps(record,indent=2)+'\n')
 def check(name,ok,detail=None):record['tests'].append({'name':name,'status':'passed' if ok else 'failed','detail':detail});save();assert ok,name
 with (d/'serial.jsonl').open('w') as evidence:
  c=connect(evidence);connection=None;idle=[]
  try:
   for name in ['remote-pc','wifi']:c.request('STOP '+name)
   for name in ['wifi','remote-pc']:check('start_'+name,c.request('START '+name)['ok'])
   record['http_before']=c.request('RP_HTTP')['data'];creds=c.request('NETKEY')['data']
   with device_network(creds,record):
    record['AP']=c.request('NETINFO')['data'];time.sleep(8);ping=subprocess.run(['ping','-n','4','-w','1500','192.168.4.1'],capture_output=True,text=True,timeout=10);record['AP_ping']={'returncode':ping.returncode,'output':ping.stdout};connection=http.client.HTTPConnection('192.168.4.1',7342,timeout=5);started=time.monotonic();connection.connect();record['TCP_connect_ms']=(time.monotonic()-started)*1000
    for i in range(30):
     if i==10:
      for _ in range(2):idle.append(socket.create_connection(('192.168.4.1',7342),timeout=3))
     started=time.monotonic();connection.request('POST','/hello',body='',headers={'Origin':'http://192.168.4.1:7342','Content-Type':'text/plain'});response=connection.getresponse();body=response.read();elapsed=(time.monotonic()-started)*1000;record['latencies_ms'].append(elapsed)
     check('persistent_response_'+str(i),response.status==200 and json.loads(body)['ok']);check('explicit_response_length_'+str(i),int(response.getheader('Content-Length'))==len(body));check('response_reuses_connection_'+str(i),response.getheader('Connection')=='keep-alive' and connection.sock is not None)
     time.sleep(.1)
    for peer in idle:peer.close()
    idle=[];connection.close();connection=None
    diagnostic=c.request('RP_HTTP');check('USB_HTTP_diagnostics',diagnostic['ok']);record['http']=diagnostic['data'];check('bounded_socket_count',record['http']['max_sockets']<=4);check('no_send_failures',record['http']['send_failed']==record['http_before']['send_failed']);check('all_30_requests_on_one_connection',record['http']['accepted']-record['http_before']['accepted']==3 and record['http']['requests']-record['http_before']['requests']==30);check('all_established_HTTP_roundtrips_below_2s',max(record['latencies_ms'])<2000)
    record['median_ms']=statistics.median(record['latencies_ms']);record['max_ms']=max(record['latencies_ms'])
    warm_before=c.request('RP_HTTP')['data'];peers=[http.client.HTTPConnection('192.168.4.1',7342,timeout=2) for _ in range(2)];record['alternating_warm_ms']=[]
    try:
     for index in [0,1,0,1,0,1]:
      peer=peers[index];began=time.monotonic();peer.request('POST','/hello',body='',headers={'Origin':'http://192.168.4.1:7342','Content-Type':'text/plain'});response=peer.getresponse();body=response.read();record['alternating_warm_ms'].append((time.monotonic()-began)*1000);check('established_socket_survives_slot_switch_'+str(len(record['alternating_warm_ms'])),response.status==200 and json.loads(body)['ok'] and response.getheader('Connection')=='keep-alive');time.sleep(.6)
     warm_after=c.request('RP_HTTP')['data'];record['warm_slot_counters']=warm_after;check('alternating_keeps_two_original_TCP_connections',warm_after['accepted']-warm_before['accepted']==2 and warm_after['requests']-warm_before['requests']==6);check('alternating_no_idle_or_send_failure',warm_after['idle_expired']==warm_before['idle_expired'] and warm_after['send_failed']==warm_before['send_failed'])
    finally:
     for peer in peers:peer.close()
    record['hardware']=c.request('STATUS')['data'];check('hardware_integrity_watchdog',record['hardware']['heap_integrity'] and record['hardware']['watchdog'])
  except Exception as ex:
   record['error']=repr(ex)
   try:record['failure_http']=c.request('RP_HTTP')['data'];record['failure_hardware']=c.request('STATUS')['data']
   except Exception:pass
   save();raise
  finally:
   for peer in idle:peer.close()
   if connection:connection.close()
   c.evidence=None
   for name in ['remote-pc','wifi']:c.request('STOP '+name)
   c.close();save()
 print('PASS',len(record['tests']),'median',record['median_ms'],'max',record['max_ms'])
if __name__=='__main__':main()
