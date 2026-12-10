"""Firmware Hub: local review/confirmation, serialized USB work, no startup writes."""
from pathlib import Path
import json,threading
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QPushButton,QLabel,QPlainTextEdit,QFileDialog,QMessageBox,QListWidget
from .firmware_hub import Hub,inspect_manifest,ROOT

class FirmwareHubPage(QWidget):
 def __init__(self,worker,agent,live_status):
  super().__init__();self.worker=worker;self.agent=agent;self.live_status=live_status;self.device=None;self.busy=False
  layout=QVBoxLayout(self);layout.addWidget(QLabel('Firmware Hub · USB only · 4 MiB ESP32 · preserved ESP OS layout'))
  layout.addWidget(QLabel('External firmware can replace ESP OS. No imported code/scripts are executed.\nEvery write needs a preview, local confirmation and verified private backup.'))
  self.library=QListWidget();layout.addWidget(self.library);self.buttons=[]
  for name,fn in [('Import manifest…',self.import_package),('Export selected…',self.export_package),('Detect device / ROM recovery',lambda:self.start('detect')),('Verified private backup',lambda:self.start('backup')),('Preview and install selected',self.install),('Restore private backup…',self.restore),('View installation history',self.history),('View diagnostic log',self.diagnostics)]:
   b=QPushButton(name);b.clicked.connect(fn);layout.addWidget(b);self.buttons.append(b)
  cancel=QPushButton('Cancel before writing (writes finish verification)');cancel.clicked.connect(worker.firmware_cancel.set);layout.addWidget(cancel)
  self.info=QLabel('Not detected. Existing ESP OS version appears after USB reconnect.');self.info.setWordWrap(True);layout.addWidget(self.info)
  self.log=QPlainTextEdit();self.log.setReadOnly(True);self.log.setMaximumBlockCount(400);layout.addWidget(self.log)
  worker.firmware_progress.connect(self.log.appendPlainText);worker.firmware_done.connect(self.done);self.refresh()
 def refresh(self):
  self.library.clear()
  for p in sorted((ROOT/'userdata/firmware-hub/library').glob('*/manifest.json')):self.library.addItem(str(p))
 def history(self):
  try:
   paths=sorted((ROOT/'userdata/firmware-hub').glob('*-history.json'),key=lambda p:p.stat().st_mtime,reverse=True)[:100]
   self.log.clear()
   for p in reversed(paths):
    if p.stat().st_size>65536:continue
    row=json.loads(p.read_text(encoding='utf-8'))
    self.log.appendPlainText(json.dumps({k:row.get(k) for k in ['time','operation','status']}))
   if not paths:self.log.appendPlainText('No installation history yet.')
  except Exception as e:self.problem(e)
 def diagnostics(self):
  try:
   with (ROOT/'userdata/firmware-hub/diagnostic.log').open('rb') as f:
    f.seek(0,2);length=f.tell();f.seek(max(0,length-65536));data=f.read(65536)
   self.log.setPlainText(data.decode('utf-8',errors='replace'))
  except Exception as e:self.problem(e)
 def selected(self):
  item=self.library.currentItem()
  if not item:raise ValueError('Select an imported package')
  return item.text()
 def problem(self,e):QMessageBox.warning(self,'Firmware Hub',str(e))
 def import_package(self):
  p,_=QFileDialog.getOpenFileName(self,'Import reviewed manifest','','JSON (*.json)')
  if p:
   try:Hub().import_package(p);self.refresh()
   except Exception as e:self.problem(e)
 def export_package(self):
  try:
   p=self.selected();dest=QFileDialog.getExistingDirectory(self,'Choose parent for a new firmware-export folder')
   if dest:Hub().export_package(p,Path(dest)/'firmware-export')
  except Exception as e:self.problem(e)
 def install(self):
  try:
   p=self.selected();m=inspect_manifest(p)
   if not self.device:raise ValueError('Detect device first')
   text=f"Device: {self.device['mac']} on {self.device['port']}\nKind: {m['kind']}\nLayout: {m['layout']}\n"+'\n'.join(f"{c['file']} at {c['offset']:#x}, {c['size']} bytes\nSHA256 {c['sha256']}" for c in m['components'])
   text+='\nOnly app0 will be written; boot/partition components must match the device. Private backup first. External firmware replaces ESP OS. Interrupted writes are NOT atomic rollback. Keep USB connected; ROM recovery may require BOOT/EN.'
   if QMessageBox.question(self,'Confirm local USB installation',text,QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes:self.start('install',p)
  except Exception as e:self.problem(e)
 def restore(self):
  p,_=QFileDialog.getOpenFileName(self,'Select private recovery backup',str(ROOT/'backups/firmware-hub'),'JSON (*.json)')
  if p and QMessageBox.question(self,'Confirm recovery','Restore app, boot, NVS and LittleFS from this same-device private backup? This replaces current settings and files. A verified snapshot is taken first. Interrupted recovery is not atomic.',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes:self.start('restore',p)
 def start(self,op,path=None):
  if self.busy:return
  if op!='detect' and not self.device:self.problem('Detect device first');return
  self.agent.disable('Local Firmware Hub exclusive USB operation')
  self.log.appendPlainText('Installed ESP OS snapshot: '+str(self.live_status().get('firmware','unavailable')))
  self.busy=True
  for b in self.buttons:b.setEnabled(False)
  if not self.worker.submit(('firmware',{'operation':op,'path':path,'device':self.device})):self.done({'ok':False,'error':'Worker busy'})
 def done(self,data):
  self.busy=False
  for b in self.buttons:b.setEnabled(True)
  if data.get('ok'):
   if data['operation']=='detect':self.device=data['value'];self.info.setText(json.dumps(self.device))
   self.log.appendPlainText(json.dumps(data))
  else:self.problem(data.get('error','Firmware operation failed'))
  self.log.appendPlainText('Use Connect device to establish a fresh USB session. Remote PC stays OFF.')
