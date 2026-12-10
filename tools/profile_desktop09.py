"""Comparable visible desktop/physical USB profiling; no input grants or flashing."""
from pathlib import Path
import sys,json,time,collections,threading,cProfile,pstats,io,psutil,hashlib
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from desktop.protocol import Client
from desktop.main import Window
label=sys.argv[1];out=R/'data/phase09'/(label+'.json');assert not out.exists()
counts=collections.Counter();rtt=[];lock=threading.Lock();original=Client.request;active=False
def request(self,command,timeout=None):
 t=time.monotonic();v=original(self,command,timeout)
 if active:
  with lock:counts[command.split()[0]]+=1;rtt.append((time.monotonic()-t)*1000)
 return v
Client.request=request
app=QApplication(sys.argv);w=Window();w.show();w.worker.submit(('connect',None));proc=psutil.Process();profile=cProfile.Profile();gaps=[];rss=[];state={};previous=0
def tick():
 global previous
 t=time.monotonic()
 if previous:gaps.append((t-previous)*1000)
 previous=t;rss.append(proc.memory_info().rss)
def begin():
 global active,previous
 if not w.online:raise RuntimeError('Physical USB not connected for measurement')
 state.update(start=time.monotonic(),cpu=sum(proc.cpu_times()[:2]));active=True;previous=time.monotonic();profile.enable();timer.start(20);QTimer.singleShot(12000,finish)
def finish():
 global active
 profile.disable();active=False;timer.stop();elapsed=time.monotonic()-state['start'];buf=io.StringIO();pstats.Stats(profile,stream=buf).strip_dirs().sort_stats('cumulative').print_stats(18)
 (out.with_suffix('.profile.txt')).write_text(buf.getvalue(),encoding='utf-8')
 v={'role':__doc__,'label':label,'seconds':elapsed,'process_CPU_percent':(sum(proc.cpu_times()[:2])-state['cpu'])/elapsed*100,'RSS_min_bytes':min(rss),'RSS_max_bytes':max(rss),'serial_requests':dict(counts),'requests_per_s':sum(counts.values())/elapsed,'qt_callback_max_gap_ms':max(gaps),'qt_callback_count':len(gaps),'device':w.current_status,'remote_OFF':not w.remote_page.agent.enabled,'sources':{name:hashlib.sha256((R/name).read_bytes()).hexdigest() for name in ['desktop/main.py','desktop/services_worker.py','desktop/remote_page.py']}}
 out.write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8');w.close();app.quit()
timer=QTimer();timer.timeout.connect(tick);QTimer.singleShot(2500,begin);sys.exit(app.exec())
