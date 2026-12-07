"""USB/TCP connection manager and streaming FileVault jobs in the existing worker."""
import ipaddress
import queue
import threading
import time
from PySide6.QtCore import Signal
from .worker import DeviceWorker
from .protocol import Client,SerialTransport,TcpTransport,ProtocolError,ports
from .filevault import FileVault,remote_path
from .studio import Studio,dispatch_studio

class ServicesWorker(DeviceWorker):
    studio_result=Signal(str,object)
    studio_progress=Signal(dict)
    studio_done=Signal(dict)
    vault_result=Signal(str,object)
    transfer_progress=Signal(dict)
    transfer_done=Signal(dict)
    secrets=Signal(dict)
    network=Signal(dict)
    vault_status=Signal(dict)
    def __init__(self):super().__init__();self.cancel_event=threading.Event();self.generation=0;self.cancel_serial=0
    def submit(self,command):
        if command[0] in ['connect','connect_tcp','disconnect']:self.generation+=1;self.cancel_event.set()
        if command[0] in ['vault','studio']:command=(command[0],{**command[1],'generation':self.generation})
        if command[0]=='studio':command=('studio',{**command[1],'cancel_serial':self.cancel_serial})
        if command[0]=='request':command=(*command,self.generation)
        return super().submit(command)
    def cancel_current(self):self.cancel_serial+=1;self.cancel_event.set()
    def shutdown(self):self.cancel_event.set();super().shutdown()
    def run(self):
        client=None;desired=None;retry=0;poll=0;inventory=0;creative=None
        while self.active:
            now=time.monotonic()
            if now>=inventory:self.inventory.emit(ports());inventory=now+2
            try:command=self.commands.get(timeout=.05)
            except queue.Empty:command=None
            try:
                if command and command[0] in ['connect','connect_tcp']:
                    if client:client.close();client=None
                    desired=command;retry=0
                elif command and command[0]=='disconnect':
                    desired=None
                    if client:client.close();client=None
                    self.connection.emit(False,'Disconnected')
                if desired and not client and now>=retry:
                    if desired[0]=='connect':transport=SerialTransport(desired[1]);label=transport.port
                    else:
                        address=ipaddress.ip_address(desired[1])
                        if address.version!=4 or not address.is_private or address.is_loopback or address.is_multicast:raise ProtocolError('E_NETWORK','Only trusted local IPv4 addresses are supported')
                        transport=TcpTransport((str(address),7341));label='TCP '+str(address)
                    client=Client(transport)
                    if desired[0]=='connect_tcp':
                        auth=client.request('AUTH '+desired[2])
                        if not auth['ok']:raise ProtocolError(auth['code'],'Authentication rejected')
                    hello=client.hello();creative=Studio(client);self.connection.emit(True,f"{label} · {hello['device']} · Core {hello['firmware']}")
                    self.applications.emit(client.request('APPS')['data']);poll=0
                if client and command and command[0]=='request':
                    if len(command)>2 and command[2]!=self.generation:continue
                    text=command[1];r=client.request(text)
                    if text=='NETKEY' and r['ok']:self.secrets.emit(r['data'])
                    else:self.response.emit('AUTH <redacted>' if text.startswith('AUTH ') else text,r)
                    if not r['ok']:self.error.emit(r['code']+(': '+r['data'].get('reason','') if isinstance(r['data'],dict) and r['data'].get('reason') else ''))
                    if text=='NETROTATE CONFIRM' and r['ok']:self.secrets.emit(client.request('NETKEY')['data'])
                    if text in ['APPS','LOGS'] and r['ok']:(self.applications if text=='APPS' else self.logs).emit(r['data'])
                    if text.startswith(('START ','STOP ')):self.applications.emit(client.request('APPS')['data'])
                    if text=='RESTART':client.close();client=None;retry=time.monotonic()+2;self.connection.emit(False,'Restarting · reconnecting…')
                if not client and command and command[0] in ['studio','vault']:
                    job=command[1];signal=self.studio_done if command[0]=='studio' else self.transfer_done
                    signal.emit({'job':job['job'],'operation':job['operation'],'status':'E_DISCONNECTED: device unavailable'})
                if client and command and command[0]=='studio':
                    job=command[1];operation=job['operation']
                    if job['generation']!=self.generation or job['cancel_serial']!=self.cancel_serial:
                        self.studio_done.emit({'job':job['job'],'status':'E_CANCELLED: transport changed','operation':operation});continue
                    self.cancel_event.clear()
                    creative.cancel=lambda:self.cancel_event.is_set() or not self.active or job['generation']!=self.generation or job['cancel_serial']!=self.cancel_serial
                    creative.progress=lambda data:self.studio_progress.emit({**data,'job':job['job']})
                    try:
                        value=dispatch_studio(creative,operation,job.get('args',{}),lambda frame:self.studio_result.emit('pixel_item',{'job':job['job'],'value':frame}))
                        self.studio_result.emit(operation,{'job':job['job'],'value':value})
                        self.studio_done.emit({'job':job['job'],'status':'Complete','operation':operation})
                    except Exception as exc:
                        self.studio_done.emit({'job':job['job'],'status':str(exc),'operation':operation});self.error.emit(str(exc))
                        if isinstance(exc,ProtocolError) and exc.code in ['E_TIMEOUT','E_RESTART','E_DISCONNECTED']:raise
                    poll=0
                if client and command and command[0]=='vault':
                    job=command[1]
                    if job['generation']!=self.generation:self.transfer_done.emit({'job':job['job'],'status':'Cancelled by transport change','operation':job['operation']});continue
                    self.cancel_event.clear();last_status=0
                    def progress(data):
                        nonlocal last_status
                        self.transfer_progress.emit({**data,'job':job['job']})
                        if time.monotonic()-last_status>1:
                            self.status.emit(client.request('STATUS')['data']);self.vault_status.emit(client.request('FV_STATUS')['data']);last_status=time.monotonic()
                    vault=FileVault(client,lambda:self.cancel_event.is_set() or not self.active or job['generation']!=self.generation,progress)
                    try:
                        operation=job['operation'];args=job.get('args',{})
                        if operation=='list':value={'path':args['path'],'entries':vault.listing(args['path']),'storage':vault.call('FV_STATUS')}
                        elif operation=='upload':value=vault.upload(**args)
                        elif operation in ['download','preview']:value=vault.download(**args)
                        elif operation=='backup':value=vault.backup(**args)
                        elif operation=='restore_plan':value=vault.restore_plan(**args)
                        elif operation=='restore':value=vault.restore(**args)
                        else:raise ProtocolError('E_COMMAND',operation)
                        self.vault_result.emit(operation,{'job':job['job'],'args':args,'value':value})
                        self.transfer_done.emit({'job':job['job'],'status':'Complete','operation':operation})
                    except Exception as exc:
                        self.transfer_done.emit({'job':job['job'],'status':str(exc),'operation':job['operation']});self.error.emit(str(exc))
                        if isinstance(exc,ProtocolError) and exc.code in ['E_TIMEOUT','E_RESTART','E_DISCONNECTED']:raise
                    poll=0
                if client and now>=poll:
                    r=client.request('STATUS');self.status.emit(r['data']);self.applications.emit(client.request('APPS')['data']);self.logs.emit(client.request('LOGS')['data'])
                    if 'filevault' in client.handshake.get('capabilities',[]):
                        r=client.request('NETINFO');self.network.emit(r['data'])
                        r=client.request('FV_STATUS')
                        if r['ok']:self.vault_status.emit(r['data'])
                    poll=now+1
            except Exception as exc:
                if client:
                    try:client.close()
                    except Exception:pass
                self.generation+=1;self.cancel_event.set();client=None;retry=time.monotonic()+2;self.connection.emit(False,'Reconnecting…' if desired else 'Disconnected');self.error.emit(str(exc))
        if client:client.close()
