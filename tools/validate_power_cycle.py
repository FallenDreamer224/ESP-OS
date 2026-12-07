"""Wait for a user-assisted USB power cycle while the real desktop reconnects."""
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
    app=QApplication(sys.argv);w=Window();w.show();folder=ROOT/'data/phase02';result={'state':'waiting_for_connection','tests':[]};start=time.monotonic();offline=None;absent=False
    def save():(folder/'power-cycle.json').write_text(json.dumps(result,indent=2))
    def link(online,detail):
        nonlocal offline
        if not online and 'before' in result and offline is None:offline=time.monotonic();result['state']='disconnected';save()
    def inventory(ports):
        nonlocal absent
        if not ports and 'before' in result:absent=True
    def status(data):
        if 'before' not in result:
            result['before']=data;result['state']='ready_for_user_power_cycle';save();print('READY: unplug USB for at least 5 seconds, reconnect, then return to chat.',flush=True)
        elif offline is not None and data['boots']>result['before']['boots']:
            duration=time.monotonic()-offline;ok=absent and duration>=3 and data['label']==result['before']['label']=='Phase02Persist' and data['fs_ready'] and not data['safe_mode'] and data['reset_reason']==1
            result['after']=data;result['port_absence_observed']=absent;result['disconnect_seconds']=duration;result['state']='complete';result['tests']=[{'name':'physical_power_cycle_persistence_and_desktop_reconnect','status':'passed' if ok else 'failed'}];save();print(json.dumps(result,indent=2),flush=True);w.close();app.quit()
    w.worker.connection.connect(link);w.worker.inventory.connect(inventory);w.worker.status.connect(status);w.worker.submit(('connect',None))
    def expired():
        if time.monotonic()-start>900:
            result['tests']=[{'name':'physical_power_cycle','status':'blocked','detail':'No completed user-assisted power cycle within 15 minutes'}];save();w.close();app.quit()
    timer=QTimer();timer.timeout.connect(expired);timer.start(1000);app.exec();return int(any(t['status']!='passed' for t in result['tests']))
if __name__=='__main__':sys.exit(main())
