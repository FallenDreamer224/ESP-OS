"""Native Neural Lab: local NumPy work and explicitly separate physical ESP32 jobs."""
import hashlib,json,threading,time
from pathlib import Path
import numpy as np
from PySide6.QtCore import Qt,QThread,Signal
from PySide6.QtGui import QColor,QPainter,QPen
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QPushButton,QComboBox,QSpinBox,QDoubleSpinBox,QLineEdit,QTableWidget,QTableWidgetItem,QTabWidget,QPlainTextEdit,QCheckBox,QFileDialog,QMessageBox,QInputDialog,QScrollArea,QSplitter,QSlider,QGridLayout,QHeaderView)
from .neural_model import Model,create_model,MODES,ACTIVATIONS
from .neural_training import dataset,import_dataset,split_data,train,metrics
from .studio_widgets import HistoryPlot,PixelCanvas,image_from_indices

from .runtime import data_root
LOCAL=data_root()/'userdata/neural/models'

class NetworkDiagram(QWidget):
    def __init__(self):super().__init__();self.topology=[2,8,2];self.setMinimumHeight(150)
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);p.fillRect(self.rect(),QColor('#111a27'));nodes=[]
        for layer,n in enumerate(self.topology):
            x=35+(self.width()-70)*layer/max(1,len(self.topology)-1);ys=[35+(self.height()-75)*(i+.5)/min(n,8) for i in range(min(n,8))];nodes.append((x,ys));p.setPen(QColor('#a4b8cf'));p.drawText(int(x)-20,20,str(n)+' units')
        p.setPen(QPen(QColor('#304d5c'),1))
        for (x,ys),(nx,nys) in zip(nodes,nodes[1:]):
            for y in ys:
                for ny in nys:p.drawLine(int(x),int(y),int(nx),int(ny))
        p.setBrush(QColor('#62e6bd'));p.setPen(Qt.NoPen)
        for x,ys in nodes:
            for y in ys:p.drawEllipse(int(x)-4,int(y)-4,8,8)

class LocalJob(QThread):
    result=Signal(str,object);progress=Signal(dict);failed=Signal(str)
    def __init__(self,kind,work):super().__init__();self.kind=kind;self.work=work;self.cancel_event=threading.Event()
    def run(self):
        try:self.result.emit(self.kind,self.work(self.cancel_event.is_set,self.progress.emit))
        except Exception as ex:self.failed.emit(str(ex))

