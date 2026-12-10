from .shell_ui import set_text,set_style
"""Visible local Remote PC consent and emergency stop. Authorization is never persisted."""
import json,re,secrets,time
from pathlib import Path
from PySide6.QtCore import Qt,QTimer,QEvent
from PySide6.QtWidgets import QWidget,QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QCheckBox,QComboBox,QPlainTextEdit,QListWidget,QListWidgetItem,QFileDialog,QMessageBox,QScrollArea,QFileIconProvider,QDoubleSpinBox
from PySide6.QtCore import QFileInfo
from .remote_agent import HostAgent
from .remote_actions import ActionError
from .remote_windows import windows,executable
from .runtime import data_root
ROOT=data_root();LOCAL=ROOT/'userdata/remote-pc/apps.json'
class Sandbox(QDialog):
 def __init__(self):
  super().__init__();self.setWindowTitle('ESP OS · Approved Remote PC input test window');self.resize(740,500);layout=QVBoxLayout(self);layout.addWidget(QLabel('ISOLATED TEST WINDOW — no private documents. Only this window is approved for test input.'));self.edit=QPlainTextEdit();self.edit.setPlaceholderText('Remote fixture text appears here');layout.addWidget(self.edit);self.counts={};self.edit.installEventFilter(self);self.edit.viewport().installEventFilter(self);self.label=QLabel('No test events yet');layout.addWidget(self.label);self.count_timer=QTimer(self);self.count_timer.timeout.connect(self.render_counts);self.count_timer.start(100)
 def render_counts(self):self.label.setText(str(self.counts) if self.counts else 'No test events yet')
 def eventFilter(self,obj,event):
  kinds={QEvent.KeyPress:'key_press',QEvent.KeyRelease:'key_release',QEvent.MouseButtonPress:'mouse_down',QEvent.MouseButtonRelease:'mouse_up',QEvent.MouseMove:'mouse_move',QEvent.Wheel:'wheel'}
  if event.type() in kinds:
   name=kinds[event.type()];self.counts[name]=self.counts.get(name,0)+1
  if event.type() in [QEvent.MouseButtonPress,QEvent.MouseButtonRelease] and event.button() in [Qt.RightButton,Qt.MiddleButton]:return True
  return super().eventFilter(obj,event)
 def keyPressEvent(self,event):
  if event.key() in [Qt.Key_Escape,Qt.Key_F5]:event.accept();return
  super().keyPressEvent(event)
