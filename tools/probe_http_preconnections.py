"""Physical idle-connection contention probe. No pairing or Windows input."""
from pathlib import Path
import sys,socket,time,json,argparse
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from validate_core import connect
from wlan_phase04 import device_network
def main():
 p=argparse.ArgumentParser();p.add_argument('--label',required=True);p.add_argument('--restart',action='store_true');a=p.parse_args();assert a.label.isascii() and a.label.isalnum() and len(a.label)<=16
 d=ROOT/'data/phase07'/a.label;d.mkdir(exist_ok=True);target=d/'results.json';assert not target.exists();record={'role':'Actual AP/USB HTTP idle-preconnection contention probe; no pairing, no Windows input','samples':[]};idle=[]
 with (d/'serial.jsonl').open('w') as evidence:
  c=connect(evidence)
  try:
   if a.restart:
    c.request('RESTART');c.close();time.sleep(2);c=connect(evidence);record['software_restart_before_probe']=True
   for name in ['remote-pc','wifi']:c.request('STOP '+name)
   for name in ['wifi','remote-pc']:
    response=c.request('START '+name);assert response['ok'],response['code']
   record['before']=c.request('STATUS')['data'];creds=c.request('NETKEY')['data']
   with device_network(creds,record):
    deadline=time.monotonic()+15
    while True:
     with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as route:
      route.connect(('192.168.4.1',7342));local=route.getsockname()[0]
     if local.startswith('192.168.4.') or time.monotonic()>deadline:break
     time.sleep(.5)
    record['source_IP_is_AP_subnet']=local.startswith('192.168.4.')
    record['network']=c.request('NETINFO')['data']
    try:
     with socket.create_connection(('192.168.4.1',7341),timeout=3):record['generic_TCP_reachable']=True
    except OSError as ex:record['generic_TCP_reachable']=False;record['generic_TCP_error']=type(ex).__name__
    for count in [0,1,3]:
     for _ in range(count):idle.append(socket.create_connection(('192.168.4.1',7342),timeout=3))
     time.sleep(.03);start=time.monotonic()
     with socket.create_connection(('192.168.4.1',7342),timeout=5) as s:
      s.settimeout(5);s.sendall(b'POST /hello HTTP/1.1\r\nHost: 192.168.4.1:7342\r\nOrigin: http://192.168.4.1:7342\r\nContent-Length: 0\r\nConnection: close\r\n\r\n');response=b''
      while True:
       block=s.recv(4096)
       if not block:break
       response+=block
     record['samples'].append({'idle_connections':count,'http_ms':(time.monotonic()-start)*1000,'complete_OK':response.startswith(b'HTTP/1.1 200') and json.loads(response.split(b'\r\n\r\n',1)[1])['ok']})
     for s in idle:s.close()
     idle=[];time.sleep(.9)
    record['hardware']=c.request('STATUS')['data'];record['HTTP_diagnostics']=c.request('RP_HTTP')
  except Exception as ex:record['error']=repr(ex);raise
  finally:
   for s in idle:s.close()
   c.evidence=None
   for name in ['remote-pc','wifi']:c.request('STOP '+name)
   c.close();target.write_text(json.dumps(record,indent=2)+'\n')
 print(json.dumps(record['samples'],indent=2))
if __name__=='__main__':main()
