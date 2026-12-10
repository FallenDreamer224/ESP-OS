"""Native local diffusion terminal; all device calls use the existing serial worker."""
import json,threading,time,uuid,shutil,hashlib
from pathlib import Path
from PySide6.QtCore import QThread,Signal,QTimer,QUrl,QSize
from PySide6.QtGui import QImage,QDesktopServices,QIcon,QPixmap
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QPushButton,QComboBox,QLineEdit,QSpinBox,QDoubleSpinBox,QPlainTextEdit,QCheckBox,QTabWidget,QTableWidget,QTableWidgetItem,QFileDialog,QMessageBox,QListWidget,QListWidgetItem,QScrollArea,QListView
from .comfy_bridge import Comfy,Journal,ComfyError
from .image_jobs import Coordinator
from .protocol import ProtocolError
from .studio_widgets import PixelCanvas
from .runtime import data_root
ROOT=data_root();LOCAL=ROOT/'userdata/image-ai/studio'

class ImageTask(QThread):
 device_request=Signal(object);result=Signal(object);failed=Signal(str);progress=Signal(dict)
 def __init__(self,operation,address,configuration,row=None,retain=True):
  super().__init__();self.operation=operation;self.address=address;self.configuration=configuration;self.row=row;self.retain=retain;self.cancel_event=threading.Event()
 def device(self,command,allowed=('OK',)):
  call={'command':command,'allowed':allowed,'ready':threading.Event()};self.device_request.emit(call)
  if not call['ready'].wait(15):raise ProtocolError('E_TIMEOUT','Device relay deadline; no automatic resend')
  if 'error' in call:raise ProtocolError(call['error'],'Image AI device relay')
  return call['value']
 def run(self):
  try:
   backend=Comfy(self.address)
   if self.operation=='probe':self.result.emit({'operation':'probe','value':backend.discover()});return
   if self.operation=='review':
    raw=Path(self.configuration['file'])
    if raw.stat().st_size>65536:raise ValueError('Workflow import limit 64 KiB')
    doc=json.loads(raw.read_text(encoding='utf-8'));backend.validate_workflow(doc);self.result.emit({'operation':'review','value':doc});return
   coordinator=Coordinator(self.device,backend,LOCAL)
   if self.operation=='queue':value=coordinator.create(self.configuration,self.retain)
   elif self.operation=='list':coordinator.bind();value=self.device('IA_LIST')
   elif self.operation=='cancel_queued':
    coordinator.bind();current=coordinator.state(self.row)
    if current['state']!='queued':raise ValueError('Select a queued job; running cancellation uses the active generation control')
    self.device('IA_CANCEL '+str(self.row['device_id']));value=coordinator.state(self.row)
    saved=next(x for x in coordinator.journal.jobs if x['reference']==self.row['reference']);saved['state']=value['state'];coordinator.journal.save()
   elif self.operation=='release':
    coordinator.bind();current=coordinator.state(self.row)
    if current['reference']!=self.row['reference']:raise ValueError('Device identity changed; refusing to release another job')
    value=self.device('IA_DROP '+str(self.row['device_id']))
   else:
    row=coordinator.create(self.configuration,self.retain) if self.operation=='generate' else next(x for x in coordinator.journal.jobs if x['reference']==self.row['reference'])
    value=coordinator.execute(row,self.configuration,notify=self.progress.emit,cancel=self.cancel_event.is_set,resume=self.operation=='reconcile',targeted_cancel=backend.targeted_interrupt_supported())
   self.result.emit({'operation':self.operation,'value':value})
  except Exception as ex:self.failed.emit(str(ex))

