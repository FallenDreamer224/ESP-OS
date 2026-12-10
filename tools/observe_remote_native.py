"""Native production UI with explicit, credential-free validation evidence."""
from pathlib import Path
import argparse,json,sys,time,faulthandler
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from desktop.main import Window
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--label',required=True);args=parser.parse_args()
if not args.label.isascii() or not args.label.replace('-','').isalnum() or len(args.label)>16:raise ValueError('Fresh label required')
d=ROOT/'data/phase07'/args.label;d.mkdir(exist_ok=True);assert not (d/'session.jsonl').exists()
log=(d/'session.jsonl').open('w',encoding='utf-8');fault=(ROOT/'logs'/('phase07-'+args.label+'-fault.txt')).open('w');faulthandler.enable(file=fault,all_threads=True)
app=QApplication(sys.argv);app.setStyle('Fusion');window=Window();window.show();started=time.monotonic()
def sample():
 v=window.remote_page.agent.view();v.pop('pairing_code',None)
 if v['device'].get('action'):v['device']={**v['device'],'action':{**v['device']['action'],'payload':'<redacted>'}}
 record={'elapsed_s':time.monotonic()-started,'online':window.online,'heading':window.heading.text(),'gui_frames':window.frames,'remote':v,'http':dict(getattr(window.worker,'remote_http',{})),'hardware':getattr(window,'current_status',{}),'sandbox':{'text':window.remote_page.sandbox.edit.toPlainText(),'counts':dict(window.remote_page.sandbox.counts)} if window.remote_page.sandbox else None}
 log.write(json.dumps(record,ensure_ascii=True)+'\n');log.flush()
timer=QTimer();timer.timeout.connect(sample);timer.start(1000);app.aboutToQuit.connect(sample);sys.exit(app.exec())
