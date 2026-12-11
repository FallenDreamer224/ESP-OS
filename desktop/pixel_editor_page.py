"""Native host editing and palette workspace; never requests ESP32 rendering."""
from pathlib import Path

from PIL import Image
from PySide6.QtCore import Qt, Signal, QRect
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QShortcut, QKeySequence, QPixmap, QIcon
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QScrollArea,QSplitter,
    QLabel,QComboBox,QSpinBox,QCheckBox,QPushButton,QListWidget,QListWidgetItem,QLineEdit,
    QFileDialog,QMessageBox,QColorDialog,QInputDialog,QTabWidget)

from .pixel_document import PixelDocument,load_palette,palette_text,extract_palette,palette_stats


class EditorCanvas(QWidget):
    pressed=Signal(int,int)
    moved=Signal(int,int)
    released=Signal(int,int)

    def __init__(self):
        super().__init__()
        self.setMouseTracking(True)
        self.zoom=6
        self.grid=False
        self.image=QImage()
        self.selection=None
        self.dragging=False

    def set_image(self,im):
        raw=im.convert('RGBA').tobytes()
        self.image=QImage(raw,im.width,im.height,im.width*4,QImage.Format_RGBA8888).copy()
        self.resize(im.width*self.zoom,im.height*self.zoom)
        self.setMinimumSize(self.size())
        self.update()

    def set_zoom(self,n):
        self.zoom=n
        if not self.image.isNull():
            self.setMinimumSize(1,1)
            self.resize(self.image.width()*n,self.image.height()*n)
            self.setMinimumSize(self.size())
        self.update()

    def position(self,event):
        return (int(event.position().x())//self.zoom,int(event.position().y())//self.zoom)

    def mousePressEvent(self,event):
        if event.button()==Qt.LeftButton:
            self.dragging=True
            self.pressed.emit(*self.position(event))

    def mouseMoveEvent(self,event):
        self.moved.emit(*self.position(event))

    def mouseReleaseEvent(self,event):
        if event.button()==Qt.LeftButton:
            self.dragging=False
            self.released.emit(*self.position(event))

    def paintEvent(self,event):
        painter=QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform,False)
        painter.fillRect(event.rect(),QColor('#1d2938'))
        step=max(4,self.zoom*4)
        left=event.rect().left()//step*step
        top=event.rect().top()//step*step
        for y in range(top,event.rect().bottom()+step,step):
            for x in range(left,event.rect().right()+step,step):
                if (x//step+y//step)&1:
                    painter.fillRect(x,y,step,step,QColor('#2b3b50'))
        if self.image.isNull():
            return
        painter.drawImage(QRect(0,0,self.image.width()*self.zoom,self.image.height()*self.zoom),self.image)
        if self.grid and self.zoom>=6:
            painter.setPen(QPen(QColor(130,160,190,80),1))
            x0=max(0,event.rect().left()//self.zoom)
            x1=min(self.image.width(),event.rect().right()//self.zoom+1)
            y0=max(0,event.rect().top()//self.zoom)
            y1=min(self.image.height(),event.rect().bottom()//self.zoom+1)
            for x in range(x0,x1+1):
                painter.drawLine(x*self.zoom,y0*self.zoom,x*self.zoom,y1*self.zoom)
            for y in range(y0,y1+1):
                painter.drawLine(x0*self.zoom,y*self.zoom,x1*self.zoom,y*self.zoom)
        if self.selection:
            x0,y0,x1,y1=self.selection
            painter.setPen(QPen(QColor('#fff1a5'),1,Qt.DashLine))
            painter.drawRect(x0*self.zoom,y0*self.zoom,(x1-x0)*self.zoom,(y1-y0)*self.zoom)


class PixelEditorPage(QWidget):
    """set_frame(frame) loads a verified generated frame without changing source."""
    def __init__(self):
        super().__init__()
        self.document=PixelDocument()
        self.dirty=False
        self.updating=False
        self.start_point=None
        self.previous=None
        self.color=(255,255,255,255)
        self.project_path=None
        outer=QVBoxLayout(self)
        self.provenance=QLabel()
        self.provenance.setWordWrap(True)
        outer.addWidget(self.provenance)
        toolbar=QHBoxLayout()
        self.tool=QComboBox()
        self.tool.addItems(['Pencil','Eraser','Picker','Fill','Line','Rectangle','Ellipse','Selection'])
        self.tool.setToolTip('Drawing affects the selected unlocked layer. Selection supports clear, flip and move.')
        toolbar.addWidget(self.tool)
        self.color_button=QPushButton('Color #ffffff')
        self.color_button.clicked.connect(self.choose_color)
        toolbar.addWidget(self.color_button)
        self.brush=QSpinBox();self.brush.setRange(1,16);self.brush.setValue(1);self.brush.setPrefix('Brush ')
        toolbar.addWidget(self.brush)
        self.zoom=QSpinBox();self.zoom.setRange(1,32);self.zoom.setValue(6);self.zoom.setPrefix('Zoom ')
        toolbar.addWidget(self.zoom)
        grid=QCheckBox('Grid');grid.toggled.connect(lambda b:(setattr(self.canvas,'grid',b),self.canvas.update()))
        toolbar.addWidget(grid)
        for text,fn in [('Undo',self.undo),('Redo',self.redo)]:
            button=QPushButton(text);button.clicked.connect(fn);toolbar.addWidget(button)
        outer.addLayout(toolbar)
        splitter=QSplitter()
        self.canvas=EditorCanvas()
        area=QScrollArea();area.setWidget(self.canvas);area.setWidgetResizable(False);area.setAlignment(Qt.AlignCenter)
        splitter.addWidget(area)
        self.zoom.valueChanged.connect(self.canvas.set_zoom)
        self.canvas.pressed.connect(self.press)
        self.canvas.moved.connect(self.move)
        self.canvas.released.connect(self.release)
        panels=QTabWidget();panels.setMinimumWidth(270);panels.setMaximumWidth(360)
        panels.addTab(self.layer_panel(),'Layers')
        panels.addTab(self.palette_panel(),'Palette Studio')
        splitter.addWidget(panels);splitter.setStretchFactor(0,1)
        outer.addWidget(splitter,1)
        actions=QHBoxLayout()
        for text,fn in [('New host canvas',self.new_canvas),('Open project',self.open_project),('Save project',self.save_project),('Export composed PNG',self.export_png)]:
            button=QPushButton(text);button.clicked.connect(fn);actions.addWidget(button)
        outer.addLayout(actions)
        self.notice=QLabel('Open a generated image from Advanced Generator to retain its ESP32 source. Editing and palette operations run on Windows; original indexed bytes remain preserved.')
        self.notice.setWordWrap(True);outer.addWidget(self.notice)
        self.cursor=QLabel();outer.addWidget(self.cursor)
        for sequence,fn in [('Ctrl+Z',self.undo),('Ctrl+Y',self.redo),('Ctrl+S',self.save_project)]:
            shortcut=QShortcut(QKeySequence(sequence),self);shortcut.setContext(Qt.WidgetWithChildrenShortcut);shortcut.activated.connect(fn)
        self.refresh()

    def layer_panel(self):
        panel=QWidget();layout=QVBoxLayout(panel)
        self.layer_list=QListWidget();self.layer_list.currentRowChanged.connect(self.select_layer);layout.addWidget(self.layer_list,1)
        form=QFormLayout()
        self.layer_name=QLineEdit();self.layer_name.setMaxLength(80);self.layer_name.editingFinished.connect(lambda:self.change_layer(name=self.layer_name.text()))
        form.addRow('Layer name',self.layer_name)
        self.visible=QCheckBox('Visible');self.visible.toggled.connect(lambda b:self.change_layer(visible=b));form.addRow(self.visible)
        self.locked=QCheckBox('Locked');self.locked.toggled.connect(lambda b:self.change_layer(locked=b));form.addRow(self.locked)
        self.opacity=QSpinBox();self.opacity.setRange(0,255);self.opacity.valueChanged.connect(lambda n:self.change_layer(opacity=n));form.addRow('Opacity',self.opacity)
        self.blend=QComboBox();self.blend.addItems(PixelDocument.BLENDS);self.blend.currentTextChanged.connect(lambda s:self.change_layer(blend=s));form.addRow('Blend',self.blend)
        layout.addLayout(form)
        for text,fn in [('Add transparent layer',lambda:self.mutate(self.document.add_layer)),('Duplicate layer',lambda:self.mutate(self.document.duplicate_layer)),('Move toward front',lambda:self.mutate(lambda:self.document.move_layer(1))),('Move toward back',lambda:self.mutate(lambda:self.document.move_layer(-1))),('Delete selected layer',self.delete_layer),('Clear selection',lambda:self.mutate(lambda:self.document.transform_layer('clear selection'))),('Move selection',self.move_selection)]:
            button=QPushButton(text);button.clicked.connect(fn);layout.addWidget(button)
        row=QHBoxLayout()
        for text,action in [('Flip H','flip horizontal'),('Flip V','flip vertical'),('Turn 180°','rotate 180')]:
            button=QPushButton(text);button.clicked.connect(lambda checked=False,a=action:self.mutate(lambda:self.document.transform_layer(a)));row.addWidget(button)
        layout.addLayout(row)
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(panel)
        return scroll

    def palette_panel(self):
        panel=QWidget();layout=QVBoxLayout(panel)
        self.palette_info=QLabel();self.palette_info.setWordWrap(True);layout.addWidget(self.palette_info)
        self.palette_list=QListWidget();self.palette_list.setViewMode(QListWidget.IconMode);self.palette_list.setIconSize(QPixmap(22,22).size());self.palette_list.setResizeMode(QListWidget.Adjust)
        self.palette_list.itemClicked.connect(self.pick_palette);self.palette_list.itemDoubleClicked.connect(self.edit_palette_color);layout.addWidget(self.palette_list,1)
        self.palette_lock=QCheckBox('Lock working palette');self.palette_lock.toggled.connect(self.lock_palette);layout.addWidget(self.palette_lock)
        self.palette_count=QSpinBox();self.palette_count.setRange(2,256);self.palette_count.setValue(32);self.palette_count.setPrefix('Extract colors ');layout.addWidget(self.palette_count)
        for text,fn in [('Import palette',self.import_palette),('Export palette',self.export_palette),('Extract from composite',self.extract_composite),('Extract from reference image',self.extract_reference),('Remap selected layer',self.remap_layer),('Replace paint color on layer',self.replace_color)]:
            button=QPushButton(text);button.clicked.connect(fn);layout.addWidget(button)
        note=QLabel('Windows palette operations, 1–256 colors. Double-click a swatch to edit. Alpha is preserved during remapping; these limits do not change embedded palette capacity.')
        note.setWordWrap(True);layout.addWidget(note)
        return panel

    def refresh(self,lists=True):
        self.updating=True
        try:
            d=self.document
            self.provenance.setText(f'{d.provenance} · {d.width}×{d.height} · original descriptor retained in project/export')
            self.canvas.selection=d.selection
            self.canvas.set_image(d.composite())
            if lists:
                self.layer_list.clear()
                for l in reversed(d.layers):
                    self.layer_list.addItem(('◉ ' if l.visible else '○ ')+l.name+(' [locked]' if l.locked else ''))
                self.layer_list.setCurrentRow(len(d.layers)-1-d.active)
                l=d.layers[d.active]
                self.layer_name.setText(l.name);self.visible.setChecked(l.visible);self.locked.setChecked(l.locked);self.opacity.setValue(l.opacity);self.blend.setCurrentText(l.blend)
                self.palette_list.clear()
                for index,c in enumerate(d.palette):
                    pixmap=QPixmap(22,22);pixmap.fill(QColor(*c));item=QListWidgetItem(QIcon(pixmap),str(index));item.setData(Qt.UserRole,c);item.setToolTip('#%02x%02x%02x'%c);self.palette_list.addItem(item)
                stats=palette_stats(d.palette)
                self.palette_info.setText(f'{stats["colors"]} host colors · {stats["duplicates"]} duplicates · max luminance contrast {stats["max_contrast"]:.2f}:1')
                self.palette_lock.setChecked(d.palette_locked)
        finally:
            self.updating=False

    def mutate(self,fn):
        try:
            fn();self.dirty=True;self.notice.setText('Host edit applied; original ESP32 data remains unchanged');self.refresh()
        except Exception as exc:
            self.notice.setText(str(exc));self.refresh()

    def select_layer(self,row):
        if not self.updating and row>=0:
            self.document.active=len(self.document.layers)-1-row;self.refresh()

    def change_layer(self,**changes):
        if not self.updating and any(getattr(self.document.layers[self.document.active],k)!=v for k,v in changes.items()):
            self.mutate(lambda:self.document.set_layer(**changes))

    def press(self,x,y):
        d=self.document
        if not (0<=x<d.width and 0<=y<d.height):
            return
        tool=self.tool.currentText().lower()
        if tool=='picker':
            self.color=d.composite().getpixel((x,y));self.update_color();return
        self.start_point=self.previous=(x,y)
        if tool=='selection':
            d.select((x,y),(x,y));self.refresh(False);return
        try:
            d.editable();d.checkpoint()
            if tool in ('pencil','eraser','fill'):
                d.paint(tool,(x,y),color=self.color,brush=self.brush.value(),checkpoint=False)
                self.dirty=True;self.refresh(False)
            if tool=='fill':
                self.start_point=None
        except ValueError as exc:
            self.start_point=None;self.notice.setText(str(exc))

    def move(self,x,y):
        self.cursor.setText(f'Pixel ({x}, {y})'+(f' · selection {self.document.selection}' if self.document.selection else ''))
        if self.start_point is None or not self.canvas.dragging:
            return
        tool=self.tool.currentText().lower()
        if tool=='selection':
            self.document.select(self.start_point,(x,y));self.refresh(False)
        elif tool in ('pencil','eraser'):
            self.document.paint(tool,self.previous,(x,y),self.color,self.brush.value(),checkpoint=False)
            self.previous=(max(0,min(self.document.width-1,x)),max(0,min(self.document.height-1,y)))
            self.dirty=True;self.refresh(False)

    def release(self,x,y):
        if self.start_point is None:
            return
        tool=self.tool.currentText().lower()
        if tool in ('line','rectangle','ellipse'):
            self.document.paint(tool,self.start_point,(x,y),self.color,self.brush.value(),checkpoint=False);self.dirty=True
        elif tool=='selection':
            self.document.select(self.start_point,(x,y))
        self.start_point=None;self.previous=None;self.refresh()

    def undo(self):
        if self.document.undo():
            self.dirty=True;self.refresh()

    def redo(self):
        if self.document.redo():
            self.dirty=True;self.refresh()

    def update_color(self):
        self.color_button.setText('Color #%02x%02x%02x'%self.color[:3])
        self.color_button.setStyleSheet('border-bottom: 4px solid #%02x%02x%02x;'%self.color[:3])

    def choose_color(self):
        color=QColorDialog.getColor(QColor(*self.color),self,'Host paint color',QColorDialog.ShowAlphaChannel)
        if color.isValid():
            self.color=color.getRgb();self.update_color()

    def pick_palette(self,item):
        self.color=(*item.data(Qt.UserRole),255);self.update_color()

    def edit_palette_color(self,item):
        if self.document.palette_locked:
            self.notice.setText('Unlock working palette before editing');return
        index=self.palette_list.row(item);color=QColorDialog.getColor(QColor(*self.document.palette[index]),self,'Working palette color')
        if color.isValid():
            self.document.checkpoint();self.document.palette[index]=color.getRgb()[:3];self.dirty=True;self.refresh()

    def lock_palette(self,value):
        if not self.updating:
            self.document.checkpoint();self.document.palette_locked=value;self.dirty=True

    def set_palette(self,colors):
        if self.document.palette_locked:
            raise ValueError('Unlock the working palette first')
        self.document.checkpoint();self.document.palette=colors;self.dirty=True;self.refresh()

    def import_palette(self):
        path,_=QFileDialog.getOpenFileName(self,'Import host palette','','Palettes (*.gpl *.hex *.txt *.json *.png)')
        if path:
            try:
                self.set_palette(load_palette(path));self.notice.setText('Working palette imported. Remap explicitly to change a layer.')
            except Exception as exc:
                self.notice.setText(str(exc))

    def export_palette(self):
        path,_=QFileDialog.getSaveFileName(self,'Export host palette','','GPL (*.gpl);;HEX (*.hex);;JSON (*.json);;PNG strip (*.png)')
        if path:
            try:
                if Path(path).suffix.lower()=='.png':
                    strip=Image.new('RGB',(len(self.document.palette),1));strip.putdata(self.document.palette);strip.save(path,format='PNG')
                else:
                    kind={'.gpl':'gpl','.hex':'hex','.json':'json'}.get(Path(path).suffix.lower())
                    if kind is None:raise ValueError('Choose a supported extension')
                    Path(path).write_text(palette_text(self.document.palette,kind),encoding='utf-8')
                self.notice.setText('Host palette exported')
            except Exception as exc:
                self.notice.setText(str(exc))

    def extract_composite(self):
        self.mutate(lambda:self.set_palette(extract_palette(self.document.composite(),self.palette_count.value())))

    def extract_reference(self):
        path,_=QFileDialog.getOpenFileName(self,'Extract palette from a local reference','','Images (*.png *.jpg *.jpeg)')
        if path:
            try:
                if Path(path).stat().st_size>16*1024*1024:raise ValueError('Reference file exceeds 16 MiB')
                with Image.open(path) as im:
                    if im.width>1024 or im.height>1024 or im.width*im.height>1024*1024:raise ValueError('Reference dimensions exceed 1024×1024')
                    self.set_palette(extract_palette(im,self.palette_count.value()))
                self.notice.setText('Reference colors extracted on Windows; reference artwork is not procedural output')
            except Exception as exc:
                self.notice.setText(str(exc))

    def remap_layer(self):
        self.mutate(lambda:self.document.apply_palette(self.document.palette))

    def replace_color(self):
        new=QColorDialog.getColor(QColor(*self.color),self,'Replace the current paint RGB on selected layer')
        if new.isValid():
            self.mutate(lambda:self.document.replace_color(self.color[:3],new.getRgb()[:3]))

    def delete_layer(self):
        if QMessageBox.question(self,'Delete layer','Delete the selected working layer? The original ESP32 source cannot be deleted.',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes:
            self.mutate(self.document.delete_layer)

    def move_selection(self):
        dx,ok=QInputDialog.getInt(self,'Move selected pixels','Horizontal displacement',0,-1024,1024)
        if not ok:return
        dy,ok=QInputDialog.getInt(self,'Move selected pixels','Vertical displacement',0,-1024,1024)
        if ok:self.mutate(lambda:self.document.move_selection(dx,dy))

    def confirm_discard(self):
        return not self.dirty or QMessageBox.question(self,'Unsaved pixel project','Replace this working document? Save the project first to keep manual edits.',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes

    def set_frame(self,frame):
        # Validate candidate before presenting a replacement prompt.
        candidate=PixelDocument.from_frame(frame)
        if not self.confirm_discard():return False
        self.document=candidate;self.dirty=False;self.project_path=None;self.refresh();self.notice.setText('Verified ESP32 image loaded as a locked original; draw on Manual edits or duplicate a layer')
        return True

    def new_canvas(self):
        width,ok=QInputDialog.getInt(self,'Host canvas','Width (pixels)',64,1,1024)
        if not ok:return
        height,ok=QInputDialog.getInt(self,'Host canvas','Height (pixels)',64,1,1024)
        if ok and self.confirm_discard():
            self.document=PixelDocument(width,height);self.project_path=None;self.dirty=False;self.refresh()

    def open_project(self):
        path,_=QFileDialog.getOpenFileName(self,'Open pixel project','','PixelForge project (*.pfproject.json *.json)')
        if path:
            try:
                candidate=PixelDocument.load(path)
                if self.confirm_discard():
                    self.document=candidate;self.project_path=path;self.dirty=False;self.refresh();self.notice.setText('Project validated and loaded; original source checked')
            except Exception as exc:
                self.notice.setText('Project rejected: '+str(exc))

    def save_project(self):
        path,_=QFileDialog.getSaveFileName(self,'Save pixel project',str(self.project_path or 'asset.pfproject.json'),'PixelForge project (*.pfproject.json)')
        if path:
            try:
                self.document.save(path);self.project_path=path;self.dirty=False;self.notice.setText('Project saved with original source, editable layers and working palette')
            except Exception as exc:
                self.notice.setText(str(exc))

    def export_png(self):
        path,_=QFileDialog.getSaveFileName(self,'Export host-composed PNG','','PNG (*.png)')
        if path:
            try:
                sidecar=Path(path).with_suffix('.json')
                if sidecar.exists() and QMessageBox.question(self,'Replace metadata','The export also replaces '+sidecar.name+'. Continue?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
                self.document.export_png(path);self.notice.setText('Composed PNG and provenance JSON exported; source project remains editable')
            except Exception as exc:
                self.notice.setText(str(exc))
