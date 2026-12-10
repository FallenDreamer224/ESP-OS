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

class RemoteAwareClient:
    """Keep the USB lease between serialized transfer requests, never resend a mutation."""
    def __init__(self,client,agent):self.client=client;self.agent=agent;self.next_remote=0
    def __getattr__(self,name):return getattr(self.client,name)
    def request(self,command,timeout=None):
        if self.agent and self.agent.enabled and command.split()[0] in ['FV_PUT','FV_END','BIO_SAVE','BIO_LOAD','PIX_SAVE','NN_LOAD']:
            self.agent.disable('Storage mutation — controls released; fresh local enable and approval required')
            self.agent.service(self.client)
        if self.agent and not command.startswith('RP_') and time.monotonic()>=self.next_remote:
            self.agent.service(self.client);self.next_remote=time.monotonic()+.08
        return self.client.request(command,timeout)

class ServicesWorker(DeviceWorker):
    firmware_progress=Signal(str)
    firmware_done=Signal(dict)
    studio_result=Signal(str,object)
    studio_progress=Signal(dict)
    studio_done=Signal(dict)
    vault_result=Signal(str,object)
    transfer_progress=Signal(dict)
    transfer_done=Signal(dict)
    secrets=Signal(dict)
    network=Signal(dict)
    vault_status=Signal(dict)
    def __init__(self):super().__init__();self.cancel_event=threading.Event();self.generation=0;self.cancel_serial=0;self.remote_agent=None;self.remote_http={};self.firmware_busy=False;self.firmware_cancel=threading.Event()
    def submit(self,command):
        if self.firmware_busy:
            self.error.emit("Firmware Hub owns USB; wait for completion");return False
        if command[0]=="firmware":self.firmware_busy=True;self.firmware_cancel.clear()
        if command[0] in ['connect','connect_tcp','disconnect']:
            self.generation+=1;self.cancel_event.set()
            if self.remote_agent:self.remote_agent.disconnected()
        if command[0] in ['vault','studio','remote']:command=(command[0],{**command[1],'generation':self.generation})
        if command[0]=='studio':command=('studio',{**command[1],'cancel_serial':self.cancel_serial})
        if command[0]=='request':command=(*command,self.generation)
        accepted=super().submit(command)
        if not accepted and command[0]=="firmware":self.firmware_busy=False
        return accepted
    def cancel_current(self):self.cancel_serial+=1;self.cancel_event.set()
    def shutdown(self):self.cancel_event.set();super().shutdown()
    def run(self):
        client=None;desired=None;retry=0;poll=0;inventory=0;details=0;creative=None
        while self.active:
            now=time.monotonic()
            if now>=inventory:self.inventory.emit(ports());inventory=now+2
            try:command=self.commands.get(timeout=.01 if self.remote_agent and self.remote_agent.enabled else .05)
            except queue.Empty:command=None
            try:
                if command and command[0]=='firmware':
                    job=command[1];self.generation+=1;self.cancel_event.set();desired=None
                    try:
                        if self.remote_agent:
                            self.remote_agent.disable('Firmware Hub exclusive USB')
                            if client:self.remote_agent.service(client)
                        if client:
                            if not isinstance(client.transport,SerialTransport):raise RuntimeError('Disconnect network transport before USB firmware work')
                            apps=client.request('APPS')
                            if not apps['ok']:raise RuntimeError('Cannot establish application state')
                            for a in reversed(apps['data']):
                                if a['state']=='running':
                                    result=client.request('STOP '+a['id'])
                                    if not result['ok']:raise RuntimeError('Cannot safely stop '+a['id'])
                            client.close();client=None
                        self.connection.emit(False,'Firmware Hub owns USB')
                        from .firmware_hub import Hub
                        hub=Hub(self.firmware_progress.emit,self.firmware_cancel)
                        op=job['operation'];device=job.get('device')
                        if op=='detect':value=hub.detect();device=value
                        elif op=='backup':value=hub.backup(device)
                        elif op=='install':value=hub.install(job['path'],device)
                        elif op=='restore':value=hub.restore(job['path'],device)
                        else:raise ValueError('Unknown firmware operation')
                        hub.run(device['port'],'flash-id',reset=True)
                        self.firmware_done.emit({'ok':True,'operation':op,'value':value})
                    except Exception as exc:self.firmware_done.emit({'ok':False,'error':str(exc)})
                    finally:
                        self.firmware_busy=False
                        if client:client.close();client=None
                    continue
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
                    hello=client.hello();client=RemoteAwareClient(client,self.remote_agent);creative=Studio(client);self.connection.emit(True,f"{label} · {hello['device']} · Core {hello['firmware']}")
                    self.applications.emit(client.request('APPS')['data']);poll=0
                if client and command and command[0]=='remote':
                    job=command[1]
                    if job['generation']==self.generation and self.remote_agent:
                        try:self.remote_agent.control(client,job['operation'],job.get('args',{}))
                        except Exception as exc:self.remote_agent.disable('Remote PC operation rejected');self.error.emit(str(exc))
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
                if client and self.remote_agent:
                    try:self.remote_agent.service(client)
                    except Exception as exc:
                        self.remote_agent.disable('Remote PC connection or authorization lost');self.error.emit(str(exc))
                        if isinstance(exc,ProtocolError) and exc.code in ['E_TIMEOUT','E_RESTART','E_DISCONNECTED']:raise
                if client and now>=poll:
                    remote_busy=bool(self.remote_agent and self.remote_agent.enabled)
                    r=client.request('STATUS');self.status.emit(r['data'])
                    if not remote_busy or time.monotonic()>=details:
                        self.applications.emit(client.request('APPS')['data'])
                        if not remote_busy:self.logs.emit(client.request('LOGS')['data'])
                        if 'filevault' in client.handshake.get('capabilities',[]):
                            r=client.request('NETINFO');self.network.emit(r['data'])
                            if isinstance(client.transport,SerialTransport) and 'remote_pc' in client.handshake.get('capabilities',[]):
                                diagnostic=client.request('RP_HTTP');self.remote_http=diagnostic['data'] if diagnostic['ok'] else {}
                            r=client.request('FV_STATUS')
                            if r['ok']:self.vault_status.emit(r['data'])
                        details=time.monotonic()+(3 if remote_busy else 1)
                    poll=time.monotonic()+1

            except Exception as exc:
                if client:
                    try:client.close()
                    except Exception:pass
                self.generation+=1;self.cancel_event.set();client=None;
                if self.remote_agent:self.remote_agent.disconnected()
                retry=time.monotonic()+2;self.connection.emit(False,'Reconnecting…' if desired else 'Disconnected');self.error.emit(str(exc))
        if client:client.close()
