"""Unmocked native desktop/worker streaming tests with actual ESP32 data."""
import hashlib,json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from desktop.main import Window
from desktop.filevault import verify_backup
from validate_filevault import fixture
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'data/phase03'
def main():
    app=QApplication(sys.argv);app.setStyle('Fusion');w=Window();w.show();result={'tests':[],'responses':[],'jobs':[],'telemetry':[],'timer_ms':[],'progress':[],'completed':[]};start=time.monotonic();last=start;stage=0;last_action=0;active_job=None
    local=DATA/'gui-file.txt';local.write_text('ESP OS FileVault native desktop validation.\n'*50,encoding='utf-8');out=DATA/'gui-download.txt'
    result_path=DATA/'desktop.json'
    def save():result_path.write_text(json.dumps(result,indent=2),encoding='utf-8')
    def check(name,ok):result['tests'].append({'name':name,'status':'passed' if ok else 'failed'});save();print(name,ok,flush=True)
    w.worker.response.connect(lambda cmd,r:result['responses'].append({'command':cmd,'response':r}))
    w.worker.vault_result.connect(lambda op,payload:result['jobs'].append({'operation':op,'value':payload['value']}))
    w.worker.status.connect(lambda data:result['telemetry'].append(data))
    w.worker.transfer_progress.connect(lambda data:result['progress'].append(data))
    w.worker.transfer_done.connect(lambda data:result['completed'].append(data))
    def job_done(operation):return any(j['operation']==operation for j in result['jobs'])
    def tick():
        nonlocal last,stage,last_action,active_job
        now=time.monotonic();result['timer_ms'].append((now-last)*1000);last=now
        if now-start>180:check('deadline',False);w.close();app.quit();return
        if stage==0:w.worker.submit(('connect',None));stage=1
        elif stage==1 and w.online and w.current_status:
            check('physical_core_connected',w.current_status['firmware']=='0.3.0');w.request('START filevault');stage=2;last_action=now
        elif stage==2 and now-last_action>1:
            w.nav.setCurrentRow(10);w.vault_page.refresh();stage=3
        elif stage==3 and job_done('list'):
            check('live_file_listing',w.pages.currentIndex()==7 and all('mtime' in e for e in w.vault_page.entries));w.vault_page.job('upload',{'local':str(local),'path':'/gui-file.txt','replace':True});stage=4
        elif stage==4 and job_done('upload'):
            check('gui_upload_complete',True);large=DATA/'gui-cancel.bin';fixture(large,32768);active_job=w.vault_page.job('upload',{'local':str(large),'path':'/gui-file.txt','replace':True});stage=40
        elif stage==40 and any(p['job']==active_job for p in result['progress']):
            w.worker.cancel_current();stage=41
        elif stage==41 and any(d['job']==active_job for d in result['completed']):
            check('gui_cancel_acknowledged',any(d['job']==active_job and 'E_CANCELLED' in d['status'] for d in result['completed']));w.vault_page.job('download',{'path':'/gui-file.txt','local':str(out),'replace':True});stage=5
        elif stage==5 and job_done('download'):
            check('gui_download_sha256',hashlib.sha256(local.read_bytes()).hexdigest()==hashlib.sha256(out.read_bytes()).hexdigest());w.vault_page.job('backup',{'destination':str(DATA/'desktop-backup.zip')});stage=6
        elif stage==6 and job_done('backup'):
            check('gui_verified_backup',verify_backup(DATA/'desktop-backup.zip')['format']=='esp-os-filevault');check('progress_queue_updates',any(w.vault_page.queue.item(i,1).text()=='Complete' for i in range(w.vault_page.queue.rowCount())));active_job=w.vault_page.job('upload',{'local':str(DATA/'gui-cancel.bin'),'path':'/gui-file.txt','replace':True});stage=60
        elif stage==60 and any(p['job']==active_job for p in result['progress']):
            w.worker.submit(('disconnect',));stage=7;last_action=now
        elif stage==7 and not w.online:
            check('offline_cards_clear',all(label.text()=='—' for label in w.values.values()));w.worker.submit(('connect',None));stage=8;last_action=now
        elif stage==8 and w.online and now-last_action>2:
            check('gui_reconnected',True);check('transport_change_cancels_transfer',any(d['job']==active_job and 'E_CANCELLED' in d['status'] for d in result['completed']));check('responsive_during_transfers',max(result['timer_ms'][3:])<1000 and w.frames>400);result['heartbeat_ticks']=w.frames;result['duration']=now-start;save();w.close();app.quit()
    timer=QTimer();timer.timeout.connect(tick);timer.start(100);app.exec();save();return int(any(t['status']=='failed' for t in result['tests']))
if __name__=='__main__':sys.exit(main())
