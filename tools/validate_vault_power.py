"""User-assisted cold power loss during staged upload; leave desktop connected."""
import hashlib,json,sys,time,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from desktop.main import Window
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'data/phase03'
def main():
    app=QApplication(sys.argv);app.setStyle('Fusion');w=Window();w.show();result={'state':'connecting','tests':[]};stage=0;offset=0;tid=0;absent=False;offline=None;last_chunk=0;started=time.monotonic();keyhash=None;observed_file=None;clean=False;afterkey=None
    target='/accept/persistent.bin';expected_new=hashlib.sha256(b'X'*98304).hexdigest()
    def save():(DATA/'power-cycle.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    def keys(data):
        nonlocal keyhash,afterkey
        digest=hashlib.sha256((data['token']+data['password']).encode()).hexdigest()
        if keyhash is None:keyhash=digest;result['credential_digest_before']=digest
        else:afterkey=digest
    def response(command,r):
        nonlocal stage,tid,offset,observed_file,clean,last_chunk
        if not r['ok'] and not (command=='START filevault' and r['code']=='E_STATE'):return
        if command=='FV_STAT '+target:
            if stage==2:
                result['original']=r['data'];w.request(f'FV_PUT {target} 98304:{expected_new}');stage=3
            elif stage==7:observed_file=r['data']
        elif command.startswith('FV_PUT ') and stage==3:
            tid=r['data']['id'];offset=0;stage=4;last_chunk=0
        elif command.startswith('FV_CHUNK ') and stage in [4,5]:
            offset+=64
            if stage==4:
                stage=5;result['state']='ready_for_user_power_cycle';save();print('READY: unplug ESP32 USB for at least 10 seconds, reconnect. A replacement is staged; the original is untouched.',flush=True)
        elif command=='START filevault' and stage==1:w.request('NETKEY');w.request('FV_STAT '+target);stage=2
    def link(online,detail):
        nonlocal offline
        if not online and stage==5 and offline is None:offline=time.monotonic();result['state']='disconnected';save()
    def inventory(ports):
        nonlocal absent
        if not ports and stage==5:absent=True
    def vault_state(data):
        nonlocal clean
        if stage==7:clean=not data['busy']
    def status(data):
        nonlocal stage
        if stage==0:
            result['before']=data;stage=1;w.request('START filevault')
        elif stage==5 and offline is not None and data['boots']>result['before']['boots']:
            result['after']=data;stage=6;w.request('START filevault');w.request('FV_STAT '+target);w.request('NETKEY');w.request('FV_STATUS');stage=7
    def finish():
        nonlocal stage,last_chunk
        now=time.monotonic()
        if stage in [4,5] and offline is None and now-last_chunk>5:
            last_chunk=now;w.request(f'FV_CHUNK {tid}:{offset}:64:{zlib.crc32(b"X"*64)} '+(b'X'*64).hex())
        if stage==7 and observed_file is not None and afterkey is not None and clean:
            ok=absent and result['after']['reset_reason']==1 and observed_file['sha256']==result['original']['sha256'] and observed_file['size']==result['original']['size'] and keyhash==afterkey and result['after']['label']==result['before']['label'] and not result['after']['safe_mode']
            result['tests']=[{'name':'cold_power_loss_preserves_original_and_cleans_stage','status':'passed' if ok else 'failed'},{'name':'cold_credentials_settings_persist','status':'passed' if keyhash==afterkey and result['after']['label']==result['before']['label'] else 'failed'}];result['state']='complete';result['verified_file']=observed_file;result['port_absence_observed']=absent;result['staged_bytes_before_loss']=offset;result['disconnect_seconds']=now-offline;stage=8;save();print(json.dumps(result,indent=2),flush=True);w.nav.setCurrentRow(10);w.vault_page.refresh()
        if now-started>900 and stage!=8:
            result['state']='blocked';result['tests']=[{'name':'power_cycle','status':'blocked','detail':'User-assisted power cycle not completed'}];stage=8;save()
    native={'jobs':[],'latest_status':{}}
    def native_job(operation,payload):
        native['jobs'].append({'operation':operation,'args':payload['args'],'value':payload['value']});(DATA/'native-session.json').write_text(json.dumps(native,indent=2),encoding='utf-8')
    def native_status(data):
        native['latest_status']=data
        if stage==8:(DATA/'native-session.json').write_text(json.dumps(native,indent=2),encoding='utf-8')
    w.worker.vault_result.connect(native_job);w.worker.status.connect(native_status)
    w.worker.secrets.connect(keys);w.worker.response.connect(response);w.worker.connection.connect(link);w.worker.inventory.connect(inventory);w.worker.vault_status.connect(vault_state);w.worker.status.connect(status)
    w.worker.submit(('connect',None));timer=QTimer();timer.timeout.connect(finish);timer.start(200);app.exec()
if __name__=='__main__':main()
