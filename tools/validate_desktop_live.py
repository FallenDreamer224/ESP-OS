"""Actual desktop worker/Qt-loop hardware validation; no simulated telemetry."""
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from desktop.main import Window

ROOT=Path(__file__).resolve().parents[1]
def main():
    app=QApplication(sys.argv);app.setStyle('Fusion');w=Window();w.show()
    result={'tests':[],'responses':[],'telemetry':[],'timer_intervals_ms':[]};folder=ROOT/'data/phase02';start=time.monotonic();last=start;stage=0;waiting=False;last_action=0
    w.worker.status.connect(lambda d:result['telemetry'].append(d))
    w.worker.response.connect(lambda cmd,r:result['responses'].append({'command':cmd,'response':r}))
    def save():(folder/'desktop-live.json').write_text(json.dumps(result,indent=2))
    def check(name,ok):result['tests'].append({'name':name,'status':'passed' if ok else 'failed'});save();print(name,ok,flush=True)
    def tick():
        nonlocal last,stage,last_action
        now=time.monotonic();result['timer_intervals_ms'].append((now-last)*1000);last=now
        if now-start>60:check('completed_within_deadline',False);w.close();app.quit();return
        if stage==0:
            w.worker.submit(('connect',None));stage=1;last_action=now
        elif stage==1 and w.online and w.current_status:
            check('native_gui_hardware_connected',w.current_status['firmware']=='0.2.0');w.request('START pulse');stage=2;last_action=now
        elif stage==2 and now-last_action>3:
            check('application_started',any(r['command']=='START pulse' and r['response']['ok'] for r in result['responses']));w.request('STOP pulse');w.request('FS_CHECK');stage=3;last_action=now
        elif stage==3 and now-last_action>3:
            w.worker.submit(('disconnect',));stage=4;last_action=now
        elif stage==4 and not w.online:
            check('explicit_disconnect',all(label.text()=='—' for label in w.values.values()));w.worker.submit(('connect',None));stage=5;last_action=now
        elif stage==5 and w.online and now-last_action>3:
            check('reconnection',bool(w.current_status));w.request('RESTART');stage=6;last_action=now
        elif stage==6 and w.online and now-last_action>8:
            check('restart_reconnection',any(r['command']=='RESTART' and r['response']['ok'] for r in result['responses']));check('live_measurements',len(result['telemetry'])>=8)
            check('qt_event_loop_responsive',max(result['timer_intervals_ms'][3:])<1000 and w.frames>400);result['heartbeat_ticks']=w.frames;result['elapsed_seconds']=now-start;save();w.close();app.quit()
    timer=QTimer();timer.timeout.connect(tick);timer.start(100);app.exec()
    save();return int(any(t['status']=='failed' for t in result['tests']))
if __name__=='__main__':sys.exit(main())
