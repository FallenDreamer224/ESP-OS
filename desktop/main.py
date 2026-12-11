from .image_ai_page import ImageAIPage
from .remote_page import RemotePage
from .firmware_hub_page import FirmwareHubPage
from .runtime import VERSION,channel,asset_root,initialize
from .shell_ui import STYLE,QUICK_START,install_shell,navigate_shell,update_system,confirm_restart,examples,set_text
"""Native PySide6 ESP OS management foundation. Live hardware only; no mock feed."""
from collections import deque
import json
import sys
from PySide6.QtCore import Qt,QTimer
from PySide6.QtGui import QColor,QPainter,QPen,QPainterPath,QIcon
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QLabel,QPushButton,QComboBox,QListWidget,QStackedWidget,QFrame,QTableWidget,QTableWidgetItem,QHeaderView,QPlainTextEdit,QLineEdit,QSpinBox,QFormLayout,QFileDialog,QTextBrowser,QMessageBox)
from .services_worker import ServicesWorker as DeviceWorker
from .vault_page import VaultPage
from .wireless_page import WirelessPage
from .biosim_page import BioSimPage
from .pixelforge_page import PixelForgePage
from .neural_page import NeuralLabPage


class Chart(QWidget):
    def __init__(self):
        super().__init__();self.samples=deque(maxlen=120);self.setMinimumHeight(150)
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        area=self.rect().adjusted(14,14,-14,-22);p.setPen(QColor('#29394c'))
        for i in range(4):
            y=area.top()+area.height()*i/3;p.drawLine(area.left(),int(y),area.right(),int(y))
        if not self.samples:
            p.setPen(QColor('#8799b3'));p.drawText(area,Qt.AlignCenter,'Connect a device to collect live heap samples');return
        ceiling=max(max(self.samples)*1.15,1);path=QPainterPath()
        for i,value in enumerate(self.samples):
            x=area.left()+area.width()*i/119;y=area.bottom()-value/ceiling*area.height()
            if i:path.lineTo(x,y)
            else:path.moveTo(x,y)
        p.setPen(QPen(QColor('#62e6bd'),2));p.drawPath(path)
        p.setPen(QColor('#8799b3'));p.drawText(14,self.height()-4,'Free heap · actual device samples · last 120 samples')

