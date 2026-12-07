"""Streaming FileVault client and verified portable backups. No whole-file buffers."""
import hashlib
import json
import os
from pathlib import Path,PurePosixPath
import tempfile
import time
from urllib.parse import quote
import zipfile
import zlib
from .protocol import ProtocolError

MAX_FILE=98304
def remote_path(path):
    if not isinstance(path,str) or not path.startswith('/') or len(path)>63:raise ProtocolError('E_PATH','Absolute virtual path required (63 characters max)')
    if path!='/':
        parts=path[1:].split('/')
        if len(parts)>4 or any(not p or len(p)>32 or p.startswith('.') or p in ['system','diagnostic.txt','core-state.txt'] for p in parts):raise ProtocolError('E_PATH','Reserved or invalid component')
        if any(not (c.isascii() and (c.isalnum() or c in '/ ._-')) for c in path):raise ProtocolError('E_PATH','Supported names: ASCII letters, numbers, spaces, dot, underscore and dash')
    encoded=quote(path,safe='/._-')
    if len(encoded)>80:raise ProtocolError('E_PATH','Encoded path exceeds 80 bytes')
    return encoded

def digest_file(path):
    digest=hashlib.sha256()
    with open(path,'rb') as stream:
        for block in iter(lambda:stream.read(4096),b''):digest.update(block)
    return digest.hexdigest()

class FileVault:
    def __init__(self,client,cancel=None,progress=None):self.client=client;self.cancel=cancel or (lambda:False);self.progress=progress or (lambda d:None)
    def call(self,command):
        response=self.client.request(command)
        if not response['ok']:raise ProtocolError(response['code'],command.split()[0])
        return response['data']
    def stat(self,path):return self.call('FV_STAT '+remote_path(path))
    def exists(self,path):
        try:return self.stat(path)
        except ProtocolError as exc:
            if exc.code=='E_NOT_FOUND':return None
            raise
    def listing(self,path='/'):
        entries=[];cursor=0
        for _ in range(9):
            page=self.call(f'FV_LIST {remote_path(path)} {cursor}');entries.extend(page['entries']);cursor=page['next']
            if cursor<0:return entries
        raise ProtocolError('E_FRAME','Directory pagination limit')
    def check_cancel(self):
        if self.cancel():raise ProtocolError('E_CANCELLED','Transfer cancelled')
    def upload(self,local,path,replace=False):
        remote_path(path);local=Path(local);size=local.stat().st_size
        if size>MAX_FILE:raise ProtocolError('E_SIZE',f'File limit is {MAX_FILE} bytes')
        if self.exists(path) and not replace:raise ProtocolError('E_EXISTS',path)
        sha=digest_file(local);tid=None;start=time.monotonic();offset=0
        try:
            self.check_cancel();tid=self.call(f'FV_PUT {remote_path(path)} {size}:{sha}')['id']
            with local.open('rb') as stream:
                for block in iter(lambda:stream.read(64),b''):
                    self.check_cancel();self.call(f'FV_CHUNK {tid}:{offset}:{len(block)}:{zlib.crc32(block)} {block.hex()}');offset+=len(block)
                    self.progress({'direction':'upload','path':path,'done':offset,'total':size,'bytes_per_second':offset/max(time.monotonic()-start,.001)})
            self.check_cancel();self.call(f'FV_END {tid} {sha}');tid=None
            return {'path':path,'size':size,'sha256':sha,'seconds':time.monotonic()-start,'bytes_per_second':size/max(time.monotonic()-start,.001)}
        finally:
            if tid is not None:
                try:self.call(f'FV_CANCEL {tid}')
                except Exception:pass
    def download(self,path,local,replace=False):
        local=Path(local)
        if local.exists() and not replace:raise ProtocolError('E_EXISTS',str(local))
        local.parent.mkdir(parents=True,exist_ok=True);part=None;tid=None;start=time.monotonic();offset=0;digest=hashlib.sha256()
        try:
            info=self.call('FV_GET '+remote_path(path));tid=info['id']
            descriptor,name=tempfile.mkstemp(prefix='.esp-download-',suffix='.part',dir=local.parent);part=Path(name)
            with os.fdopen(descriptor,'wb') as stream:
                while offset<info['size']:
                    self.check_cancel();length=min(64,info['size']-offset);r=self.call(f'FV_READ {tid}:{offset} {length}');block=bytes.fromhex(r['hex'])
                    if r['id']!=tid or r['offset']!=offset or r['length']!=length or len(block)!=length or zlib.crc32(block)!=r['crc']:raise ProtocolError('E_CRC','Download chunk mismatch')
                    stream.write(block);digest.update(block);offset+=length
                    self.progress({'direction':'download','path':path,'done':offset,'total':info['size'],'bytes_per_second':offset/max(time.monotonic()-start,.001)})
                stream.flush();os.fsync(stream.fileno())
            self.check_cancel()
            if digest.hexdigest()!=info['sha256']:raise ProtocolError('E_HASH','Downloaded content mismatch')
            self.call(f"FV_END {tid} {info['sha256']}");tid=None;os.replace(part,local);part=None
            return {'path':path,'local':str(local),'size':offset,'sha256':digest.hexdigest(),'seconds':time.monotonic()-start,'bytes_per_second':offset/max(time.monotonic()-start,.001)}
        finally:
            if tid is not None:
                try:self.call(f'FV_CANCEL {tid}')
                except Exception:pass
            if part:part.unlink(missing_ok=True)
    def walk(self,path='/'):
        directories=[];files=[]
        for entry in self.listing(path):
            full=path.rstrip('/')+'/'+entry['name'];remote_path(full)
            if entry['directory']:
                directories.append(full);d,f=self.walk(full);directories+=d;files+=f
            else:files.append(full)
        return directories,files
    def backup(self,destination):
        destination=Path(destination);temporary=destination.with_name(destination.name+'.part')
        directories,files=self.walk();manifest={'format':'esp-os-filevault','schema':1,'protocol':1,'device':self.client.handshake.get('device'),'directories':directories,'files':[]}
        try:
            with tempfile.TemporaryDirectory(prefix='esp-backup-') as temp,zipfile.ZipFile(temporary,'w',zipfile.ZIP_DEFLATED) as archive:
                for i,path in enumerate(files):
                    self.check_cancel();local=Path(temp)/str(i);info=self.download(path,local);archive.write(local,'files'+path);local.unlink();manifest['files'].append({k:info[k] for k in ['path','size','sha256']})
                archive.writestr('manifest.json',json.dumps(manifest,indent=2))
            verify_backup(temporary);os.replace(temporary,destination);return manifest
        finally:temporary.unlink(missing_ok=True)
    def restore_plan(self,archive):
        manifest=verify_backup(archive);status=self.call('FV_STATUS');telemetry=self.call('STATUS');replacements=[];delta=0
        current_dirs,current_files=self.walk();current=set(current_dirs+current_files)
        new_directories=0
        for path in manifest['directories']:
            old=self.exists(path)
            if old and not old['directory']:raise ProtocolError('E_TYPE','Directory/file conflict')
            if not old:new_directories+=1
        future_entries=len(current | set(manifest['directories']) | {entry['path'] for entry in manifest['files']})
        for entry in manifest['files']:
            old=self.exists(entry['path'])
            if old and old['directory']:raise ProtocolError('E_TYPE','Directory/file conflict')
            if old:replacements.append(entry['path'])
            delta+=entry['size']-(old['size'] if old else 0)
        maximum=max((entry['size'] for entry in manifest['files']),default=0)
        return {'manifest':manifest,'replacements':replacements,'new_bytes':delta,'entries_after':future_entries,'fits':future_entries<=64 and status['user_bytes']+delta<=status['quota'] and telemetry['fs_total']-telemetry['fs_used']>=max(0,delta)+maximum+24576+8192*new_directories}
    def restore(self,archive,replace=False):
        plan=self.restore_plan(archive)
        if not plan['fits']:raise ProtocolError('E_SPACE','Restore exceeds capacity/staging reserve')
        if plan['replacements'] and not replace:raise ProtocolError('E_CONFIRM','Existing files require explicit replacement confirmation')
        with zipfile.ZipFile(archive) as source,tempfile.TemporaryDirectory(prefix='esp-restore-') as temp:
            for path in sorted(plan['manifest']['directories'],key=lambda p:p.count('/')):
                old=self.exists(path)
                if not old:self.call('FV_MKDIR '+remote_path(path))
                elif not old['directory']:raise ProtocolError('E_TYPE','Directory conflict')
            for i,entry in enumerate(plan['manifest']['files']):
                self.check_cancel();local=Path(temp)/str(i)
                with source.open('files'+entry['path']) as src,local.open('wb') as dst:
                    for block in iter(lambda:src.read(4096),b''):dst.write(block)
                self.upload(local,entry['path'],replace=replace);local.unlink()
        return plan

