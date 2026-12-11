"""Advanced PixelForge controls. All procedural pixels come from the ESP32."""
from dataclasses import asdict
from pathlib import Path
import json,secrets,re
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage,QIcon,QPixmap
from PySide6.QtWidgets import QWidget,QHBoxLayout,QVBoxLayout,QFormLayout,QScrollArea,QComboBox,QSpinBox,QLineEdit,QPushButton,QCheckBox,QLabel,QListWidget,QListWidgetItem,QFileDialog,QInputDialog,QMessageBox
from .advanced import AdvancedConfig,KINDS,SUBTYPES,MATERIALS,STYLES,QUALITY,image,export,reproduction_matches
from .studio_widgets import PixelCanvas
from .runtime import data_root

class AdvancedPage(QWidget):
 def __init__(self,worker,request,online):
  super().__init__();self.worker=worker;self.request=request;self.online=online;self.serial=3000000;self.pending={};self.current=None;self.reproduction_failed=set()
  outer=QHBoxLayout(self);box=QWidget();self.form=QFormLayout(box);f=self.form;f.setRowWrapPolicy(QFormLayout.WrapLongRows);self.controls={}
  def combo(name,label,values):
   w=QComboBox();w.addItems(values);self.controls[name]=w;f.addRow(label,w);return w
  self.kind=combo('kind','Asset category',KINDS);self.subtype=combo('subtype','Asset subtype',SUBTYPES[0]);combo('style','Rendering style',STYLES);combo('quality','Quality',QUALITY)
  combo('width','Width',['16','24','32','48','64','96','128','256']);combo('height','Height',['16','24','32','48','64','96','128','256'])
  for name,label in [('structure','Structure seed'),('materialSeed','Material seed'),('decor','Decoration seed')]:w=QLineEdit('1');self.controls[name]=w;f.addRow(label,w)
  random=QPushButton('Vary decoration only');random.clicked.connect(lambda:self.controls['decor'].setText(str(secrets.randbits(32))));f.addRow(random)
  for name,label,maximum in [('detail','Structured detail',100),('texture','Texture intensity',100),('weather','Weathering',100),('outline','Outline thickness',2),('shadow','Contact/AO shadow',100),('intensity','Key light intensity',100),('ambient','Ambient light',100),('density','Leaf/fruit detail density',100),('semantic','Body proportions',100)]:
   w=QSpinBox();w.setRange(0,maximum);self.controls[name]=w;f.addRow(label,w)
  combo('light','Light direction',['North','NE','East','SE','South','SW','West','NW']);self.material=combo('material','Surface material',MATERIALS)
  self.orientation=QComboBox();self.orientation.addItems(['0° · front corner','90° · right corner','180° · rear corner','270° · left corner']);f.addRow('Object orientation',self.orientation)
  self.orientation.currentIndexChanged.connect(lambda index:self.controls['semantic'].setValue(index*25) if self.kind.currentIndex()>=7 else None)
  self.controls['semantic'].valueChanged.connect(lambda value:self.orientation.setCurrentIndex(min(3,value//25)) if self.kind.currentIndex()>=7 else None)
  self.light_preset=QComboBox();self.light_preset.addItems(['Warm key','Cool moonlight','Flat retro','Emissive accent']);f.addRow('Lighting preset',self.light_preset);self.light_preset.currentIndexChanged.connect(self.lighting)
  for name,label in [('background','Background RGB'),('edge','Outline RGB'),('accent','Fabric/accent RGB'),('lightColor','Light RGB')]:w=QLineEdit();w.setMaxLength(6);self.controls[name]=w;f.addRow(label,w)
  for name,label in [('symmetry','Character bilateral symmetry'),('dither','Selective dithering'),('transparent','Transparent background')]:w=QCheckBox(label);self.controls[name]=w;f.addRow(w)
  self.controls['style'].setToolTip('Top-down applies to architecture/props. PF11 characters/equipment remain front-view; new modular figures use a fixed three-quarter camera. Object orientation rotates actual Studio20 geometry. Styles alter relevant material/outline/light rules.')
  self.kind.currentIndexChanged.connect(self.category_changed)
  self.subtype.currentIndexChanged.connect(self.recipe_defaults);self.subtype.currentIndexChanged.connect(self.relevance);self.material.currentIndexChanged.connect(self.relevance);self.controls['style'].currentIndexChanged.connect(self.relevance);self.controls['transparent'].toggled.connect(self.relevance)
  for label,action in [('Reset to defaults',self.defaults),('Generate on ESP32',self.generate),('Related batch (4 decorative variations)',lambda:self.generate(True)),('Cancel generation/transfer',getattr(worker,'cancel_current',lambda:None)),('Stop and release device memory',lambda:(getattr(worker,'cancel_current',lambda:None)(),request('STOP pixelforge'))),('Save reproduction preset',self.save_preset),('Load reproduction preset',self.load_preset),('Favorite selected',self.favorite),('Load favorite',self.load_favorite),('Reproduce selected',self.reproduce)]:
   b=QPushButton(label);b.clicked.connect(action);f.addRow(b)
  self.remote_path=QLineEdit('/pixelforge-advanced.png');f.addRow('FileVault PNG path',self.remote_path);b=QPushButton('Verify reproduction and save PNG to FileVault');b.clicked.connect(self.save_device);f.addRow(b)
  self.export_preset=QComboBox();self.export_preset.addItems(['Generic','Godot','IsoForge']);f.addRow('Atlas metadata preset',self.export_preset)
  for label,action in [('Export PNG + reproduction JSON',self.export_one),('Export selected atlas + JSON + palette',self.export_atlas)]:b=QPushButton(label);b.clicked.connect(action);f.addRow(b)
  self.zoom=QSpinBox();self.zoom.setRange(1,64);self.zoom.setValue(5);self.zoom.valueChanged.connect(lambda n:[c.set_zoom(n) for c in [self.canvas,self.compare]]);f.addRow('Nearest-neighbor zoom',self.zoom)
  b=QPushButton('Original size (1×)');b.clicked.connect(lambda:self.zoom.setValue(1));f.addRow(b);grid=QCheckBox('Pixel grid');grid.toggled.connect(self.grid);f.addRow(grid)
  scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(box);scroll.setMinimumWidth(305);scroll.setMaximumWidth(360);outer.addWidget(scroll)
  right=QVBoxLayout();outer.addLayout(right,1);self.stats=QLabel('Native ESP32 indexed128-color rendering · Windows assembly/export only');self.stats.setWordWrap(True);right.addWidget(self.stats)
  views=QHBoxLayout();self.canvas=PixelCanvas();self.compare=PixelCanvas();views.addWidget(self.canvas);views.addWidget(self.compare);right.addLayout(views,1)
  self.history=QListWidget();self.history.setSelectionMode(QListWidget.ExtendedSelection);self.history.setMaximumHeight(150);self.history.itemSelectionChanged.connect(self.selection);right.addWidget(self.history)
  self.notice=QLabel('Select two history rows to compare verified ESP32 outputs. Pixel Editor applies separately labelled Windows edits. Native crops ≤128×128;256 images assemble global-coordinate crops. Studio20 adds depth-correct 2.5D assets; editing is explicitly host processing.');self.notice.setWordWrap(True);right.addWidget(self.notice)
  self.supported=False
  if hasattr(worker,'studio_result'):worker.studio_result.connect(self.result);worker.studio_done.connect(self.done);worker.studio_progress.connect(self.progress)
  if hasattr(worker,'status'):worker.status.connect(lambda d:setattr(self,'supported',d.get('firmware','').startswith(('1.1.','2.0.'))))
  self.defaults()
 def category_changed(self):
  k=self.kind.currentIndex();self.subtype.clear();self.subtype.addItems(SUBTYPES[k])
  for n,show in [('material',k in [4,5,7,8]),('semantic',k in [0,7,8,9]),('density',k==3),('symmetry',k==0)]:self.form.setRowVisible(self.controls[n],show)
  if k==5:self.controls['width'].setCurrentText('64');self.controls['height'].setCurrentText('32')
  if k>=7:self.controls['semantic'].setValue(0);self.recipe_defaults()
  self.relevance()
 def recipe_defaults(self,*args):
  k=self.kind.currentIndex();sub=self.subtype.currentIndex()
  if k in [7,8]:self.material.setCurrentIndex(3 if k==7 and sub==1 or k==8 and sub==3 else 2 if k==8 else 0)
 def defaults(self):
  p=asdict(AdvancedConfig())
  for k,w in self.controls.items():
   if isinstance(w,QCheckBox):w.setChecked(bool(p[k]))
   elif isinstance(w,QSpinBox):w.setValue(p[k])
   elif isinstance(w,QLineEdit):w.setText(f'{p[k]:06x}' if k in ['background','edge','accent','lightColor'] else str(p[k]))
   elif k in ['width','height']:w.setCurrentText(str(p[k]))
   else:w.setCurrentIndex(p[k])
  self.category_changed()
 def config(self):
  d=asdict(AdvancedConfig())
  for k,w in self.controls.items():
   if isinstance(w,QCheckBox):d[k]=int(w.isChecked())
   elif isinstance(w,QSpinBox):d[k]=w.value()
   elif isinstance(w,QLineEdit):d[k]=int(w.text(),16 if k in ['background','edge','accent','lightColor'] else 10)
   else:d[k]=int(w.currentText()) if k in ['width','height'] else w.currentIndex()
  d.update(bw=min(d['width'],128),bh=min(d['height'],128));p=AdvancedConfig(**d);p.wire();return asdict(p)
 def lighting(self,index):
  for k,v in [dict(light=7,intensity=75,ambient=40,shadow=70,lightColor='ffe6bd'),dict(light=1,intensity=65,ambient=25,shadow=85,lightColor='9fcaff'),dict(light=0,intensity=25,ambient=70,shadow=25,lightColor='ffffff'),dict(light=6,intensity=95,ambient=20,shadow=80,lightColor='ff88d2')][index].items():
   w=self.controls[k]
   if isinstance(w,QLineEdit):w.setText(v)
   elif isinstance(w,QComboBox):w.setCurrentIndex(v)
   else:w.setValue(v)
 def job(self,op,args):
  if not self.online():self.notice.setText('Connect the actual ESP32 first');return
  if not self.supported:self.notice.setText('Advanced rendering requires firmware1.1 with pixelforge11; Legacy33 remains available');return
  self.serial+=1;self.pending[self.serial]=(op,args)
  if not self.worker.submit(('studio',{'job':self.serial,'operation':op,'args':args})):self.pending.pop(self.serial,None)
 def generate(self,batch=False):
  try:self.job('advanced_batch' if batch else 'advanced_generate',{'config':self.config(),'count':4} if batch else {'config':self.config()})
  except Exception as e:self.notice.setText(str(e))
 def qimage(self,frame):
  im=image(frame).convert('RGBA');return QImage(im.tobytes(),im.width,im.height,im.width*4,QImage.Format_RGBA8888).copy()
 def add(self,frame):
  item=QListWidgetItem(f"{KINDS[frame['metadata']['parameters']['kind']]} · {QUALITY[frame['metadata']['parameters']['quality']]} · {frame['metadata']['sha256'][:8]}");item.setData(Qt.UserRole,frame);self.history.addItem(item)
  while self.history.count()>32:self.history.takeItem(0)
  self.history.setCurrentItem(item);self.selection()
 def selection(self):
  selected=self.history.selectedItems()
  for canvas,item in zip([self.canvas,self.compare],selected[-2:]):canvas.set_image(self.qimage(item.data(Qt.UserRole)))
  if not selected:return
  self.current=selected[-1].data(Qt.UserRole);m=self.current['metadata'];p=m['parameters'];rows=m.get('crop_status',[m['device_status']])
  self.stats.setText(f"ESP32 native {p['width']}×{p['height']} · {len(rows)} crop(s) · palette128\nGeneration {sum(s['generation_us'] for s in rows)/1000:.2f} ms · USB/TCP transfer {m['transfer_seconds']:.3f}s · Windows assembly {m['assembly_seconds']*1000:.2f}ms\nSampled heap minimum {min(s['heap_min'] for s in rows):,}B · block output ≤{max(s['arena_bytes'] for s in rows):,}B · scratch0B · stack low-water {min(s['stack'] for s in rows)}B")
 def result(self,op,data):
  if data['job'] not in self.pending or not self.online():return
  if op=='advanced_generate':
   expected=self.pending[data['job']][1].get('expected_image_sha256')
   if expected and not reproduction_matches(data['value'],expected,self.pending[data['job']][1].get('legacy_image_identity',False)):self.reproduction_failed.add(data['job']);return
   self.add(data['value'])
  elif op in ['advanced_batch','advanced_collection']:
   for frame in data['value']:self.add(frame)
  elif op=='advanced_save':self.notice.setText('Verified ESP32 reproduction uploaded to FileVault')
 def done(self,data):
  item=self.pending.pop(data['job'],None)
  if not item:return
  if data['job'] in self.reproduction_failed:self.reproduction_failed.remove(data['job']);self.notice.setText('Reproduction differs; previous selection retained. Check renderer version.');return
  self.notice.setText(data['status'])
  if item[0]=='advanced_save' and data['status'].startswith('E_EXISTS') and QMessageBox.question(self,'Replace FileVault PNG?','Replace the existing destination after verification?')==QMessageBox.Yes:self.job(item[0],{**item[1],'replace':True})
 def progress(self,data):
  if data.get('job') in self.pending:self.notice.setText(f"{data.get('stage')} · {data.get('done',0)}/{data.get('total',100)} · ESP32 work / verified transfer")
 def grid(self,on):
  for canvas in [self.canvas,self.compare]:canvas.grid=on;canvas.viewport().update()
 def save_device(self):
  if self.current:self.job('advanced_save',{'config':self.current['metadata']['parameters'],'sha256':self.current['metadata']['sha256'],'image_sha256':self.current['metadata']['image_sha256'],'path':self.remote_path.text()})
 def reproduce(self):
  if self.current:self.job('advanced_generate',{'config':self.current['metadata']['parameters'],'expected_image_sha256':self.current['metadata']['image_sha256']})
 def save_preset(self):
  name,ok=QInputDialog.getText(self,'Save preset','Name (ASCII letters/digits/-/_):')
  if not ok:return
  try:
   if not re.fullmatch('[A-Za-z0-9_-]{1,40}',name):raise ValueError('Invalid preset name')
   folder=data_root()/'userdata/pixelforge/advanced-presets';folder.mkdir(parents=True,exist_ok=True)
   if len(list(folder.glob('*.json')))>=64:raise ValueError('Preset limit64')
   path=folder/(name+'.json')
   if path.exists():raise ValueError('Choose an unused preset name')
   path.write_text(json.dumps(self.config(),indent=2));self.notice.setText('Preset saved locally')
  except Exception as e:self.notice.setText(str(e))
 def load_preset(self):
  path,_=QFileDialog.getOpenFileName(self,'Load local reproduction preset',str(data_root()/'userdata/pixelforge/advanced-presets'),'JSON (*.json)')
  if not path:return
  try:
   p=Path(path)
   if p.stat().st_size>8192:raise ValueError('Preset too large')
   config=AdvancedConfig(**json.loads(p.read_text()));config.wire();self.apply_config(config);self.notice.setText('Reproduction preset loaded; generate to render on ESP32')
  except Exception as e:self.notice.setText(str(e))
 def favorite(self):
  if not self.current:return
  folder=data_root()/'userdata/pixelforge/advanced-favorites';folder.mkdir(parents=True,exist_ok=True)
  if len(list(folder.glob('*.png')))>=64:self.notice.setText('Favorites limit64');return
  path=folder/(self.current['metadata']['image_sha256'][:24]+'.png');image(self.current).save(path);path.with_suffix('.json').write_text(json.dumps(self.current['metadata'],indent=2));self.notice.setText('Saved local device-art favorite')
 def export_one(self):
  if not self.current:return
  path,_=QFileDialog.getSaveFileName(self,'Export verified device PNG','','PNG (*.png)')
  if path:image(self.current).save(path);Path(path).with_suffix('.json').write_text(json.dumps(self.current['metadata'],indent=2))
 def export_atlas(self):
  frames=[i.data(Qt.UserRole) for i in self.history.selectedItems()]
  if not frames:return
  path,_=QFileDialog.getSaveFileName(self,'Export atlas','','PNG (*.png)')
  if path:export(frames,path,self.export_preset.currentText())

 def apply_config(self,config):
  self.controls['kind'].setCurrentIndex(config.kind)
  for k,w in self.controls.items():
   value=getattr(config,k)
   if isinstance(w,QCheckBox):w.setChecked(bool(value))
   elif isinstance(w,QSpinBox):w.setValue(value)
   elif isinstance(w,QLineEdit):w.setText(f'{value:06x}' if k in ['background','edge','accent','lightColor'] else str(value))
   elif k in ['width','height']:w.setCurrentText(str(value))
   else:w.setCurrentIndex(value)
 def load_favorite(self):
  path,_=QFileDialog.getOpenFileName(self,'Reproduce favorite',str(data_root()/'userdata/pixelforge/advanced-favorites'),'JSON (*.json)')
  if not path:return
  try:
   p=Path(path)
   if p.stat().st_size>16384:raise ValueError('Favorite metadata too large')
   metadata=json.loads(p.read_text());config=AdvancedConfig(**metadata['parameters']);config.wire();self.apply_config(config);self.job('advanced_generate',{'config':asdict(config),'expected_image_sha256':metadata['image_sha256'],'legacy_image_identity':metadata.get('format')=='esp-os-pixelforge-advanced' and metadata.get('version')==1 and metadata.get('renderer')=='PF11-v1' and 'asset_descriptor' not in metadata})
  except Exception as e:self.notice.setText(str(e))

 def set_online(self,online):
  if online:self.notice.setText('Connected · generate on ESP32; existing history contains cached device artwork')
  if not online:self.pending.clear();self.supported=False;self.notice.setText('Offline · cached ESP32 artwork remains available; generation and device saves require USB/authenticated local transport')

 def relevance(self,*args):
  k=self.kind.currentIndex();sub=self.subtype.currentIndex();m=self.material.currentIndex();modern=self.controls['style'].currentIndex()==3
  self.form.labelForField(self.controls['semantic']).setText('Quarter turn: 0 / 25 / 50 / 75' if k>=7 else 'Body proportions')
  self.form.setRowVisible(self.controls['material'],k in [4,5,8] or k==7 and sub<2)
  self.form.setRowVisible(self.orientation,k>=7)
  for index in [5,7,8]:
   item=self.controls['style'].model().item(index);item.setEnabled(k<7);item.setToolTip('Preserved PF11 style; no separate rendering variant in Studio20 fixed geometry. Choose another supported style.' if k>=7 else '')
  for key,on in [('structure',k>=7 or k==0 and sub not in [6,7]),('semantic',k==0 and sub not in [6,7]),('symmetry',k==0 and sub!=7),('density',k==3 and sub<2 or k==8 and sub==3),('outline',k!=4 and not modern),('edge',k!=4 and not modern),('background',not self.controls['transparent'].isChecked()),('accent',k in [0,1,6,9] or k==8 and sub==2 or k in [4,5,7,8] and m==7)]:self.form.setRowVisible(self.controls[key],on)