class ImageAIPage(QWidget):
 def __init__(self,worker,online):
  super().__init__();self.worker=worker;self.online=online;self.task=None;self.sequence=0;self.pending={};self.capabilities=None;self.rows=[];self.selected=None;self.last_event=None
  layout=QVBoxLayout(self);banner=QLabel('ComfyUI generates images on Windows/GPU. ESP32 owns the bounded coordination queue.');banner.setWordWrap(True);layout.addWidget(banner)
  self.tabs=QTabWidget();layout.addWidget(self.tabs);self.notice=QLabel('Connect ESP32, then probe the local ComfyUI backend. Nothing starts ComfyUI automatically.');self.notice.setWordWrap(True);layout.addWidget(self.notice)
  self.generation();self.jobs_page();self.gallery_page();self.backend_page();self.reload()
  for label in self.findChildren(QLabel):label.setWordWrap(True)
  for index in range(self.tabs.count()):
   content=self.tabs.widget(index);name=self.tabs.tabText(index);self.tabs.removeTab(index);scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(content);self.tabs.insertTab(index,scroll,name)
  self.tabs.setCurrentIndex(0)
  if hasattr(worker,'studio_result'):worker.studio_result.connect(self.device_result);worker.studio_done.connect(self.device_done)
 def button(self,layout,text,fn):button=QPushButton(text);button.clicked.connect(fn);layout.addWidget(button);return button
 @staticmethod
 def spin(low,high,value):w=QSpinBox();w.setRange(low,high);w.setValue(value);return w
 def generation(self):
  page=QWidget();layout=QVBoxLayout(page);self.positive=QPlainTextEdit('a tiny red robot tending a green plant, clean pixel art illustration, simple cream background');self.positive.setMaximumHeight(90);self.negative=QPlainTextEdit('text, watermark, blurry');self.negative.setMaximumHeight(65);layout.addWidget(QLabel('Positive prompt — retained only in private host history when enabled'));layout.addWidget(self.positive);layout.addWidget(QLabel('Negative prompt'));layout.addWidget(self.negative)
  form=QFormLayout();self.checkpoint=QComboBox();form.addRow('Installed checkpoint',self.checkpoint);self.preset=QComboBox();self.preset.addItem('Conservative text-to-image · reviewed built-in nodes');form.addRow('Workflow preset',self.preset)
  self.width=self.spin(64,512,256);self.width.setSingleStep(64);self.height=self.spin(64,512,256);self.height.setSingleStep(64);form.addRow('Width',self.width);form.addRow('Height',self.height);self.seed=QLineEdit('42');form.addRow('Seed (uint32)',self.seed);self.button(form,'Random seed',lambda:self.seed.setText(str(uuid.uuid4().int&0xffffffff)));self.steps=self.spin(1,100,8);form.addRow('Sampling steps',self.steps);self.cfg=QDoubleSpinBox();self.cfg.setRange(0,20);self.cfg.setValue(5);form.addRow('CFG',self.cfg);self.sampler=QComboBox();self.scheduler=QComboBox();form.addRow('Sampler',self.sampler);form.addRow('Scheduler',self.scheduler);self.batch=self.spin(1,1,1);self.batch.setEnabled(False);self.batch.setToolTip('Batch 1 only in this 4 GB VRAM preset');form.addRow('Batch (bounded preset)',self.batch);layout.addLayout(form)
  self.retain=QCheckBox('Keep prompts and settings in private local history for reproducibility');self.retain.setChecked(True);layout.addWidget(self.retain);self.warning=QLabel('Estimated compatibility: SDXL can exceed 4 GB VRAM. Start at 256×256, batch 1; this is a conservative limit, not a VRAM guarantee. No model downloads or upgrades.');self.warning.setWordWrap(True);layout.addWidget(self.warning)
  actions=QHBoxLayout();layout.addLayout(actions);self.generate_button=self.button(actions,'Generate through ESP32',lambda:self.launch('generate'));self.button(actions,'Add ESP32 job without submitting',lambda:self.launch('queue'));self.button(actions,'Cancel owned generation',self.cancel);self.status=QLabel('ESP32: disconnected or not queried · ComfyUI: not probed');self.status.setWordWrap(True);layout.addWidget(self.status);self.tabs.addTab(page,'Generation')
 def jobs_page(self):
  page=QWidget();layout=QVBoxLayout(page);self.table=QTableWidget(0,6);self.table.setHorizontalHeaderLabels(['ESP32 ID','Host reference','Backend prompt ID','State','Elapsed s','Output']);self.table.setSelectionBehavior(QTableWidget.SelectRows);self.table.setEditTriggers(QTableWidget.NoEditTriggers);self.table.itemSelectionChanged.connect(self.inspect_job);layout.addWidget(self.table);actions=QHBoxLayout();layout.addLayout(actions)
  self.button(actions,'Run selected queued job',lambda:self.launch('run'));self.button(actions,'Reconcile existing backend job',lambda:self.launch('reconcile'));self.button(actions,'Explicit new retry',self.retry);self.button(actions,'Refresh ESP32 queue',lambda:self.launch('list'));self.button(layout,'Cancel selected queued job',lambda:self.launch('cancel_queued'));self.button(layout,'Release selected terminal ESP32 slot',lambda:self.launch('release'));self.details=QPlainTextEdit();self.details.setReadOnly(True);layout.addWidget(self.details);layout.addWidget(QLabel('Queue capacity: 4 device records; terminal records occupy slots until released. Uncertain submissions are never automatically resent. Restart loses the volatile device queue; local history remains.'));self.tabs.addTab(page,'Jobs')
 def gallery_page(self):
  page=QWidget();layout=QVBoxLayout(page);self.gallery=QListWidget();self.gallery.setViewMode(QListView.IconMode);self.gallery.setIconSize(QSize(80,80));self.gallery.setSpacing(8);self.gallery.setMaximumHeight(145);self.gallery.currentRowChanged.connect(self.select_gallery);layout.addWidget(self.gallery);self.preview=PixelCanvas();self.preview.scene().clear();self.preview.scene().addText('No ComfyUI host image selected');layout.addWidget(self.preview);row=QHBoxLayout();layout.addLayout(row);self.button(row,'Fit',self.fit);self.button(row,'1:1 pixels',lambda:self.preview.set_zoom(1));self.button(row,'Favorite',self.favorite);self.button(row,'Inspect metadata',lambda:self.tabs.setCurrentIndex(1));row=QHBoxLayout();layout.addLayout(row);self.button(row,'Reproduce settings',self.reproduce);self.button(row,'Save PNG',self.export_png);self.button(row,'Export metadata / prompts',self.export_metadata);self.button(layout,'Open local gallery folder',lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(LOCAL))));self.button(layout,'Delete selected local gallery entry…',self.delete);self.tabs.addTab(page,'Gallery')
 def backend_page(self):
  page=QWidget();layout=QVBoxLayout(page);self.address=QLineEdit('http://127.0.0.1:8188');layout.addWidget(QLabel('Explicit local backend origin — loopback HTTP only. Start your existing ComfyUI manually, then Probe; ESP OS does not install, upgrade or automatically start it.'));layout.addWidget(self.address);self.button(layout,'Probe backend and discover installed models',lambda:self.launch('probe'));self.backend_info=QPlainTextEdit();self.backend_info.setReadOnly(True);layout.addWidget(self.backend_info);self.button(layout,'Review API workflow JSON (inert)',self.review);layout.addWidget(QLabel('Imported workflows are reviewed only and never executed automatically. Only the built-in typed text-to-image preset is submitted. No custom nodes, paid endpoints, automatic backend startup or public listeners. Running cancellation requires the locally verified per-prompt API source; pending cancellation targets only the owned prompt.'));self.tabs.addTab(page,'Backend / workflow')
 def configuration(self):
  return {'checkpoint':self.checkpoint.currentText(),'positive':self.positive.toPlainText(),'negative':self.negative.toPlainText(),'width':self.width.value(),'height':self.height.value(),'seed':int(self.seed.text()),'steps':self.steps.value(),'cfg':self.cfg.value(),'sampler':self.sampler.currentText(),'scheduler':self.scheduler.currentText(),'batch':1}
 def inspect_job(self):
  index=self.table.currentRow()
  if 0<=index<len(self.rows):self.details.setPlainText(json.dumps(self.rows[index],indent=2))
 def selected_row(self):
  index=self.table.currentRow()
  if not 0<=index<len(self.rows):raise ValueError('Select a job first')
  return self.rows[index]
 def launch(self,operation,configuration=None):
  try:
   if self.task and self.task.isRunning():raise ValueError('A backend operation is active. Cancel it or wait; other ESP OS pages remain available.')
   if operation not in ['probe','review'] and not self.online():raise ValueError('Connect the physical ESP32 first; no host-only substitution')
   row=self.selected_row() if operation in ['run','reconcile','release','cancel_queued'] else None
   config=configuration if configuration is not None else (row.get('config') if row and operation in ['run','reconcile'] else self.configuration())
   if operation in ['run','reconcile'] and not config:raise ValueError('Prompt retention was disabled; explicitly supply settings before retrying')
   self.task=ImageTask(operation,self.address.text(),config,row,self.retain.isChecked());self.task.device_request.connect(self.relay);self.task.result.connect(self.result);self.task.failed.connect(self.failed);self.task.progress.connect(self.progress);self.task.finished.connect(self.reload);self.task.start();self.notice.setText(operation+' · local backend worker active; device I/O stays in its existing worker')
  except Exception as ex:self.failed(str(ex))
 def relay(self,call):
  if not self.online():call['error']='E_DISCONNECTED';call['ready'].set();return
  self.sequence+=1;job=4000000+self.sequence;self.pending[job]=call
  if self.worker.submit(('studio',{'job':job,'operation':'image_call','args':{'command':call['command']}})) is False:self.pending.pop(job);call['error']='E_QUEUE_FULL';call['ready'].set()
 def device_result(self,operation,payload):
  if operation!='image_call':return
  call=self.pending.pop(payload['job'],None)
  if call:
   result=payload['value']
   if result['code'] in call['allowed']:call['value']=result['data']
   else:call['error']=result['code']
   call['ready'].set()
 def device_done(self,payload):
  call=self.pending.pop(payload['job'],None)
  if call:call['error']=payload['status'];call['ready'].set()
 def result(self,payload):
  operation=payload['operation'];value=payload['value']
  if operation=='probe':
   self.capabilities=value;self.checkpoint.clear();self.checkpoint.addItems(value['checkpoints']);self.sampler.clear();self.sampler.addItems(value['samplers']);self.sampler.setCurrentText('euler');self.scheduler.clear();self.scheduler.addItems(value['schedulers']);self.scheduler.setCurrentText('normal');self.backend_info.setPlainText(json.dumps({'stats':value['stats'],'checkpoints':value['checkpoints'],'samplers':value['samplers'],'schedulers':value['schedulers'],'connection_seconds':value['seconds']},indent=2));self.status.setText('ComfyUI reachable · installed models discovered · ESP32 is independently connected' if self.online() else 'ComfyUI reachable · ESP32 disconnected')
  elif operation=='review':self.backend_info.setPlainText('INERT REVIEW ONLY — not submitted\n'+json.dumps(value,indent=2));self.tabs.setCurrentIndex(3)
  else:self.reload();self.details.setPlainText(json.dumps(value,indent=2))
  self.notice.setText(operation+' completed · host generation and ESP32 coordination remain distinct')
 def progress(self,event):
  self.last_event=event;row=event.get('row',{});event={**event,'device_id':event.get('device_id',row.get('device_id')),'backend_id':event.get('backend_id',row.get('backend_id')),'elapsed_seconds':event.get('elapsed_seconds',row.get('elapsed_seconds',0))};p=event.get('progress');progress='output retrieved and hash verified' if event.get('state')=='completed' else f"sampler event {p['done']}/{p['total']} (not overall progress)" if p else 'backend working; step progress unavailable'
  self.status.setText(f"ESP32 job {event.get('device_id')} · backend {event.get('backend_id')} · {event.get('state')} · {progress} · host elapsed {event.get('elapsed_seconds',0):.1f}s");self.details.setPlainText(json.dumps(event,indent=2))
 def failed(self,message):self.notice.setText(message);self.reload()
 def cancel(self):
  if self.task and self.task.isRunning():self.task.cancel_event.set();self.notice.setText('Cancellation requested for the owned job; completion requires actual backend confirmation. Global interruption is disabled; running cancellation requires verified per-prompt support.')
 def reload(self):
  try:
   self.rows=Journal(LOCAL).jobs;self.table.setRowCount(len(self.rows));self.gallery.blockSignals(True);self.gallery.clear();self.gallery_rows=[]
   for index,row in enumerate(self.rows):
    for col,value in enumerate([row.get('device_id','—'),row['reference'],row.get('backend_id','—'),row['state'],round(row.get('elapsed_seconds',0),3),row.get('outputs',[{}])[0].get('file','—') if row.get('outputs') else '—']):self.table.setItem(index,col,QTableWidgetItem(str(value)))
    if row.get('outputs'):
     self.gallery_rows.append(row);item=QListWidgetItem(('★ ' if row.get('favorite') else '')+row['reference'][:12]+' · ComfyUI host output');path=self.image_path(row);item.setIcon(QIcon(str(path)));self.gallery.addItem(item)
   self.gallery.blockSignals(False)
   if self.gallery_rows:self.gallery.setCurrentRow(len(self.gallery_rows)-1)
  except Exception as ex:self.notice.setText('Local history error: '+str(ex))
 def image_path(self,row):
  name=row['outputs'][0]['file'];path=(LOCAL/name).resolve()
  if path.parent!=LOCAL.resolve() or path.suffix.lower()!='.png':raise ValueError('Unsafe local gallery path')
  return path
 def select_gallery(self,index):
  if 0<=index<len(getattr(self,'gallery_rows',[])):
   self.selected=self.gallery_rows[index];self.preview.set_image(QImage(str(self.image_path(self.selected))));self.details.setPlainText(json.dumps(self.selected,indent=2)) if self.tabs.currentIndex()==2 else None
 def fit(self):
  if self.selected:self.preview.fitInView(self.preview.sceneRect(),__import__('PySide6.QtCore',fromlist=['Qt']).Qt.KeepAspectRatio)
 def favorite(self):
  if self.task and self.task.isRunning():self.notice.setText('Wait for the active operation before changing history');return
  if self.selected:self.selected['favorite']=not self.selected.get('favorite',False);journal=Journal(LOCAL);journal.jobs=[self.selected if x['reference']==self.selected['reference'] else x for x in journal.jobs];journal.save();self.reload()
 def reproduce(self):
  if not self.selected or not self.selected.get('config'):self.notice.setText('No retained generation settings for this entry');return
  c=self.selected['config'];self.positive.setPlainText(c['positive']);self.negative.setPlainText(c['negative']);self.checkpoint.setCurrentText(c['checkpoint']);self.width.setValue(c['width']);self.height.setValue(c['height']);self.seed.setText(str(c['seed']));self.steps.setValue(c['steps']);self.cfg.setValue(c['cfg']);self.sampler.setCurrentText(c['sampler']);self.scheduler.setCurrentText(c['scheduler']);self.tabs.setCurrentIndex(0);self.notice.setText('Settings restored; generation requires an explicit new submission')
 def export_png(self):
  if not self.selected:return
  path,_=QFileDialog.getSaveFileName(self,'Export ComfyUI host image','','PNG (*.png)')
  if path:shutil.copyfile(self.image_path(self.selected),path)
 def export_metadata(self):
  if not self.selected:return
  path,_=QFileDialog.getSaveFileName(self,'Export retained prompts and image metadata','','JSON (*.json)')
  if path:Path(path).write_text(json.dumps(self.selected,indent=2),encoding='utf-8')
 def delete(self):
  if self.task and self.task.isRunning():self.notice.setText('Wait for the active operation before changing history');return
  if not self.selected:return
  if QMessageBox.question(self,'Delete local gallery entry?','Remove this local history entry and its ESP OS gallery copy? The original backend output is preserved.')!=QMessageBox.Yes:return
  path=self.image_path(self.selected)
  if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()!=self.selected['outputs'][0]['sha256']:self.notice.setText('Image changed on disk; deletion refused');return
  if path.exists():path.unlink()
  journal=Journal(LOCAL);journal.jobs=[x for x in journal.jobs if x['reference']!=self.selected['reference']];journal.save();self.selected=None;self.reload()
 def retry(self):
  try:
   row=self.selected_row()
   if not row.get('config'):raise ValueError('No retained settings; create a new configuration explicitly')
   self.launch('generate',row['config'])
  except Exception as ex:self.failed(str(ex))
 def review(self):
  path,_=QFileDialog.getOpenFileName(self,'Review inert API workflow','','JSON (*.json)')
  if path:self.launch('review',{'file':path})
 def set_online(self,online):
  if online:self.status.setText('ESP32 connected · queue not yet queried; ComfyUI availability is shown after an explicit probe')
  if not online:
   self.status.setText('ESP32 disconnected · no live coordination state; backend job may still exist. Reconnect and explicitly reconcile; no automatic resubmission.')
   for call in self.pending.values():call['error']='E_DISCONNECTED';call['ready'].set()
   self.pending.clear()
 def shutdown(self):
  if self.task and self.task.isRunning():self.notice.setText('A backend operation is active. Wait or request owned cancellation before closing.');return False
  return True
