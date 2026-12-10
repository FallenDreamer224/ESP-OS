"""Visible Phase08 acceptance observer; no simulated input or acknowledgements."""
from pathlib import Path
import json,sys,time,psutil
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from desktop.main import Window
out=ROOT/'data/phase08/native2.jsonl'
if out.exists():raise RuntimeError('Preserve existing native evidence')
log=out.open('w',encoding='utf-8');origin=time.monotonic();app=QApplication(sys.argv);window=Window()
def record(kind,**data):log.write(json.dumps({'elapsed_s':time.monotonic()-origin,'kind':kind,**data})+'\n');log.flush()
window.worker.firmware_done.connect(lambda data:record('firmware_result',result=data))
window.worker.connection.connect(lambda online,detail:record('USB_connection',online=online,detail=detail))
def sample():record('native_sample',frames=window.frames,online=window.online,firmware_busy=window.worker.firmware_busy,status=window.current_status,remote_enabled=window.remote_page.agent.enabled,RSS_bytes=psutil.Process().memory_info().rss)
timer=QTimer();timer.timeout.connect(sample);timer.start(1000);window.show();app.aboutToQuit.connect(log.close);sys.exit(app.exec())
