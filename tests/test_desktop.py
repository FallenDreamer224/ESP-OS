"""Widget contract tests with a labelled test worker; physical UI tested separately."""
from PySide6.QtCore import QObject,Signal
import threading
from desktop.main import Window

class TestWorker(QObject):
    __test__=False
    firmware_progress=Signal(str);firmware_done=Signal(dict)
    connection=Signal(bool,str);status=Signal(dict);applications=Signal(list);logs=Signal(list);response=Signal(str,dict);error=Signal(str);inventory=Signal(list)
    def __init__(self):super().__init__();self.commands=[];self.firmware_cancel=threading.Event()
    def submit(self,command):self.commands.append(command)
    def start(self):pass
    def shutdown(self):pass
    def wait(self,timeout):return True

def test_offline_dashboard_and_planned_navigation(qtbot):
    w=Window(TestWorker());qtbot.addWidget(w)
    assert all(label.text()=='—' for label in w.values.values())
    assert not w.start_button.isEnabled()
    w.nav.setCurrentRow(10)
    assert w.pages.currentIndex()==7 and w.heading.text()=='FileVault'

def test_settings_enqueues_work_without_blocking(qtbot):
    worker=TestWorker();w=Window(worker);qtbot.addWidget(w);w.online=True;w.label.setText('TestLabel');w.save_settings()
    assert worker.commands[0]==('request','SET label TestLabel')
    assert len(worker.commands)==3
