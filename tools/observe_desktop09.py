"""Visible Phase09 final readiness observer; no simulated input or acknowledgements."""
from pathlib import Path
import json,sys,time,psutil,argparse,hashlib
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from desktop.main import Window
parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args()
if not args.label.isascii() or not args.label.isalnum() or len(args.label)>24:raise ValueError('Fresh short label required')
out=ROOT/'data/phase09'/(args.label+'.jsonl')
if out.exists():raise RuntimeError('Preserve existing native evidence')
log=out.open('w',encoding='utf-8');origin=time.monotonic();app=QApplication(sys.argv);window=Window()
def record(kind,**data):
 line=json.dumps({'elapsed_s':time.monotonic()-origin,'kind':kind,**data})+'\n'
 if log.tell()+len(line.encode('utf-8'))<=8388608:log.write(line);log.flush()
record('source_manifest',sources={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ['desktop/firmware_hub.py','desktop/firmware_hub_page.py','desktop/services_worker.py','desktop/main.py','desktop/shell_ui.py']})
window.worker.firmware_done.connect(lambda data:record('firmware_result',result=data))
window.worker.connection.connect(lambda online,detail:record('USB_connection',online=online,detail=detail))
def sample():record('native_sample',frames=window.frames,online=window.online,firmware_busy=window.worker.firmware_busy,status=window.current_status,remote_enabled=window.remote_page.agent.enabled,RSS_bytes=psutil.Process().memory_info().rss)
timer=QTimer();timer.timeout.connect(sample);timer.start(1000);window.show();app.aboutToQuit.connect(log.close);sys.exit(app.exec())