def verify_backup(path):
    try:
        with zipfile.ZipFile(path) as archive:
            if archive.getinfo('manifest.json').file_size>32768:raise ValueError('Manifest too large')
            manifest=json.loads(archive.read('manifest.json'))
            if manifest.get('format')!='esp-os-filevault' or type(manifest.get('schema')) is not int or manifest.get('schema')!=1 or type(manifest.get('protocol')) is not int or manifest.get('protocol')!=1:raise ValueError('Incompatible manifest')
            files=manifest['files'];directories=manifest['directories']
            if not isinstance(files,list) or not isinstance(directories,list) or len(files)+len(directories)>64:raise ValueError('Entry limit')
            expected={'manifest.json'};paths=set()
            for directory in directories:
                remote_path(directory)
                if directory=='/' or directory in paths:raise ValueError('Duplicate directory')
                paths.add(directory)
            for entry in files:
                full=entry['path'];remote_path(full)
                if full=='/' or full in paths:raise ValueError('Duplicate or invalid file')
                paths.add(full);name='files'+full;expected.add(name)
                size=entry['size'];digest=hashlib.sha256();count=0
                if type(size) is not int or size<0 or size>MAX_FILE:raise ValueError('Invalid size')
                if archive.getinfo(name).file_size!=size:raise ValueError('Incomplete file')
                with archive.open(name) as stream:
                    for block in iter(lambda:stream.read(4096),b''):count+=len(block);digest.update(block)
                if count!=size or digest.hexdigest()!=entry['sha256']:raise ValueError('SHA-256 mismatch')
            if sum(e['size'] for e in files)>196608 or len(archive.namelist())!=len(expected) or set(archive.namelist())!=expected:raise ValueError('Unexpected/missing archive entries')
            for full in paths:
                parent=str(PurePosixPath(full).parent)
                if parent!='/' and parent not in directories:raise ValueError('Missing parent directory')
            return manifest
    except (ValueError,KeyError,TypeError,OSError,zipfile.BadZipFile,RuntimeError) as exc:raise ProtocolError('E_BACKUP',str(exc)) from exc
