from .runtime import asset_root
"""Shared desktop shell and real-device System Center. No device mutations here."""
from pathlib import Path
import json
from PySide6.QtCore import Qt,QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QWidget,QGridLayout,QVBoxLayout,QLabel,QPushButton,QPlainTextEdit,QScrollArea,QFrame,QStyle,QMessageBox

STYLE='''
QWidget {background:#10151f;color:#e5edf8;font-family:"Segoe UI";font-size:10pt;}
QLabel {background:transparent;}
QLabel#brand {font-size:20pt;font-weight:700;color:#76e3cd;}
QLabel#title {font-size:20pt;font-weight:650;}
QLabel#muted {color:#a2b3ca;}
QLabel#value {font-size:18pt;font-weight:650;color:#82ead4;}
QFrame#card {background:#182333;border:1px solid #2e4058;border-radius:10px;}
QListWidget {background:#141d2b;border:0;padding:6px;outline:0;}
QListWidget::item {padding:10px 8px;margin:2px;border-radius:7px;}
QListWidget::item:selected {background:#24483f;color:#b0ffdf;}
QListWidget::item:hover {background:#233348;}
QPushButton {background:#263a52;border:1px solid #405673;border-radius:6px;padding:7px 11px;}
QPushButton:hover {background:#34506d;border-color:#86bcdb;}
QPushButton:focus,QLineEdit:focus,QComboBox:focus {border:1px solid #7ce4cc;}
QPushButton:disabled {color:#8290a4;background:#1a2535;border-color:#29394c;}
QPushButton#primary:disabled {background:#233a3a;color:#87a69d;}
QPushButton#primary {background:#62d8b7;color:#0b241c;font-weight:650;}
QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox {background:#1a283a;border:1px solid #3b506a;border-radius:5px;padding:5px;}
QPlainTextEdit,QTextBrowser,QTableWidget {background:#121d2b;border:1px solid #33475e;border-radius:7px;selection-background-color:#285a5b;gridline-color:#263a50;}
QPlainTextEdit {font-family:Consolas;font-size:9pt;}
QHeaderView::section {background:#23364e;color:#d6e7fa;border:0;padding:8px;}
QTabWidget::pane {border:1px solid #33475e;border-radius:5px;}
QTabBar::tab {background:#1b2a3c;padding:8px 12px;}
QTabBar::tab:selected {background:#2d4c59;color:#b3ffdf;}
QScrollArea {border:0;}
QScrollBar:vertical {background:#152031;width:11px;}
QScrollBar::handle:vertical {background:#455f7a;min-height:24px;border-radius:4px;}
QToolTip {background:#243a4e;color:#f0f6ff;border:1px solid #73cdb8;padding:5px;}
'''

DESCRIPTIONS={0:'System Center · live ESP32 health, hardware, tasks, settings and recovery controls.',6:'Neural Lab · Windows training and datasets; inference on ESP32. Built-in demos are not pre-trained.',7:'BioSim · simulation on ESP32. Rule mode is standard; inherited neural behavior is experimental.',8:'PixelForge · deterministic indexed pixel art generated on ESP32; Windows previews and exports.',9:'Image AI · ESP32 job metadata, local Windows ComfyUI generation. Start your backend manually.',10:'FileVault · internal Flash files shared by creative apps and Neural Lab. Verified transfers and backups.',11:'Remote PC · trusted USB host, phone AP, fresh local approval and scoped input. Disabled by default.',12:'Firmware Hub · local USB/ROM installation. Review hashes and private backup before confirming.',13:'Quick start · offline instructions and example locations.',14:'Wireless · ESP32 AP configuration. Keep the laptop on its ordinary network and USB.'}
QUICK_START='''<h2>Welcome to ESP OS</h2><ol><li>Connect the ESP32 with a USB data cable and choose <b>Auto-detect → Connect device</b>.</li><li>Open <b>System Center</b> for real hardware, memory, tasks and health. CPU utilization is unavailable; CPU frequency is measured separately.</li><li>Use FileVault for shared Flash files. BioSim and PixelForge run on ESP32; Neural Lab trains on Windows and runs device inference. Start with their built-in demos/presets.</li><li>Image AI needs your existing local ComfyUI backend. It does not run diffusion on the ESP32.</li><li>Remote PC starts OFF. Only the phone joins the ESP32 AP; the laptop retains normal Internet/USB. Pair, approve locally and keep the approved window in front.</li><li>Firmware Hub requires a reviewed manifest and local confirmation. Verified private backup precedes writes; interruption is not atomic rollback.</li></ol><p>STOP/recovery and Settings are in System Center. No startup flashing, Bluetooth initialization, extra hardware or cloud account is required.</p><p><b>Examples:</b> Neural Lab's dataset selector and Load demo initialize synthetic examples; train before deployment. Creative apps include device presets. Source examples and datasets are in the project examples folder. Phase0.7 acceptance debt remains tracked for1.0.</p>'''

def set_text(widget,value):
 if widget.text()!=value:widget.setText(value)
def set_style(widget,value):
 if widget.styleSheet()!=value:widget.setStyleSheet(value)
def examples():QDesktopServices.openUrl(QUrl.fromLocalFile(str(asset_root()/'examples')))

