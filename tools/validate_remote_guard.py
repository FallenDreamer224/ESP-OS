"""Actual abrupt-process-exit safety check. Only the visible fixture receives Shift."""
from pathlib import Path
import argparse,json,os,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

def child():
 from PySide6.QtWidgets import QApplication,QDialog,QVBoxLayout,QLabel,QPushButton
 from PySide6.QtCore import QTimer
 from desktop.remote_windows import WindowsInput,user
 app=QApplication([]);window=QDialog();window.setWindowTitle('ESP OS · Abrupt exit release validation');window.resize(620,180)
 layout=QVBoxLayout(window);layout.addWidget(QLabel('This isolated fixture holds only Shift, then exits abruptly.\nThe visible release guard must release Shift without the host.'))
 button=QPushButton('Run approved Shift release test');layout.addWidget(button);adapter=WindowsInput()
 def run():
  button.setEnabled(False);adapter.approve(int(window.winId()),'sandbox',sandbox=True);adapter.guard.start();adapter.guard.wait_ready()
  adapter.perform('kdown','shift');print(json.dumps({'held':bool(user.GetAsyncKeyState(16)&0x8000),'guardian_pid':adapter.guard.process.pid}),flush=True)
  QTimer.singleShot(150,lambda:os._exit(73))
 button.clicked.connect(run);window.show();app.exec()

def main():
 p=argparse.ArgumentParser();p.add_argument('--child',action='store_true');p.add_argument('--label');a=p.parse_args()
 if a.child:return child()
 if not a.label or not a.label.isalnum() or len(a.label)>16:raise ValueError('Fresh label required')
 from desktop.remote_windows import user
 import psutil
 target=ROOT/'data/phase07'/a.label;target.mkdir(exist_ok=True);output=target/'results.json';assert not output.exists()
 if user.GetAsyncKeyState(16)&0x8000:raise RuntimeError('Local Shift already held; test refused')
 process=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--child'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,creationflags=subprocess.CREATE_NO_WINDOW)
 record={'role':'Actual Windows Shift and visible release-only guard after abrupt fixture host exit','tests':[]}
 try:
  line=process.stdout.readline();data=json.loads(line);exitcode=process.wait(timeout=4);began=time.monotonic()
  while time.monotonic()-began<1.5 and user.GetAsyncKeyState(16)&0x8000:time.sleep(.01)
  released=not bool(user.GetAsyncKeyState(16)&0x8000)
  while time.monotonic()-began<2 and psutil.pid_exists(data['guardian_pid']):time.sleep(.02)
  record.update({'held_before_exit':data['held'],'host_exit_code':exitcode,'release_observed_after_exit_ms':(time.monotonic()-began)*1000,'guard_exited':not psutil.pid_exists(data['guardian_pid'])})
  for name,ok in [('actual_Shift_held',data['held']),('abrupt_host_exit',exitcode==73),('Shift_released_without_parent_cleanup',released),('visible_guard_exited',record['guard_exited'])]:record['tests'].append({'name':name,'status':'passed' if ok else 'failed'})
  assert all(t['status']=='passed' for t in record['tests'])
 except Exception as ex:record['error']=repr(ex);raise
 finally:output.write_text(json.dumps(record,indent=2),encoding='utf-8')
 print('PASS',len(record['tests']))
if __name__=='__main__':main()