class RemotePage(QWidget):
 def __init__(self,worker):
  super().__init__();self.worker=worker;self.agent=HostAgent();worker.remote_agent=self.agent;self.usb=False;self.sandbox=None;self.ap=False;self.rows=[];self.apps={}
  if LOCAL.exists():
   try:
    data=json.loads(LOCAL.read_text(encoding='utf-8'))
    if isinstance(data,dict) and len(data)<=8:
     for id,row in data.items():
      if not isinstance(id,str) or not re.fullmatch('[0-9a-f]{8}',id) or not isinstance(row,dict):continue
      if set(row)!={'path','size','mtime_ns','name'} or not isinstance(row['name'],str) or not re.fullmatch('[A-Za-z0-9_-]{1,32}',row['name']):continue
      if not isinstance(row['path'],str) or type(row['size'])!=int or type(row['mtime_ns'])!=int:continue
      try:
       if executable(row['path'])=={k:row[k] for k in ['path','size','mtime_ns']}:self.apps[id]=row
      except (OSError,ValueError,ActionError):pass
   except (OSError,ValueError):pass
  self.agent.adapter.apps=self.apps
  root=QVBoxLayout(self);scroll=QScrollArea();scroll.setWidgetResizable(True);content=QWidget();layout=QVBoxLayout(content);scroll.setWidget(content);root.addWidget(scroll)
  self.state=QLabel('REMOTE CONTROL DISABLED');self.state.setStyleSheet('font-size:22px;color:#62e6bd;font-weight:700');layout.addWidget(self.state);self.connection=QLabel('Connect the ESP32 through trusted USB.');layout.addWidget(self.connection);layout.addWidget(QLabel('Controller: http://192.168.4.1:7342 · join the owner AP from the phone. Your PC uses USB and may keep its ordinary network. HTTP is trusted-local only; no TLS.'))
  self.permissions={};caps=QHBoxLayout();layout.addLayout(caps)
  for mask,name in [(1,'Mouse'),(2,'Keyboard'),(4,'Media'),(8,'Presentation'),(16,'Launcher'),(32,'Telemetry')]:
   box=QCheckBox(name);box.setChecked(mask==32);caps.addWidget(box);self.permissions[mask]=box;box.toggled.connect(self.permission_changed)
  actions=QHBoxLayout();layout.addLayout(actions);self.button(actions,'Start controller page (control stays disabled)',self.start_page);self.button(actions,'Enable for a new pairing',self.enable);self.button(actions,'Disable / revoke all',lambda:self.agent.disable('Local revocation'));stop=self.button(layout,'EMERGENCY STOP — release controls and revoke',lambda:self.agent.disable('Local emergency stop'));stop.setStyleSheet('background:#76343d;font-weight:700')
  sensitivity=QDoubleSpinBox();sensitivity.setRange(.25,3.);sensitivity.setSingleStep(.25);sensitivity.setValue(1.);sensitivity.valueChanged.connect(lambda v:setattr(self.agent.adapter,'sensitivity',v));layout.addWidget(QLabel('Local pointer sensitivity (bounded inside approved window)'));layout.addWidget(sensitivity)
  self.http=QLabel('HTTP connection diagnostics unavailable');layout.addWidget(self.http);self.code=QLabel('No pairing code');self.pending=QLabel('No pending request');layout.addWidget(self.code);layout.addWidget(self.pending);pair=QHBoxLayout();layout.addLayout(pair);self.approve=self.button(pair,'Approve matching pending request (5 minutes)',self.approve_pair);self.button(pair,'Reject request and revoke',lambda:self.agent.disable('Pairing rejected locally'))
  layout.addWidget(QLabel('Input window approval is local and temporary. Mouse movement/clicks stay inside an approved foreground window. Dialogs, command interpreters and unrelated foreground windows are refused. Held modifiers: 750 ms maximum; mouse buttons: 2 seconds. Storage mutations revoke control before writing; enable and approve again afterward.'))
  self.targets=QComboBox();layout.addWidget(self.targets);self.profile=QComboBox();self.profile.addItems(['Input window','PowerPoint / LibreOffice presentation']);layout.addWidget(self.profile);target_actions=QHBoxLayout();layout.addLayout(target_actions);self.button(target_actions,'Refresh local window list',self.refresh_windows);self.button(target_actions,'Approve selected window',self.approve_window);self.button(layout,'Open and approve isolated input test window',self.open_sandbox)
  layout.addWidget(QLabel('Locally approved application launcher (remote clients receive identifiers and display names only). Changes revoke any current session.'))
  self.app_list=QListWidget();self.app_list.setMaximumHeight(130);layout.addWidget(self.app_list);app_actions=QHBoxLayout();layout.addLayout(app_actions);self.button(app_actions,'Add approved application…',self.add_app);self.button(app_actions,'Remove selected approval',self.remove_app);layout.addWidget(QLabel('Optional macros are deferred. No executable/script imports or unrestricted shortcut engine.'))
  self.telemetry=QLabel('Waiting for measured Windows telemetry');layout.addWidget(self.telemetry);self.history=QPlainTextEdit();self.history.setReadOnly(True);self.history.setMaximumHeight(180);layout.addWidget(self.history);self.notice=QLabel('Enable and pairing approval are required for every new session. Startup does not grant control.');layout.addWidget(self.notice)
  for label in self.findChildren(QLabel):label.setWordWrap(True)
  self.banner=QWidget(None,Qt.Tool|Qt.WindowStaysOnTopHint|Qt.WindowDoesNotAcceptFocus);self.banner.setWindowTitle('ESP OS Remote PC authorization');bl=QHBoxLayout(self.banner);self.banner_text=QLabel();bl.addWidget(self.banner_text);self.button(bl,'STOP REMOTE CONTROL',lambda:self.agent.disable('Local emergency stop'));self.banner.setStyleSheet('background:#76343d;color:white;padding:8px;');self.banner.hide()
  self.timer=QTimer(self);self.timer.timeout.connect(self.update_view);self.timer.start(150);self.reload_apps()
  if hasattr(worker,'network'):worker.network.connect(self.network)
 @staticmethod
 def button(layout,text,fn):b=QPushButton(text);b.clicked.connect(fn);layout.addWidget(b);return b
 def permission_changed(self):
  if self.agent.enabled:self.agent.disable('Permissions changed — fresh enable and approval required')
 def start_page(self):
  if not self.usb:self.notice.setText('Trusted USB connection required');return
  self.worker.submit(('request','START wifi'));self.worker.submit(('request','START remote-pc'))
 def enable(self):
  try:
   if not self.usb:raise ValueError('Trusted USB connection required; TCP owner credentials do not authorize host control')
   caps=sum(k for k,v in self.permissions.items() if v.isChecked());key=self.agent.reserve(caps)
   if self.worker.submit(('remote',{'operation':'enable','args':{'key':key}})) is False:self.agent.disable('Device command queue full')
  except Exception as ex:self.notice.setText(str(ex));self.agent.disable('Previous session is still stopping — try Enable again shortly' if getattr(ex,'code',None)=='E_BUSY' else 'Enable rejected')
 def approve_pair(self):
  value=self.agent.view();pending=value['device'].get('pending',0)
  if not pending:self.notice.setText('No current pending request');return
  self.worker.submit(('remote',{'operation':'approve','args':{'pending':pending}}))
 def set_connection(self,online,detail):
  self.usb=online and not detail.startswith('TCP ');self.connection.setText(('USB connected' if self.usb else 'USB unavailable')+' · '+detail)
  if not self.usb:self.agent.disconnected()
  else:
   with self.agent.lock:
    if not self.agent.enabled:self.agent.reason='USB connected — control disabled; start a new pairing'
 def network(self,value):self.ap=value.get('active',False)
 def refresh_windows(self):
  self.rows=windows();self.targets.clear()
  for row in self.rows:self.targets.addItem(row['title'],row['hwnd'])
 def approve_window(self):
  try:
   hwnd=self.targets.currentData()
   if not hwnd:raise ValueError('Refresh and select a local window first')
   self.agent.adapter.approve(hwnd,'presentation' if self.profile.currentIndex() else 'input');self.notice.setText('Selected local window approved for input; only while it is foreground')
  except Exception as ex:self.notice.setText(str(ex))
 def open_sandbox(self):
  if not self.sandbox:self.sandbox=Sandbox()
  self.sandbox.show();self.sandbox.raise_();self.sandbox.activateWindow();self.sandbox.edit.setFocus();self.agent.adapter.approve(int(self.sandbox.winId()),'sandbox',sandbox=True);self.notice.setText('Only the isolated input test window was approved')
 def reload_apps(self):
  self.app_list.clear();provider=QFileIconProvider()
  for id,row in self.apps.items():
   item=QListWidgetItem(provider.icon(QFileInfo(row['path'])),row['name']);item.setData(Qt.UserRole,id);self.app_list.addItem(item)
 def save_apps(self):
  LOCAL.parent.mkdir(parents=True,exist_ok=True);temporary=LOCAL.with_suffix('.tmp');temporary.write_text(json.dumps(self.apps,indent=2),encoding='utf-8');temporary.replace(LOCAL);self.agent.adapter.apps=self.apps;self.reload_apps()
 def add_app(self):
  self.agent.disable('Launcher permissions changed locally');path,_=QFileDialog.getOpenFileName(self,'Select a known installed application','','Windows executable (*.exe)')
  if not path:return
  try:
   if len(self.apps)>=8:raise ValueError('At most eight approved applications')
   row=executable(path);name=re.sub('[^A-Za-z0-9_-]','_',Path(path).stem)[:32] or 'Application'
   if QMessageBox.question(self,'Approve application launch?',f'Allow a paired controller with Launcher permission to start {name}?\n{row["path"]}\nNo remote arguments or paths are accepted.')!=QMessageBox.Yes:return
   self.apps[secrets.token_hex(4)]={**row,'name':name};self.save_apps()
  except Exception as ex:self.notice.setText(str(ex))
 def remove_app(self):
  item=self.app_list.currentItem()
  if item:self.agent.disable('Launcher approval removed');self.apps.pop(item.data(Qt.UserRole),None);self.save_apps()
 def update_view(self):
  if not self.isVisible() and not self.agent.enabled and not self.banner.isVisible():return
  diagnostic=getattr(self.worker,'remote_http',{});set_text(self.http,'Controller transport: '+(str(diagnostic.get('requests',0))+' requests served · send errors '+str(diagnostic.get('send_failed',0)) if diagnostic else 'waiting for connection'))
  v=self.agent.view();enabled=v['enabled'];active=bool(v['session']);set_text(self.state,'REMOTE CONTROL ACTIVE' if active else 'REMOTE PC ENABLED — awaiting local pairing approval' if enabled else 'REMOTE CONTROL DISABLED');set_style(self.state,'font-size:22px;font-weight:700;color:'+('#ff9c9c' if enabled else '#62e6bd'));set_text(self.code,'Single-use pairing code: '+v['pairing_code'] if v['pairing_code'] else 'No usable pairing code');set_text(self.pending,'Pending request: '+str(v['device'].get('pending') or 'none')+' · AP '+('on' if self.ap else 'off'));self.approve.setEnabled(enabled and bool(v['device'].get('pending')));set_text(self.notice,{'E_TARGET':'Approved window check failed. Bring it to the front, then enable and pair again.','controller_timeout':'Phone heartbeat lost. Controls released; fresh local approval is required.','grant_expired':'Five-minute approval expired. Enable and pair again to continue.'}.get(v['reason'],v['reason']));h=v['host'];fmt=lambda n:'unavailable' if n<0 else str(n);set_text(self.telemetry,f'Windows CPU {fmt(h[0]/10)}% · RAM {fmt(h[1])} MiB used / {fmt(h[2])} MiB available · uptime {fmt(h[4])} s\nGPU utilization {fmt(h[6])}% · GPU memory {fmt(h[7])}/{fmt(h[8])} MiB · volume {fmt(h[9])}%\nESP OS process CPU {fmt(h[10]/10)}% · process RAM {fmt(h[11])} MiB (whole desktop, not isolated agent)');history='\n'.join(f"Action {x['id']} · {x['kind']} · {x['code']} · host {x['host_execution_ms']:.2f} ms" for x in v['history'])
  if history!=self.history.toPlainText():self.history.setPlainText(history)
  if enabled:
   set_text(self.banner_text,'REMOTE CONTROL ACTIVE' if active else 'Remote PC enabled — waiting for approval')
   if not self.banner.isVisible():self.banner.adjustSize();self.banner.show()
  else:self.banner.hide()
 def shutdown(self):
  self.timer.stop();self.agent.shutdown();self.banner.close()
  if self.sandbox:self.sandbox.close()
