"""Version 1 client; transport-independent request matching and finite deadlines."""
import json
import socket
import time
import serial
from serial.tools import list_ports

class ProtocolError(Exception):
    def __init__(self,code,message=''):
        self.code=code
        super().__init__(f'{code}: {message}')

def ports():
    return [p.device for p in list_ports.comports() if (p.vid,p.pid)==(0x1a86,0x7523)]

def detect():
    found=ports()
    if len(found)!=1:raise ProtocolError('E_DEVICE',f'Expected one CH340 adapter, found {found}')
    return found[0]

class SerialTransport:
    def __init__(self,port=None):
        self.port=port or detect()
        self.io=serial.Serial(port=None,baudrate=115200,timeout=.1,write_timeout=1)
        self.io.dtr=False;self.io.rts=False;self.io.port=self.port;self.io.open()
    def write(self,data):self.io.write(data)
    def read(self):return self.io.read_until(b'\n',4097)
    def close(self):self.io.close()

class TcpTransport:
    # Local Wi-Fi may delay a complete response under contention. No command retry.
    request_timeout=8
    def __init__(self,address=('192.168.4.1',7341)):
        self.io=socket.create_connection(address,timeout=2);self.io.settimeout(.1);self.io.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
    def write(self,data):self.io.sendall(data)
    def read(self):
        try:
            data=self.io.recv(4097)
            if not data:raise ProtocolError('E_DISCONNECTED','TCP peer closed')
            return data
        except socket.timeout:return b''
    def close(self):self.io.close()

class Client:
    def __init__(self,transport,evidence=None):
        self.transport=transport;self.sequence=0;self.buffer=b'';self.evidence=evidence;self.handshake={}
    def request(self,command,timeout=None):
        if timeout is None:timeout=getattr(self.transport,"request_timeout",3)
        self.sequence=self.sequence%0xffffffff+1
        payload=f'{self.sequence} {command}\n'.encode('ascii')
        if len(payload)-1>192:raise ProtocolError('E_FRAME','Request exceeds 192 bytes')
        if '\n' in command or '\r' in command:raise ProtocolError('E_INPUT','Only one request is allowed')
        start=time.monotonic();self.transport.write(payload)
        while time.monotonic()-start<timeout:
            if b'\n' not in self.buffer:
                self.buffer+=self.transport.read()
                if len(self.buffer)>8192:raise ProtocolError('E_FRAME','Receive buffer limit')
                continue
            raw,self.buffer=self.buffer.split(b'\n',1)
            if len(raw)>4096:raise ProtocolError('E_FRAME','Response exceeds 4096 bytes')
            try:response=json.loads(raw)
            except (ValueError,UnicodeError):continue
            if not isinstance(response,dict):continue
            if response.get('event')=='boot':raise ProtocolError('E_RESTART','Device restarted')
            if response.get('id')!=self.sequence:continue
            if response.get('v')!=1:raise ProtocolError('E_VERSION','Unexpected response version')
            if self.evidence:
                safe_command=command.split()[0] if command.startswith(('AUTH ','IA_BIND ','RP_')) else command
                safe_response={**response,'data':'<redacted>'} if command=='NETKEY' or command.startswith(('RP_ENABLE ','RP_ALLOW ')) else response
                if command.startswith('RP_POLL ') and isinstance(response.get('data'),dict):
                    safe_data=dict(response['data'])
                    if safe_data.get('action'):safe_data['action']={**safe_data['action'],'payload':'<redacted>'}
                    safe_response={**response,'data':safe_data}
                if command.startswith('RP_TICK ') and isinstance(response.get('data'),dict):
                    safe_data=dict(response['data'])
                    if isinstance(safe_data.get('v'),list) and len(safe_data['v'])==4:
                        safe_data['v']=[*safe_data['v'][:2],'<redacted>',safe_data['v'][3]]
                    safe_response={**response,'data':safe_data}
                self.evidence.write(json.dumps({'time':time.time(),'command':safe_command,'response':safe_response,'rtt_ms':(time.monotonic()-start)*1000})+'\n');self.evidence.flush()
            return response
        raise ProtocolError('E_TIMEOUT',command.split()[0])
    def hello(self):
        reply=self.request('HELLO 1')
        if not reply['ok']:raise ProtocolError(reply['code'])
        self.handshake=reply['data'];return self.handshake
    def close(self):self.transport.close()