class Window(QMainWindow):
    def __init__(self,worker=None):
        super().__init__();self.setWindowTitle('ESP OS '+VERSION);self.setWindowIcon(QIcon(str(asset_root()/'assets/esp_os.ico')));self.resize(1240,850);self.setMinimumSize(1040,720)
        self.online=False;self.current_status={};self.app_data=[];self.frames=0
        self.worker=worker or DeviceWorker()
        self.setStyleSheet(STYLE)
        shell=QWidget();self.setCentralWidget(shell);layout=QHBoxLayout(shell);layout.setContentsMargins(0,0,0,0);layout.setSpacing(0)
        side=QWidget();side.setFixedWidth(208);sl=QVBoxLayout(side);brand=QLabel('◈  ESP OS');brand.setObjectName('brand');sl.addWidget(brand);sl.addWidget(QLabel('DESKTOP '+VERSION+' / LOCAL FIRST'))
        self.nav=QListWidget();names=['System Center','Applications','System logs','Serial terminal','Settings','Diagnostics','Neural Lab','BioSim','PixelForge','Image AI','FileVault','Remote PC','Firmware Hub','Quick start','Wireless services'];self.nav.addItems(names);sl.addWidget(self.nav);sl.addWidget(QLabel('FreeRTOS foundation\nUSB recovery available'));layout.addWidget(side)
        body=QWidget();bl=QVBoxLayout(body);bl.setContentsMargins(20,16,20,16);bl.setSpacing(16);layout.addWidget(body)
        header=QHBoxLayout();self.heading=QLabel('System overview');self.heading.setObjectName('title');header.addWidget(self.heading);header.addStretch();about=QPushButton('About');about.clicked.connect(self.about);header.addWidget(about);self.link=QLabel('●  DISCONNECTED');header.addWidget(self.link);bl.addLayout(header)
        connect=QHBoxLayout();self.port=QComboBox();self.port.setMinimumWidth(155);self.port.addItem('Auto-detect',None);connect.addWidget(self.port)
        self.connect_button=QPushButton('Connect device');self.connect_button.setObjectName('primary');self.connect_button.clicked.connect(lambda:self.worker.submit(('connect',self.port.currentData())));connect.addWidget(self.connect_button)
        self.disconnect_button=QPushButton('Disconnect');self.disconnect_button.clicked.connect(lambda:self.worker.submit(('disconnect',)));connect.addWidget(self.disconnect_button);connect.addStretch();self.device=QLabel('CH340 USB · 115200 baud');self.device.setObjectName('muted');connect.addWidget(self.device);bl.addLayout(connect)
        self.pages=QStackedWidget();bl.addWidget(self.pages,1)
        overview=QWidget();ov=QVBoxLayout(overview);ov.setContentsMargins(0,0,0,0);grid=QGridLayout();self.values={}
        for i,(key,name) in enumerate([('heap','Free heap'),('largest','Largest block'),('minimum','Minimum heap'),('uptime_ms','Uptime'),('wifi','Wi-Fi'),('safe_mode','Boot mode')]):
            card=QFrame();card.setObjectName('card');cl=QVBoxLayout(card);label=QLabel(name);label.setObjectName('muted');cl.addWidget(label);value=QLabel('—');value.setObjectName('value');cl.addWidget(value);self.values[key]=value;grid.addWidget(card,i//3,i%3)
        ov.addLayout(grid);self.chart=Chart();ov.addWidget(self.chart,1);self.hardware=QLabel('No live device data. Connect the ESP32 to begin.');self.hardware.setWordWrap(True);ov.addWidget(self.hardware);self.service_label=QLabel('Services offline');self.service_label.setWordWrap(True);ov.addWidget(self.service_label);self.pages.addWidget(overview)
        apppage=QWidget();al=QVBoxLayout(apppage);self.table=QTableWidget(0,5);self.table.setHorizontalHeaderLabels(['Application','Availability','State','Heap request','Error']);self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch);self.table.setSelectionBehavior(QTableWidget.SelectRows);self.table.setEditTriggers(QTableWidget.NoEditTriggers);al.addWidget(self.table);buttons=QHBoxLayout();self.start_button=QPushButton('Start selected');self.stop_button=QPushButton('Stop selected');self.start_button.clicked.connect(lambda:self.app_action('START'));self.stop_button.clicked.connect(lambda:self.app_action('STOP'));self.table.itemSelectionChanged.connect(self.selection_changed);buttons.addWidget(self.start_button);buttons.addWidget(self.stop_button);buttons.addStretch();al.addLayout(buttons);self.pages.addWidget(apppage)
        self.logview=QPlainTextEdit();self.logview.setReadOnly(True);self.logview.setMaximumBlockCount(600);logpage=QWidget();loglayout=QVBoxLayout(logpage);loglayout.addWidget(self.logview);export=QPushButton('Export diagnostic logs');export.clicked.connect(self.export_logs);loglayout.addWidget(export);self.pages.addWidget(logpage)
        terminal=QWidget();tl=QVBoxLayout(terminal);self.terminal=QPlainTextEdit();self.terminal.setReadOnly(True);self.terminal.setMaximumBlockCount(600);tl.addWidget(self.terminal);self.command=QLineEdit();self.command.setPlaceholderText('USB command, e.g. STATUS or START pulse');self.command.returnPressed.connect(self.send_terminal);tl.addWidget(self.command);self.pages.addWidget(terminal)
        settings=QWidget();form=QFormLayout(settings);self.label=QLineEdit();self.label.setMaxLength(32);self.floor=QSpinBox();self.floor.setRange(65536,200000);self.floor.setValue(65536);self.block=QSpinBox();self.block.setRange(32768,200000);self.block.setValue(32768);form.addRow('Device label (letters, digits, underscore)',self.label);form.addRow('Minimum free heap margin (bytes)',self.floor);form.addRow('Minimum contiguous block (bytes)',self.block);save=QPushButton('Save to NVS');save.clicked.connect(self.save_settings);form.addRow(save);restart=QPushButton('Graceful restart');restart.clicked.connect(lambda:confirm_restart(self));form.addRow(restart);self.pages.addWidget(settings)
        diagnostic=QWidget();dl=QVBoxLayout(diagnostic);self.diagnostics=QPlainTextEdit();self.diagnostics.setReadOnly(True);self.diagnostics.setMaximumBlockCount(600);dl.addWidget(QLabel('Physical device checks · no synthetic telemetry or CPU utilization'));dl.addWidget(self.diagnostics)
        for text,cmd in [('Check LittleFS read/write','FS_CHECK'),('Refresh telemetry','STATUS'),('Enter safe mode','SAFE ON'),('Clear safe mode','SAFE CLEAR')]:
            button=QPushButton(text);button.clicked.connect(lambda checked=False,c=cmd:self.request(c));dl.addWidget(button)
        self.pages.addWidget(diagnostic)
        future=QWidget();fl=QVBoxLayout(future);self.future_title=QLabel('Quick start');self.future_title.setObjectName('title');fl.addWidget(self.future_title);self.guide=QTextBrowser();self.guide.setHtml(QUICK_START);fl.addWidget(self.guide);demo=QPushButton('Open local examples folder');demo.clicked.connect(examples);fl.addWidget(demo);self.pages.addWidget(future)
        self.vault_page=VaultPage(self.worker,self.request,lambda:self.online);self.pages.addWidget(self.vault_page);self.wireless_page=WirelessPage(self.worker,self.request);self.pages.addWidget(self.wireless_page)
        self.bio_page=BioSimPage(self.worker,self.request,lambda:self.online);self.pages.addWidget(self.bio_page)
        self.pixel_page=PixelForgePage(self.worker,self.request,lambda:self.online);self.pages.addWidget(self.pixel_page)
        self.neural_page=NeuralLabPage(self.worker,lambda:self.online);self.pages.addWidget(self.neural_page)
        self.image_page=ImageAIPage(self.worker,lambda:self.online);self.pages.addWidget(self.image_page)
        self.remote_page=RemotePage(self.worker);self.pages.addWidget(self.remote_page)
        self.firmware_page=FirmwareHubPage(self.worker,self.remote_page.agent,lambda:self.current_status);self.pages.addWidget(self.firmware_page)
        self.notice=QLabel('Ready · select Connect device');self.notice.setObjectName('muted');self.notice.setWordWrap(True);bl.addWidget(self.notice)
        install_shell(self,bl)
        self.nav.currentRowChanged.connect(self.navigate);self.nav.setCurrentRow(0)
        self.worker.connection.connect(self.connection);self.worker.status.connect(self.update_status);self.worker.applications.connect(self.update_apps);self.worker.logs.connect(self.update_logs);self.worker.response.connect(self.response);self.worker.error.connect(self.show_error);self.worker.inventory.connect(self.inventory)
        if hasattr(self.worker,'transfer_progress'):self.worker.transfer_progress.connect(lambda d:self.notice.setText(f"{d['direction']} {d['path']} · {d['done']:,}/{d['total']:,} bytes · {d['bytes_per_second']/1024:.2f} KiB/s"))
        if hasattr(self.worker,'transfer_done'):self.worker.transfer_done.connect(lambda d:self.notice.setText(d['status']))
        self.heartbeat=QTimer(self);self.heartbeat.timeout.connect(self.heartbeat_tick);self.heartbeat.start(20);self.connection(False,'Disconnected');self.worker.start()
    def about(self):
        QMessageBox.about(self,'About ESP OS',f"ESP OS {VERSION}\nChannel: {channel()}\nEmbedded firmware: {self.current_status.get('firmware','not connected')}\nNative Windows management and ESP32 applications.\nComfyUI is an optional existing local backend.\nSee bundled release docs for licenses, security and validation limits.")
    def heartbeat_tick(self):self.frames+=1
    def navigate(self,row):
        navigate_shell(self,row)
        self.pages.setCurrentIndex(14 if row==12 else 13 if row==11 else 12 if row==9 else 11 if row==6 else 9 if row==7 else 10 if row==8 else 7 if row==10 else 8 if row==14 else row if row<6 else 6);self.heading.setText(['System Center','Application manager','System logs','USB command terminal','Device settings','Diagnostics'][row] if row<6 else self.nav.item(row).text().split(' ·')[0]);self.future_title.setText(self.heading.text())
    def inventory(self,ports):
        previous=self.port.currentData();self.port.clear();self.port.addItem('Auto-detect',None)
        for p in ports:self.port.addItem(p,p)
        index=self.port.findData(previous)
        if index>=0:self.port.setCurrentIndex(index)
    def connection(self,online,detail):
        self.notice.setStyleSheet('');self.notice.setText('Connected · live device samples' if online else detail)
        self.remote_page.set_connection(online,detail);self.image_page.set_online(online);self.neural_page.set_online(online);self.vault_page.setEnabled(online);self.bio_page.set_online(online);self.pixel_page.set_online(online);self.online=online;self.link.setText('●  CONNECTED' if online else '○  OFFLINE');self.link.setStyleSheet('color:#62e6bd' if online else 'color:#efb96b');self.device.setText(detail);self.connect_button.setEnabled(not online);self.disconnect_button.setEnabled(True)
        if not online:
            for label in self.values.values():label.setText('—')
            self.app_data=[];self.table.setRowCount(0);self.system_details.setPlainText('Offline · live hardware, tasks and usage are unavailable. Connect over USB; Firmware Hub ROM recovery also works without ESP OS.');self.service_label.setText('Services offline · no live transfer data');self.current_status={};self.hardware.setText('Live telemetry unavailable · connect or wait for reconnection');self.chart.samples.clear();self.chart.update()
        self.selection_changed()
    def update_status(self,data):
        self.current_status=data
        names=', '.join(a['name'] for a in self.app_data if a['state']=='running') or 'None'
        self.service_label.setText('Active services: '+names+' · Connected transport: '+self.device.text())
        for key,label in self.values.items():
            v=data[key]
            label.setText(f'{v/1024:.1f} KiB' if key in ['heap','largest','minimum'] else f'{v//1000:,} s' if key=='uptime_ms' else ('Enabled' if v else 'Off') if key=='wifi' else ('Safe mode' if v else 'Normal'))
        self.chart.samples.append(data['heap']);self.chart.update();update_system(self,data)
        if not self.label.hasFocus() and not self.label.isModified():self.label.setText(data['label'])
        if not self.floor.hasFocus():self.floor.setValue(data['floor'])
        if not self.block.hasFocus():self.block.setValue(data['block'])
    def update_apps(self,apps):
        if apps==self.app_data:return
        self.bio_page.update_lifecycle(any(a['id']=='biosim' and a['state']=='running' for a in apps))
        selected=self.table.currentRow();self.app_data=apps;self.table.blockSignals(True);self.table.setRowCount(len(apps))
        for row,a in enumerate(apps):
            host=a['id'] in ['firmware-hub','system-center']
            values=[a['name'],'Desktop USB' if host else 'ESP32' if a['available'] else 'Unavailable','Open desktop page' if host else a['state'],'—' if host else a.get('arena_bytes',0),'—' if host else a['heap_request'],'—' if host or not a.get('stack_highwater') else a['stack_highwater'],'—' if host else a.get('ticks',0),'—' if host else a['error']]
            for col,value in enumerate(values):
                item=self.table.item(row,col)
                if item is None:self.table.setItem(row,col,QTableWidgetItem(str(value)))
                elif item.text()!=str(value):item.setText(str(value))
        if 0<=selected<len(apps):self.table.selectRow(selected)
        self.table.blockSignals(False);self.selection_changed()
    def selection_changed(self):
        row=self.table.currentRow();a=self.app_data[row] if 0<=row<len(self.app_data) else None
        host=bool(a and a['id'] in ['firmware-hub','system-center']);self.start_button.setText('Open selected' if host else 'Start selected')
        self.start_button.setToolTip('Open the desktop tool without MCU allocation' if host else 'Request device admission; unsafe resource combinations are rejected')
        self.start_button.setEnabled(bool(self.online and a and (a['available'] and a['state'] in ['stopped','failed'] or a['id'] in ['firmware-hub','system-center'])));self.stop_button.setEnabled(bool(self.online and a and a['state']=='running'))
    def app_action(self,action):
        row=self.table.currentRow()
        if 0<=row<len(self.app_data):
            id_=self.app_data[row]['id']
            if id_ in ['firmware-hub','system-center']:
                if action=='START':self.nav.setCurrentRow(12 if id_=='firmware-hub' else 0)
                return
            self.request(action+' '+id_)
    def request(self,text):
        if not self.online:self.show_error('Connect a device first');return
        self.worker.submit(('request',text))
    def send_terminal(self):
        text=self.command.text().strip()
        if text:self.request(text);self.command.clear()
    def save_settings(self):
        for text in [f'SET label {self.label.text()}',f'SET floor {self.floor.value()}',f'SET block {self.block.value()}']:self.request(text)
        self.label.setModified(False)
    def response(self,text,data):
        if data.get("ok"):self.notice.setStyleSheet('')
        if text.startswith(('AUTH ','RP_')):text=text.split()[0]+' <redacted>';data={**data,'data':'<redacted>'}
        if text=='NETKEY':data={**data,'data':'<redacted>'}
        if text.startswith(('FV_MKDIR ','FV_RENAME ','FV_DELETE ','FV_QUOTA ')) and data['ok']:self.vault_page.refresh()
        rendered=json.dumps(data,ensure_ascii=True);self.terminal.appendPlainText('> '+text+'\n'+rendered);self.notice.setText(text+' · '+data['code']);self.diagnostics.appendPlainText(text+' · '+rendered)
    def update_logs(self,entries):self.logview.setPlainText('\n'.join(f"[{r['ms']:>9} ms] {r['text']}" for r in entries))
    def show_error(self,message):
        self.notice.setStyleSheet('color:#ffbdad');self.notice.setText(message)
    def export_logs(self):
        path,_=QFileDialog.getSaveFileName(self,'Export diagnostic logs','','Text files (*.txt)')
        if path:
            from pathlib import Path
            Path(path).write_text(self.logview.toPlainText(),encoding='utf-8')
    def closeEvent(self,event):
        if self.firmware_page.busy:event.ignore();self.notice.setText("Wait for firmware verification; do not interrupt a write");return
        self.remote_page.agent.disable("Desktop close requested")
        if self.pixel_page.editor_page.dirty and QMessageBox.question(self,'Unsaved PixelForge project','Close ESP OS and discard unsaved manual edits? Save the project first to keep them.',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:event.ignore();return
        if not self.image_page.shutdown():event.ignore();return
        if not self.neural_page.shutdown():event.ignore();self.notice.setText("Waiting for local training worker to stop");return
        self.remote_page.shutdown();self.worker.shutdown()
        if not self.worker.wait(5000):event.ignore();self.notice.setText('Waiting for the communication worker to stop');return
        event.accept()

def main():
    initialize();app=QApplication(sys.argv);app.setApplicationName('ESP OS');app.setApplicationVersion(VERSION);app.setStyle('Fusion');window=Window();window.show();sys.exit(app.exec())
if __name__=='__main__':main()
