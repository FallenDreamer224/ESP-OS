"""Real native Qt/USB navigation and advanced generation. No mocked pixels."""
from pathlib import Path
import sys,time,json
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from desktop.main import Window
from desktop.advanced import image
label=sys.argv[1] if len(sys.argv)>1 else '';assert label.isalnum() or not label;out=R/'data/phase11'/('desktop-'+label+'.json' if label else 'desktop.json');assert not out.exists();app=QApplication([]);app.setStyle('Fusion');w=Window();w.show();start=time.monotonic();record={'role':__doc__,'tests':[]};state=0;last=time.monotonic();gaps=[]
def save():out.write_text(json.dumps(record,indent=2)+'\n')
def check(name,ok):record['tests'].append({'name':name,'status':'passed' if ok else 'failed'});save();assert ok,name
def step():
 global state
 if time.monotonic()-start>45 and state<3:record['error']='native flow timed out';save();timer.stop();return
 if state==0 and w.online and w.current_status:
  check('actual_USB_connection',True);check('new_firmware',w.current_status['firmware']=='1.1.0-dev');w.nav.setCurrentRow(8);a=w.pixel_page.advanced_page if hasattr(w,'pixel_page') else w.pixel.advanced_page
  global page
  page=a;check('advanced_capability_enabled',a.supported);a.controls['kind'].setCurrentIndex(2);a.controls['quality'].setCurrentIndex(3);a.generate();state=1
 elif state==1 and page.current and not page.pending:
  check('actual_ESP32_frame',page.current['metadata']['origin']=='ESP32' and len(page.current['pixels'])==4096);check('preview_native_rectangular_support',image(page.current).size==(64,64));record['frame']=page.current['metadata'];state=2
 elif state==2:
  for row,idx in [(0,0),(10,7),(7,9),(8,10),(6,11),(9,12),(11,13),(12,14)]:w.nav.setCurrentRow(row);check('app_route_'+str(row),w.pages.currentIndex()==idx)
  w.nav.setCurrentRow(8);check('RemotePC_default_OFF',not w.remote_page.agent.enabled);record['status']=w.current_status;record['qt_max_gap_ms']=max(gaps);record['USB_connected']=True;record['RemotePC_OFF']=True;save();state=3;timer.stop()
def probe():
 global last
 now=time.monotonic();gaps.append((now-last)*1000);last=now
p=QTimer();p.timeout.connect(probe);p.start(20);timer=QTimer();timer.timeout.connect(step);timer.start(150);w.worker.submit(('connect',None));save();app.exec()
