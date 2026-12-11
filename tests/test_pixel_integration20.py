from dataclasses import asdict
from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QMessageBox
from desktop.advanced import AdvancedConfig
from desktop.pixelforge_page import PixelForgePage
from desktop.pixel_descriptors import AssetDescriptor
from test_desktop import TestWorker

def test_explicit_review_apply_preserves_geometry_config_and_does_not_flash_or_render(qtbot):
    worker=TestWorker();submitted=[];worker.submit=lambda command:submitted.append(command) or True
    page=PixelForgePage(worker,lambda _:None,lambda:True);qtbot.addWidget(page)
    config=AdvancedConfig(kind=7,subtype=1,semantic=75,material=3,quality=3)
    page.apply_design(asdict(config))
    assert page.tabs.currentWidget() is page.advanced_page
    assert page.advanced_page.config()==asdict(config) and not submitted
    assert page.advanced_page.orientation.currentIndex()==3
    page.advanced_page.supported=True;page.advanced_page.generate()
    assert len(submitted)==1 and submitted[0][0]=='studio' and submitted[0][1]['operation']=='advanced_generate'

def test_editor_is_explicit_and_retains_source(qtbot):
    page=PixelForgePage(TestWorker(),lambda _:None,lambda:False);qtbot.addWidget(page)
    p=AdvancedConfig(width=16,height=16,bw=16,bh=16)
    frame={'pixels':bytes([2])*256,'palette':bytes([100])*384,'metadata':{'origin':'ESP32','parameters':asdict(p)}}
    page.advanced_page.current=frame;page.edit_advanced()
    assert page.tabs.currentWidget() is page.editor_page
    doc=page.editor_page.document
    assert doc.source and doc.layers[0].locked and doc.layers[0].origin=='ESP32 generated indexed source'
    doc.paint('pencil',(1,1),color=(255,0,0,255));assert doc.layers[0].image.getpixel((1,1))!=(255,0,0,255)

def test_design_collection_is_one_bounded_explicit_worker_job(qtbot):
    worker=TestWorker();submitted=[];worker.submit=lambda command:submitted.append(command) or True
    page=PixelForgePage(worker,lambda _:None,lambda:True);qtbot.addWidget(page)
    page.advanced_page.supported=True
    page.design_page.seed_from_config(asdict(AdvancedConfig(kind=8,subtype=0,material=2,semantic=0)))
    page.design_page.breed();page.design_page.table.selectAll();page.design_page.render_selected()
    assert len(submitted)==1 and submitted[0][1]['operation']=='advanced_collection'
    assert 1<=len(submitted[0][1]['args']['configs'])<=8

def test_unsaved_editor_close_is_cancellable(qtbot,monkeypatch):
    from desktop.main import Window
    window=Window(worker=TestWorker());qtbot.addWidget(window)
    window.pixel_page.editor_page.dirty=True
    monkeypatch.setattr(QMessageBox,'question',lambda *a,**k:QMessageBox.No)
    event=QCloseEvent();window.closeEvent(event)
    assert not event.isAccepted()
    window.pixel_page.editor_page.dirty=False


def test_historical_PF11_identity_compatibility_requires_exact_pixels_and_palette():
    import hashlib
    from desktop.advanced import reproduction_matches
    p=asdict(AdvancedConfig(width=16,height=16,bw=16,bh=16))
    f={'pixels':bytes([2])*256,'palette':bytes([120])*384,'metadata':{'parameters':p}}
    historical=hashlib.sha256(f['pixels']+f['palette']).hexdigest()
    assert not reproduction_matches(f,historical)
    assert reproduction_matches(f,historical,allow_legacy=True)
    changed={**f,'palette':bytes([121])*384}
    assert not reproduction_matches(changed,historical,allow_legacy=True)


def test_legacy_style_aliases_hidden_for_new_fixed_geometry_and_restored_for_PF11(qtbot):
    page=PixelForgePage(TestWorker(),lambda _:None,lambda:False);qtbot.addWidget(page)
    advanced=page.advanced_page;advanced.controls['kind'].setCurrentIndex(7)
    assert all(not advanced.controls['style'].model().item(i).isEnabled() for i in [5,7,8])
    advanced.controls['kind'].setCurrentIndex(0)
    assert all(advanced.controls['style'].model().item(i).isEnabled() for i in range(11))
