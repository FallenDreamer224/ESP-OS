"""All device I/O lives in one worker, with a bounded cross-thread command queue."""
import queue
import time
from PySide6.QtCore import QThread,Signal
from .protocol import Client,SerialTransport,ports

class DeviceWorker(QThread):
    connection=Signal(bool,str)
    status=Signal(dict)
    applications=Signal(list)
    logs=Signal(list)
    response=Signal(str,dict)
    error=Signal(str)
    inventory=Signal(list)

    def __init__(self):
        super().__init__();self.commands=queue.Queue(maxsize=32);self.active=True
    def submit(self,command):
        try:self.commands.put_nowait(command);return True
        except queue.Full:self.error.emit('Command queue is full');return False
    def run(self):
        client=None;desired=False;port=None;retry=0;poll=0;inventory=0
        while self.active:
            now=time.monotonic()
            if now>=inventory:
                self.inventory.emit(ports());inventory=now+2
            try:command=self.commands.get(timeout=.05)
            except queue.Empty:command=None
            try:
                if command and command[0]=='connect':desired=True;port=command[1];retry=0
                elif command and command[0]=='disconnect':
                    desired=False
                    if client:client.close();client=None
                    self.connection.emit(False,'Disconnected')
                if desired and not client and now>=retry:
                    client=Client(SerialTransport(port));hello=client.hello()
                    self.connection.emit(True,f"{client.transport.port} · {hello['device']} · Core {hello['firmware']}")
                    self.applications.emit(client.request('APPS')['data']);poll=0
                if client and command and command[0]=='request':
                    text=command[1];r=client.request(text);self.response.emit(text,r)
                    if not r['ok']:self.error.emit(r['code'])
                    if text in ['APPS','LOGS'] and r['ok']:
                        (self.applications if text=='APPS' else self.logs).emit(r['data'])
                    if text.startswith(('START ','STOP ')):
                        self.applications.emit(client.request('APPS')['data'])
                    if text=='RESTART':
                        client.close();client=None;retry=time.monotonic()+2;self.connection.emit(False,'Restarting · reconnecting…')
                if client and now>=poll:
                    r=client.request('STATUS');self.status.emit(r['data'])
                    self.applications.emit(client.request('APPS')['data'])
                    self.logs.emit(client.request('LOGS')['data']);poll=now+1
            except Exception as exc:
                if client:
                    try:client.close()
                    except Exception:pass
                client=None;retry=time.monotonic()+2
                self.connection.emit(False,'Reconnecting…' if desired else 'Disconnected');self.error.emit(str(exc))
        if client:client.close()

    def shutdown(self):self.active=False
