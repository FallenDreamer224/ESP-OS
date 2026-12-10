from PySide6.QtWidgets import QWidget,QFormLayout,QLineEdit,QPushButton,QLabel,QMessageBox,QApplication
from PySide6.QtCore import QTimer

class WirelessPage(QWidget):
    def __init__(self,worker,request):
        super().__init__();self.worker=worker;self.request=request;layout=QFormLayout(self)
        self.state=QLabel('Wi-Fi off until explicitly started');self.state.setWordWrap(True);layout.addRow(self.state)
        self.ssid=QLineEdit('ESP-OS-Core');self.ssid.setMaxLength(32);layout.addRow('Access point SSID',self.ssid)
        configure=QPushButton('Save AP name over USB (Wi-Fi must be off)');configure.clicked.connect(lambda:request('NETCONFIG '+self.ssid.text()));layout.addRow(configure)
        for title,command in [('Activate Wi-Fi','START wifi'),('Deactivate Wi-Fi','STOP wifi'),('Provision credentials over USB','NETKEY')]:
            button=QPushButton(title);button.clicked.connect(lambda checked=False,c=command:request(c));layout.addRow(button)
        self.password=QLineEdit();self.password.setReadOnly(True);self.password.setEchoMode(QLineEdit.Password);layout.addRow('AP password (memory only)',self.password)
        reveal=QPushButton('Show AP password locally for 15 seconds');reveal.clicked.connect(self.reveal_password);layout.addRow(reveal)
        copy=QPushButton('Copy AP password for phone Wi-Fi');copy.clicked.connect(self.copy_password);layout.addRow(copy)
        self.host=QLineEdit('192.168.4.1');layout.addRow('Trusted local IPv4 address',self.host)
        self.token=QLineEdit();self.token.setEchoMode(QLineEdit.Password);self.token.setMaxLength(32);layout.addRow('Authentication token (memory only)',self.token)
        connect=QPushButton('Connect desktop over Wi-Fi / TCP');connect.clicked.connect(lambda:worker.submit(('connect_tcp',self.host.text().strip(),self.token.text().strip())));layout.addRow(connect)
        disconnect=QPushButton('Disconnect transport');disconnect.clicked.connect(lambda:worker.submit(('disconnect',)));layout.addRow(disconnect)
        rotate=QPushButton('Rotate network credentials over USB');rotate.clicked.connect(self.rotate);layout.addRow(rotate)
        note=QLabel('Keep this laptop on its normal Internet connection and trusted USB. Only the phone joins the ESP32 AP. For the phone web controller, open Remote PC and select Start controller page, then open http://192.168.4.1:7342 on the phone. Port 7341 is the separate generic TCP protocol, not a web page. Credentials stay in desktop memory only.\n\nLocal trusted-network service: WPA2 + bearer authentication; application traffic is not TLS. Station mode is not enabled.');note.setWordWrap(True);layout.addRow(note)
        if hasattr(worker,'secrets'):worker.secrets.connect(self.provision);worker.network.connect(self.update_info)
    def provision(self,data):self.ssid.setText(data['ssid']);self.password.setText(data['password']);self.token.setText(data['token']);self.state.setText('Provisioned over USB. Join '+data['ssid']+' only from the phone; keep the laptop on normal Internet and USB. Start the web page from Remote PC: http://192.168.4.1:7342.')
    def update_info(self,data):self.state.setText(f"{data['ssid']} · {data['mode']} · {'active' if data['active'] else 'off'} · {data['ip'] or 'no AP address'} · {data['clients']} clients · generic TCP {data['port']} (not HTTP) · controller http://192.168.4.1:7342 (start in Remote PC) · TLS unavailable")
    def rotate(self):
        if QMessageBox.question(self,'Rotate credentials?','Wi-Fi must be stopped. This invalidates the old AP password and TCP token. Continue?')==QMessageBox.Yes:self.request('NETROTATE CONFIRM')
    def reveal_password(self):
        self.password.setEchoMode(QLineEdit.Normal)
        QTimer.singleShot(15000,lambda:self.password.setEchoMode(QLineEdit.Password))
    def copy_password(self):
        password=self.password.text()
        if not password:self.state.setText('Provision credentials over USB first');return
        clipboard=QApplication.clipboard();clipboard.setText(password);self.state.setText('AP password copied. Clipboard is cleared in 60 seconds if unchanged.')
        clear=lambda:clipboard.clear() if clipboard.text()==password else None
        QTimer.singleShot(60000,clear);QApplication.instance().aboutToQuit.connect(clear)