class NeuralLabPage(QWidget):
    def __init__(self,worker,online):
        super().__init__();self.worker=worker;self.online=online;self.sequence=0;self.local_job=None;self.data=dataset('XOR');self.fp=None;self.model=None;self.current_file=None;self.training_result=None;self.pending={};self.last_device=None
        root=QVBoxLayout(self);self.banner=QLabel('Training/reference: Windows NumPy. Physical execution: ESP32. No automatic inference fallback.');self.banner.setWordWrap(True);root.addWidget(self.banner)
        self.tabs=QTabWidget();root.addWidget(self.tabs);self.info=QLabel('Create a model or load a demonstration');self.info.setWordWrap(True);root.addWidget(self.info)
        self.designer();self.datasets();self.training();self.deployment();self.inference();self.library_page()
        for index in range(self.tabs.count()):
            content=self.tabs.widget(index);title=self.tabs.tabText(index);self.tabs.removeTab(index);scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(content);self.tabs.insertTab(index,scroll,title)
        self.tabs.setCurrentIndex(0);self.load_demo()
        if hasattr(worker,'studio_result'):
            worker.studio_result.connect(self.device_result);worker.studio_done.connect(self.device_done);worker.studio_progress.connect(self.device_progress)
    @staticmethod
    def spin(lo,hi,value):w=QSpinBox();w.setRange(lo,hi);w.setValue(value);return w
    @staticmethod
    def decimal(lo,hi,value,places=5):w=QDoubleSpinBox();w.setDecimals(places);w.setRange(lo,hi);w.setValue(value);return w
    def button(self,layout,text,fn):b=QPushButton(text);b.clicked.connect(fn);layout.addWidget(b);return b
    def designer(self):
        page=QWidget();l=QVBoxLayout(page);form=QFormLayout();l.addLayout(form);self.name=QLineEdit('xor');self.inputs=self.spin(1,64,2);self.outputs=self.spin(1,64,2);form.addRow('Model identifier',self.name);form.addRow('Input count',self.inputs);form.addRow('Output count',self.outputs)
        self.layers=QTableWidget(0,2);self.layers.setHorizontalHeaderLabels(['Hidden neurons','Activation']);self.layers.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch);self.layers.verticalHeader().setDefaultSectionSize(48);self.layers.setMaximumHeight(170);l.addWidget(self.layers);row=QHBoxLayout();l.addLayout(row);self.button(row,'Add hidden layer',lambda:self.add_layer());self.button(row,'Remove selected hidden layer',self.remove_layer)
        self.output_activation=QComboBox();self.output_activation.addItems(ACTIVATIONS);form.addRow('Output activation',self.output_activation);self.button(l,'Apply network / initialize weights',self.build);self.diagram=NetworkDiagram();l.addWidget(self.diagram);self.estimate=QLabel();self.estimate.setWordWrap(True);l.addWidget(self.estimate)
        row=QHBoxLayout();l.addLayout(row);self.button(row,'Import configuration',self.import_configuration);self.button(row,'Export configuration',self.export_configuration);self.button(row,'Duplicate current model',self.duplicate);l.addWidget(QLabel('Dense sequential only · ≤6 layers · ≤128 units/layer · ≤64 inputs/outputs · ≤20,000 parameters\nFP32: all listed activations. INT8/INT16: linear, ReLU, leaky ReLU. Admission is measured on device.'));self.tabs.addTab(page,'Network designer')
    def add_layer(self,n=8,activation='relu'):
        if self.layers.rowCount()>=5:self.info.setText('Maximum five hidden layers plus output');return
        row=self.layers.rowCount();self.layers.insertRow(row);self.layers.setCellWidget(row,0,self.spin(1,128,n if isinstance(n,int) and n else 8));a=QComboBox();a.addItems(ACTIVATIONS);a.setCurrentText(activation);self.layers.setCellWidget(row,1,a)
    def remove_layer(self):
        row=self.layers.currentRow()
        if row>=0:self.layers.removeRow(row)
    def build(self):
        try:
            top=[self.inputs.value()]+[self.layers.cellWidget(i,0).value() for i in range(self.layers.rowCount())]+[self.outputs.value()];acts=[self.layers.cellWidget(i,1).currentText() for i in range(self.layers.rowCount())]+[self.output_activation.currentText()];self.fp=create_model(top,acts,self.name.text(),self.seed.value() if hasattr(self,'seed') else 1);self.set_model(self.fp);self.info.setText('Initialized local FP32 model · not deployed')
        except Exception as ex:self.info.setText(str(ex))
    def set_model(self,m):
        m.validate();raw=m.encode();LOCAL.mkdir(parents=True,exist_ok=True);path=LOCAL/(hashlib.sha256(raw).hexdigest()[:24]+'.nn05')
        if not path.exists() and len(list(LOCAL.glob('*.nn05')))>=64:raise ValueError('Local model library limit 64; remove unused local models')
        path.write_bytes(raw);self.model=m;self.current_file=path;self.diagram.topology=m.topology;self.diagram.update();self.estimate.setText(f"{m.name} · {MODES[m.mode]} · topology {m.topology}\n{m.parameters:,} parameters · {m.macs:,} multiply-accumulates/inference · file {len(raw):,} B · arena {int.from_bytes(raw[16:20],'little'):,} B + task/manager/view costs\nCRC {int.from_bytes(raw[12:16],'little'):08x} · shape/operator validation passed locally; physical admission still required")
        self.local_status.setPlainText(json.dumps(m.configuration(),indent=2));self.refresh_library();self.manual.setText(','.join('0' for _ in range(m.topology[0])))
    def import_configuration(self):
        path,_=QFileDialog.getOpenFileName(self,'Import network configuration','','JSON (*.json)')
        if not path:return
        try:
            d=json.loads(Path(path).read_text());m=create_model(d['topology'],d['activations'],d['name']);self.apply_config(m);self.fp=m;self.set_model(m)
        except Exception as ex:self.info.setText(str(ex))
    def apply_config(self,m):
        self.name.setText(m.name);self.inputs.setValue(m.topology[0]);self.outputs.setValue(m.topology[-1]);self.layers.setRowCount(0)
        for n,a in zip(m.topology[1:-1],m.activations[:-1]):self.add_layer(n,ACTIVATIONS[a])
        self.output_activation.setCurrentIndex(m.activations[-1])
    def export_configuration(self):
        if not self.model:return
        path,_=QFileDialog.getSaveFileName(self,'Export network configuration','','JSON (*.json)')
        if path:Path(path).write_text(json.dumps(self.model.configuration(),indent=2))
    def duplicate(self):
        if not self.model:return
        m=Model.decode(self.model.encode());m.name=m.name[:25]+'-copy';self.set_model(m)
        self.fp=m if not m.mode else None
    def datasets(self):
        page=QWidget();l=QVBoxLayout(page);row=QHBoxLayout();self.demo=QComboBox();self.demo.addItems(['XOR','Geometry','Function','Patterns','Anomaly']);row.addWidget(self.demo);self.button(row,'Load demonstration',self.load_demo);l.addLayout(row)
        self.task=QComboBox();self.task.addItems(['classification','regression']);form=QFormLayout();form.addRow('Task / labels',self.task);self.input_columns=QLineEdit('0,1');self.target_columns=QLineEdit('2');form.addRow('CSV/NPY input column indices',self.input_columns);form.addRow('CSV/NPY target column indices',self.target_columns);self.val_fraction=self.decimal(.05,.4,.2,2);self.test_fraction=self.decimal(.05,.4,.2,2);form.addRow('Validation fraction',self.val_fraction);form.addRow('Test fraction',self.test_fraction);l.addLayout(form)
        row=QHBoxLayout();l.addLayout(row);self.button(row,'Import CSV / JSON / NumPy',self.import_data);self.button(row,'Export dataset JSON',self.export_data);self.data_info=QLabel();self.data_info.setWordWrap(True);l.addWidget(self.data_info);self.preview=QTableWidget();l.addWidget(self.preview);self.tabs.addTab(page,'Datasets')
    def load_demo(self):
        if not hasattr(self,'demo'):return
        self.data=dataset(self.demo.currentText(),71);top=self.data['topology'];m=create_model(top,['relu']*(len(top)-2)+['linear'],self.demo.currentText().lower(),11);self.task.setCurrentText(self.data['task']);self.interpret.setCurrentText(self.data['task']);self.apply_config(m);self.fp=m;self.set_model(m);self.refresh_data();self.info.setText('Synthetic local demonstration loaded · model is initialized, not trained or deployed')
    def refresh_data(self):
        x=self.data['x'];y=np.asarray(self.data['y']).reshape(len(x),-1);self.preview.setRowCount(min(80,len(x)));self.preview.setColumnCount(x.shape[1]+y.shape[1]);self.preview.setHorizontalHeaderLabels([f'x{i}' for i in range(x.shape[1])]+[f'target{i}' for i in range(y.shape[1])])
        for row in range(min(80,len(x))):
            for col,value in enumerate([*x[row],*y[row]]):self.preview.setItem(row,col,QTableWidgetItem(f'{value:.5g}'))
        self.data_info.setText(f"{self.data['name']} · {len(x)} rows · {x.shape[1]} inputs · {self.data['task']} · preview first {min(80,len(x))}\n{self.data.get('provenance','User-provided local dataset')}\nClassification labels: {(self.data.get('labels') or np.unique(y).tolist()) if self.data['task']=='classification' else 'regression targets'}")
    def import_data(self):
        path,_=QFileDialog.getOpenFileName(self,'Import bounded local dataset','','Datasets (*.csv *.json *.npy *.npz)')
        if not path:return
        try:self.data=import_dataset(path,[int(v) for v in self.input_columns.text().split(',')],[int(v) for v in self.target_columns.text().split(',')],self.task.currentText());self.task.setCurrentText(self.data['task']);self.interpret.setCurrentText(self.data['task']);self.refresh_data();self.info.setText('Dataset imported; align network dimensions before training')
        except Exception as ex:self.info.setText(str(ex))
    def export_data(self):
        path,_=QFileDialog.getSaveFileName(self,'Export dataset','','JSON (*.json)')
        if path:Path(path).write_text(json.dumps({**{k:v for k,v in self.data.items() if k not in ['x','y']},'x':self.data['x'].tolist(),'y':self.data['y'].tolist()},indent=2))
    def training(self):
        page=QWidget();l=QVBoxLayout(page);form=QFormLayout();self.epochs=self.spin(1,10000,350);self.learning=self.decimal(.000001,1,.01,6);self.batch=self.spin(1,1024,32);self.optimizer=QComboBox();self.optimizer.addItems(['Adam','SGD']);self.regularization=self.decimal(0,1,0);self.seed=self.spin(0,2147483647,17);self.normalize=QCheckBox('Fit normalization on training rows only');self.normalize.setChecked(True)
        for name,w in [('Epochs',self.epochs),('Learning rate',self.learning),('Mini-batch size',self.batch),('Optimizer',self.optimizer),('L2 coefficient',self.regularization),('Training/shuffle seed',self.seed)]:form.addRow(name,w)
        form.addRow(self.normalize);l.addLayout(form);self.train_button=self.button(l,'Train locally with NumPy',self.start_training);self.button(l,'Cancel local training / conversion',self.cancel_local);self.loss_plot=HistoryPlot(('Training loss','Validation loss'),minimum_scale=1e-12);l.addWidget(self.loss_plot);self.train_metrics=QPlainTextEdit();self.train_metrics.setReadOnly(True);l.addWidget(self.train_metrics);self.tabs.addTab(page,'Training')
    def local(self,kind,fn):
        if self.local_job and self.local_job.isRunning():self.info.setText('A local worker is active; cancel or wait');return
        job=LocalJob(kind,fn);self.local_job=job;job.result.connect(self.local_result);job.failed.connect(self.info.setText);job.progress.connect(self.training_progress);job.start();self.info.setText(kind+' · local worker running')
    def start_training(self):
        if not self.fp:self.info.setText('Initialize/import an FP32 model first');return
        m=Model.decode(self.fp.encode());data={**self.data,'x':self.data['x'].copy(),'y':self.data['y'].copy()};kwargs={'epochs':self.epochs.value(),'rate':self.learning.value(),'batch':self.batch.value(),'optimizer':self.optimizer.currentText(),'l2':self.regularization.value(),'seed':self.seed.value(),'normalize':self.normalize.isChecked(),'validation_fraction':self.val_fraction.value(),'test_fraction':self.test_fraction.value()};self.local('Training',lambda cancel,progress:train(m,data,cancel=cancel,progress=progress,**kwargs))
    def cancel_local(self):
        if self.local_job:self.local_job.cancel_event.set()
    def training_progress(self,d):
        if 'epoch' in d:self.loss_plot.append([d['train']['loss'],d['validation']['loss']]);self.train_metrics.setPlainText(json.dumps(d,indent=2))
    def local_result(self,kind,r):
        if kind=='Training':
            self.training_result={k:v for k,v in r.items() if k!='model'};self.fp=r['model'];self.set_model(self.fp);self.train_metrics.setPlainText(json.dumps({**{k:v for k,v in self.training_result.items() if k!='history'},'recorded_epochs':len(r['history']),'final_epoch':r['history'][-1] if r['history'] else None},indent=2));self.info.setText('Local training '+('cancelled; partial weights retained locally' if r['cancelled'] else 'complete; test metrics recorded'))
        elif kind=='Quantization':self.set_model(r['model']);self.local_status.setPlainText(json.dumps(r['metrics'],indent=2));self.info.setText('Converted locally; physical deployment/admission is still required')
        elif kind=='Boundary':self.boundary.set_image(image_from_indices(bytes(r),bytes.fromhex('17384662e6bd9279ca'),24));self.info.setText('Desktop reference boundary · 24×24 reference predictions; click to request a physical point')
        else:self.output.setPlainText(json.dumps(r,indent=2));self.info.setText('Desktop reference result · ESP32 was not used')
    def deployment(self):
        page=QWidget();l=QVBoxLayout(page);self.mode=QComboBox();self.mode.addItems(MODES);l.addWidget(self.mode);self.button(l,'Calibrate / convert selected arithmetic',self.convert);self.local_status=QPlainTextEdit();self.local_status.setReadOnly(True);l.addWidget(self.local_status);self.remote=QLineEdit('/neural-model.nn05');l.addWidget(QLabel('FileVault model destination / activation path'));l.addWidget(self.remote);self.deploy_button=self.button(l,'Upload, validate and activate on ESP32',self.deploy);self.button(l,'Activate stored FileVault path',lambda:self.job('neural_load',{'path':self.remote.text()}));self.button(l,'Unload active device model',lambda:self.job('neural_unload'));self.button(l,'Refresh actual device status',lambda:self.job('neural_status'));self.device_status=QPlainTextEdit();self.device_status.setReadOnly(True);l.addWidget(self.device_status);self.tabs.addTab(page,'Quantize / deploy')
    def convert(self):
        if not self.fp:self.info.setText('Initialize or import matching FP32 weights before training or calibration');return
        mode=self.mode.currentIndex()
        if not mode:self.set_model(self.fp);return
        m=Model.decode(self.fp.encode());tr,_,test=split_data(self.data,self.seed.value(),self.val_fraction.value(),self.test_fraction.value());task=self.data['task']
        def work(cancel,progress):
            if cancel():raise ValueError('Conversion cancelled')
            x=test[0][:128];y=test[1][:128];reference=m.batch(x);converted={k:m.quantized(k,tr[0][:128]) for k in [1,2]};comparisons=[]
            reference_metric=float(np.mean(reference.argmax(1)==y)) if task=='classification' else float(np.mean((reference-y)**2))
            for numeric,model in [(0,m),*converted.items()]:
                if cancel():raise ValueError('Conversion cancelled')
                output=reference if not numeric else model.batch(x);encoded=model.encode();row={'mode':MODES[numeric],'file_bytes':len(encoded),'arena_bytes':int.from_bytes(encoded[16:20],'little'),'max_output_deviation':float(np.max(np.abs(reference-output))),'mean_output_deviation':float(np.mean(np.abs(reference-output)))}
                if task=='classification':row['accuracy']=float(np.mean(output.argmax(1)==y));row['accuracy_change_vs_FP32']=row['accuracy']-reference_metric
                else:row['mse']=float(np.mean((output-y)**2));row['mse_change_vs_FP32']=row['mse']-reference_metric
                comparisons.append(row)
            return {'model':converted[mode],'metrics':{'selected':MODES[mode],'calibration_rows':min(128,len(tr[0])),'evaluation_rows':len(x),'modes':comparisons}}
        self.local('Quantization',work)
    def deploy(self,replace=False):
        if not self.current_file:return
        self.job('neural_deploy',{'local':str(self.current_file),'path':self.remote.text(),'replace':replace})
    def inference(self):
        page=QWidget();l=QVBoxLayout(page);self.execution=QComboBox();self.execution.addItems(['ESP32 physical inference','Desktop reference','Quantized reference comparison']);l.addWidget(self.execution);self.interpret=QComboBox();self.interpret.addItems(['classification','regression']);l.addWidget(QLabel('Interpret outputs (select explicitly for imported models)'));l.addWidget(self.interpret);self.task.currentTextChanged.connect(self.change_task);self.manual=QLineEdit('0,1');l.addWidget(QLabel('Numerical inputs, comma-separated'));l.addWidget(self.manual);row=QHBoxLayout();l.addLayout(row);self.button(row,'Dataset row',self.dataset_input);self.button(row,'Random vector',self.random_input);self.dataset_row=self.spin(0,19999,0);row.addWidget(self.dataset_row)
        sliderrow=QHBoxLayout();l.addLayout(sliderrow);self.sliders=[]
        for i in range(4):
            s=QSlider(Qt.Horizontal);s.setRange(-100,100);s.valueChanged.connect(self.slider_input);sliderrow.addWidget(s);self.sliders.append(s)
        self.pattern=[];grid=QGridLayout();l.addLayout(grid)
        for i in range(9):b=QCheckBox('1');b.toggled.connect(self.pattern_input);grid.addWidget(b,i//3,i%3);self.pattern.append(b)
        row=QHBoxLayout();l.addLayout(row);self.infer_button=self.button(row,'Execute selected mode',self.execute);self.button(row,'Physical batch: next 8 dataset rows',self.batch_infer);self.button(row,'Cancel physical job',lambda:self.worker.cancel_current());self.repeat=self.spin(1,10000,1);row.addWidget(self.repeat)
        self.output=QPlainTextEdit();self.output.setReadOnly(True);l.addWidget(self.output);self.boundary=PixelCanvas();self.boundary.setMinimumHeight(120);self.boundary.setMaximumHeight(180);self.boundary.cell_selected.connect(self.boundary_input);l.addWidget(self.boundary);self.button(l,'Plot desktop reference boundary (2D classification)',self.plot_boundary);self.tabs.addTab(page,'Inference / compare')
    def change_task(self,text):
        self.data['task']=text;self.interpret.setCurrentText(text)
    def dataset_input(self):
        row=self.dataset_row.value()%len(self.data['x']);self.manual.setText(','.join(format(float(v),'.9g') for v in self.data['x'][row]))
    def random_input(self):
        if self.model:self.manual.setText(','.join(format(float(v),'.8g') for v in np.random.default_rng().uniform(-1,1,self.model.topology[0])))
    def slider_input(self):
        if self.model and self.model.topology[0]<=4:self.manual.setText(','.join(str(s.value()/100) for s in self.sliders[:self.model.topology[0]]))
    def pattern_input(self):
        if self.model and self.model.topology[0]==9:self.manual.setText(','.join(str(int(b.isChecked())) for b in self.pattern))
    def execute(self):
        try:
            x=[float(v) for v in self.manual.text().split(',')];m=Model.decode(self.model.encode())
            if len(x)!=m.topology[0] or not np.all(np.isfinite(x)) or max(abs(v) for v in x)>1e6:raise ValueError('Invalid input dimensions/range')
            if self.execution.currentIndex()==0:self.job('neural_infer',{'model':str(self.current_file),'values':x,'repeat':self.repeat.value()})
            else:
                if self.execution.currentIndex()==2 and not m.mode:raise ValueError('Convert to INT8/INT16 first')
                self.local('Reference',lambda cancel,progress:{'origin':'Desktop quantized reference' if m.mode else 'Desktop FP32 reference','input':x,'output':m.predict(x).tolist(),'trace':[v.tolist() for v in m.raw_trace(x)]})
        except Exception as ex:self.info.setText(str(ex))
    def batch_infer(self):
        if self.current_file:self.job('neural_batch',{'model':str(self.current_file),'rows':self.data['x'][self.dataset_row.value()%len(self.data['x']):][:8].tolist()})
    def plot_boundary(self):
        if not self.model or self.data['task']!='classification' or self.model.topology[0]!=2 or self.model.topology[-1]<2:self.info.setText('Boundary needs a 2-input classification model');return
        m=Model.decode(self.model.encode())
        def work(cancel,progress):
            pixels=[]
            for y in range(24):
                if cancel():raise ValueError('Reference boundary cancelled')
                for x in range(24):pixels.append(int(np.argmax(m.predict([x/11.5-1,y/11.5-1])))%3)
            return pixels
        self.local('Boundary',work)
    def boundary_input(self,x,y):self.manual.setText(f'{x/11.5-1:.7g},{y/11.5-1:.7g}');self.execution.setCurrentIndex(0);self.execute()
    def library_page(self):
        page=QWidget();l=QVBoxLayout(page);self.library=QComboBox();l.addWidget(self.library);self.button(l,'Refresh local library',self.refresh_library);self.button(l,'Select local model',self.select_library);self.button(l,'Import supported model weights (.nn05)',self.import_model);self.button(l,'Export current model (.nn05)',self.export_model);self.button(l,'Delete selected local model',self.delete_model);self.button(l,'Enumerate device model files',lambda:self.job('neural_library',{'path':str(Path(self.remote.text()).parent).replace('\\','/')}));l.addWidget(QLabel('Local library: at most 64 versioned models. Device storage uses FileVault quotas/staging.\nLarge training datasets remain on Windows. Use FileVault for confirmed device-file deletion.'));self.tabs.addTab(page,'Model library')
    def refresh_library(self):
        self.library.clear()
        for p in sorted(LOCAL.glob('*.nn05')):
            try:m=Model.decode(p.read_bytes());self.library.addItem(m.name+' · '+MODES[m.mode],str(p))
            except ValueError:continue
    def select_library(self):
        path=self.library.currentData()
        if path:

            if Path(path).stat().st_size>65536:raise ValueError('NN05 model exceeds 64 KiB')
            m=Model.decode(Path(path).read_bytes());self.set_model(m);self.apply_config(m)
            self.fp=m if not m.mode else None
    def import_model(self):
        path,_=QFileDialog.getOpenFileName(self,'Import NN05 model','','ESP OS models (*.nn05)')
        if not path:return
        try:

            if Path(path).stat().st_size>65536:raise ValueError('NN05 model exceeds 64 KiB')
            m=Model.decode(Path(path).read_bytes());self.set_model(m);self.apply_config(m)
            self.fp=m if not m.mode else None
        except Exception as ex:self.info.setText(str(ex))
    def export_model(self):
        if not self.model:return
        path,_=QFileDialog.getSaveFileName(self,'Export NN05 model','','ESP OS models (*.nn05)')
        if path:Path(path).write_bytes(self.model.encode())
    def delete_model(self):
        path=self.library.currentData()
        if path and QMessageBox.question(self,'Delete local model?','Delete the selected local library file? Device files are unaffected.')==QMessageBox.Yes:Path(path).unlink();self.refresh_library()
    def job(self,operation,args=None):
        if not self.online():self.info.setText('Physical ESP32 disconnected; select a reference mode explicitly for PC work');return
        self.sequence+=1;job=3000000+self.sequence;self.pending[job]=(operation,args or {});accepted=self.worker.submit(('studio',{'job':job,'operation':operation,'args':args or {}}))
        if accepted is False:self.pending.pop(job);self.info.setText('Worker queue full')
        else:self.info.setText(operation+' · physical device job queued')
        return job
    def device_result(self,op,payload):
        if not op.startswith('neural_'):return
        value=payload['value'];self.last_device=value
        if op in ['neural_infer','neural_batch']:
            if op=='neural_infer':
                if self.interpret.currentText()=='classification':
                    predicted=int(np.argmax(value['output']));value['predicted_class']=predicted
                    if self.data.get('labels') and predicted<len(self.data['labels']):value['predicted_label']=self.data['labels'][predicted]
                    value['score_semantics']='Normalized softmax probabilities' if value.get('model',{}).get('activations',[])[-1:] == ['softmax'] and value['status']['mode']==0 else 'Raw output scores, not probabilities/confidence'
                    if self.data.get('name')=='Anomaly' and len(value['output'])==2:value['anomaly_logit_difference']=value['output'][1]-value['output'][0]
                else:value['regression_output']=value['output']
            self.output.setPlainText(json.dumps(value,indent=2));self.info.setText('Physical ESP32 result · complete layer tensors compared with host reference' if op=='neural_batch' or value.get('comparison_passed',True) else 'Numerical mismatch: physical output differs from the selected model reference')
        else:self.device_status.setPlainText(json.dumps(value,indent=2));self.info.setText('Physical device response: '+op)
    def device_done(self,d):
        if not d['operation'].startswith('neural_'):return
        op,args=self.pending.pop(d['job'],(None,{}))
        if op=='neural_deploy' and d['status'].startswith('E_EXISTS'):
            if QMessageBox.question(self,'Replace stored model?',f"Replace {args['path']} after staged verification? The active model is preserved if admission fails.")==QMessageBox.Yes:self.job(op,{**args,'replace':True})
        elif d['status']!='Complete':self.info.setText(d['status'])
    def device_progress(self,d):
        if d.get('kind')=='neural' or d.get('job') in self.pending:self.info.setText(f"Physical device {d.get('stage',d.get('direction','transfer'))}: {d.get('done',0)} / {d.get('total',0)}")
    def set_online(self,online):
        self.deploy_button.setEnabled(online)
        if not online:
            self.pending.clear();self.device_status.setPlainText('Offline · no live inference/model measurements')
            if not self.output.toPlainText().startswith('Offline'):self.output.setPlainText('Offline · previous output is cached, not live inference.\n'+self.output.toPlainText()[:8192])
            self.info.setText('Device offline · local training/reference remain available; no automatic fallback')
        else:self.device_status.setPlainText('Connected · request Neural Lab status for current model measurements')
    def shutdown(self):
        if self.local_job and self.local_job.isRunning():self.local_job.cancel_event.set();return self.local_job.wait(5000)
        return True
