"""Native pixel display and bounded plots for measured device data."""
from collections import deque
import math
import time
from PySide6.QtCore import Qt,Signal
from PySide6.QtGui import QColor,QImage,QPainter,QPainterPath,QPen,QPixmap
from PySide6.QtWidgets import QGraphicsView,QGraphicsScene,QWidget

class PixelCanvas(QGraphicsView):
    cell_selected=Signal(int,int)
    def __init__(self):
        super().__init__();self.setScene(QGraphicsScene(self));self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse);self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.setBackgroundBrush(QColor('#182231'));self.setMinimumSize(240,240)
        self.width_pixels=0;self.height_pixels=0;self.grid=False;self.selected=None;self.paints=0;self.paint_window=time.monotonic();self.redraw_rate=0;self.last_press=None
        self.scene().addText('Waiting for device pixels').setDefaultTextColor(QColor('#9eafc5'))
    def set_image(self,image):
        changed=image.width()!=self.width_pixels;self.width_pixels=image.width();self.height_pixels=image.height();self.scene().clear()
        self.scene().addPixmap(QPixmap.fromImage(image));self.setSceneRect(0,0,image.width(),image.height())
        if changed:self.set_zoom(max(1,min(12,int(min(self.viewport().width(),self.viewport().height())/image.width()))))
        self.viewport().update()
    def set_zoom(self,value):self.resetTransform();self.scale(value,value)
    def wheelEvent(self,event):
        factor=1.25 if event.angleDelta().y()>0 else .8;new=self.transform().m11()*factor
        if .5<=new<=64:self.scale(factor,factor)
        event.accept()
    def mousePressEvent(self,event):self.last_press=event.position();super().mousePressEvent(event)
    def mouseReleaseEvent(self,event):
        if self.last_press is not None and (event.position()-self.last_press).manhattanLength()<4:
            point=self.mapToScene(event.position().toPoint());x,y=math.floor(point.x()),math.floor(point.y())
            if 0<=x<self.width_pixels and 0<=y<self.height_pixels:self.cell_selected.emit(x,y)
        super().mouseReleaseEvent(event)
    def drawBackground(self,painter,rect):
        painter.fillRect(rect,QColor('#1d2a3b'))
        # Checkerboard is only a transparency visualization, never artwork data.
        step=4;x0=math.floor(rect.left()/step)*step;y0=math.floor(rect.top()/step)*step
        if rect.width()/step*rect.height()/step<50000:
            for y in range(y0,math.ceil(rect.bottom()),step):
                for x in range(x0,math.ceil(rect.right()),step):
                    if (x//step+y//step)&1:painter.fillRect(x,y,step,step,QColor('#26384c'))
    def drawForeground(self,painter,rect):
        if self.grid and self.transform().m11()>=6:
            pen=QPen(QColor(100,130,150,100));pen.setCosmetic(True);painter.setPen(pen)
            for v in range(self.width_pixels+1):painter.drawLine(v,0,v,self.height_pixels)
            for v in range(self.height_pixels+1):painter.drawLine(0,v,self.width_pixels,v)
        if self.selected:
            pen=QPen(QColor('#fff3a0'));pen.setCosmetic(True);painter.setPen(pen);painter.drawRect(*self.selected,1,1)
    def paintEvent(self,event):
        super().paintEvent(event);self.paints+=1;now=time.monotonic()
        if now-self.paint_window>=1:self.redraw_rate=self.paints/(now-self.paint_window);self.paints=0;self.paint_window=now

def image_from_indices(pixels,palette,width,transparent=False):
    if len(pixels)!=width*width or len(palette)%3:raise ValueError('Invalid indexed image dimensions')
    colors=[QColor(palette[i],palette[i+1],palette[i+2]).rgba() for i in range(0,len(palette),3)]
    if transparent:colors[0]=QColor(0,0,0,0).rgba()
    image=QImage(pixels,width,width,width,QImage.Format_Indexed8).copy();image.setColorTable(colors);return image

class HistoryPlot(QWidget):
    def __init__(self,labels=('Population','Births','Deaths'),minimum_scale=1):
        super().__init__();self.values=deque(maxlen=240);self.labels=labels;self.minimum_scale=minimum_scale;self.setMinimumHeight(120)
    def append(self,values):self.values.append(tuple(values));self.update()
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.Antialiasing);painter.fillRect(self.rect(),QColor('#111a27'))
        colors=['#62e6bd','#92b9ff','#ee8b9c'];area=self.rect().adjusted(10,25,-10,-12)
        painter.setPen(QColor('#91a5bf'));painter.drawText(10,17,' / '.join(self.labels)+' · measured samples')
        if not self.values:return
        maximum=max(self.minimum_scale,max(max(v) for v in self.values));length=max(2,len(self.values))
        for series in range(len(self.labels)):
            path=QPainterPath()
            for i,values in enumerate(self.values):
                x=area.left()+area.width()*i/(length-1);y=area.bottom()-area.height()*values[series]/maximum
                if i:path.lineTo(x,y)
                else:path.moveTo(x,y)
            painter.setPen(QPen(QColor(colors[series%3]),1.5));painter.drawPath(path)
