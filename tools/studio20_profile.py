"""Finite normal-desktop process profile; event-loop probe starts at app.exec, not construction."""
from pathlib import Path
import sys,time,json
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
import psutil,numpy as np
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from desktop.main import Window
from desktop.advanced import AdvancedConfig
out=R/'data/phase20/profile-poststartup.json';assert not out.exists();app=QApplication([]);app.setStyle('Fusion');start=time.perf_counter();w=Window();construction=time.perf_counter()-start;w.show();process=psutil.Process();state=0;last=0;gaps=[];rss=[];begun=time.perf_counter();mark=begun;cpu_mark=0;record={'role':__doc__,'window_construction_seconds':construction}
def cpu():t=process.cpu_times();return t.user+t.system
def probe():
 global last
 now=time.perf_counter()
 if last:gaps.append((now-last)*1000)
 last=now;rss.append(process.memory_info().rss)
def save():out.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
def finish(error=None):
 record['status']='failed' if error else 'passed'
 if error:record['error']=str(error)
 record['RSS_max_bytes']=max(rss);record['Qt_20ms_probe']={'max_ms':max(gaps),'p95_ms':float(np.percentile(gaps,95)),'samples':len(gaps),'initial_construction_excluded':True};save();timer.stop();heartbeat.stop();w.close();app.quit()
def step():
 global state,mark,cpu_mark
 try:
  if time.perf_counter()-begun>70:raise TimeoutError('Profile stage timed out')
  if state==0 and w.online and w.current_status:
   mark=time.perf_counter();cpu_mark=cpu();state=1
  elif state==1 and time.perf_counter()-mark>=8:
   record['idle']={'seconds':time.perf_counter()-mark,'CPU_percent_one_logical_CPU':(cpu()-cpu_mark)/(time.perf_counter()-mark)*100,'RSS_bytes':process.memory_info().rss};mark=time.perf_counter();cpu_mark=cpu();w.nav.setCurrentRow(8);w.pixel_page.advanced_page.apply_config(AdvancedConfig(kind=7,semantic=0,quality=3,width=128,height=128,bw=128,bh=128));w.pixel_page.advanced_page.generate();state=2
  elif state==2 and w.pixel_page.advanced_page.current and not w.pixel_page.advanced_page.pending:
   record['render']=w.pixel_page.advanced_page.current['metadata'];w.pixel_page.edit_advanced()
   for widget in [w.pixel_page.design_page,w.pixel_page.editor_page,w.pixel_page.advanced_page]:w.pixel_page.tabs.setCurrentWidget(widget)
   record['active']={'seconds':time.perf_counter()-mark,'CPU_percent_one_logical_CPU':(cpu()-cpu_mark)/(time.perf_counter()-mark)*100};record['RemotePC_OFF']=not w.remote_page.agent.enabled;state=3;mark=time.perf_counter()
  elif state==3 and time.perf_counter()-mark>.5:finish()
 except Exception as error:finish(error)
heartbeat=QTimer();heartbeat.timeout.connect(probe);heartbeat.start(20);timer=QTimer();timer.timeout.connect(step);timer.start(150);w.worker.submit(('connect',None));save();last=time.perf_counter();app.exec();assert record['status']=='passed';print(json.dumps({k:v for k,v in record.items() if k!='render'}))
