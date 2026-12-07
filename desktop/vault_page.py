"""Native FileVault file browser, bounded job queue and local previews."""
import json
from pathlib import Path
import tempfile
from PySide6.QtCore import Qt,QUrl
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QLineEdit,QTableWidget,QTableWidgetItem,QHeaderView,QFileDialog,QInputDialog,QMessageBox,QProgressBar,QDialog,QPlainTextEdit,QStyle,QSpinBox)
from .filevault import remote_path

class VaultPage(QWidget):
    def __init__(self,worker,request,online):
        super().__init__();self.worker=worker;self.request=request;self.online=online;self.path='/';self.entries=[];self.next_job=0;self.rows={};self.pending={};self.restore_preview=None;self.preview_cache=tempfile.TemporaryDirectory(prefix='esp-preview-');self.setAcceptDrops(True)
        layout=QVBoxLayout(self);layout.setContentsMargins(0,0,0,0)
        top=QHBoxLayout();self.activate=QPushButton('Start FileVault');self.activate.clicked.connect(lambda:self.request('START filevault'));top.addWidget(self.activate);refresh=QPushButton('Refresh');refresh.clicked.connect(self.refresh);top.addWidget(refresh);self.search=QLineEdit();self.search.setPlaceholderText('Filter this folder…');self.search.textChanged.connect(self.filter);top.addWidget(self.search);layout.addLayout(top)
        self.breadcrumb=QHBoxLayout();layout.addLayout(self.breadcrumb);self.capacity=QProgressBar();self.capacity.setRange(0,262144);self.capacity.setFormat('Connect and start FileVault to read storage');layout.addWidget(self.capacity)
        quota_row=QHBoxLayout();quota_row.addWidget(QLabel('User quota (bytes)'));self.quota=QSpinBox();self.quota.setRange(4096,196608);self.quota.setValue(196608);quota_row.addWidget(self.quota);save_quota=QPushButton('Save quota over USB');save_quota.clicked.connect(lambda:self.request('FV_QUOTA '+str(self.quota.value())));quota_row.addWidget(save_quota);quota_row.addStretch();layout.addLayout(quota_row)
        self.files=QTableWidget(0,4);self.files.setHorizontalHeaderLabels(['Name','Type','Size','Modified']);self.files.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch);self.files.setSelectionBehavior(QTableWidget.SelectRows);self.files.setSelectionMode(QTableWidget.ExtendedSelection);self.files.setEditTriggers(QTableWidget.NoEditTriggers);self.files.cellDoubleClicked.connect(self.open_entry);layout.addWidget(self.files,3)
        self.buttons={}
        for actions in [[('Upload','upload'),('Download','download'),('New file','empty'),('New folder','mkdir'),('Rename','rename'),('Delete','delete')],[('Preview','preview'),('Back up','backup'),('Restore…','restore')]]:
            row=QHBoxLayout()
            for label,operation in actions:
                button=QPushButton(label);button.clicked.connect(lambda checked=False,op=operation:self.action(op));row.addWidget(button);self.buttons[operation]=button
            row.addStretch();layout.addLayout(row)
        self.queue=QTableWidget(0,4);self.queue.setHorizontalHeaderLabels(['Transfer','State','Progress','Speed']);self.queue.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch);self.queue.setEditTriggers(QTableWidget.NoEditTriggers);layout.addWidget(self.queue,1)
        cancel=QPushButton('Cancel active transfer');cancel.clicked.connect(lambda:getattr(self.worker,'cancel_current',lambda:None)());layout.addWidget(cancel);self.info=QLabel('Protected storage · verified staged writes · timestamps unavailable');self.info.setWordWrap(True);layout.addWidget(self.info);self.crumbs()
        if hasattr(worker,'vault_result'):
            worker.vault_result.connect(self.result);worker.transfer_progress.connect(self.progress);worker.transfer_done.connect(self.done);worker.vault_status.connect(self.storage)
    def job(self,operation,args):
        if not self.online():self.info.setText('Connect a device first');return
        if self.queue.rowCount()>=100:
            removable=next((i for i in range(self.queue.rowCount()) if self.queue.item(i,1).text() not in ['Queued','Transferring']),None)
            if removable is None:self.info.setText('Transfer queue full; wait for an active job');return
            self.queue.removeRow(removable);self.rows={k:r-(r>removable) for k,r in self.rows.items() if r!=removable}
        self.next_job+=1;number=self.next_job;row=self.queue.rowCount();self.queue.insertRow(row);self.rows[number]=row
        for col,text in enumerate([operation+' '+str(args.get('path',args.get('destination',''))),'Queued','—','—']):self.queue.setItem(row,col,QTableWidgetItem(text))
        if not self.worker.submit(('vault',{'job':number,'operation':operation,'args':args})):self.queue.item(row,1).setText('Rejected: worker queue full')
        return number
    def refresh(self):self.job('list',{'path':self.path})
    def selected(self):return [self.entries[i] for i in sorted(set(index.row() for index in self.files.selectedIndexes()))]
    def full(self,name):return self.path.rstrip('/')+'/'+name
    def crumbs(self):
        while self.breadcrumb.count():
            item=self.breadcrumb.takeAt(0)
            if item.widget():item.widget().deleteLater()
        paths=[('/', 'FileVault')];current=''
        for part in self.path.strip('/').split('/'):
            if part:current+='/'+part;paths.append((current,part))
        for path,name in paths:
            button=QPushButton(name);button.clicked.connect(lambda checked=False,p=path:self.navigate(p));self.breadcrumb.addWidget(button)
        self.breadcrumb.addStretch()
    def navigate(self,path):self.path=path;self.crumbs();self.refresh()
    def filter(self):
        needle=self.search.text().casefold()
        for i,e in enumerate(self.entries):self.files.setRowHidden(i,needle not in e['name'].casefold())
    def open_entry(self,row,column):
        if self.entries[row]['directory']:self.navigate(self.full(self.entries[row]['name']))
        else:self.action('preview')
    def enqueue_upload(self,paths):
        for local in paths:
            if not Path(local).is_file():self.info.setText('Drop files, not directories');continue
            remote=self.full(Path(local).name)
            try:remote_path(remote)
            except Exception as exc:self.info.setText(str(exc));continue
            exists=any(e['name']==Path(local).name for e in self.entries)
            if exists and QMessageBox.question(self,'Replace file?',f'Replace {remote}? The old file remains until verification succeeds.')!=QMessageBox.Yes:continue
            self.job('upload',{'local':str(local),'path':remote,'replace':exists})
    def action(self,operation):
        if not self.online():self.info.setText('Connect a device first');return
        selected=self.selected()
        if operation=='upload':paths,_=QFileDialog.getOpenFileNames(self,'Upload files');self.enqueue_upload(paths)
        elif operation in ['download','preview']:
            if not selected:return
            if operation=='preview':
                entry=selected[0]
                if entry['directory']:return
                local=Path(self.preview_cache.name)/entry['name'];self.job('preview',{'path':self.full(entry['name']),'local':str(local),'replace':True})
            else:
                folder=QFileDialog.getExistingDirectory(self,'Download to folder')
                if not folder:return
                for e in selected:
                    if e['directory']:continue
                    local=Path(folder)/e['name'];replace=local.exists()
                    if replace and QMessageBox.question(self,'Replace local file?',str(local))!=QMessageBox.Yes:continue
                    self.job('download',{'path':self.full(e['name']),'local':str(local),'replace':replace})
        elif operation in ['mkdir','empty','rename']:
            if operation=='rename' and len(selected)!=1:return
            name,ok=QInputDialog.getText(self,operation.title(),'Name (ASCII, maximum 32 characters):',text=selected[0]['name'] if operation=='rename' else '')
            if not ok:return
            try:path=remote_path(self.full(name))
            except Exception as exc:self.info.setText(str(exc));return
            if operation=='mkdir':self.request('FV_MKDIR '+path)
            elif operation=='rename':self.request('FV_RENAME '+remote_path(self.full(selected[0]['name']))+' '+path)
            else:
                local=Path(self.preview_cache.name)/'empty';local.write_bytes(b'');self.job('upload',{'local':str(local),'path':self.full(name),'replace':False})
        elif operation=='delete':
            if selected and QMessageBox.question(self,'Delete selected items?',f'Delete {len(selected)} selected item(s)? Directories must be empty.')==QMessageBox.Yes:
                for e in selected:self.request('FV_DELETE '+remote_path(self.full(e['name'])))
        elif operation=='backup':
            path,_=QFileDialog.getSaveFileName(self,'Verified FileVault backup','','ZIP archives (*.zip)')
            if path:self.job('backup',{'destination':path})
        elif operation=='restore':
            path,_=QFileDialog.getOpenFileName(self,'Inspect FileVault backup','','ZIP archives (*.zip)')
            if path:self.job('restore_plan',{'archive':path})
    def result(self,operation,payload):
        value=payload['value']
        if operation=='list':
            self.path=value['path'];self.crumbs();self.entries=value['entries'];self.files.setRowCount(len(self.entries))
            for row,e in enumerate(self.entries):
                for col,text in enumerate([e['name'],'Folder' if e['directory'] else 'File','—' if e['directory'] else f"{e['size']:,} B",'Unavailable']):self.files.setItem(row,col,QTableWidgetItem(text))
                self.files.item(row,0).setIcon(self.style().standardIcon(QStyle.SP_DirIcon if e['directory'] else QStyle.SP_FileIcon))
            self.storage(value['storage']);self.filter()
        elif operation=='restore_plan':
            plan=value
            if not plan['fits']:self.info.setText('Restore rejected: capacity/staging reserve insufficient');return
            message=f"Verified backup: {len(plan['manifest']['files'])} files, {len(plan['manifest']['directories'])} folders.\nReplace {len(plan['replacements'])} existing files?\n"+'\n'.join(plan['replacements'][:12])
            if QMessageBox.question(self,'Confirm restore',message)==QMessageBox.Yes:self.job('restore',{'archive':payload['args']['archive'],'replace':True})
        elif operation=='preview':self.preview(Path(value['local']))
        elif operation in ['upload','restore']:self.refresh()
    def progress(self,data):
        row=self.rows.get(data['job'])
        if row is None:return
        for col,text in [(1,'Transferring'),(2,f"{data['done']:,} / {data['total']:,} B"),(3,f"{data['bytes_per_second']/1024:.2f} KiB/s")]:self.queue.item(row,col).setText(text)
    def done(self,data):
        row=self.rows.get(data['job'])
        if row is not None:self.queue.item(row,1).setText(data['status'])
        self.info.setText(data['status'])
    def storage(self,data):
        self.capacity.setMaximum(data['quota']);self.capacity.setValue(data['user_bytes']);self.capacity.setFormat(f"User files: {data['user_bytes']:,} / {data['quota']:,} B quota · transfer {'active' if data['busy'] else 'idle'}")
        if not self.quota.hasFocus():self.quota.setValue(data['quota'])
    def preview(self,path):
        dialog=QDialog(self);dialog.setWindowTitle('Local preview · '+path.name);dialog.resize(800,600);layout=QVBoxLayout(dialog)
        try:
            if path.suffix.lower() in ['.png','.jpg','.jpeg','.bmp','.gif','.webp']:
                from PIL import Image
                with Image.open(path) as im:
                    if im.width*im.height>4000000:raise ValueError('Image dimensions exceed preview safety limit')
                label=QLabel();label.setPixmap(QPixmap(str(path)).scaled(760,550,Qt.KeepAspectRatio,Qt.SmoothTransformation));layout.addWidget(label)
            else:
                text=path.read_text(encoding='utf-8')
                if '\x00' in text:raise ValueError('Binary data is not a text preview')
                edit=QPlainTextEdit(text);edit.setReadOnly(True);layout.addWidget(edit)
            dialog.exec()
        except Exception as exc:QMessageBox.information(self,'Preview unavailable',str(exc))
    def dragEnterEvent(self,event):
        if event.mimeData().hasUrls():event.acceptProposedAction()
    def dropEvent(self,event):self.enqueue_upload([url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]);event.acceptProposedAction()
