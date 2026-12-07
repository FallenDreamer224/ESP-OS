"""BioSim configuration, device snapshots, organism inspection and exports."""
from collections import deque
from dataclasses import asdict
import csv,json,secrets,time
from PySide6.QtCore import Qt,QTimer
from PySide6.QtGui import QColor,QImage
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QComboBox,QSpinBox,QDoubleSpinBox,QLineEdit,QLabel,QPushButton,QCheckBox,QPlainTextEdit,QScrollArea,QSplitter,QTabWidget,QFileDialog,QMessageBox)
from .studio import BioConfig,ENVIRONMENTS
from .studio_widgets import PixelCanvas,HistoryPlot

class BioSimPage(QWidget):
    def __init__(self,worker,request,online):
        super().__init__();self.worker=worker;self.request=request;self.online=online;self.pending=None;self.sequence=0;self.app_active=False;self.current=None;self.history=deque(maxlen=240);self.last_frame_time=0;self.jobs={}
        root=QHBoxLayout(self);root.setContentsMargins(0,0,0,0);split=QSplitter();root.addWidget(split)
        controls=QWidget();form=QFormLayout(controls);self.width=QComboBox();self.width.addItems(['16','32','64','96','128']);self.width.setCurrentText('32');form.addRow('World dimensions',self.width)
        self.capacity=self.spin(16,1024,128);self.initial=self.spin(0,1024,32);form.addRow('Population limit',self.capacity);form.addRow('Initial organisms',self.initial)
        self.policy=QComboBox();self.policy.addItems(['Rule-based (default)','Experimental neural 8-4-4']);form.addRow('Organism policy',self.policy)
        inspect_genome=QPushButton('Inspect selected neural genotype');inspect_genome.clicked.connect(self.inspect_genome);form.addRow(inspect_genome)
        self.seed=QLineEdit('1');form.addRow('Numerical seed',self.seed);random=QPushButton('Random seed');random.clicked.connect(lambda:self.seed.setText(str(secrets.randbits(32))));form.addRow(random)
        self.environment=QComboBox();self.environment.addItems(ENVIRONMENTS);form.addRow('Environment',self.environment)
        self.mutation=self.spin(0,1000,60);self.regeneration=self.spin(0,64,8);self.food=self.spin(0,15,8);self.hazards=self.spin(0,100,4)
        for label,widget in [('Mutation / 1000 births',self.mutation),('Regeneration effort',self.regeneration),('Initial resource level',self.food),('Hazard percentage',self.hazards)]:form.addRow(label,widget)
        self.rate=self.spin(1,200,20);form.addRow('Requested ticks/s',self.rate)
        self.new_button=QPushButton('Create seeded world');self.new_button.clicked.connect(self.new_world);form.addRow(self.new_button)
        self.run_button=QPushButton('Run');self.run_button.clicked.connect(lambda:self.control('run',self.rate.value()));form.addRow(self.run_button)
        pause=QPushButton('Pause');pause.clicked.connect(lambda:self.control('pause'));form.addRow(pause)
        self.step_button=QPushButton('Single step');self.step_button.clicked.connect(lambda:self.control('step',1));form.addRow(self.step_button)
        reset=QPushButton('Reset to seed');reset.clicked.connect(self.reset_world);form.addRow(reset)
        stop=QPushButton('Stop BioSim / release memory');stop.clicked.connect(self.stop);form.addRow(stop)
        self.refresh_rate=QDoubleSpinBox();self.refresh_rate.setRange(.1,5);self.refresh_rate.setValue(1);self.refresh_rate.setSuffix(' Hz');form.addRow('Requested view refresh',self.refresh_rate)
        self.zoom=self.spin(1,64,8);self.zoom.valueChanged.connect(lambda v:self.canvas.set_zoom(v));form.addRow('Pixel zoom',self.zoom)
        self.layers={}
        for name in ['Organisms','Resources','Terrain','Hazards','Lineages']:
            box=QCheckBox(name);box.setChecked(True);box.toggled.connect(self.render_current);form.addRow(box);self.layers[name]=box
        grid=QCheckBox('Grid overlay');grid.toggled.connect(lambda value:(setattr(self.canvas,'grid',value),self.canvas.viewport().update()));form.addRow(grid)
        self.path=QLineEdit('/biosim-state.bsv');form.addRow('FileVault path',self.path)
        for title,op,args in [('Save complete state','bio_save',{'kind':'state'}),('Save configuration','bio_save',{'kind':'config'}),('Load state/configuration','bio_load',{})]:
            button=QPushButton(title);button.clicked.connect(lambda checked=False,o=op,a=args:self.save_load(o,a));form.addRow(button)
        export=QPushButton('Export statistics and organisms');export.clicked.connect(self.export);form.addRow(export)
        note=QLabel('Device simulation, simplified energy ecology. No biological realism claim. Saves pause the world. Drag to pan; wheel to zoom.');note.setWordWrap(True);form.addRow(note)
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(controls);scroll.setMinimumWidth(265);scroll.setMaximumWidth(340);split.addWidget(scroll)
        content=QWidget();layout=QVBoxLayout(content);layout.setContentsMargins(8,0,0,0);self.metrics=QLabel('Connect and create a world on the ESP32');self.metrics.setWordWrap(True);layout.addWidget(self.metrics)
        self.canvas=PixelCanvas();self.canvas.cell_selected.connect(self.select);layout.addWidget(self.canvas,4)
        tabs=QTabWidget();self.plot=HistoryPlot();tabs.addTab(self.plot,'Population / cumulative births / deaths');self.inspector=QPlainTextEdit();self.inspector.setReadOnly(True);self.inspector.setMaximumBlockCount(100);tabs.addTab(self.inspector,'Organism / traits');self.traits=QPlainTextEdit();self.traits.setReadOnly(True);tabs.addTab(self.traits,'Trait distributions');tabs.setMaximumHeight(170);layout.addWidget(tabs)
        self.info=QLabel('No simulation statistics are synthesized by the desktop.');self.info.setWordWrap(True);layout.addWidget(self.info);split.addWidget(content);split.setStretchFactor(1,1)
        if hasattr(worker,'studio_result'):
            worker.studio_result.connect(self.result);worker.studio_done.connect(self.done)
        self.timer=QTimer(self);self.timer.timeout.connect(self.poll);self.timer.start(100)
    @staticmethod
    def spin(minimum,maximum,value):
        spin=QSpinBox();spin.setRange(minimum,maximum);spin.setValue(value);return spin
    def config(self):return BioConfig(int(self.width.currentText()),self.capacity.value(),self.initial.value(),int(self.seed.text()),self.environment.currentIndex(),self.mutation.value(),self.regeneration.value(),self.food.value(),self.hazards.value(),self.rate.value())
    def job(self,operation,args=None):
        if not self.online():self.info.setText('Connect a physical ESP32 first');return
        self.sequence+=1;job=1000000+self.sequence;self.pending=job
        self.jobs[job]=(operation,args or {})
        if self.worker.submit(('studio',{'job':job,'operation':operation,'args':args or {}})) is False:self.pending=None;self.info.setText('Worker queue full');return
        self.info.setText(operation.replace('_',' ')+' · waiting for device');return job
    def new_world(self,checked=False,confirm=True):
        try:
            config=self.config();config.wire()
            if self.policy.currentIndex() and config.capacity>256:raise ValueError('Neural mode population limit is 256; reduce the pool before creating a world')
        except Exception as exc:self.info.setText(str(exc));return
        if confirm and self.current and QMessageBox.question(self,'Create new world?','Replace the current in-memory simulation? Save it first if needed.')!=QMessageBox.Yes:return
        self.worker.cancel_current() if hasattr(self.worker,'cancel_current') else None
        self.history.clear();self.plot.values.clear();self.job('bio_new',{'config':asdict(config),'neural':bool(self.policy.currentIndex())})
    def control(self,action,value=None):
        if hasattr(self.worker,'cancel_current'):self.worker.cancel_current()
        self.job('bio_control',{'action':action,'value':value})
    def reset_world(self):
        if QMessageBox.question(self,'Reset world?','Discard the current in-memory state and regenerate its seed?')==QMessageBox.Yes:self.control('reset')
    def stop(self):
        if hasattr(self.worker,'cancel_current'):self.worker.cancel_current()
        self.request('STOP biosim')
    def save_load(self,operation,extra):
        if operation=='bio_load' and self.current and QMessageBox.question(self,'Load saved world?','Replace the current in-memory simulation with the validated saved state?')!=QMessageBox.Yes:return
        self.job(operation,{'path':self.path.text(),**extra})
    def poll(self):
        if self.online() and self.app_active and self.isVisible() and self.pending is None and time.monotonic()-self.last_frame_time>=1/self.refresh_rate.value():
            self.last_frame_time=time.monotonic();self.job('bio_frame')
    def result(self,operation,payload):
        if not operation.startswith('bio_'):return
        value=payload['value']
        if operation=='bio_genome':self.inspector.setPlainText(json.dumps(value,indent=2));return
        if operation=='bio_inspect':self.inspector.setPlainText(json.dumps(value,indent=2));return
        if operation=='bio_save':self.info.setText('Verified save committed: '+value['path']);return
        if 'stats' not in value:return
        self.current=value;stats=value['stats'];self.policy.setCurrentIndex(int(stats.get('neural',False)));self.render_current()
        population=stats['population'];average_energy=stats['energy_sum']/max(1,population);average_age=stats['age_sum']/max(1,population)
        view=value.get('view');transfer=view['transfer_seconds'] if view else 0
        rate=f"{stats['tps_milli']/1000:.2f} ticks/s" if stats['running'] and stats['tps_milli'] else 'warming up' if stats['running'] else 'paused / manual steps'
        self.metrics.setText(f"Tick {stats['tick']:,} · population {population}/{stats['capacity']} · generation {stats['generation']} · {'RUNNING' if stats['running'] else 'PAUSED'}\nBirths {stats['births']} · deaths {stats['deaths']} · mutations {stats['mutations']} · extinction events {stats['extinctions']} · resources {stats['resources']}\nAverage energy {average_energy:.1f} · age {average_age:.1f} · device auto rate: {rate} · desktop redraws {self.canvas.redraw_rate:.1f}/s\nTick median/worst {stats['median_us']}/{stats['worst_us']} µs · arena {stats['arena_bytes']:,} B · heap {stats['heap']:,} B · view {transfer:.3f} s")
        if stats.get('neural'):self.metrics.setText(self.metrics.text()+f"\nNeural 8-4-4 · {stats['genome_bytes']} B/genome · {stats['policy_evaluations']:,} evaluations · {stats['gene_mutations']} neural mutations")
        self.plot.append((population,stats['births'],stats['deaths']));self.history.append({'host_time':time.time(),**stats})
        self.traits.setPlainText('Metabolism bins (1–4): '+str(stats['metabolism'])+'\nGenome high-nibble distribution:\n'+str(stats['genomes'])+'\nMutation events / births: '+str(stats['mutations'])+' / '+str(stats['births']))
        if view:
            from collections import Counter
            lineages=Counter(o['lineage'] for o in view['organisms'])
            self.traits.appendPlainText('\nRoot lineage population counts (current device snapshot):\n'+str(lineages.most_common(32))+('\nAdditional roots: '+str(len(lineages)-32) if len(lineages)>32 else ''))
        self.info.setText('ESP32 snapshot '+(value.get('view') or {}).get('metadata',{}).get('mode','cached')+' · view refresh and simulation rate are independent')
    def done(self,data):
        if not data['operation'].startswith('bio_'):return
        if self.pending==data['job']:self.pending=None
        operation,args=self.jobs.pop(data['job'],(None,{}))
        if operation=='bio_save' and data['status'].startswith('E_EXISTS'):
            if QMessageBox.question(self,'Replace saved simulation?',f"Replace {args['path']}? The old file remains until the new save verifies.")==QMessageBox.Yes:self.job(operation,{**args,'replace':True})
        if data['status']!='Complete':self.info.setText(data['status'])
    def render_current(self,*args):
        if not self.current or not self.current.get('view'):return
        view=self.current['view'];w=view['metadata']['width'];grid=view['grid'];pixels=bytearray(w*w*4)
        for i,value in enumerate(grid):
            terrain=value>>4;food=value&15;r,g,b=20,29,37
            if self.layers['Resources'].isChecked():g+=food*9;r+=food*2
            if self.layers['Terrain'].isChecked() and terrain in [1,2]:r,g,b=(85,94,108) if terrain==1 else (28,74,116)
            if self.layers['Hazards'].isChecked() and terrain==3:r,g,b=145,44+food*3,51
            pixels[i*4:i*4+4]=bytes((b,g,r,255))
        if self.layers['Organisms'].isChecked():
            for organism in view['organisms']:
                color=QColor.fromHsv((organism['lineage']*47)%360,140,255) if self.layers['Lineages'].isChecked() else QColor('#f4e8bf')
                i=organism['cell']*4;pixels[i:i+4]=bytes((color.blue(),color.green(),color.red(),255))
        image=QImage(bytes(pixels),w,w,w*4,QImage.Format_ARGB32).copy();self.canvas.set_image(image)
    def select(self,x,y):
        self.canvas.selected=(x,y);self.canvas.viewport().update()
        if self.current and self.current.get('view'):
            for o in self.current['view']['organisms']:
                if o['x']==x and o['y']==y:self.job('bio_inspect',{'id':o['id']});return
        self.inspector.setPlainText(f'Cell ({x}, {y}) has no organism in the displayed snapshot.')
    def inspect_genome(self):
        try:oid=json.loads(self.inspector.toPlainText())['id'];self.job('bio_genome',{'id':oid})
        except Exception:self.info.setText('Select an organism and inspect it before requesting its neural genotype')
    def export(self):
        if not self.current:return
        path,_=QFileDialog.getSaveFileName(self,'Export BioSim statistics','','JSON (*.json)')
        if not path:return
        from pathlib import Path
        target=Path(path);target.write_text(json.dumps({'format':'esp-os-biosim-statistics','history':list(self.history),'organisms':(self.current.get('view') or {}).get('organisms',[])},indent=2),encoding='utf-8')
        records=(self.current.get('view') or {}).get('organisms',[])
        if records:
            with target.with_suffix('.csv').open('w',newline='',encoding='utf-8') as out:
                writer=csv.DictWriter(out,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)
        self.info.setText('Exported actual sampled statistics and organism snapshot')
    def set_online(self,online):
        if not online:self.pending=None;self.jobs.clear();self.metrics.setText('Offline · cached world image; no live simulation measurements');self.info.setText('Reconnect to obtain new device data')
    def update_lifecycle(self,active):
        self.app_active=active
        if not active:self.metrics.setText('BioSim stopped · cached world image; create or load a world for live measurements')
