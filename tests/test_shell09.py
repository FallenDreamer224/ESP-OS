"""Widget contracts with recorded fixtures; not current hardware measurements."""
import json
from pathlib import Path
from PySide6.QtWidgets import QScrollArea
from desktop.main import Window
from desktop.shell_ui import open_hardware
from test_desktop import TestWorker

def test_all_eight_app_routes_and_quick_start(qtbot):
 w=Window(TestWorker());qtbot.addWidget(w)
 for row,page in [(0,0),(10,7),(7,9),(8,10),(6,11),(9,12),(11,13),(12,14),(13,6)]:
  w.nav.setCurrentRow(row);assert w.pages.currentIndex()==page
  assert isinstance(w.pages.currentWidget(),QScrollArea)
 assert 'Welcome' in w.guide.toPlainText()
 assert all('planned' not in w.nav.item(i).text().lower() for i in range(w.nav.count()))
 w.resize(980,680);assert w.minimumWidth()<=980

def test_system_details_offline_and_host_only_tools(qtbot):
 worker=TestWorker();w=Window(worker);qtbot.addWidget(w)
 data=json.loads((Path(__file__).resolve().parents[1]/'data/phase08/afterRecovery.json').read_text())['final']
 w.update_status(data);open_hardware(w)
 assert w.pages.currentIndex()==15 and 'CPU utilization: unavailable' in w.system_details.toPlainText()
 assert str(data['tasks']) in w.system_details.toPlainText()
 w.online=True;w.update_apps([{'id':'firmware-hub','name':'Firmware Hub','available':False,'state':'stopped','heap_request':0,'error':'OK'}]);w.table.selectRow(0);w.selection_changed()
 assert w.start_button.text()=='Open selected'
 w.app_action('START');assert w.nav.currentRow()==12 and not worker.commands
 w.connection(False,'Disconnected');assert not w.current_status and w.table.rowCount()==0 and 'Offline' in w.system_details.toPlainText()
 assert w.floor.minimum()==65536 and w.block.minimum()==32768
