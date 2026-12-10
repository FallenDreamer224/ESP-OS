"""Visible real-USB widget flow; navigation is programmatic, not phone input."""
from pathlib import Path
import sys,json,time,hashlib
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from desktop.main import Window
from desktop.shell_ui import open_hardware
label=sys.argv[1];assert label.isascii() and label.isalnum() and len(label)<=24
out=R/'data/phase09'/(label+'.json');assert not out.exists();record={'role':__doc__,'tests':[]};start=time.monotonic();app=QApplication(sys.argv);construct=time.monotonic();w=Window();record['window_construct_s']=time.monotonic()-construct;w.show();w.worker.submit(('connect',None));gaps=[];previous=time.monotonic();steps=iter([(0,0),(10,7),(7,9),(8,10),(6,11),(9,12),(11,13),(12,14),(13,6)]);closed=False
def save():out.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
def check(name,ok):record['tests'].append({'name':name,'status':'passed' if ok else 'failed'});save();assert ok,name
def heartbeat():
 global previous
 now=time.monotonic();gaps.append((now-previous)*1000);previous=now
def navigate():
 try:row,page=next(steps)
 except StopIteration:
  open_hardware(w);check('System_Center_actual_hardware',str(w.current_status['tasks']) in w.system_details.toPlainText() and 'CPU utilization: unavailable' in w.system_details.toPlainText());w.resize(980,680);check('small_window_usable',w.width()==980 and w.height()==680);w.resize(1240,850);QTimer.singleShot(300,disconnect);return
 w.nav.setCurrentRow(row);check('navigate_'+w.nav.item(row).text().replace(' ','_'),w.pages.currentIndex()==page);QTimer.singleShot(250,navigate)
def begin():
 if not w.online:
  if time.monotonic()-start>20:check('USB_startup_connected',False);return
  QTimer.singleShot(250,begin);return
 record['USB_first_ready_s']=time.monotonic()-start;check('USB_startup_connected',True);check('RemotePC_default_OFF',not w.remote_page.agent.enabled);navigate()
def disconnect():w.worker.submit(('disconnect',));QTimer.singleShot(700,reconnect)
def reconnect():
 check('software_disconnect_clears_live_data',not w.online and not w.current_status);w.worker.submit(('connect',None));QTimer.singleShot(1200,complete)
def complete():
 if not w.online or not w.current_status:
  QTimer.singleShot(250,complete);return
 timer.stop();check('USB_software_reconnected',w.online);check('authorization_not_restored',not w.remote_page.agent.enabled);open_hardware(w)
 record.update(final_status=w.current_status,USB_connected=w.online,RemotePC_OFF=not w.remote_page.agent.enabled,qt_max_gap_ms=max(gaps),scope='Software serial disconnect/reconnect, not literal cable loss; no Flash installation/recovery repeated',source_sha256={name:hashlib.sha256((R/'desktop'/name).read_bytes()).hexdigest() for name in ['main.py','shell_ui.py','services_worker.py','remote_page.py']});save()
timer=QTimer();timer.timeout.connect(heartbeat);timer.start(20);QTimer.singleShot(500,begin)
# Remain open after the finite flow for native visual inspection/final readiness.
sys.exit(app.exec())
