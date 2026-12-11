"""Native controls, comparison and export for ESP32-generated indexed artwork."""
from dataclasses import asdict
import hashlib,json,secrets,time
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor,QIcon,QPixmap
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QGridLayout,QComboBox,QSpinBox,QLineEdit,QLabel,QPushButton,QCheckBox,QScrollArea,QSplitter,QListWidget,QListWidgetItem,QFileDialog,QColorDialog,QMessageBox,QInputDialog,QProgressBar,QTabWidget)
from .studio import PixelConfig,CATEGORIES,SIZES,PALETTE_NAMES,indexed_image,export_image,export_sheet
from .studio_widgets import PixelCanvas,image_from_indices

from .runtime import data_root
FAVORITES=data_root()/'userdata/pixelforge/favorites'

class PixelForgePage(QWidget):
    def __init__(self,worker,request,online):
        super().__init__();self.worker=worker;self.request=request;self.online=online;self.sequence=0;self.pending=None;self.current=None;self.expected=None;self.custom=False;self.jobs={}
        self.palette_colors=[QColor.fromHsv(i*360//16,130,80+i*11) for i in range(16)]
        tabs=QTabWidget();outer=QVBoxLayout(self);outer.addWidget(tabs);legacy=QWidget();tabs.addTab(legacy,'Legacy · 33 algorithms');from .advanced_page import AdvancedPage;self.advanced_page=AdvancedPage(worker,request,online);tabs.addTab(self.advanced_page,'Advanced Generator');tabs.setCurrentIndex(1)
        self.tabs=tabs
        from .pixel_editor_page import PixelEditorPage
        self.editor_page=PixelEditorPage();tabs.addTab(self.editor_page,'Pixel Editor / Palette')
        from .pixel_design_page import PixelDesignPage
        self.design_page=PixelDesignPage();tabs.addTab(self.design_page,'Design Lab')
        self.design_page.apply_config.connect(self.apply_design)
        self.design_page.source_requested.connect(self.seed_design)
        self.design_page.render_configs.connect(self.render_designs)
        edit=QPushButton('Edit selected ESP32 image in Pixel Editor');self.advanced_page.form.addRow(edit)
        edit.clicked.connect(self.edit_advanced)
        root=QHBoxLayout(legacy);root.setContentsMargins(0,0,0,0);split=QSplitter();root.addWidget(split)
        controls=QWidget();form=QFormLayout(controls);self.category=QComboBox();self.category.addItems(CATEGORIES);form.addRow('Generation algorithm',self.category)
        self.width=QComboBox();self.width.addItems([str(v) for v in SIZES]);self.width.setCurrentText('32');form.addRow('Resolution',self.width)
        self.seed=QLineEdit('1');form.addRow('Numerical seed',self.seed);random=QPushButton('Random seed');random.clicked.connect(lambda:self.seed.setText(str(secrets.randbits(32))));form.addRow(random)
        self.palette=QComboBox();self.palette.addItems(PALETTE_NAMES+['Custom RGB']);self.palette.setCurrentIndex(1);self.palette.currentIndexChanged.connect(self.palette_changed);form.addRow('Palette',self.palette)
        self.colors=self.spin(2,16,16);form.addRow('Palette size',self.colors)
        palette_grid=QWidget();pg=QGridLayout(palette_grid);pg.setContentsMargins(0,0,0,0);self.palette_buttons=[]
        for i in range(16):
            b=QPushButton(str(i));b.setFixedSize(42,28);b.clicked.connect(lambda checked=False,index=i:self.edit_color(index));pg.addWidget(b,i//4,i%4);self.palette_buttons.append(b)
        form.addRow(palette_grid);self.refresh_palette()
        self.symmetry=QComboBox();self.symmetry.addItems(['None','Horizontal','Vertical','Both axes']);self.symmetry.setCurrentIndex(1);form.addRow('Symmetry',self.symmetry)
        self.noise=self.spin(0,100,30);self.variation=self.spin(0,100,50);self.shading=self.spin(0,100,65);self.density=self.spin(0,100,50);self.complexity=self.spin(1,16,4);self.detail=self.spin(0,16,5)
        for title,widget in [('Noise amount',self.noise),('Shape variation',self.variation),('Shading',self.shading),('Density',self.density),('Complexity / iterations',self.complexity),('Details / craters',self.detail)]:form.addRow(title,widget)
        self.outline=QCheckBox('Outline');self.outline.setChecked(True);form.addRow(self.outline);self.transparent=QCheckBox('Transparent background');self.transparent.setChecked(True);form.addRow(self.transparent)
        self.generate_button=QPushButton('Generate on ESP32');self.generate_button.setObjectName('primary');self.generate_button.clicked.connect(self.generate);form.addRow(self.generate_button)
        self.batch_count=self.spin(1,100,4);form.addRow('Batch images',self.batch_count);self.cycle_categories=QCheckBox('Cycle algorithms');self.cycle_sizes=QCheckBox('Cycle resolutions');form.addRow(self.cycle_categories);form.addRow(self.cycle_sizes)
        batch=QPushButton('Generate batch on ESP32');batch.clicked.connect(self.batch);form.addRow(batch)
        cancel=QPushButton('Cancel active job');cancel.clicked.connect(lambda:getattr(self.worker,'cancel_current',lambda:None)());form.addRow(cancel)
        stop=QPushButton('Stop PixelForge / release memory');stop.clicked.connect(self.stop);form.addRow(stop)
        self.zoom=self.spin(1,64,8);self.zoom.valueChanged.connect(lambda n:(self.canvas.set_zoom(n),self.compare.set_zoom(n)));form.addRow('Pixel zoom',self.zoom)
        grid=QCheckBox('Grid overlay');grid.toggled.connect(self.grid);form.addRow(grid)
        self.path=QLineEdit('/pixelforge-image.pxi');form.addRow('FileVault path',self.path);save=QPushButton('Save selected indexed image');save.setToolTip('Regenerate the selected parameters on the ESP32, verify the original pixel hash, then save through FileVault');save.clicked.connect(self.save_current);form.addRow(save)
        for title,action in [('Export PNG + metadata','png'),('Export indexed bytes','indexed'),('Export selected sprite sheet','sheet'),('Export terrain tile','tile'),('Export metadata JSON','metadata')]:
            button=QPushButton(title);button.clicked.connect(lambda checked=False,a=action:self.export(a));form.addRow(button)
        favorite=QPushButton('Favorite locally');favorite.clicked.connect(self.favorite);form.addRow(favorite);load_favorite=QPushButton('Reproduce local favorite');load_favorite.clicked.connect(self.load_favorite);form.addRow(load_favorite)
        reproduce=QPushButton('Reproduce selected parameters');reproduce.clicked.connect(self.reproduce);form.addRow(reproduce)
        note=QLabel('Device procedural algorithms, not a trained generative model. Controls apply where relevant to the selected algorithm. PNG and sheets are encoded locally from verified device indices.');note.setWordWrap(True);form.addRow(note)
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(controls);scroll.setMinimumWidth(280);scroll.setMaximumWidth(350);split.addWidget(scroll)
        body=QWidget();layout=QVBoxLayout(body);layout.setContentsMargins(8,0,0,0);self.metrics=QLabel('Choose an algorithm and generate on the physical ESP32');self.metrics.setWordWrap(True);layout.addWidget(self.metrics)
        row=QHBoxLayout();self.canvas=PixelCanvas();self.compare=PixelCanvas();row.addWidget(self.canvas);row.addWidget(self.compare);layout.addLayout(row,4)
        self.progress=QProgressBar();self.progress.setRange(0,100);self.progress.setValue(0);layout.addWidget(self.progress)
        self.history=QListWidget();self.history.setSelectionMode(QListWidget.ExtendedSelection);self.history.setViewMode(QListWidget.IconMode);self.history.setMaximumHeight(135);self.history.setIconSize(__import__('PySide6.QtCore',fromlist=['QSize']).QSize(64,64));self.history.itemSelectionChanged.connect(self.selection);layout.addWidget(QLabel('Device generation history · select two items to compare · newest 32 retained'));layout.addWidget(self.history)
        self.info=QLabel('No device-generated image yet');self.info.setWordWrap(True);layout.addWidget(self.info);split.addWidget(body);split.setStretchFactor(1,1)
        if hasattr(worker,'studio_result'):
            worker.studio_result.connect(self.result);worker.studio_progress.connect(self.update_progress);worker.studio_done.connect(self.done)
    def apply_design(self,config):
        from .advanced import AdvancedConfig
        try:
            candidate=AdvancedConfig(**config);candidate.wire();self.advanced_page.apply_config(candidate);self.tabs.setCurrentWidget(self.advanced_page)
        except (ValueError,TypeError) as error:self.design_page.notice.setText(str(error))

    def seed_design(self):
        try:self.design_page.seed_from_config(self.advanced_page.config())
        except (ValueError,TypeError) as error:self.design_page.notice.setText(str(error))

    def render_designs(self,configs):
        self.tabs.setCurrentWidget(self.advanced_page);self.advanced_page.job('advanced_collection',{'configs':configs})

    def edit_advanced(self):
        frame=self.advanced_page.current
        if frame is None:self.advanced_page.notice.setText('Generate or select an ESP32 image first');return
        if self.editor_page.set_frame(frame):self.tabs.setCurrentWidget(self.editor_page)

    @staticmethod
    def spin(low,high,value):
        widget=QSpinBox();widget.setRange(low,high);widget.setValue(value);return widget
    def config(self):
        return PixelConfig(self.category.currentIndex(),int(self.width.currentText()),int(self.seed.text()),self.colors.value(),min(self.palette.currentIndex(),5) if self.palette.currentIndex()<6 else 0,self.symmetry.currentIndex(),self.noise.value(),self.variation.value(),int(self.outline.isChecked()),self.shading.value(),self.density.value(),self.complexity.value(),self.detail.value(),int(self.transparent.isChecked()))
    def custom_palette(self):return ''.join(c.name()[1:] for c in self.palette_colors[:self.colors.value()]) if self.palette.currentIndex()==6 else '-'
    def refresh_palette(self):
        for color,button in zip(self.palette_colors,self.palette_buttons):button.setStyleSheet('background:'+color.name()+';color:'+('#ffffff' if color.lightness()<140 else '#101822')+';padding:0;border-radius:3px;')
    def edit_color(self,index):
        color=QColorDialog.getColor(self.palette_colors[index],self,f'Palette index {index}')
        if color.isValid():self.palette_colors[index]=color;self.palette.setCurrentIndex(6);self.refresh_palette()
    def palette_changed(self,index):self.custom=index==6
    def job(self,operation,args=None):
        if not self.online():self.info.setText('Connect the physical ESP32 first');return
        self.sequence+=1;job=2000000+self.sequence;self.pending=job
        self.jobs[job]=(operation,args or {})
        if self.worker.submit(('studio',{'job':job,'operation':operation,'args':args or {}})) is False:self.pending=None;self.info.setText('Worker queue full');return
        self.info.setText(operation.replace('_',' ')+' · device work queued');return job
    def generate(self):
        try:config=self.config();config.wire();palette=self.custom_palette()
        except Exception as exc:self.info.setText(str(exc));return
        self.job('pixel_generate',{'config':asdict(config),'custom_palette':palette})
    def batch(self):
        try:config=self.config();config.wire();palette=self.custom_palette()
        except Exception as exc:self.info.setText(str(exc));return
        self.job('pixel_batch',{'config':asdict(config),'custom_palette':palette,'count':self.batch_count.value(),'cycle_categories':self.cycle_categories.isChecked(),'cycle_sizes':self.cycle_sizes.isChecked()})
    def stop(self):
        if hasattr(self.worker,'cancel_current'):self.worker.cancel_current()
        self.request('STOP pixelforge')
    def grid(self,value):
        self.canvas.grid=value;self.compare.grid=value;self.canvas.viewport().update();self.compare.viewport().update()
    def add_frame(self,frame):
        self.current=frame;image=image_from_indices(frame['pixels'],frame['palette'],frame['metadata']['parameters']['width'],bool(frame['metadata']['parameters']['transparent']));self.canvas.set_image(image)
        item=QListWidgetItem(QIcon(QPixmap.fromImage(image)),str(frame['metadata']['parameters']['seed']));item.setData(Qt.UserRole,frame);self.history.addItem(item)
        while self.history.count()>32:self.history.takeItem(0)
        self.history.setCurrentItem(item);self.history.scrollToItem(item)
        p=frame['metadata']['parameters'];stats=frame['metadata']['device_status']
        self.metrics.setText(f"{CATEGORIES[p['category']]} · {p['width']} × {p['width']} · seed {p['seed']}\nDevice generation {stats['generation_us']/1000:.2f} ms · algorithm work {stats['work_us']/1000:.2f} ms · transfer {frame['metadata']['transfer_seconds']:.3f} s\nIndexed buffer {len(frame['pixels']):,} B · arena {stats['arena_bytes']:,} B · sampled min heap {stats['heap_min']:,} B · CRC {frame['metadata']['crc32']:08x}")
        self.palette_colors[:p['colors']]=[QColor(frame['palette'][i],frame['palette'][i+1],frame['palette'][i+2]) for i in range(0,len(frame['palette']),3)];self.refresh_palette()
        if self.expected:self.info.setText('Reproduction '+('matched device pixels' if self.expected==frame['metadata']['sha256'] else 'differs; check firmware/parameters'));self.expected=None
        else:self.info.setText('Verified ESP32-generated indexed pixels · SHA-256 '+frame['metadata']['sha256'][:16])
    def result(self,operation,payload):
        if operation in ['pixel_generate','pixel_item']:self.add_frame(payload['value'])
        elif operation=='pixel_save':self.info.setText('Device image verified and committed to '+payload['value']['path'])
        elif operation=='pixel_batch':self.info.setText(f"Batch complete: {len(payload['value']['images'])} device images")
    def done(self,data):
        if not data['operation'].startswith('pixel_'):return
        if self.pending==data['job']:self.pending=None
        operation,args=self.jobs.pop(data['job'],(None,{}))
        if operation=='pixel_save' and data['status'].startswith('E_EXISTS'):
            if QMessageBox.question(self,'Replace saved image?',f"Replace {args['path']}? The old file remains until the new save verifies.")==QMessageBox.Yes:self.job(operation,{**args,'replace':True})
        if data['status']!='Complete':self.info.setText(data['status'])
    def update_progress(self,data):
        if data.get('kind') not in ['pixel','batch']:return
        total=max(1,data.get('total',1));self.progress.setValue(int(data.get('done',0)*100/total));self.progress.setFormat(data.get('kind','work')+' / '+data.get('stage','work')+' · %p%')
    def selection(self):
        items=self.history.selectedItems()
        for canvas,item in zip([self.canvas,self.compare],items[-2:] if len(items)>1 else items):
            frame=item.data(Qt.UserRole);p=frame['metadata']['parameters'];canvas.set_image(image_from_indices(frame['pixels'],frame['palette'],p['width'],bool(p['transparent'])))
        if items:self.current=items[-1].data(Qt.UserRole)
        if self.current:
            p=self.current['metadata']['parameters'];s=self.current['metadata']['device_status']
            self.metrics.setText(f"Cached ESP32 frame · {CATEGORIES[p['category']]} · {p['width']} × {p['width']} · seed {p['seed']}\nGeneration {s['generation_us']/1000:.2f} ms · transfer {self.current['metadata']['transfer_seconds']:.3f} s · captured minimum heap {s['heap_min']:,} B")
    def save_current(self):
        if not self.current:return
        metadata=self.current['metadata'];self.job('pixel_save',{'path':self.path.text(),'config':metadata['parameters'],'custom_palette':self.current['palette'].hex(),'expected_sha':metadata['sha256']})
    def reproduce(self):
        if not self.current:return
        meta=self.current['metadata'];self.expected=meta['sha256'];self.job('pixel_generate',{'config':meta['parameters'],'custom_palette':self.current['palette'].hex()})
    def export(self,kind):
        if not self.current:return
        if kind=='tile' and self.current['metadata']['parameters']['category'] not in range(10,17):self.info.setText('Select a generated terrain texture first');return
        suffix='JSON (*.json)' if kind=='metadata' else 'Indexed bytes (*.idx)' if kind=='indexed' else 'PNG (*.png)'
        path,_=QFileDialog.getSaveFileName(self,'Export device-generated artwork','',suffix)
        if not path:return
        try:
            target=Path(path)
            if kind=='sheet':export_sheet([i.data(Qt.UserRole) for i in self.history.selectedItems()] or [self.current],target)
            elif kind=='metadata':target.write_text(json.dumps(self.current['metadata'],indent=2),encoding='utf-8')
            elif kind=='indexed':target.write_bytes(self.current['pixels']);target.with_suffix('.json').write_text(json.dumps(self.current['metadata'],indent=2),encoding='utf-8')
            else:export_image(self.current,target)
            self.info.setText('Exported '+str(target))
        except Exception as exc:self.info.setText(str(exc))
    def favorite(self):
        if not self.current:return
        FAVORITES.mkdir(parents=True,exist_ok=True);name=self.current['metadata']['sha256'][:24];path=FAVORITES/(name+'.png')
        if not path.exists() and len(list(FAVORITES.glob('*.json')))>=64:self.info.setText('Local favorites limit is 64; manage the favorites folder before adding more');return
        export_image(self.current,path);self.info.setText('Favorite saved locally: '+name)
    def load_favorite(self):
        files=sorted(FAVORITES.glob('*.json'))
        if not files:self.info.setText('No local favorites yet');return
        name,ok=QInputDialog.getItem(self,'Reproduce favorite','Device metadata:',[p.stem for p in files],editable=False)
        if not ok:return
        try:
            meta=json.loads((FAVORITES/(name+'.json')).read_text(encoding='utf-8'));PixelConfig(**meta['parameters']).wire();self.expected=meta['sha256'];self.job('pixel_generate',{'config':meta['parameters'],'custom_palette':meta['device_status']['palette']})
        except Exception as exc:self.info.setText(str(exc))
    def set_online(self,online):
        self.advanced_page.set_online(online)
        self.generate_button.setEnabled(online)
        self.progress.setValue(0)
        self.progress.setFormat('Idle · connected' if online else 'Offline · no active generation')
        if online:self.info.setText('Connected · cached history remains available; generate on the ESP32 for a new image')
        else:self.pending=None;self.jobs.clear();self.info.setText('Offline · history is cached device artwork; generation and device saves require connection')