def install_shell(w,layout):
 w.resize(1240,850);w.setMinimumSize(980,680);w.nav.setMinimumWidth(185)
 for row in range(1,6):w.nav.item(row).setHidden(True)
 icons={0:QStyle.SP_ComputerIcon,6:QStyle.SP_FileDialogContentsView,7:QStyle.SP_DriveNetIcon,8:QStyle.SP_FileDialogDetailedView,9:QStyle.SP_FileIcon,10:QStyle.SP_DirIcon,11:QStyle.SP_DesktopIcon,12:QStyle.SP_DriveHDIcon,13:QStyle.SP_DialogHelpButton,14:QStyle.SP_BrowserReload}
 for row,icon in icons.items():w.nav.item(row).setIcon(w.style().standardIcon(icon));w.nav.item(row).setToolTip(DESCRIPTIONS[row])
 w.app_intro=QLabel();w.app_intro.setWordWrap(True);w.app_intro.setObjectName('muted');layout.insertWidget(2,w.app_intro)
 w.core_tools=QWidget();grid=QGridLayout(w.core_tools);grid.setContentsMargins(0,0,0,0)
 for i,(text,row) in enumerate([('Overview',0),('Applications',1),('Hardware / tasks',15),('Logs',2),('Settings',4),('Diagnostics',5),('USB terminal',3),('Wireless',14)]):
  b=QPushButton(text);b.setToolTip('System Center · '+text);b.clicked.connect(lambda checked=False,n=row:open_hardware(w) if n==15 else w.nav.setCurrentRow(n));grid.addWidget(b,i//4,i%4)
 layout.insertWidget(3,w.core_tools)
 w.system_details=QPlainTextEdit();w.system_details.setReadOnly(True);w.system_details.setMaximumBlockCount(80);w.system_details.setPlainText('Connect the ESP32 for live hardware, filesystem and RTOS task information.');w.pages.addWidget(w.system_details)
 w.device.setWordWrap(True);w.device.setMinimumWidth(200);w.port.setToolTip('Auto-detect refuses ambiguous CH340 adapters. USB is the trusted primary connection.')
 w.connect_button.setToolTip('Connect only; never builds, flashes or restores Remote PC approval.')
 w.command.setToolTip('Advanced USB terminal. Do not retry a timed-out mutation automatically.')
 w.table.setColumnCount(8);w.table.setHorizontalHeaderLabels(['Application','Execution','State','Arena B','Budget B','Stack HWM B','Ticks','Result'])
 w.table.setToolTip('Managed app data from ESP32. Arena is allocated bytes; budget is admission estimate; stack HWM is last sampled free stack. Per-task CPU is unavailable.')
 # Scroll overflowing tools instead of forcing every page's minimum onto the window.
 children=[w.pages.widget(i) for i in range(w.pages.count())]
 for child in children:w.pages.removeWidget(child)
 for child in children:
  area=QScrollArea();area.setFrameShape(QFrame.NoFrame);area.setWidgetResizable(True);area.setWidget(child);w.pages.addWidget(area)
 if hasattr(w.worker,'network'):w.worker.network.connect(lambda data:setattr(w,'current_network',data))
 w.current_network={};w.worker.want_logs=False

def navigate_shell(w,row):
 w.core_tools.setVisible(row<6 or row==14)
 set_text(w.app_intro,DESCRIPTIONS.get(row,'System Center · '+w.heading.text()))
 w.worker.want_logs=row==2
 if row==2 and w.online:w.worker.submit(('request','LOGS'))

def update_system(w,data):
 rev=data.get("revision");revision=f"{rev//100}.{rev%100}" if isinstance(rev,int) and rev>=100 else str(rev or "unavailable")
 fs=f"{data['fs_used']:,} / {data['fs_total']:,} bytes ({100*data['fs_used']/max(1,data['fs_total']):.1f}%)"
 text=f"ESP32 HARDWARE\n{data.get('model','ESP32')} · revision {revision} · {data['cores']} cores · {data['cpu_mhz']} MHz\nCPU utilization: unavailable · per-task CPU: unavailable\n\nMEMORY\nFree {data['heap']:,} B / pool {data['heap_total']:,} B\nMinimum {data['minimum']:,} B · largest {data['largest']:,} B\nAdmission floor {data['floor']:,} B · contiguous reserve {data['block']:,} B\nRTOS tasks {data['tasks']} · main-loop stack low-water {data['loop_stack_highwater']} B\nManaged app arenas/stack samples are in Applications.\n\nSTORAGE\nFlash capacity {data['flash']:,} B · total Flash used: not reported\nLittleFS {fs}\nFirmware component sizes/layout: Firmware Hub manifest preview\n\nHEALTH / CONNECTION\nCore {data['firmware']} · Protocol {data['protocol']} · boot #{data['boots']}\nHeap integrity {data['heap_integrity']} · watchdog {data['watchdog']} · safe mode {data['safe_mode']}\nESP32 Wi-Fi {'on' if data['wifi'] else 'off'} · Bluetooth {'on' if data['bluetooth'] else 'off'}\n{w.device.text()}\nUSB/ROM recovery remains available."
 net=getattr(w,'current_network',{})
 text+=f"\nDevice AP: {'on' if net.get('active') else 'off'} · clients {net.get('clients','unavailable')} · IP {net.get('ip') or 'inactive'} · local TCP {net.get('port','unavailable')}\n"
 if w.system_details.toPlainText()!=text:w.system_details.setPlainText(text)
 set_text(w.hardware,f"{data.get('model','ESP32')} · {data['cores']} cores at {data['cpu_mhz']} MHz · {data['flash']//1048576} MiB Flash\nLittleFS {fs} · RTOS tasks {data['tasks']} · Core {data['firmware']}\nCPU utilization unavailable · Open Diagnostics for detailed hardware/resources.")

def confirm_restart(w):
 if QMessageBox.question(w,'Restart ESP32','Restart the device and reconnect over USB? Running device apps stop and Remote PC approval is revoked.',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes:w.request('RESTART')


def open_hardware(w):
 w.nav.setCurrentRow(0);w.pages.setCurrentIndex(15);w.heading.setText('Hardware and tasks');w.worker.want_logs=False
 w.app_intro.setText('Live hardware and memory samples. Per-task CPU utilization and total Flash usage are not reported by the current firmware.')
